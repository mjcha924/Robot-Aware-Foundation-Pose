"""Add measured correction figures, native-robot media and lighting to a gallery.

Run after cohort delivery and the main coverage gallery. Inputs are explicit
repository-relative paths; captures and their original reports are read-only.
"""
import argparse,json,shutil,subprocess,sys
from pathlib import Path
import numpy as np
import imageio_ffmpeg
repo=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',type=Path,required=True);args=p.parse_args()
inputs=json.loads(args.inputs.read_text())
from package_generation_diversity import plot_support,plot_workspace,plot_placement_feedback,plot_jacobian,plot_drive_tracking,plot_gripper_closure
from package_generation_release import sha,write
from audit_generation_diversity import read
out=repo/inputs['gallery'];media=out/'media';evidence=out/'evidence'
coverage=read(out/'evidence/coverage.json')
selected={a['episode_id']:Path(a['source']) for a in coverage['attempt_details'] if a['selected_for_coverage']}
copy_records=[]
def copy(src,dest):
 shutil.copy2(src,dest);copy_records.append(dict(source=str(src.relative_to(repo)),destination=str(dest.relative_to(out)),sha256=sha(dest)))
def gif(src,dest,width):
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-n','-i',str(src),'-filter_complex',f'fps=4,scale={width}:-1,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=5','-loop','0',str(dest)],check=True)
for identifier,path in selected.items():
 for name in ['control_jacobian_audit.json']:
  copy(repo/path/'raw'/name,evidence/(identifier+'_'+name))
examples=repo/inputs['lighting_comparison']
for name in ['lighting_comparison.png','lighting_comparison.mp4']:copy(examples/name,media/name)
copy(examples/'comparison.json',evidence/'lighting_comparison.json')
gif(media/'lighting_comparison.mp4',media/'lighting_comparison.gif',960)
for label,path in inputs['lighting_replays'].items():
 root=repo/path
 report=read(root/'replay_report.json');frames=report.pop('frames')
 report.update(frame_count=len(frames),minimum_target_iou=min(r['mask_iou'] for r in frames),maximum_depth_p95_m=max(r['depth_p95_m'] for r in frames),full_report_in_release=str(root.relative_to(repo)/'replay_report.json'))
 write(evidence/(label+'_lighting.json'),report)
fr=repo/inputs['franka_episode']
for src,dest in [('sample/review.mp4','media/franka_compact_desk.mp4'),('sample/validation/geometry_overlay.mp4','media/franka_compact_desk_overlay.mp4'),('status.json','evidence/franka_status.json'),('raw/task_behavior.json','evidence/franka_behavior.json'),('raw/control_jacobian_audit.json','evidence/franka_control_jacobian.json'),('delivery_audit.json','evidence/franka_delivery.json')]:copy(fr/src,out/dest)
gif(media/'franka_compact_desk.mp4',media/'franka_compact_desk.gif',640)
p=out/'MEDIA.md';p.write_text(p.read_text().rstrip()+'\n| franka_panda | box | desk | grasp_transport | compact | [RGB](media/franka_compact_desk.mp4) / [overlay](media/franka_compact_desk_overlay.mp4) |\n\n[Aligned baseline/weak/side lighting video](media/lighting_comparison.mp4). These are replays of one accepted physical trajectory.\n')
before=repo/inputs['support_before_raw']
after=repo/inputs['support_after_raw']
plot_support(before,after,repo/inputs['support_model'],media/'support_correction.png')
workspace=plot_workspace(repo/inputs['workspace_before'],repo/selected['omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop'],media/'workspace_clearance.png')
feedback=plot_placement_feedback(repo/inputs['feedback_before'],repo/selected['omy_cylinder_grasp_transport_00_pause_reverse_desk'],media/'placement_feedback.png')
jac=plot_jacobian(repo/inputs['jacobian_before'],repo/inputs['jacobian_after'],media/'jacobian_correction.png')
drive=plot_drive_tracking(repo/inputs['drive_before'],repo/inputs['drive_after'],media/'drive_tracking.png')
gripper=plot_gripper_closure(repo/inputs['gripper_before'],repo/selected['omy_cylinder_release_retreat_00_wide_arc_shelf_backdrop'],media/'gripper_closure.png')
write(evidence/'controller_corrections.json',dict(workspace=workspace,feedback=feedback,jacobian=jac,drive=drive,gripper=gripper))
# Measure commanded dwell using recorded phase-before-step; no claim that its name proves a pause.
dwells=[]
for obj in ['box','cylinder']:
 identifier=f'omy_{obj}_grasp_transport_00_pause_reverse_desk'
 if identifier not in selected:continue
 root=repo/selected[identifier]
 rows=read(root/'raw/diagnostics.json')['frames'];carry=[r for r in rows if r.get('controller_diagnostic',{}).get('phase_before_step')=='carry']
 # displacement() defines the exact dwell range; retain all samples for later interpretation.
 travel=read(root/'design.json')['parameters']['travel_frames'] if (root/'design.json').exists() else 120
 poses=np.array([r['target_usd_world'] for r in carry]);xyz=poses[:,:3,3];times=np.array([r['physics_time_s'] for r in carry])
 phase_start=next(r['frame'] for r in rows if r['phase']=='carry')
 phase_frames=np.array([r['frame'] for r in carry])-phase_start
 speeds=np.linalg.norm(np.diff(xyz,axis=0),axis=1)/np.diff(times)
 relative=np.einsum('nji,njk->nik',poses[:-1,:3,:3],poses[1:,:3,:3])
 angular=np.degrees(np.arccos(np.clip((np.trace(relative,axis1=1,axis2=2)-1)/2,-1,1)))/np.diff(times)
 dwell=(phase_frames[:-1]>=.35*travel)&(phase_frames[1:]<.50*travel)
 dwells.append(dict(commanded_dwell_mean_speed_m_s=float(speeds[dwell].mean()),commanded_dwell_min_speed_m_s=float(speeds[dwell].min()),
     commanded_dwell_mean_angular_speed_deg_s=float(angular[dwell].mean()),commanded_dwell_stationary_fraction=float(np.mean((speeds[dwell]<.001)&(angular[dwell]<1.))),
     object=obj,source=str(root.relative_to(repo)),travel_frames=travel,carry_phase_frames=phase_frames.tolist(),speed_m_s=speeds.tolist(),angular_speed_deg_s=angular.tolist()))
