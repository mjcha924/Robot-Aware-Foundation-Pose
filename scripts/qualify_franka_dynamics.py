"""GPU qualification of pinned Franka USD, measured joint FK and finger motion.

This is a robot-adapter prerequisite, not grasp/transport/release dataset acceptance.
"""
import argparse,json,traceback,hashlib,sys,importlib.metadata
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--asset',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
p.add_argument('--frames',type=int,default=180)
a=p.parse_args()
if a.frames<180:p.error('At least 180 frames required for settle and motion')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_generation.gpu import acquire_gpu_lock
gpu_lock=acquire_gpu_lock(Path(__file__).resolve().parents[1])
a.output.mkdir(parents=True,exist_ok=False)
from isaacsim import SimulationApp
app=SimulationApp({'headless':True,'renderer':'RaytracedLighting'})
try:
 import numpy as np
 from scipy.spatial.transform import Rotation
 from PIL import Image
 from pxr import Usd,UsdGeom,UsdPhysics,UsdLux,PhysxSchema,Gf
 import omni.usd
 import omni.timeline
 import omni.replicator.core as rep
 import omni.physics.tensors as tensors
 from robot_kinematics import KinematicTree
 from robot_usd_inventory import inventory_from_stage
 context=omni.usd.get_context();context.new_stage();stage=context.get_stage()
 UsdGeom.SetStageMetersPerUnit(stage,1);UsdGeom.SetStageUpAxis(stage,'Z')
 UsdGeom.Xform.Define(stage,'/World');stage.SetDefaultPrim(stage.GetPrimAtPath('/World'))
 robot=UsdGeom.Xform.Define(stage,'/World/Robot');robot.GetPrim().GetReferences().AddReference(str(a.asset.resolve()))
 physics=UsdPhysics.Scene.Define(stage,'/World/Physics');physics.CreateGravityMagnitudeAttr(9.81)
 physics.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1))
 PhysxSchema.PhysxSceneAPI.Apply(physics.GetPrim()).CreateTimeStepsPerSecondAttr(120)
 UsdLux.DomeLight.Define(stage,'/World/Fill').CreateIntensityAttr(1000)
 camera=UsdGeom.Camera.Define(stage,'/World/sensor');camera.CreateFocalLengthAttr(24)
 UsdGeom.Xformable(camera).MakeMatrixXform().Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(1.6,-1.6,1.4),Gf.Vec3d(.25,0,.4),Gf.Vec3d(0,0,1)).GetInverse())
 product=rep.create.render_product('/World/sensor',(640,480))
 rgb=rep.AnnotatorRegistry.get_annotator('rgb');rgb.attach(product)
 inventory=inventory_from_stage(stage,'/World/Robot','/World/Robot/panda_link0')
 (a.output/'joint_inventory.json').write_text(json.dumps(inventory,indent=2))
 joints={prim.GetName():prim for prim in stage.Traverse() if prim.IsA(UsdPhysics.Joint)}
 # Authored API receives revolute degrees and prismatic metres.
 neutral=[0,-.7,0,-2.1,0,1.4,.785398]
 for i,q in enumerate(neutral,1):UsdPhysics.DriveAPI(joints[f'panda_joint{i}'],'angular').CreateTargetPositionAttr(float(np.rad2deg(q)))
 for name in ('panda_finger_joint1','panda_finger_joint2'):
  drive=UsdPhysics.DriveAPI.Apply(joints[name],'linear');drive.CreateStiffnessAttr(1000);drive.CreateDampingAttr(100);drive.CreateMaxForceAttr(40);drive.CreateTargetPositionAttr(.04)
 stage.GetRootLayer().Export(str((a.output/'scene.usda').resolve()))
 timeline=omni.timeline.get_timeline_interface();timeline.play()
 for _ in range(8):app.update()
 view=None;tree=None;records=[];max_t=max_r=0.;limit_violations=0
 for frame in range(a.frames):
  progress=np.clip((frame-60)/90,0,1)
  # Slow bounded arm sweep and symmetric open-close-open finger excursion.
  wave=float(np.sin(np.pi*progress)**2)
  for i,q in enumerate(neutral,1):
   command=q+(.12*wave if i==1 else -.08*wave if i==3 else 0)
   UsdPhysics.DriveAPI(joints[f'panda_joint{i}'],'angular').GetTargetPositionAttr().Set(float(np.rad2deg(command)))
  for name in ('panda_finger_joint1','panda_finger_joint2'):
   UsdPhysics.DriveAPI(joints[name],'linear').GetTargetPositionAttr().Set(.04*(1-wave))
  rep.orchestrator.step(delta_time=1/30,rt_subframes=1,pause_timeline=False)
  if view is None:
   sim=tensors.create_simulation_view('torch',stage_id=context.get_stage_id());sim.set_subspace_roots('/')
   view=sim.create_articulation_view('/World/Robot')
   if view.count!=1:raise ValueError('Expected one Panda articulation')
   names=list(view.shared_metatype.dof_names);tree=KinematicTree(inventory,names)
   limits=view.get_dof_limits().cpu().numpy()[0]
  q=view.get_dof_positions().cpu().numpy()[0]
  if not np.isfinite(q).all():raise ValueError('Nonfinite state')
  tolerance=np.array([.0001 if 'finger' in n else .001 for n in names])
  limit_violations+=int(np.any(q<limits[:,0]-tolerance) or np.any(q>limits[:,1]+tolerance))
  cache=UsdGeom.XformCache();base=np.asarray(cache.GetLocalToWorldTransform(stage.GetPrimAtPath(inventory['base_link']))).T
  predicted=tree.evaluate(q,base,full_paths=True)
  translation=rotation=0.
  for path,pose in predicted.items():
   actual=np.asarray(cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))).T
   translation=max(translation,float(np.linalg.norm(pose[:3,3]-actual[:3,3])))
   rotation=max(rotation,float(np.rad2deg(Rotation.from_matrix(pose[:3,:3]@actual[:3,:3].T).magnitude())))
  max_t=max(max_t,translation);max_r=max(max_r,rotation)
  records.append({'frame':frame,'timestamp_s':timeline.get_current_time(),'joint_positions':q.tolist(),
                  'fk_translation_m':translation,'fk_rotation_deg':rotation})
  if frame in (0,60,105,a.frames-1):Image.fromarray(rgb.get_data()[:,:,:3]).save(a.output/f'frame_{frame:04d}.png')
 fingers=np.array([[r['joint_positions'][names.index(n)] for n in ('panda_finger_joint1','panda_finger_joint2')] for r in records[60:]])
 excursion=np.ptp(fingers,axis=0)
 report={'passed':max_t<=.001 and max_r<=.1 and limit_violations==0 and bool(np.all(excursion>.025)),
         'scope':'Robot actuation and measured-state FK only; no object grasp or tracking claim',
         'frames':len(records),'joint_names':names,'max_fk_translation_m':max_t,'max_fk_rotation_deg':max_r,
         'limit_violation_frames':limit_violations,'finger_excursion_m':excursion.tolist(),
         'grasp_transport_qualified':False,'release_qualified':False,'asset':str(a.asset.resolve()),
         'asset_sha256':hashlib.sha256(a.asset.read_bytes()).hexdigest(),
         'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'python_version':sys.version,'isaacsim_version':importlib.metadata.version('isaacsim')}
 (a.output/'observations.json').write_text(json.dumps(records,indent=2))
 (a.output/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
 if not report['passed']:raise RuntimeError('Franka dynamics qualification failed')
except Exception:
 (a.output/'error.txt').write_text(traceback.format_exc());raise
finally:
 app.close(exit_code=1 if sys.exc_info()[0] is not None else 0)
 gpu_lock.close()
