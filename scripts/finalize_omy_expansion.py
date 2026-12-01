"""Build a new portable 90-source delivery only after complete scenario acceptance."""
import argparse,hashlib,json,os,shutil
from pathlib import Path
from audit_omy_expansion_cohort import audit
from check_omy_joint_limits import audit_sample
from validate_omy_expansion import evaluate

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--config',type=Path,default=Path('configs/omy_tracking/expansion_90_20261129.json'))
p.add_argument('--output',type=Path,required=True)
p.add_argument('--allow-incomplete',action='store_true',help='User decision 2026-11-30: package the accepted slots only; open slots are listed, never filled')
a=p.parse_args()
config=json.loads(a.config.read_text());inventory=audit(config,Path(config['output_root']))
if inventory['issues']:p.error('Cohort audit issues must be resolved: '+json.dumps(inventory['issues']))
if not inventory['complete'] and not a.allow_incomplete:p.error('All 90 unique accepted source slots and splits are required')
NEAR_FULL={'strict':None,'near_full_005':.05,'near_full_010':.10}
count=inventory['accepted_count']
slots={r['run_id']:r for r in config['runs']}
if a.output.exists() or a.output.with_name(a.output.name+'.building').exists():p.error('Choose a fresh delivery path')
# Revalidate before creating any delivery directory.
for sid,entry in inventory['accepted'].items():
 sample=Path(entry['path']);slot=slots[sid]
 if not audit_sample(sample)['passed']:raise ValueError(sid+' joint audit failed')
 if not evaluate(sample,slot['scenario'],slot['occlusion_duration_stratum_s'],NEAR_FULL[entry['tier']])['passed']:raise ValueError(sid+' scenario revalidation failed')
 if not (sample/'review.mp4').is_file() or not (sample/'validation/geometry_overlay.mp4').is_file():raise ValueError(sid+' missing review media')
staging=a.output.with_name(a.output.name+'.building');staging.mkdir(parents=True)
def copy_file(source,target):
 source=Path(source)
 if source.suffix in ('.json','.jsonl','.py','.txt','.md','.usda'):return shutil.copy2(source,target)
 try:os.link(source,target)
 except OSError:shutil.copy2(source,target)
 return target
manifest={'sequences':{},'sequence_count':count,'planned_slot_count':90,'open_slots':inventory['missing_slots'],'occlusion_tier_counts':inventory['tier_counts'],
 'occlusion_tier_definition':{'strict':'full occlusion = zero target pixels','near_full_005':'hidden = visible/amodal <= 0.05 (amendment 2026-11-29)','near_full_010':'hidden = visible/amodal <= 0.10 fallback'},'capture_hz':30,'split_counts':inventory['split_counts'],'test_policy':'Reserved for final evaluation, not training or configuration selection','quaternion_ordering':'xyzw where quaternions occur in physics metadata; pose transforms stored as matrices','transform_convention':'T_A_B maps B coordinates to A using column vectors','units':{'length':'metres','joint_position':'radians','time':'simulated seconds','depth':'optical-axis uint16 millimetres; zero invalid'},'camera_axes':'OpenCV +X right +Y down +Z forward'}
for sid,entry in sorted(inventory['accepted'].items()):
 source=Path(entry['path']);dest=staging/sid;shutil.copytree(source,dest,copy_function=copy_file)
 meta=json.loads((dest/'manifest.json').read_text());start,stop=meta['omy_tracking']['parent_interval'];parent=Path(meta['source']['diagnostic_parent'])
 meta['omy_tracking'].update(status='expansion_scenario_accepted',accepted=True,scenario=slots[sid]['scenario'])
 (dest/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
 amodal=dest/'validation/amodal_masks';amodal.mkdir()
 for index,frame in enumerate(range(start,stop)):
  copy_file(parent/'exported_geometry_audit/amodal_masks'/f'{frame:06d}.png',amodal/f'{index:06d}.png')
 (dest/'validation/expansion_selection.json').write_text(json.dumps({'slot':slots[sid],'original_source':str(source),'accepted':True},indent=2)+'\n')
 visibility=json.loads((dest/'validation/expansion_acceptance.json').read_text())['details']['visibility']
 manifest['sequences'][sid]={**slots[sid],'status':'accepted','path':sid,'frames':meta['frame_count'],'parent_group':meta['omy_tracking']['parent_group'],'measured_visibility':visibility,'occlusion_tier':entry['tier']}
reader=staging/'reader';reader.mkdir()
for name in ['read_omy_tracking_sample.py','omy_robot_surface.py','omy_kinematics.py','robot_kinematics.py','read_tracking_sample.py','robot_surface.py']:shutil.copy2(Path('scripts')/name,reader/name)
(reader/'requirements.txt').write_text('numpy\nPillow\nscipy\n')
shutil.copy2('configs/omy_tracking/assets.json',staging/'asset_inventory.json')
shutil.copy2(a.config,staging/'generation_plan.json')
(staging/'dataset_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(staging/'README.md').write_text(f'''# OMY expansion: {count} of 90 planned independent source sequences

Split counts {inventory['split_counts']} (plan 54/18/18), three objects and five scenarios at 30 Hz.
Open slots (not generated to acceptance, listed in dataset_manifest.json open_slots): {', '.join(inventory['missing_slots']) or 'none'}.
Full-occlusion tiers: {inventory['tier_counts']}; near_full_005 means the object is at most 5% visible
(amendment 2026-11-29); strict means zero visible pixels.
Use reader/read_omy_tracking_sample.py with the previous estimated object pose.
RGB-D, measured joints/base pose and calibration are model inputs. frames.jsonl,
validation/, object masks, event/force metadata and ground-truth link/object poses
are privileged supervision/evaluation data. Do not feed them into tracking.
Relative motion uses explicitly logged external PhysX forces, not physical slip.
The stationary full-occlusion condition is stratified by hidden duration.
Other scenarios report their actual measured visibility intervals; manipulation
may produce additional hidden intervals outside those controlled duration groups.
Camera is fixed within each sequence. See dataset_manifest.json for conventions.
asset_inventory.json preserves the inspected source URLs, versions, root-layer
hashes, and recorded asset terms; its early inspection fields are historical.
Per-sequence validation reports record the later physical and visual checks.
generation_plan.json preserves the assigned source IDs, seeds, and split plan.
Contact records aggregate physics events within each 30-Hz observation interval;
join their frame_id to privileged frames.jsonl for the interval-end timestamp.
Exact per-substep event timestamps and simulator link velocities were not recorded.
Measured joint velocities are included in robot_observations.jsonl. Task phases
are controller labels, not substitutes for measured contact or grasp success.
Original raw captures and rejected attempts remain outside this delivery.
Technical acceptance is not proof of tracking accuracy. Run the final delivery
checksum, media decode and reader-isolation audit before announcing completion.
''')
# Checksums are relative to the delivered directory and exclude the checksum file itself.
with (staging/'checksums.sha256').open('x') as f:
 for path in sorted(staging.rglob('*')):
  if path.is_file() and path.name!='checksums.sha256':
   with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
   f.write(digest+'  '+str(path.relative_to(staging))+'\n')
staging.rename(a.output)
print(json.dumps({'dataset':str(a.output),'sequences':count,'status':'packaged_pending_independent_delivery_audit'}))
