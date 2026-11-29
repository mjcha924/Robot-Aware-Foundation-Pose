import json,os,subprocess,time
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--scenario',choices=['grasp_transport','release_retreat'],required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--limit',type=int,default=1);p.add_argument('--run-id',action='append');p.add_argument('--carry-pitch',type=float,default=-25);a=p.parse_args()
root=a.output;root.mkdir(exist_ok=False)
cfg=json.loads(Path('configs/omy_tracking/pilot_capture.json').read_text()); py=cfg['python']
assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='feature/omy-tracking-dataset'
(root/'config_snapshot.json').write_text(json.dumps(cfg,indent=2))
results=[]
def run(args,log):
    with log.open('x') as f:
        subprocess.run(list(map(str,args)),stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'YES'},check=True,timeout=900)
slots=json.loads(Path('configs/omy_tracking/expansion_90_20261129.json').read_text())['runs']
from audit_omy_expansion_cohort import audit as cohort_audit
cohort_config=json.loads(Path('configs/omy_tracking/expansion_90_20261129.json').read_text())
existing=cohort_audit(cohort_config,Path(cohort_config['output_root']))['accepted']
for i,slot in enumerate([s for s in slots if s['scenario']==a.scenario and s['run_id'] not in existing and (not a.run_id or s['run_id'] in a.run_id)][:a.limit]):
    obj=slot['object'];variant=int(slot['run_id'].rsplit('_',1)[1])
    s=cfg['objects'][obj]; parent=root/(slot['run_id']+'_source'); logs=root/(slot['run_id']+'_logs'); logs.mkdir(exist_ok=False)
    x,y=[(.22,-.16),(.215,-.165),(.225,-.155),(.218,-.17),(.23,-.16),(.21,-.15)][variant]; eye=cfg['camera']['eye']; z=s['rest_root_z_m']; seed=slot['seed']; started=time.monotonic()
    # Separate B/C source trajectories beyond their seeds and exported intervals.
    if a.scenario=='grasp_transport':x+=.002;y+=.002
    else:x+=.003;y-=.004
    cmd=[py,'scripts/render_omy_motion_check.py','--scene',cfg['scene'],'--output',parent,'--frames',540,'--export-observations','--upright-target','--upright-axis',s['upright_axis'],'--upright-angle',s['upright_angle_deg'],'--target-yaw',s['target_yaw_deg'],'--target-x',x,'--target-y',y,'--target-usd','https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/YCB/Axis_Aligned/'+s['asset'],'--target-mass',s['mass_kg'],'--collision-approximation',s['collision'],'--seed',seed,'--camera-eye',*eye,'--camera-look',*cfg['camera']['look'],'--occlusion-probe','--occlusion-centre-x',x+.1*(eye[0]-x),'--occlusion-y',y+.1*(eye[1]-y),'--occlusion-z',z+.1*(eye[2]-z),'--occlusion-amplitude',[-.09,-.07,-.11,-.08,-.10,-.12][variant],'--occlusion-clearance-rise',[.08,.10,.07,.09,.06,.11][variant],'--occlusion-cycle-frames',[150,180,165,195,160,175][variant],'--no-gif']
    cmd=cmd[:cmd.index('--occlusion-probe')]
    cmd[1]='scripts/render_omy_expansion.py'
    cmd[cmd.index('--frames')+1]=1500
    cmd += ['--grasp-probe','--carry-probe','--place-probe','--pilot-timing','--stop-after-retreat','--moving-pad-centre',
            '--grasp-height',s['grasp_height_m'],'--grasp-offset-x',s['grasp_offset_xy_m'][0],'--grasp-offset-y',s['grasp_offset_xy_m'][1],
            '--gripper-close',s['gripper_close_rad'],'--carry-x',[.05,.045,-.045,.04,-.04,.035][variant],
            '--carry-y',[.025,.04,.035,-.03,.02,-.04][variant],'--carry-yaw',[-45,-43,-41,-39,-37,-47][variant],
            '--carry-pitch',a.carry_pitch,'--carry-hold-frames',120,'--place-return-pitch','--release-lift-distance',.04,
            '--release-lift-frames',15,'--freeze-release-tcp','--release-ramp-frames',30,'--release-open-angle',.02,
            '--lift-distance',s['lift_distance_m'],'--approach-clearance',.08,'--approach-offset-x',-.08,'--retreat-y',.12,'--retreat-tail-frames',150,'--no-gif']
    if a.scenario=='release_retreat':
        for flag,value in [('--carry-x',[.04,-.05,.035,-.045,.05,-.03][variant]),
                           ('--carry-y',[-.025,.03,.045,.025,-.035,-.04][variant]),
                           ('--carry-yaw',[-38,-46,-42,-40,-44,-36][variant])]:
            cmd[cmd.index(flag)+1]=value
    (logs/'command.json').write_text(json.dumps(list(map(str,cmd)),indent=2))
    row={'object':obj,'run_id':slot['run_id'],'split':slot['split'],'seed':seed,'status':'running'}; results.append(row)
    try:
        run(['python3','scripts/run_omy_capture_measured.py','--output',parent,'--log',logs/'capture.log','--',*cmd],logs/'resource_wrapper.log')
        run([py,'scripts/check_omy_task_behavior.py',parent,s['model']],logs/'behavior.log')
        behavior=json.loads((parent/'task_behavior.json').read_text())
        task='B' if a.scenario=='grasp_transport' else 'C'
        if not behavior.get(task,{}).get('behavior_pass') or not behavior.get('no_deep_table_penetration'):
            raise ValueError('Physical behavior rejected; full raw capture and task_behavior.json retained')
        if not behavior.get('phase_frames',{}).get('retreat'):
            raise ValueError('Retreat was not reached; full raw capture retained')
        run([py,'scripts/audit_omy_all_link_fk.py',parent],logs/'fk.log')
        records=json.loads((parent/'diagnostics.json').read_text())['frames']
        carry=[r['frame'] for r in records if r['phase']=='carry'];close=[r['frame'] for r in records if r['phase']=='close']
        if not carry or not close:raise ValueError('Missing grasp/carry phases')
        descend=[r['frame'] for r in records if r['phase']=='descend']
        if not descend:raise ValueError('Missing approach/descend boundary')
        # Include clear pre-approach and post-release recovery around grasp/carry.
        start,stop=(max(1,descend[0]-60),len(records)) if a.scenario=='grasp_transport' else (carry[-1]-29,len(records))
        audit=parent/'exported_geometry_audit'
        run([py,'scripts/audit_omy_exported_geometry.py',parent,'--model',s['model'],'--start',start,'--stop',stop,'--output',audit],logs/'geometry.log')
        sample=root/slot['run_id']
        run([py,'scripts/package_omy_sample.py',parent,sample,'--model',s['model'],'--start',start,'--stop',stop,'--task','B' if a.scenario=='grasp_transport' else 'C','--object',obj,'--seed',seed,'--parent-group',slot['run_id'],'--split',slot['split']],logs/'package.log')
        run([py,'scripts/validate_omy_sample.py',sample,'--model-audit',s['model_audit'],'--geometry-audit',audit,'--gates','configs/omy_tracking/expansion_acceptance.json'],logs/'validate.log')
        run([py,'scripts/validate_omy_expansion.py',sample,'--scenario',a.scenario,'--output',sample/'validation/expansion_acceptance.json'],logs/'expansion_validate.log')
        run([py,'scripts/encode_omy_review.py',sample],logs/'video.log')
        run([py,'scripts/package_omy_overlay_video.py',audit/'geometry_overlay.mp4',sample/'validation/geometry_overlay.mp4','--start-frame',0,'--frames',stop-start],logs/'overlay.log')
        row['status']='technical_checks_completed';row['sample']=str(sample)
    except Exception as e: row['status']='failed';row['error']=str(e)
    row['wall_seconds']=time.monotonic()-started
    (root/'status.json').write_text(json.dumps(results,indent=2));print(json.dumps(row),flush=True)
