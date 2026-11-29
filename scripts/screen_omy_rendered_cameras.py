"""Screen fixed cameras using rendered exported geometry at occluded and clear poses.

This is candidate screening, not sequence acceptance. Ground truth is used only
in this offline scene-design tool.
"""
import argparse,json,traceback
from pathlib import Path
from isaacsim import SimulationApp
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('sequence',type=Path);p.add_argument('--model',type=Path,required=True)
p.add_argument('--robot-model',type=Path,default=Path('outputs/omy_robot_geometry_001'))
p.add_argument('--inventory',type=Path,default=Path('outputs/omy_physics_inventory_001/physics_inventory.json'))
p.add_argument('--start',type=int,default=0);p.add_argument('--stop',type=int)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
app=SimulationApp({'headless':True})
try:
 import omni.usd
 import omni.replicator.core as rep
 import numpy as np
 import cv2,imageio_ffmpeg
 from PIL import Image
 from pxr import UsdGeom,UsdPhysics,Gf
 from omy_kinematics import forward_kinematics
 omni.usd.get_context().open_stage(str((a.sequence/'capture_scene.usda').resolve()));stage=omni.usd.get_context().get_stage()
 for prim in stage.Traverse():
  if prim.HasAPI(UsdPhysics.RigidBodyAPI):UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr(False)
  if prim.IsA(UsdPhysics.Joint):UsdPhysics.Joint(prim).CreateJointEnabledAttr(False)
 UsdGeom.Imageable(stage.GetPrimAtPath('/World/Robot')).MakeInvisible()
 stage.GetPrimAtPath('/World/Target/Asset').SetActive(False)
 def mesh_from_obj(source,path):
  vertices=[];faces=[]
  for line in source.read_text().splitlines():
   parts=line.split()
   if not parts:continue
   if parts[0]=='v':vertices.append(tuple(map(float,parts[1:4])))
   elif parts[0]=='f':faces.append([int(v.split('/')[0])-1 for v in parts[1:]])
  mesh=UsdGeom.Mesh.Define(stage,path);mesh.CreatePointsAttr(vertices);mesh.CreateFaceVertexCountsAttr([len(f) for f in faces]);mesh.CreateFaceVertexIndicesAttr([v for f in faces for v in f]);mesh.CreateSubdivisionSchemeAttr('none')
  return mesh
 mesh_from_obj(a.model/'object.obj','/World/Target/ExportedAuditMesh')
 robot=json.loads((a.robot_model/'manifest.json').read_text())
 UsdGeom.Xform.Define(stage,'/World/ExportedRobot')
 for link in robot['links']:mesh_from_obj(a.robot_model/link['path'],'/World/ExportedRobot/'+link['name'])
 rep.modify.semantics([('class','robot_audit')],input_prims=['/World/ExportedRobot'],mode='replace')
 rep.modify.semantics([('class','target_object')],input_prims=['/World/Target'],mode='replace')
 product=rep.create.render_product('/World/sensor',(640,480));depth=rep.AnnotatorRegistry.get_annotator('distance_to_image_plane');depth.attach(product);seg=rep.AnnotatorRegistry.get_annotator('semantic_segmentation',init_params={'colorize':False});seg.attach(product)
 d=json.loads((a.sequence/'diagnostics.json').read_text());inventory=json.loads(a.inventory.read_text());frames=d['frames'][a.start:a.stop]
 def place(path,t):
  prim=stage.GetPrimAtPath(path);parent=np.array(UsdGeom.XformCache().GetLocalToWorldTransform(prim.GetParent())).T
  UsdGeom.Xformable(prim).MakeMatrixXform().Set(Gf.Matrix4d((np.linalg.inv(parent)@t).T.tolist()))
 results=[]
 centre=np.array(d['frames'][360]['target_usd_world'])[:3,3]
 camera=UsdGeom.Xformable(stage.GetPrimAtPath('/World/sensor'))
 def target_pixels():
  rep.orchestrator.step(delta_time=0,rt_subframes=1,pause_timeline=True)
  data=seg.get_data();ids=[int(k) for k,v in data['info']['idToLabels'].items() if v.get('class')=='target_object']
  return int(np.isin(data['data'].reshape(480,640),ids).sum())
 def set_frame(index):
  row=d['frames'][index]
  poses=forward_kinematics(inventory,d['joint_names'],row['measured_joint_positions'][0],row['T_world_robot_base'])
  for name,t in poses.items():place('/World/ExportedRobot/'+name,t)
  place('/World/Target',np.array(row['target_usd_world']))
 for elevation in np.arange(50,86,2.5):
  for azimuth in range(-180,180,5):
   el,az=np.deg2rad([elevation,azimuth]);eye=centre+1.5*np.array([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)])
   camera.MakeMatrixXform().Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye),Gf.Vec3d(*centre),Gf.Vec3d(0,0,1)).GetInverse())
   set_frame(360);covered=target_pixels()
   if covered>0:continue
   set_frame(539);clear=target_pixels()
   occluders=[stage.GetPrimAtPath(path) for path in ['/World/ExportedRobot','/World/PackingTable','/World/Background']]
   for prim in occluders:
    if prim:UsdGeom.Imageable(prim).MakeInvisible()
   amodal=target_pixels()
   for prim in occluders:
    if prim:UsdGeom.Imageable(prim).MakeVisible()
   fraction=clear/amodal if amodal else 0
   result={'eye':eye.tolist(),'look':centre.tolist(),'azimuth_deg':azimuth,'elevation_deg':float(elevation),'occluded_pixels':covered,'clear_pixels':clear,'amodal_pixels':amodal,'final_visible_fraction':fraction}
   result['sampled_zero_pose_span_s']=0.
   if fraction>=.95 and amodal>100:
    samples=[];streak=longest=0
    for frame in range(335,396,5):
     set_frame(frame);pixels=target_pixels();samples.append({'frame':frame,'target_pixels':pixels})
     streak=streak+1 if pixels==0 else 0;longest=max(longest,streak)
    result['sampled_nearby_poses']=samples
    result['sampled_zero_pose_span_s']=max(0,longest-1)*5/30
   results.append(result)
  print('Screened elevation',float(elevation),'zero-pixel candidates',len(results),flush=True)
 results.sort(key=lambda r:(-r['sampled_zero_pose_span_s'],-r['final_visible_fraction'],-r['amodal_pixels']))
 report={'protocol':'rendered_static_pose_screening_only','occluded_frame':360,'clear_frame':539,'proposals':[r for r in results if r['final_visible_fraction']>=.95 and r['amodal_pixels']>100 and r['sampled_zero_pose_span_s']>=.2],'all_zero_pixel_candidates':results,'note':'Sampled-pose spans are screening estimates, not proof of visibility between samples. Every selected camera still requires full dynamic capture, geometry replay and temporal visibility qualification.'}
 (a.output/'report.json').write_text(json.dumps(report,indent=2));print('Qualified screening candidates',len(report['proposals']),flush=True)
except Exception:
 traceback.print_exc();(a.output/'error.txt').write_text(traceback.format_exc())
finally:app.close()
