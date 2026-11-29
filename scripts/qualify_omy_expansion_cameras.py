import argparse,json,os,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,default=Path('outputs/omy_expansion_90_20261129_001/camera_qualification_001'))
p.add_argument('--objects',nargs='+',choices=['cylinder','asymmetric'],default=['cylinder','asymmetric'])
p.add_argument('--proposal-file',type=Path)
p.add_argument('--max-candidates',type=int,default=3)
options=p.parse_args()
root=options.output;root.mkdir(exist_ok=False)
cfg=json.loads(Path('configs/omy_tracking/pilot_capture.json').read_text()); py=cfg['python']
assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='feature/omy-tracking-dataset'
(root/'config_snapshot.json').write_text(json.dumps(cfg,indent=2))
results=[]
def run(args,log):
    with log.open('x') as f:
        subprocess.run(list(map(str,args)),stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'YES'},check=True,timeout=900)
qualified=set()
for i,(obj,candidate) in enumerate((o,c) for o in options.objects for c in range(options.max_candidates)):
    if obj in qualified:continue
    proposal_file='marker_camera_proposals.json' if obj=='cylinder' else 'banana_camera_proposals_fine.json'
    proposals=json.loads((options.proposal_file or root.parent/proposal_file).read_text())['proposals']
    if candidate>=len(proposals):continue
    proposal=proposals[candidate]
    attempt=obj+'_camera_'+str(candidate)
    s=cfg['objects'][obj]; parent=root/(attempt+'_source'); logs=root/(attempt+'_logs'); logs.mkdir(exist_ok=False)
    x,y=.22,-.16; eye=cfg['camera']['eye']; z=s['rest_root_z_m']; seed=291100+i; started=time.monotonic()
    cmd=[py,'scripts/render_omy_motion_check.py','--scene',cfg['scene'],'--output',parent,'--frames',540,'--export-observations','--upright-target','--upright-axis',s['upright_axis'],'--upright-angle',s['upright_angle_deg'],'--target-yaw',s['target_yaw_deg'],'--target-x',x,'--target-y',y,'--target-usd','https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/YCB/Axis_Aligned/'+s['asset'],'--target-mass',s['mass_kg'],'--collision-approximation',s['collision'],'--seed',seed,'--camera-eye',*eye,'--camera-look',*cfg['camera']['look'],'--occlusion-probe','--occlusion-centre-x',x+.16*(eye[0]-x),'--occlusion-y',y+.16*(eye[1]-y),'--occlusion-z',z+.16*(eye[2]-z),'--occlusion-amplitude',-.09,'--occlusion-clearance-rise',.08,'--occlusion-cycle-frames',120,'--grasp-yaw',45,'--no-gif']
    for key,value in [('--camera-eye',proposal['eye']),('--camera-look',proposal['look'])]:
        j=cmd.index(key);cmd[j+1:j+4]=value
    (logs/'command.json').write_text(json.dumps(list(map(str,cmd)),indent=2))
    row={'object':obj,'seed':seed,'status':'running'}; results.append(row)
    try:
        run(['python3','scripts/run_omy_capture_measured.py','--output',parent,'--log',logs/'capture.log','--',*cmd],logs/'resource_wrapper.log')
        run([py,'scripts/check_omy_task_behavior.py',parent,s['model']],logs/'behavior.log')
        run([py,'scripts/audit_omy_all_link_fk.py',parent],logs/'fk.log')
        audit=parent/'exported_geometry_audit'
        run([py,'scripts/audit_omy_exported_geometry.py',parent,'--model',s['model'],'--start',270,'--stop',540,'--output',audit],logs/'geometry.log')
        sample=root/(attempt+'_A_diagnostic')
        run([py,'scripts/package_omy_sample.py',parent,sample,'--model',s['model'],'--start',270,'--stop',540,'--task','A','--object',obj,'--seed',seed,'--parent-group',obj+'_diagnostic_20261129','--split','train'],logs/'package.log')
        run([py,'scripts/validate_omy_sample.py',sample,'--model-audit',s['model_audit'],'--geometry-audit',audit],logs/'validate.log')
        run([py,'scripts/validate_omy_expansion.py',sample,'--scenario','full_occlusion','--duration-bounds',.2,2,'--output',sample/'validation/expansion_acceptance.json'],logs/'expansion_validate.log')
        run([py,'scripts/encode_omy_review.py',sample],logs/'video.log')
        qualified.add(obj)
        row['status']='technical_checks_completed';row['sample']=str(sample)
    except Exception as e: row['status']='failed';row['error']=str(e)
    row['wall_seconds']=time.monotonic()-started
    (root/'status.json').write_text(json.dumps(results,indent=2));print(json.dumps(row),flush=True)
