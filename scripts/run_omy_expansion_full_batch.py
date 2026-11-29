import argparse,json,os,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,default=Path('outputs/omy_expansion_90_20261129_001/full_batch_001'))
p.add_argument('--run-id',action='append')
p.add_argument('--cycle-frames',type=int)
p.add_argument('--start-frame',type=int,default=270)
p.add_argument('--sweep-amplitude',type=float)
p.add_argument('--clearance-rise',type=float)
p.add_argument('--hold-frames',type=int,default=0,help='Clear hold at sweep start (noncontact_sweep phase)')
p.add_argument('--camera-source',type=Path,help='Sample whose fixed camera eye/look to reuse (explicit; replaces strict-qualified lookup)')
p.add_argument('--near-full',action='store_true',help='Amendment 2026-11-29: also write near-full 5%%/10%% reports; validator failures do not stop media encoding')
options=p.parse_args()
if options.cycle_frames is not None and options.cycle_frames<1:p.error('Cycle must be positive')
if not 1<=options.start_frame<=300:p.error('Start frame must retain settled preroll and the previous state')
root=options.output;root.mkdir(exist_ok=False)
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
accepted=cohort_audit(cohort_config,Path(cohort_config['output_root']),tiers=('strict','near_full_005'))['accepted']
for i,slot in enumerate(s for s in slots if s['scenario']=='full_occlusion'):
    if slot['run_id'] in accepted or (options.run_id and slot['run_id'] not in options.run_id):continue
    obj=slot['object'];variant=int(slot['run_id'].rsplit('_',1)[1])
    s=cfg['objects'][obj]; parent=root/(slot['run_id']+'_source'); logs=root/(slot['run_id']+'_logs'); logs.mkdir(exist_ok=False)
    x,y=[(.22,-.16),(.215,-.165),(.225,-.155),(.218,-.17),(.23,-.16),(.21,-.15)][variant]; eye=cfg['camera']['eye']; z=s['rest_root_z_m']; seed=slot['seed']; started=time.monotonic()
    cmd=[py,'scripts/render_omy_motion_check.py','--scene',cfg['scene'],'--output',parent,'--frames',540,'--export-observations','--upright-target','--upright-axis',s['upright_axis'],'--upright-angle',s['upright_angle_deg'],'--target-yaw',s['target_yaw_deg'],'--target-x',x,'--target-y',y,'--target-usd','https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/YCB/Axis_Aligned/'+s['asset'],'--target-mass',s['mass_kg'],'--collision-approximation',s['collision'],'--seed',seed,'--camera-eye',*eye,'--camera-look',*cfg['camera']['look'],'--occlusion-probe','--occlusion-centre-x',x+.16*(eye[0]-x),'--occlusion-y',y+.16*(eye[1]-y),'--occlusion-z',z+.16*(eye[2]-z),'--occlusion-amplitude',[-.09,-.07,-.11,-.08,-.10,-.12][variant],'--occlusion-clearance-rise',[.08,.10,.07,.09,.06,.11][variant],'--occlusion-cycle-frames',[30,60,120,35,65,125][variant],'--grasp-yaw',45,'--no-gif']
    if options.camera_source:
        manifest=json.loads((options.camera_source/'manifest.json').read_text());args=manifest['omy_tracking']['generation_arguments']
        for key,value in [('--camera-eye',args['camera_eye']),('--camera-look',args['camera_look'])]:
            j=cmd.index(key);cmd[j+1:j+4]=value
        (logs/'camera_source.json').write_text(json.dumps({'camera_source':str(options.camera_source),'camera_eye':args['camera_eye'],'camera_look':args['camera_look']},indent=2))
    elif obj!='box':
        qualified=[]
        for report_path in Path(cohort_config['output_root']).glob('camera_qualification_*/'+obj+'_camera_*_A_diagnostic/validation/expansion_acceptance.json'):
            if json.loads(report_path.read_text()).get('passed'):qualified.append(report_path)
        if not qualified:
            results.append({'run_id':slot['run_id'],'status':'unqualified_camera','object':obj})
            (root/'status.json').write_text(json.dumps(results,indent=2));continue
        qualified.sort()
        calibration=json.loads(qualified[0].read_text())
        manifest=json.loads((qualified[0].parents[1]/'manifest.json').read_text())
        args=manifest['omy_tracking']['generation_arguments']
        for key,value in [('--camera-eye',args['camera_eye']),('--camera-look',args['camera_look'])]:
            j=cmd.index(key);cmd[j+1:j+4]=value
        measured_duration=calibration['details']['visibility']['longest_full_occlusion_s']
        requested_duration=[.35,.75,1.5,.4,.8,1.6][variant]
        cycle=max(1,round(args['occlusion_cycle_frames']*requested_duration/measured_duration))
        cmd[cmd.index('--occlusion-cycle-frames')+1]=cycle
        (logs/'duration_calibration.json').write_text(json.dumps({'qualification':str(qualified[0]),'measured_duration_s':measured_duration,'target_duration_s':requested_duration,'proposed_cycle_frames':cycle,'note':'Linear timing proposal only; measured final visibility must pass the requested stratum.'},indent=2))
    if options.cycle_frames is not None:cmd[cmd.index('--occlusion-cycle-frames')+1]=options.cycle_frames
    if options.sweep_amplitude is not None:cmd[cmd.index('--occlusion-amplitude')+1]=options.sweep_amplitude
    if options.clearance_rise is not None:cmd[cmd.index('--occlusion-clearance-rise')+1]=options.clearance_rise
    if options.hold_frames:cmd+=['--occlusion-hold-frames',options.hold_frames]
    cycle=cmd[cmd.index('--occlusion-cycle-frames')+1]
    stop=300+max(240,options.hold_frames+cycle+90)
    cmd[cmd.index('--frames')+1]=stop
    (logs/'command.json').write_text(json.dumps(list(map(str,cmd)),indent=2))
    row={'object':obj,'run_id':slot['run_id'],'split':slot['split'],'seed':seed,'status':'running'}; results.append(row)
    try:
        run(['python3','scripts/run_omy_capture_measured.py','--output',parent,'--log',logs/'capture.log','--',*cmd],logs/'resource_wrapper.log')
        run([py,'scripts/check_omy_task_behavior.py',parent,s['model']],logs/'behavior.log')
        run([py,'scripts/audit_omy_all_link_fk.py',parent],logs/'fk.log')
        audit=parent/'exported_geometry_audit'
        run([py,'scripts/audit_omy_exported_geometry.py',parent,'--model',s['model'],'--start',options.start_frame,'--stop',stop,'--output',audit],logs/'geometry.log')
        sample=root/slot['run_id']
        run([py,'scripts/package_omy_sample.py',parent,sample,'--model',s['model'],'--start',options.start_frame,'--stop',stop,'--task','A','--object',obj,'--seed',seed,'--parent-group',slot['run_id'],'--split',slot['split']],logs/'package.log')
        if options.near_full:
            try:run([py,'scripts/validate_omy_sample.py',sample,'--model-audit',s['model_audit'],'--geometry-audit',audit,'--gates','configs/omy_tracking/expansion_acceptance.json'],logs/'validate.log')
            except subprocess.CalledProcessError:
                if not (sample/'validation/acceptance.json').exists():raise
            for tag,extra in [('',[]),('_near_full_005',['--near-full-max-visible',.05]),('_near_full_010',['--near-full-max-visible',.10])]:
                try:run([py,'scripts/validate_omy_expansion.py',sample,'--scenario','full_occlusion','--duration-bounds',*slot['occlusion_duration_stratum_s'],*extra,'--output',sample/f'validation/expansion_acceptance{tag}.json'],logs/f'expansion_validate{tag}.log')
                except subprocess.CalledProcessError:pass
        else:
            run([py,'scripts/validate_omy_sample.py',sample,'--model-audit',s['model_audit'],'--geometry-audit',audit,'--gates','configs/omy_tracking/expansion_acceptance.json'],logs/'validate.log')
            run([py,'scripts/validate_omy_expansion.py',sample,'--scenario','full_occlusion','--duration-bounds',*slot['occlusion_duration_stratum_s'],'--output',sample/'validation/expansion_acceptance.json'],logs/'expansion_validate.log')
        run([py,'scripts/encode_omy_review.py',sample],logs/'video.log')
        run([py,'scripts/package_omy_overlay_video.py',audit/'geometry_overlay.mp4',sample/'validation/geometry_overlay.mp4','--start-frame',0,'--frames',stop-options.start_frame],logs/'overlay.log')
        row['status']='technical_checks_completed';row['sample']=str(sample)
    except Exception as e: row['status']='failed';row['error']=str(e)
    row['wall_seconds']=time.monotonic()-started
    (root/'status.json').write_text(json.dumps(results,indent=2));print(json.dumps(row),flush=True)
