"""Measure dataset coverage without treating planned captures or retries as data.

Uses privileged poses for offline analysis only, never tracker inference.
"""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np

FACTORS=('robot','object','scenario','context','motion','viewpoint')


def read(path):return json.loads(Path(path).read_text())


def factors(episode):
    return {**{k:episode[k] for k in ('robot','object','scenario')},
            'context':episode.get('design',{}).get('context','workbench'),
            'motion':episode.get('design',{}).get('motion','legacy'),
            'viewpoint':episode.get('camera_view',{}).get('name','baseline')}


def motion_metrics(poses,times):
    poses=np.asarray(poses,dtype=float);times=np.asarray(times,dtype=float)
    if len(poses)<2:return None
    dt=np.diff(times)
    if not np.isfinite(poses).all() or not np.isfinite(times).all() or np.any(dt<=0):
        raise ValueError('Nonfinite poses or nonincreasing time')
    xyz=poses[:,:3,3];distance=np.linalg.norm(np.diff(xyz,axis=0),axis=1)
    net=xyz[-1]-xyz[0];net_length=float(np.linalg.norm(net))
    projection=(xyz-xyz[0])@(net/net_length) if net_length>1e-9 else None
    reverse=None if projection is None else float((np.maximum.accumulate(projection)-projection).max())
    rotation=poses[:,:3,:3]
    relative=np.einsum('nji,njk->nik',rotation[:-1],rotation[1:])
    angles=np.degrees(np.arccos(np.clip((np.trace(relative,axis1=1,axis2=2)-1)/2,-1,1)))
    angle_net=np.degrees(np.arccos(np.clip((np.trace(rotation[0].T@rotation[-1])-1)/2,-1,1)))
    return dict(path_m=float(distance.sum()),net_m=net_length,max_backward_excursion_along_net_axis_m=reverse,
                xyz_range_m=np.ptp(xyz,axis=0).tolist(),max_speed_m_s=float((distance/dt).max()),
                rotation_path_deg=float(angles.sum()),rotation_net_deg=float(angle_net),
                stationary_time_fraction=float(dt[(distance/dt<.001)&(angles/dt<1.)].sum()/dt.sum()),
                sampled_duration_s=float(times[-1]-times[0]))


def measurements(root):
    sample=root/'sample'
    rows=[json.loads(line) for line in (sample/'frames.jsonl').read_text().splitlines()]
    metrics={}
    for name,key in [('object','T_world_object_gt'),('effector','T_world_effector')]:
        metrics[name]=motion_metrics([r[key] for r in rows],[r['timestamp_s'] for r in rows])
        carry=[r for r in rows if r['task_phase']=='carry']
        metrics[name+'_carry']=motion_metrics([r[key] for r in carry],[r['timestamp_s'] for r in carry])
        released=[r for r in rows if r['task_phase'] in ('release','retreat')]
        metrics[name+'_release_retreat']=motion_metrics([r[key] for r in released],[r['timestamp_s'] for r in released])
    trace=np.array([list(np.asarray(r['T_world_object_gt']).ravel())+r['joint_positions'] for r in rows])
    # Exact quantized trace duplication is a lower bound, not a near-duplicate detector.
    metrics['quantized_trace_sha256']=hashlib.sha256(np.round(trace,6).astype('<f8').tobytes()).hexdigest()
    vis=np.array([r['visible_fraction'] for r in read(root/'geometry/report.json')['frames']])
    if len(vis)!=len(rows) or not np.isfinite(vis).all() or np.any((vis<0)|(vis>1)):
        raise ValueError('Visibility does not match selected frames')
    metrics.update(selected_frames=len(rows),duration_s=len(rows)/30,
        visibility=dict(minimum=float(vis.min()),full_frames=int((vis==0).sum()),
                        low_frames=int(((vis>0)&(vis<.3)).sum()),
                        partial_frames=int(((vis>=.3)&(vis<.8)).sum()),clear_frames=int((vis>=.8).sum())))
    return metrics


