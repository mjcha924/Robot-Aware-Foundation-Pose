"""Render matched measured states from fixed viewpoints for design screening.

This is a sparse, physics-disabled preview, not additional accepted data.
Full capture/geometry/scenario gates must qualify every new camera condition.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'src'))


def main():
    from data_generation.cameras import VIEWPOINTS,view_spec,resolve_camera,camera_world_matrix
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--parent',type=Path,action='append',required=True)
    p.add_argument('--viewpoints',nargs='+',choices=list(VIEWPOINTS),default=list(VIEWPOINTS))
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if len(set(a.viewpoints))!=len(a.viewpoints):p.error('Duplicate viewpoints')
    if len({x.resolve() for x in a.parent})!=len(a.parent):p.error('Duplicate parents')
    for parent in a.parent:
        if json.loads((parent/'status.json').read_text()).get('accepted') is not True:
            p.error('Only accepted physical parents may be previewed')
    from data_generation.gpu import acquire_gpu_lock
    lock=acquire_gpu_lock(REPO)
    a.output.mkdir(parents=True,exist_ok=False)
    from isaacsim import SimulationApp
    from data_generation.capture import SYNC_APP_ARGS
    app=SimulationApp({'headless':True,'renderer':'RaytracedLighting','extra_args':SYNC_APP_ARGS})
    try:
        import carb
        import numpy as np
        import omni.usd
        import omni.timeline
        import omni.replicator.core as rep
        from PIL import Image,ImageDraw
        from pxr import UsdGeom,UsdPhysics
        from data_generation.adapters import get_adapter
        from data_generation.replay import place_recorded_world_poses
        carb.settings.get_settings().set_bool('/rtx/post/histogram/enabled',False)
        rep.orchestrator.set_capture_on_play(False)
        report={'protocol':'matched_state_camera_screening','accepted_for_training':False,
                'physics_resimulated':False,'independent_episode_increment':0,'parents':[]}
        for parent in a.parent:
            episode=json.loads((parent/'episode.json').read_text())
            config=json.loads((parent.parent/'capture_config.json').read_text())
            base=get_adapter(episode['robot'],config).camera_parameters(episode)
            raw=parent/'raw';data=json.loads((raw/'diagnostics.json').read_text())
            manifest=json.loads((parent/'sample/manifest.json').read_text())
            metadata=manifest.get('robot_tracking',manifest.get('omy_tracking'))
            start,stop=metadata['parent_interval']
            vis=json.loads((parent/'geometry/report.json').read_text())['frames']
            indices={start,stop-1,start+int(np.argmin([r['visible_fraction'] for r in vis]))}
            for phase in ('carry','release'):
                selected=[i for i in range(start,stop) if data['frames'][i]['phase']==phase]
                if selected:indices.add(selected[len(selected)//2])
            indices=sorted(indices)
            destination=a.output/episode['episode_id'];destination.mkdir()
            omni.usd.get_context().open_stage(str((raw/'capture_scene.usda').resolve()))
            stage=omni.usd.get_context().get_stage();omni.timeline.get_timeline_interface().stop()
            for prim in stage.Traverse():
                if prim.HasAPI(UsdPhysics.RigidBodyAPI):UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr(False)
                if prim.IsA(UsdPhysics.Joint):UsdPhysics.Joint(prim).CreateJointEnabledAttr(False)
            width,height=data['render_settings']['resolution']
            cam=UsdGeom.Camera(stage.GetPrimAtPath('/World/sensor'))
            fx=width*cam.GetFocalLengthAttr().Get()/cam.GetHorizontalApertureAttr().Get()
            K=np.array([[fx,0,width/2],[0,fx,height/2],[0,0,1.]])
            product=rep.create.render_product('/World/sensor',(width,height))
            rgb=rep.AnnotatorRegistry.get_annotator('rgb');seg=rep.AnnotatorRegistry.get_annotator('semantic_segmentation')
            rgb.attach(product);seg.attach(product)
            def mask():
                v=seg.get_data(do_array_copy=True)
                ids=[int(k) for k,labels in v['info']['idToLabels'].items() if labels.get('class')=='target_object']
                return np.isin(v['data'].reshape(height,width),ids)
            names={path.rsplit('/',1)[-1]:path for path in data['contact_body_order']}
            if len(names)!=len(data['contact_body_order']):raise ValueError('Ambiguous recorded link names')
            entry={'episode_id':episode['episode_id'],'parent_group_id':episode['parent_group_id'],
                   'source':str(parent),'source_diagnostics_sha256':hashlib.sha256((raw/'diagnostics.json').read_bytes()).hexdigest(),
                   'resolution':[width,height],'K':K.tolist(),'views':[]}
            canvas=Image.new('RGB',(width*len(indices),(height+48)*len(a.viewpoints)),'white');draw=ImageDraw.Draw(canvas)
            for vi,name in enumerate(a.viewpoints):
                camera=resolve_camera(base,view_spec(name));T=camera_world_matrix(camera['eye'],camera['look'])
                view={'name':name,'eye':camera['eye'],'look':camera['look'],'T_world_camera':T.tolist(),'frames':[]}
                for fi,index in enumerate(indices):
                    row=data['frames'][index]
                    if set(row['T_world_robot_links'])!=set(names):raise ValueError('Incomplete link recording')
                    poses={names[k]:v for k,v in row['T_world_robot_links'].items()}
                    poses.update({'/World/Target':row['target_usd_world'],'/World/sensor':T@np.diag([1,-1,-1,1])})
                    error=place_recorded_world_poses(stage,poses)
                    rep.set_global_seed(episode['variants'][0]['appearance_seed'])
                    rep.orchestrator.step(delta_time=0,rt_subframes=2,pause_timeline=True,wait_for_render=True)
                    pixels=np.asarray(rgb.get_data(do_array_copy=True))[:,:,:3];visible=mask()
                    hidden=[]
                    for path in ('/World/Robot','/World/PackingTable','/World/Background'):
                        prim=stage.GetPrimAtPath(path)
                        if prim:
                            imageable=UsdGeom.Imageable(prim);attr=imageable.GetVisibilityAttr()
                            hidden.append((attr,attr.Get()));imageable.MakeInvisible()
                    rep.orchestrator.step(delta_time=0,rt_subframes=2,pause_timeline=True,wait_for_render=True)
                    amodal=mask()
                    for attr,value in hidden:
                        if value is None:attr.Clear()
                        else:attr.Set(value)
                    area=int(amodal.sum());fraction=float(visible.sum()/area) if area else None
                    stem=f'{name}_{index:06d}.png';Image.fromarray(pixels).save(destination/stem)
                    frame={'source_frame':index,'phase':row['phase'],'image':stem,'pose_max_abs_error':error,
                           'visible_pixels':int(visible.sum()),'amodal_pixels':area,'visible_fraction':fraction,
                           'touches_image_boundary':bool(amodal[0].any() or amodal[-1].any() or amodal[:,0].any() or amodal[:,-1].any()),
                           'T_camera_target_usd':(np.linalg.inv(T)@row['target_usd_world']).tolist()}
                    if name=='baseline':
                        old=np.asarray(Image.open(parent/'sample/masks'/f'{index-start:06d}.png'))>0
                        union=old|visible
                        frame['baseline_mask_iou']=float((old&visible).sum()/union.sum()) if union.any() else 1.
                        frame['baseline_camera_max_abs_error']=float(np.abs(T-row['T_world_camera']).max())
                    view['frames'].append(frame)
                    y=vi*(height+48);canvas.paste(Image.fromarray(pixels),(fi*width,y+48))
                    label=f'{name} | {row["phase"]} | frame {index} | visible {fraction:.2f}' if fraction is not None else f'{name} | target out of view'
                    draw.text((fi*width+8,y+14),label,fill='black',font_size=21)
                    print(episode['episode_id'],name,index,'visibility',fraction,flush=True)
                entry['views'].append(view)
            canvas.save(destination/'comparison.png')
            rgb.detach(product);seg.detach(product);product.destroy()
            report['parents'].append(entry)
            baseline=[f for e in report['parents'] for v in e['views'] if v['name']=='baseline' for f in v['frames']]
            report['baseline_reproduction_passed']=bool(baseline) and all(f['baseline_mask_iou']>=.99 and f['baseline_camera_max_abs_error']<=1e-6 for f in baseline)
            (a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        if 'baseline' in a.viewpoints and not report['baseline_reproduction_passed']:
            raise ValueError('Reference-camera reproduction failed')
    except Exception:
        import traceback
        traceback.print_exc()
        (a.output/'error.txt').write_text(traceback.format_exc())
        raise
    finally:
        app.close(exit_code=1 if sys.exc_info()[0] is not None else 0)
        lock.close()


if __name__=='__main__':main()
