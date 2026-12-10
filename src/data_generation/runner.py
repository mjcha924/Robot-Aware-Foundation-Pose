"""Serial stage runner with fresh outputs and fail-closed acceptance evidence."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from .adapters import get_adapter
from .plan import DELIVERED, MECHANISM, SCENARIOS, fingerprint


def write_json(path, value):
    with Path(path).open('x') as stream:
        json.dump(value,stream,indent=2,allow_nan=False)
        stream.write('\n')


def require_report(path, key):
    report=json.loads(Path(path).read_text())
    if report.get(key) is not True:
        raise ValueError(f'{path}: {key} is not true')
    if 'checks' in report and (not report['checks'] or any(v is not True for v in report['checks'].values())):
        raise ValueError(f'{path}: missing or failed checks')
    return report


def preflight(repo, plan, capture_config):
    adapter=get_adapter(plan['configuration']['robot'],capture_config)
    missing=[str(p) for name in adapter.prerequisites() if not (p:=Path(name) if Path(name).is_absolute() else repo/name).exists()] if adapter else []
    try:
        gpu=subprocess.run(['nvidia-smi','--query-gpu=name,memory.free','--format=csv,noheader'],
                           capture_output=True,text=True,timeout=10)
        gpu_available=gpu.returncode==0
        gpu_detail=(gpu.stdout+gpu.stderr).strip()
    except (OSError,subprocess.TimeoutExpired) as exc:
        gpu_available=False;gpu_detail=str(exc)
    return {'passed':adapter is not None and not missing and gpu_available,
            'robot_backend_available':adapter is not None,'missing_prerequisites':missing,
            'gpu_available':gpu_available,'gpu_detail':gpu_detail,
            'supported_objects':list(capture_config['objects']),
            'scope':'Environment only; this is not physics or dataset acceptance'}


def run_episode(repo, output, episode, capture_config, plan_hash, gpu_lock_fd=None):
    """An attempted capture stays distinct from accepted data even after failure."""
    adapter=get_adapter(episode['robot'],capture_config)
    adapter.validate_episode(episode)
    output.mkdir(parents=True,exist_ok=False)
    logs=output/'logs';logs.mkdir()
    raw=output/'raw';sample=output/'sample';geometry=output/'geometry'
    py=capture_config['python']
    obj=capture_config['objects'][episode['object']]
    lighting=output/'lighting.json';write_json(lighting,episode['variants'][0]['lighting'])
    write_json(output/'episode.json',episode)
    if 'camera_view' in episode:
        write_json(output/'camera_view.json',{'recipe':episode['camera_view'],'resolved':adapter.camera_parameters(episode)})
    if 'design' in episode:write_json(output/'design.json',episode['design'])
    status={'episode_id':episode['episode_id'],'plan_sha256':plan_hash,'accepted':False,
            'parent_group_id':episode['parent_group_id'],'split':episode['split'],
            'role':episode['role'],'stages':[], 'appearance_variants_generated':0}
    started=time.monotonic()

    def stage(name, command):
        command=list(map(str,command))
        write_json(logs/(name+'.command.json'),command)
        before=time.monotonic()
        with (logs/(name+'.log')).open('x') as stream:
            # Keep the caller's EULA choice; never auto-accept it here.
            environment=os.environ.copy()
            environment.pop('ROBOT_GENERATION_GPU_LOCK_FD',None)
            if gpu_lock_fd is not None:environment['ROBOT_GENERATION_GPU_LOCK_FD']=str(gpu_lock_fd)
            result=subprocess.run(command,cwd=repo,stdout=stream,stderr=subprocess.STDOUT,
                                  timeout=1800,check=False,env=environment,
                                  pass_fds=() if gpu_lock_fd is None else (gpu_lock_fd,))
        status['stages'].append({'name':name,'returncode':result.returncode,
                                 'wall_seconds':time.monotonic()-before})
        if result.returncode:raise RuntimeError(f'Stage {name} failed; see {logs/(name+".log")}')

    try:
        stage('capture',adapter.capture_command(episode,raw,lighting))
        if (raw/'error.txt').exists():raise RuntimeError('Capture recorded an error')
        records=json.loads((raw/'diagnostics.json').read_text())['frames']
        if capture_config.get('enable_self_collisions'):
            stage('self_collision',[py,'scripts/audit_generation_self_collision.py',raw])
            require_report(raw/'self_collision_audit.json','passed')
        if 'camera_view' in episode:
            from .cameras import audit_camera_recording
            write_json(raw/'camera_view_audit.json',audit_camera_recording(adapter.camera_parameters(episode),records))
            require_report(raw/'camera_view_audit.json','passed')
            status['camera_view_passed']=True
        stage('behavior',[py,'scripts/check_omy_task_behavior.py',raw,obj['model']])
        behavior=json.loads((raw/'task_behavior.json').read_text())
        task=SCENARIOS[episode['scenario']]
        # Variants whose point is that the object moves (push, failed grasp) are judged by the scenario validator.
        moving=DELIVERED[episode['scenario']]=='relative_motion'
        if (not moving and behavior.get(task,{}).get('behavior_pass') is not True) or behavior.get('no_deep_table_penetration') is not True:
            raise ValueError('Measured physical behavior failed; capture retained')
        if 'design' in episode and task in ('B','C') and not moving and any(behavior.get(t,{}).get('behavior_pass') is not True for t in ('B','C')):
            raise ValueError('Diversity manipulation requires both a valid grasp and supported release; capture retained')
        robot_args=adapter.geometry_arguments(raw)
        inventory=robot_args[robot_args.index('--inventory')+1]
        stage('fk',[py,'scripts/audit_omy_all_link_fk.py',raw,'--inventory',inventory])
        require_report(raw/'all_link_fk_audit.json','passed')
        if 'design' in episode:
            stage('control_jacobian',[py,'scripts/audit_control_jacobian.py',raw,'--inventory',inventory,
                                     '--output',raw/'control_jacobian_audit.json'])
            require_report(raw/'control_jacobian_audit.json','passed')
        start,stop=adapter.select_interval(episode,records)
        # Regrasp clips may use their own bound (Franka: two grasp attempts need up to 1,200 frames); the
        # adapter trims to it, so the check here and the technical duration gate must use the same bound.
        limit=capture_config.get('maximum_clip_frames')
        if episode['scenario']=='relative_motion_regrasp' and capture_config.get('regrasp_maximum_clip_frames'):
            limit=capture_config['regrasp_maximum_clip_frames']
        write_json(raw/'interval_selection.json',dict(passed=limit is None or stop-start<=limit,start=start,stop=stop,frames=stop-start,
            maximum_clip_frames=limit,
            policy='Retain task phases and recovery; optional duration bound trims approach only, preserving at least 30 approach frames (regrasp: trims the tail of the final retreat, keeping at least 90 retreat frames).'))
        require_report(raw/'interval_selection.json','passed')
        stage('geometry',[py,'scripts/audit_omy_exported_geometry.py',raw,'--model',obj['model'],
                          '--start',start,'--stop',stop,'--output',geometry,*robot_args])
        require_report(geometry/'report.json','passed')
        stage('package',[py,'scripts/package_omy_sample.py',raw,sample,'--model',obj['model'],
                         '--start',start,'--stop',stop,'--task',task,'--object',episode['object'],
                         '--seed',episode['physics_seed'],'--parent-group',episode['parent_group_id'],'--split',episode['split'],*robot_args])
        stage('technical',[py,'scripts/validate_omy_sample.py',sample,'--model-audit',obj['model_audit'],
                           '--geometry-audit',geometry,'--gates','configs/omy_tracking/expansion_acceptance.json',
                           *(['--object-motion-by-scenario'] if moving else []),
                           *(['--maximum-clip-duration-s',limit/30] if limit and limit>900 else [])])
        require_report(sample/'validation/acceptance.json','technical_pass')
        scenario_report=sample/'validation/expansion_acceptance.json'
        mechanism=['--mechanism',MECHANISM[episode['scenario']]] if episode['scenario'] in MECHANISM else []
        if episode['scenario'] in ('full_occlusion_short','full_occlusion_long'):
            from .adapters import FULL_OCCLUSION_BOUNDS_S,FULL_OCCLUSION_NEAR_FULL_MAX_VISIBLE
            mechanism+=['--duration-bounds',*FULL_OCCLUSION_BOUNDS_S[MECHANISM[episode['scenario']]],
                        '--near-full-max-visible',FULL_OCCLUSION_NEAR_FULL_MAX_VISIBLE]
        stage('scenario',[py,'scripts/validate_omy_expansion.py',sample,'--scenario',DELIVERED[episode['scenario']],*mechanism,'--output',scenario_report])
        require_report(scenario_report,'passed')
        stage('video',[py,'scripts/encode_omy_review.py',sample])
        stage('overlay',[py,'scripts/package_omy_overlay_video.py',geometry/'geometry_overlay.mp4',
                         sample/'validation/geometry_overlay.mp4','--start-frame',0,'--frames',stop-start])
        stage('delivery',[py,'scripts/audit_omy_expansion_delivery.py',sample,'--output',output/'delivery_audit.json'])
        require_report(output/'delivery_audit.json','passed')
        # Provenance supplements the legacy format without changing its truth boundary.
        write_json(sample/'generation.json',{'episode':episode,'plan_sha256':plan_hash,
                  'capture_config_sha256':fingerprint(capture_config),'role':episode['role'],
                  'variant_id':episode['variants'][0]['variant_id']})
        status.update(accepted=True,sample=str(sample),appearance_variants_generated=1)
    except Exception as exc:
        status['error']=f'{type(exc).__name__}: {exc}'
    finally:
        status['wall_seconds']=time.monotonic()-started
        write_json(output/'status.json',status)
        if capture_config.get('trim_after_capture'):
            # Opt-in disk policy (2026-12-08): never changes acceptance; see data_generation/trim.py.
            from .trim import trim_capture
            try:trim_capture(output,status['accepted'])
            except Exception as exc:write_json(output/'trim_error.json',{'error':f'{type(exc).__name__}: {exc}'})
    return status


def execute(repo, output, plan, capture_config, episode_ids):
    selected=[e for e in plan['episodes'] if e['episode_id'] in episode_ids]
    if not selected or len(selected)!=len(set(episode_ids)):
        raise ValueError('Choose valid explicit --episode IDs from the plan')
    adapter=get_adapter(plan['configuration']['robot'],capture_config)
    for episode in selected:adapter.validate_episode(episode)
    environment=preflight(repo,plan,capture_config)
    if not environment['passed']:raise RuntimeError(json.dumps(environment))
    # Coordinates this runner's GPU stages; existing unrelated jobs are not stopped.
    lockpath=repo/'outputs/generation_gpu.lock';lockpath.parent.mkdir(exist_ok=True)
    with lockpath.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        output.mkdir(parents=True,exist_ok=False)
        write_json(output/'plan.json',plan)
        write_json(output/'capture_config.json',capture_config)
        write_json(output/'preflight.json',environment)
        sources={}
        for directory in ('scripts','src/data_generation','configs/omy_tracking','configs/generation'):
            for p in sorted((repo/directory).rglob('*')):
                if p.is_file() and p.suffix in ('.py','.json'):
                    sources[str(p.relative_to(repo))]=hashlib.sha256(p.read_bytes()).hexdigest()
        write_json(output/'source_hashes.json',sources)
        results=[run_episode(repo,output/e['episode_id'],e,capture_config,plan['plan_sha256'],lock.fileno()) for e in selected]
        summary={'accepted':sum(r['accepted'] for r in results),'attempted':len(results),
                 'planned_independent_episodes':plan['independent_episode_count'],
                 'planned_capture_count':len(plan['episodes']),'results':results,
                 'lighting_replay_complete':False,'role':plan['configuration']['role']}
        write_json(output/'summary.json',summary)
        return summary
