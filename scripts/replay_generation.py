"""Render a lighting variant from recorded states of an accepted development parent.

No physical re-simulation. Output remains unaccepted until RGB-D/mask replay
consistency passes; appearance quality still requires review. Requires GPU.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'src'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--parent',type=Path,required=True,help='Successful run_generation episode directory')
    p.add_argument('--variant-index',type=int,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    parent=a.parent.resolve();raw=parent/'raw';sample=parent/'sample'
    status=json.loads((parent/'status.json').read_text())
    episode=json.loads((parent/'episode.json').read_text())
    if status.get('accepted') is not True:p.error('Only an accepted physical parent may be replayed')
    if status.get('episode_id')!=episode['episode_id']:p.error('Parent episode identity mismatch')
    if not 0<=a.variant_index<len(episode['variants']):p.error('Select a planned variant; index 0 checks baseline replay')
    variant=dict(episode['variants'][a.variant_index])
    if a.variant_index==0:variant['kind']='baseline_replay_check'
    if variant['kind'] not in ('state_replay','baseline_replay_check') or variant['parent_group_id']!=episode['parent_group_id'] or variant['split']!=episode['split']:
        p.error('Invalid derivative lineage')
    if not Path('/dev/nvidiactl').exists():p.error('GPU devices are unavailable in this session')
    manifest=json.loads((sample/'manifest.json').read_text())
    meta=manifest.get('robot_tracking',manifest.get('omy_tracking'));start,stop=meta['parent_interval']
    diagnostics=json.loads((raw/'diagnostics.json').read_text())
    if diagnostics['arguments']['seed']!=episode['physics_seed']:p.error('Physical seed mismatch')
    frames=diagnostics['frames'][start:stop]
    if len(frames)!=manifest['frame_count']:p.error('Incomplete physical recording')
    from data_generation.gpu import acquire_gpu_lock
    gpu_lock=acquire_gpu_lock(REPO)
    a.output.mkdir(parents=True,exist_ok=False)
    from isaacsim import SimulationApp
    from data_generation.capture import SYNC_APP_ARGS
    app=SimulationApp({'headless':True,'renderer':'RaytracedLighting','extra_args':SYNC_APP_ARGS})
    try:
        import carb
        import omni.usd
        import omni.timeline
        import omni.replicator.core as rep
        rep.orchestrator.set_capture_on_play(False)
        import numpy as np
        from PIL import Image
        from pxr import UsdGeom,UsdPhysics
        from data_generation.lighting import apply_lighting
        from data_generation.replay import place_recorded_world_poses
        carb.settings.get_settings().set_bool('/rtx/post/histogram/enabled',False)
        omni.usd.get_context().open_stage(str((raw/'capture_scene.usda').resolve()))
        stage=omni.usd.get_context().get_stage()
        omni.timeline.get_timeline_interface().stop()
        for prim in stage.Traverse():
            if prim.HasAPI(UsdPhysics.RigidBodyAPI):UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr(False)
            if prim.IsA(UsdPhysics.Joint):UsdPhysics.Joint(prim).CreateJointEnabledAttr(False)
        lighting=apply_lighting(stage,variant['lighting'])
        (a.output/'lighting_config.json').write_text(json.dumps(variant['lighting'],indent=2)+'\n')
        (a.output/'replay_snapshot.py').write_bytes(Path(__file__).read_bytes())
        rep.set_global_seed(variant['appearance_seed'])
        width,height=diagnostics['render_settings']['resolution']
        product=rep.create.render_product('/World/sensor',(width,height))
        annotators={name:rep.AnnotatorRegistry.get_annotator(name) for name in ('rgb','distance_to_image_plane','semantic_segmentation')}
        for annotator in annotators.values():annotator.attach(product)
        for folder in ('rgb','depth','masks'):(a.output/folder).mkdir()
        paths=diagnostics['contact_body_order']
        names={path.rsplit('/',1)[-1]:path for path in paths}
        if len(names)!=len(paths):raise ValueError('Ambiguous recorded link names')
        reports=[]
        for index,row in enumerate(frames):
            if set(row['T_world_robot_links'])!=set(names):raise ValueError('Missing link state')
            poses={names[name]:value for name,value in row['T_world_robot_links'].items()}
            poses['/World/Target']=row['target_usd_world']
            poses['/World/sensor']=np.asarray(row['T_world_camera'])@np.diag([1,-1,-1,1])
            error=place_recorded_world_poses(stage,poses)
            rep.orchestrator.step(delta_time=0,rt_subframes=2,pause_timeline=True,wait_for_render=True)
            rgb=np.asarray(annotators['rgb'].get_data(do_array_copy=True))[:,:,:3]
            depth=np.asarray(annotators['distance_to_image_plane'].get_data(do_array_copy=True)).reshape(height,width)
            segmentation=annotators['semantic_segmentation'].get_data(do_array_copy=True)
            ids=[int(k) for k,v in segmentation['info']['idToLabels'].items() if v.get('class')=='target_object']
            mask=np.isin(segmentation['data'].reshape(height,width),ids)
            stem=f'{index:06d}.png'
            old_mask=np.asarray(Image.open(sample/'masks'/stem))>0
            old_depth=np.asarray(Image.open(sample/'depth'/stem))*.001
            valid=np.isfinite(depth)&(depth>0)&(depth<65.535)
            mm=np.zeros((height,width),dtype=np.uint16);mm[valid]=np.rint(depth[valid]*1000).astype(np.uint16)
            Image.fromarray(rgb).save(a.output/'rgb'/stem)
            Image.fromarray(mm).save(a.output/'depth'/stem)
            Image.fromarray(mask.astype(np.uint8)*255).save(a.output/'masks'/stem)
            union=mask|old_mask;overlap=valid&(old_depth>0)
            iou=float((mask&old_mask).sum()/union.sum()) if union.any() else 1.
            depth_error=float(np.percentile(np.abs(depth[overlap]-old_depth[overlap]),95)) if overlap.any() else None
            valid_agreement=float((valid==(old_depth>0)).mean())
            if index%60==0:
                (a.output/'progress.json').write_text(json.dumps({'frame':index,'total':len(frames),'lighting':variant['lighting']['name']})+'\n')
            reports.append({'frame_id':f'{index:06d}','source_frame':row['frame'],'timestamp_s':row.get('physics_time_s',row['timeline_s']),
                'pose_max_abs_error':error,'mask_iou':iou,'depth_p95_m':depth_error,'depth_valid_agreement':valid_agreement,
                'dark_pixel_fraction':float((rgb.max(axis=2)<5).mean()),
                'saturated_pixel_fraction':float((rgb.max(axis=2)>250).mean()),
                'geometry_passed':iou>=.99 and depth_error is not None and depth_error<=.003 and valid_agreement>=.99})
        report={'schema_version':2,
                'parent_scene_sha256':hashlib.sha256((raw/'capture_scene.usda').read_bytes()).hexdigest(),
                'parent_manifest_sha256':hashlib.sha256((sample/'manifest.json').read_bytes()).hexdigest(),
                'parent_episode_sha256':hashlib.sha256((parent/'episode.json').read_bytes()).hexdigest(),
                'replay_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'parent_group_id':episode['parent_group_id'],'episode_id':episode['episode_id'],
                'variant':variant,'split':episode['split'],'independent_episode_increment':0,
                'source_diagnostics_sha256':hashlib.sha256((raw/'diagnostics.json').read_bytes()).hexdigest(),
                'lighting':lighting,'frames':reports,'physics_resimulated':False,
                'geometry_consistency_passed':bool(reports) and all(r['geometry_passed'] for r in reports),
                'appearance_review_passed':False,'accepted_for_training':False,
                'note':'Unaccepted raw replay. Run deliver_lighting_variant.py for independent geometry, image-quality, temporal, lineage and portable-delivery checks.'}
        (a.output/'replay_report.json').write_text(json.dumps(report,indent=2)+'\n')
        if not report['geometry_consistency_passed']:raise RuntimeError('Replay geometry consistency failed')
    finally:
        app.close(exit_code=1 if sys.exc_info()[0] is not None else 0)
        gpu_lock.close()


if __name__=='__main__':main()