def audit(runs):
    if len({Path(run).resolve() for run in runs})!=len(runs):raise ValueError('Duplicate run directory')
    planned={};attempts=[]
    for run in runs:
        run=Path(run);plan=read(run/'plan.json')
        capture_hash=None
        if (run/'capture_config.json').exists():
            capture_hash=hashlib.sha256(json.dumps(read(run/'capture_config.json'),sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        for episode in plan['episodes']:
            planned[(episode['parent_group_id'],episode['episode_id'])]=episode
        for path in sorted(run.glob('*/episode.json')):
            root=path.parent;episode=read(path)
            status=read(root/'status.json') if (root/'status.json').exists() else {'accepted':False,'error':'incomplete'}
            interruption=read(root/'interruption.json') if (root/'interruption.json').exists() else {}
            accepted=status.get('accepted') is True
            if accepted:
                if 'camera_view' in episode and read(root/'raw/camera_view_audit.json').get('passed') is not True:
                    raise ValueError('Accepted sample failed requested-camera verification')
                if capture_hash is not None and read(root/'sample/generation.json')['capture_config_sha256']!=capture_hash:
                    raise ValueError('Accepted sample capture configuration does not match its run')
                for report,key in [('delivery_audit.json','passed'),('sample/validation/acceptance.json','technical_pass'),('sample/validation/expansion_acceptance.json','passed')]:
                    if read(root/report).get(key) is not True:raise ValueError('Inconsistent accepted status: '+str(root))
            entry=dict(episode_id=episode['episode_id'],plan_sha256=plan['plan_sha256'],
                capture_config_sha256=capture_hash,
                parent_group_id=episode['parent_group_id'],source=str(root),accepted=accepted,
                factors=factors(episode),error=status.get('error') or interruption.get('reason'),
                failed_stages=[s['name'] for s in status.get('stages',[]) if s['returncode']!=0])
            if accepted:entry['measured']=measurements(root)
            attempts.append(entry)
    accepted=[a for a in attempts if a['accepted']]
    # Retries count as attempts, but each planned episode contributes once to coverage.
    unique_accepted={(a['parent_group_id'],a['episode_id']):a for a in accepted}
    unique_attempts={(a['parent_group_id'],a['episode_id']):a for a in attempts}
    selected_sources={a['source'] for a in unique_accepted.values()}
    for a in attempts:a['selected_for_coverage']=a['accepted'] and a['source'] in selected_sources
    rows=[factors(e) for e in planned.values()]
    tables={}
    for keys in [*( (f,) for f in FACTORS),*itertools.combinations(FACTORS,2)]:
        counts=[]
        for values in sorted({tuple(row[k] for k in keys) for row in rows}):
            matches=lambda row:tuple(row[k] for k in keys)==values
            counts.append(dict(values=dict(zip(keys,values)),planned=sum(matches(row) for row in rows),
                attempted=sum(matches(a['factors']) for a in unique_attempts.values()),
                accepted=sum(matches(a['factors']) for a in unique_accepted.values())))
        tables[' x '.join(keys)]=counts
    duplicates=defaultdict(list)
    for a in accepted:duplicates[a['measured']['quantized_trace_sha256']].append(a['source'])
    groups=defaultdict(list)
    for a in unique_accepted.values():groups[a['parent_group_id']].append(a['episode_id'])
    families=defaultdict(list)
    for a in unique_accepted.values():
        families[' / '.join(a['factors'][k] for k in ('robot','object','motion'))].append(a['source'])
    return dict(schema_version=1,scope='Generation coverage under declared allocations, not tracking accuracy or proof of unbiasedness',
        planned_captures=len(planned),attempts=len(attempts),accepted_attempts=len(accepted),
        planned_render_targets=sum(len(e['variants']) for e in planned.values()),
        accepted_baseline_videos=len(unique_accepted),lighting_replays_in_this_report=0,
        accepted_unique_captures=len(unique_accepted),accepted_physical_recipe_groups=len(groups),
        selected_samples=sorted(selected_sources),conservative_motion_families=dict(families),
        selected_frames=sum(a['measured']['selected_frames'] for a in unique_accepted.values()),
        selected_seconds=sum(a['measured']['duration_s'] for a in unique_accepted.values()),
        coverage=tables,physical_recipe_groups=dict(groups),
        exact_quantized_duplicate_traces=[v for v in duplicates.values() if len(v)>1],attempt_details=attempts,
        interpretation=['Counts are clips, not frames; retries are deduplicated by physical parent and episode ID even when plan ordering or lighting targets change.',
            'Camera/context/lighting siblings share recipe groups and must share any future split.',
            'Physical recipe groups are bookkeeping units, not evidence of statistical independence.',
            'Conservative motion families group robot/object/profile across conditions and repeats; B/C can reuse similar controller paths despite different parent IDs.',
            'Failure/rejection gaps may introduce selection bias; inspect attempted versus accepted cells.',
            'Metrics use selected intervals. Carry metrics exclude approach/retreat; C may contain only a carry tail.',
            'Pose differences and rotation path include simulator jitter; stationary threshold is <1 mm/s AND <1 degree/s.',
            'No exact duplicate does not establish absence of correlated or near-duplicate trajectories.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs',type=Path,nargs='+');parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();report=audit(args.runs)
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/'coverage.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    with (args.output/'captures.csv').open('w',newline='') as stream:
        fields=['episode_id',*FACTORS,'accepted','selected_for_coverage','parent_group_id','capture_config_sha256','selected_frames','duration_s','object_path_m','effector_path_m','object_carry_path_m','object_carry_net_m','object_release_retreat_path_m','object_release_retreat_net_m','error']
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for a in report['attempt_details']:
            m=a.get('measured',{})
            row={k:a[k] for k in ['episode_id','accepted','selected_for_coverage','parent_group_id','capture_config_sha256','error']};row.update(a['factors'])
            row.update({k:m.get(k) for k in ['selected_frames','duration_s']})
            row.update(object_path_m=m.get('object',{}).get('path_m'),effector_path_m=m.get('effector',{}).get('path_m'),
                       object_carry_path_m=(m.get('object_carry') or {}).get('path_m'),object_carry_net_m=(m.get('object_carry') or {}).get('net_m'),
                       object_release_retreat_path_m=(m.get('object_release_retreat') or {}).get('path_m'),object_release_retreat_net_m=(m.get('object_release_retreat') or {}).get('net_m'))
            writer.writerow(row)
    print(json.dumps({k:v for k,v in report.items() if k not in ('attempt_details','coverage','physical_recipe_groups','selected_samples','conservative_motion_families')},indent=2))


if __name__=='__main__':main()