write(evidence/'pause_profile_measurements.json',dict(scope='Measured target speed during carry; dwell boundaries are defined in the versioned motion recipe.',captures=dwells))
# Summarize the original accepted reports; never rerun or rewrite their gates.
qualification=[]
for root in [*(repo/path for path in selected.values()),fr]:
 status=read(root/'status.json');delivery=read(root/'delivery_audit.json')
 geometry=read(root/'geometry/report.json');jacobian=read(root/'raw/control_jacobian_audit.json')
 if not all([status['accepted'],delivery['passed'],geometry['passed'],jacobian['passed']]):
  raise ValueError('Unqualified source in gallery: '+str(root))
 if len(status['stages'])!=11:raise ValueError('Expected eleven-stage diversity source')
 qualification.append(dict(episode_id=status['episode_id'],source=str(root.relative_to(repo)),
  selected_frames=delivery['frames'],passed_stages=len(status['stages']),
  minimum_target_mask_iou=min(r['target_mask_iou'] for r in geometry['frames']),
  maximum_robot_depth_p95_m=max(r['robot_audit_depth_p95_m'] for r in geometry['frames'] if r['robot_audit_depth_p95_m'] is not None),
  maximum_target_depth_p95_m=max(r['target_object_depth_p95_m'] for r in geometry['frames'] if r['target_object_depth_p95_m'] is not None),
  target_depth_evaluable_frames=sum(r['target_object_depth_p95_m'] is not None for r in geometry['frames']),
  fk_max_translation_m=delivery['fk_max_translation_m'],fk_max_rotation_deg=delivery['fk_max_rotation_deg'],
  controller_jacobian_samples=jacobian['checked_frames'],
  controller_linear_max_absolute_error=max(r['linear_max_absolute_error'] for r in jacobian['frames']),
  controller_angular_max_absolute_error=max(r['angular_max_absolute_error'] for r in jacobian['frames']),
  reader_privileged_access_blocked=delivery['reader_privileged_access_blocked']))
write(evidence/'qualification_summary.json',dict(passed=True,sequence_count=len(qualification),
 selected_frames=sum(r['selected_frames'] for r in qualification),captures=qualification,
 scope='Aggregated original acceptance reports. Geometry/FK cover selected frames; numerical controller Jacobians are sampled. Depth maxima are maxima of per-frame interior-pixel p95, not maximum pixel errors. No tracking-accuracy or arm self-collision certification.'))
write(evidence/'additional_media_sources.json',dict(files=copy_records,note='Original videos and reports copied byte-for-byte; GIFs are 4 fps previews and charts are measured-data figures.'))
print('Additional media and evidence prepared',flush=True)
