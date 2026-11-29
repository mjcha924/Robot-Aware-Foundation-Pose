import argparse,json,os,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,default=Path('outputs/omy_expansion_90_20261129_001/relative_batch_001'))
p.add_argument('--run-id',action='append')
p.add_argument('--force-scale',type=float,default=1.)
p.add_argument('--duration-scale',type=float,default=1.)
options=p.parse_args()
if options.force_scale<=0 or options.duration_scale<=0:p.error('Scales must be positive')
root=options.output;root.mkdir(exist_ok=False)
cfg=json.loads(Path('configs/omy_tracking/pilot_capture.json').read_text()); py=cfg['python']
assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='feature/omy-tracking-dataset'
(root/'config_snapshot.json').write_text(json.dumps(cfg,indent=2))
results=[]
def run(args,log):
    with log.open('x') as f:
        subprocess.run(list(map(str,args)),stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'YES'},check=True,timeout=900)
slots=json.loads(Path('configs/omy_tracking/expansion_90_20261129.json').read_text())['runs']
for i,slot in enumerate(s for s in slots if s['scenario']=='relative_motion'):
    if options.run_id and slot['run_id'] not in options.run_id:continue
    obj=slot['object'];variant=int(slot['run_id'].rsplit('_',1)[1])
    s=cfg['objects'][obj]; parent=root/(slot['run_id']+'_source'); logs=root/(slot['run_id']+'_logs'); logs.mkdir(exist_ok=False)
    x,y=[(.22,-.16),(.215,-.165),(.225,-.155),(.218,-.17),(.23,-.16),(.21,-.15)][variant]; eye=cfg['camera']['eye']; z=s['rest_root_z_m']; seed=slot['seed']; started=time.monotonic()
    cmd=[py,'scripts/render_omy_expansion.py','--scene',cfg['scene'],'--output',parent,'--frames',540,'--export-observations','--upright-target','--upright-axis',s['upright_axis'],'--upright-angle',s['upright_angle_deg'],'--target-yaw',s['target_yaw_deg'],'--target-x',x,'--target-y',y,'--target-usd','https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/YCB/Axis_Aligned/'+s['asset'],'--target-mass',s['mass_kg'],'--collision-approximation',s['collision'],'--seed',seed,'--camera-eye',*eye,'--camera-look',*cfg['camera']['look'],'--occlusion-probe','--occlusion-centre-x',x+.16*(eye[0]-x),'--occlusion-y',y+.16*(eye[1]-y),'--occlusion-z',z+.16*(eye[2]-z),'--occlusion-amplitude',[-.09,-.07,-.11,-.08,-.10,-.12][variant],'--occlusion-clearance-rise',[.08,.10,.07,.09,.06,.11][variant],'--occlusion-cycle-frames',[150,180,165,195,160,175][variant],'--grasp-yaw',45,'--occlusion-sweep-y',[0,.04,-.04,.06,-.06,.02][variant],'--no-gif','--disturbance-force-world-n',s['mass_kg']*[10,8,-10,9,-8,11][variant],s['mass_kg']*[0,3,0,-3,2,-2][variant],0,'--disturbance-start-frame',350,'--disturbance-frames',[6,8,6,7,8,5][variant]]
    force_index=cmd.index('--disturbance-force-world-n')
    cmd[force_index+1:force_index+4]=[v*options.force_scale for v in cmd[force_index+1:force_index+4]]
    duration_index=cmd.index('--disturbance-frames')+1
    cmd[duration_index]=max(1,round(cmd[duration_index]*options.duration_scale))
    (logs/'command.json').write_text(json.dumps(list(map(str,cmd)),indent=2))
    row={'object':obj,'run_id':slot['run_id'],'split':slot['split'],'seed':seed,'status':'running'}; results.append(row)
    try:
        run(['python3','scripts/run_omy_capture_measured.py','--output',parent,'--log',logs/'capture.log','--',*cmd],logs/'resource_wrapper.log')
        run([py,'scripts/check_omy_task_behavior.py',parent,s['model']],logs/'behavior.log')
        run([py,'scripts/audit_omy_all_link_fk.py',parent],logs/'fk.log')
        audit=parent/'exported_geometry_audit'
        run([py,'scripts/audit_omy_exported_geometry.py',parent,'--model',s['model'],'--start',300,'--stop',540,'--output',audit],logs/'geometry.log')
        sample=root/slot['run_id']
        run([py,'scripts/package_omy_sample.py',parent,sample,'--model',s['model'],'--start',300,'--stop',540,'--task','A','--object',obj,'--seed',seed,'--parent-group',slot['run_id'],'--split',slot['split']],logs/'package.log')
        try:
            run([py,'scripts/validate_omy_sample.py',sample,'--model-audit',s['model_audit'],'--geometry-audit',audit],logs/'validate.log')
        except subprocess.CalledProcessError:
            if not (sample/'validation/acceptance.json').exists(): raise
        run([py,'scripts/validate_omy_expansion.py',sample,'--scenario','relative_motion','--output',sample/'validation/expansion_acceptance.json'],logs/'expansion_validate.log')
        run([py,'scripts/encode_omy_review.py',sample],logs/'video.log')
        run([py,'scripts/package_omy_overlay_video.py',audit/'geometry_overlay.mp4',sample/'validation/geometry_overlay.mp4','--start-frame',0,'--frames',240],logs/'overlay.log')
        row['status']='technical_checks_completed';row['sample']=str(sample)
    except Exception as e: row['status']='failed';row['error']=str(e)
    row['wall_seconds']=time.monotonic()-started
    (root/'status.json').write_text(json.dumps(results,indent=2));print(json.dumps(row),flush=True)
