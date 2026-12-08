"""Physical Panda manipulation capture with shared clocks, FK and behavior gates.

Drive control only: no object attachment, pose setting or velocity injection. The 2026-12-08 request
adds the YCB marker and banana, a logged external push during the noncontact sweep, full-occlusion
sweeps, and failed grasps (slip, twist, regrasp) made with finger-force limits and logged PhysX forces.
This trial is not dataset acceptance; exported-geometry and tracker checks are separate.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'src'),str(REPO/'scripts')]
from data_generation.gpu import acquire_gpu_lock
from data_generation.capture import SYNC_APP_ARGS,step_and_check

SWEEP_SCENARIOS=('partial_occlusion','relative_motion_push','full_occlusion_short','full_occlusion_long')
GRASP_SCENARIOS=('grasp_transport','release_retreat','relative_motion_slip','relative_motion_twist','relative_motion_regrasp','hidden_grasp')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--asset',type=Path,required=True)
    p.add_argument('--scene',type=Path,default=REPO/'outputs/omy_workstation_preview_007/workstation.usda')
    p.add_argument('--model',type=Path,default=REPO/'outputs/omy_target_model_001')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--frames',type=int,default=1500)
    p.add_argument('--target-xy',type=float,nargs=2,default=[.45,-.10])
    p.add_argument('--grasp-height',type=float,default=1.055)
    p.add_argument('--grasp-yaw',type=float,default=90,help='Pinch the upright box across its 30 mm thickness')
    p.add_argument('--ik-gain',type=float,default=2)
    p.add_argument('--seed',type=int,default=7100)
    p.add_argument('--scenario',choices=[*SWEEP_SCENARIOS,*GRASP_SCENARIOS],default='grasp_transport')
    p.add_argument('--appearance-seed',type=int,default=7100)
    p.add_argument('--lighting-config',type=Path)
    p.add_argument('--design-config',type=Path)
    p.add_argument('--enable-self-collisions',action='store_true')
    p.add_argument('--occlusion-offset',type=float,default=.035)
    p.add_argument('--occlusion-finger-opening',type=float,default=.005,
                   help='Per-finger A target in metres; keep a gap without losing the occluding silhouette')
    p.add_argument('--retreat-tail-frames',type=int,default=90,
                   help='Target hold after the full 90-frame retreat; at least 60 frames (2 seconds)')
    p.add_argument('--camera-eye',type=float,nargs=3,default=[.9,-.9,2.6])
    p.add_argument('--camera-look',type=float,nargs=3,default=[.25,0.,1.25])
    p.add_argument('--target-usd',help='Replace /World/Target/Asset (default: the workstation gelatin box)')
    p.add_argument('--target-mass',type=float,default=.10)
    p.add_argument('--target-yaw',type=float,default=0.)
    p.add_argument('--upright-axis',choices=['X','Y'],default='Y')
    p.add_argument('--upright-angle',type=float,default=90.)
    p.add_argument('--collision-approximation',default='convexHull')
    p.add_argument('--sweep-frames',type=int,default=360,help='noncontact_sweep length (task A)')
    p.add_argument('--occlusion-ray-fraction',type=float,default=.14,help='Occluder at this multiple of (camera eye - object) from the object')
    p.add_argument('--occlusion-cycle-override',type=int,default=0,help='Sweep cycle frames applied after any design (full occlusion)')
    p.add_argument('--occlusion-lead-frames',type=int,default=0,help='Clear sweep frames before the cycle starts')
    p.add_argument('--occlusion-side-xy',type=float,nargs=2,help='World XY direction of the clear end of the sweep (default: perpendicular to the camera ray)')
    p.add_argument('--occlusion-clear-min-m',type=float,default=0.,help='Minimum distance of the clear end from the camera ray')
    p.add_argument('--disturbance-force-world-n',type=float,nargs=3,default=[0.,0.,0.])
    p.add_argument('--disturbance-start-frame',type=int,default=0,help='noncontact_sweep frame')
    p.add_argument('--disturbance-frames',type=int,default=6)
    p.add_argument('--grip-force',type=float,default=40.,help='Finger drive maximum force, N')
    p.add_argument('--approach-offset-xy',type=float,nargs=2,default=[0.,0.],help='Approach beside the grasp point; the descent moves in (hidden grasp from overhead)')
    p.add_argument('--held-weak-start',type=int,default=-1,help='carry frame; -1 disables')
    p.add_argument('--held-weak-frames',type=int,default=0)
    p.add_argument('--held-weak-force',type=float,default=0.,help='Finger drive maximum force while weak, N')
    p.add_argument('--held-force-world-n',type=float,nargs=3,default=[0.,0.,0.])
    p.add_argument('--held-force-offset-m',type=float,nargs=3,default=[0.,0.,0.])
    p.add_argument('--held-force-start',type=int,default=-1,help='carry frame; -1 disables')
    p.add_argument('--held-force-frames',type=int,default=0)
    p.add_argument('--regrasp-first-force',type=float,default=0.,help='>0: first grasp uses this finger force and is retried once if the lift fails')
    p.add_argument('--regrasp-lift-check-m',type=float,default=.02)
    p.add_argument('--regrasp-first-min-opening',type=float,default=0.,help='Per-finger target floor (m) during the weak first grasp; the fingers slide off the object and must not meet')
    p.add_argument('--reopen-frames',type=int,default=45)
    a=p.parse_args()
    sweep=a.scenario in SWEEP_SCENARIOS
    moving=a.scenario.startswith('relative_motion')
    if a.sweep_frames<240:p.error('Need at least 240 sweep frames')
    if any(a.disturbance_force_world_n) and a.scenario!='relative_motion_push':p.error('External push only for relative_motion_push')
    if (a.held_weak_start>=0 or a.held_force_start>=0 or a.regrasp_first_force>0) and sweep:p.error('Failed-grasp options need a grasp scenario')
    if a.held_weak_start>=0 and (a.held_weak_frames<1 or a.held_weak_force<=0):p.error('Weak grip needs frames and a positive force')
    if a.held_force_start>=0 and (a.held_force_frames<1 or not any(a.held_force_world_n)):p.error('Held force needs frames and a force')
    from data_generation.cameras import validate_camera
    validate_camera(a.camera_eye,a.camera_look)
    design=None
    if a.design_config:
        from data_generation.diversity import validate_design,apply_context,displacement,sweep_coverage
        from data_generation.placement_feedback import feedback_placement_target
        from data_generation.control import point_jacobian
        design=validate_design(json.loads(a.design_config.read_text()))
    if a.frames<180:p.error('Need at least 180 frames')
    if not 0<a.ik_gain<=3:p.error('IK gain must be in (0,3]')
    if not 0<a.occlusion_finger_opening<=.04:p.error('Occlusion finger opening must be in (0,0.04] metres')
    if a.retreat_tail_frames<60:p.error('Retreat requires at least 60 recovery frames')
    gpu_lock=acquire_gpu_lock(REPO)
    a.output.mkdir(parents=True,exist_ok=False)
    shutil.copy2(__file__,a.output/'generator_snapshot.py')
    sources=['scripts/qualify_franka_tasks.py','scripts/robot_kinematics.py',
             'scripts/robot_usd_inventory.py','scripts/check_omy_task_behavior.py',
             'src/data_generation/capture.py','src/data_generation/gpu.py','src/data_generation/lighting.py','src/data_generation/diversity.py','src/data_generation/placement.py','src/data_generation/cameras.py']
    source_hashes={name:hashlib.sha256((REPO/name).read_bytes()).hexdigest() for name in sources}
    from isaacsim import SimulationApp
    app=SimulationApp({'headless':True,'renderer':'RaytracedLighting','extra_args':SYNC_APP_ARGS})
    try:
        import carb
        import numpy as np
        from scipy.spatial.transform import Rotation
        from PIL import Image
        from pxr import Usd,UsdGeom,UsdPhysics,UsdShade,PhysxSchema,Gf,PhysicsSchemaTools
        import omni.usd
        import omni.timeline
        import omni.replicator.core as rep
        import omni.physics.tensors as tensors
        from omni.physx import get_physx_simulation_interface
        from isaacsim.core.simulation_manager import SimulationManager
        from robot_usd_inventory import inventory_from_stage
        from robot_kinematics import KinematicTree
        from check_omy_task_behavior import check
        from data_generation.lighting import apply_lighting
        carb.settings.get_settings().set_bool('/rtx/post/histogram/enabled',False)
        rep.orchestrator.set_capture_on_play(False);rep.set_global_seed(a.appearance_seed)
        context=omni.usd.get_context();context.open_stage(str(a.scene.resolve()));stage=context.get_stage()
        context_settings=apply_context(stage,design) if design else None
        if design:shutil.copy2(a.design_config,a.output/'design_config.json')
        lighting=apply_lighting(stage,json.loads(a.lighting_config.read_text()) if a.lighting_config else {'name':'baseline','lights':[]})
        # OMY is composed through the workstation's reference; a local RemovePrim
        # cannot erase that weaker-layer prim. Deactivation masks its composition.
        stage.GetPrimAtPath('/World/Robot/OMY').SetActive(False)
        robot_path='/World/Robot/Panda'
        robot=UsdGeom.Xform.Define(stage,robot_path)
        robot.GetPrim().GetReferences().AddReference(str(a.asset.resolve()))
        # Make instanced visuals/colliders traversable for explicit material and export checks.
        while True:
            instances=[prim for prim in Usd.PrimRange(robot.GetPrim()) if prim.IsInstance()]
            if not instances:break
            for prim in instances:prim.SetInstanceable(False)
        physics=UsdPhysics.Scene.Define(stage,'/World/Physics')
        physics.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1));physics.CreateGravityMagnitudeAttr(9.81)
        PhysxSchema.PhysxSceneAPI.Apply(physics.GetPrim()).CreateTimeStepsPerSecondAttr(120)
        for prim in Usd.PrimRange(robot.GetPrim()):
            if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
                api=PhysxSchema.PhysxArticulationAPI.Apply(prim)
                api.CreateSolverPositionIterationCountAttr(32);api.CreateSolverVelocityIterationCountAttr(4)
        table=.9940513388652052
        target=stage.GetPrimAtPath('/World/Target');xf=UsdGeom.Xformable(target)
        if a.target_usd:
            reference=stage.GetPrimAtPath('/World/Target/Asset').GetReferences();reference.ClearReferences();reference.AddReference(a.target_usd)
        xf.ClearXformOpOrder();translate=xf.AddTranslateOp();translate.Set(Gf.Vec3d(*a.target_xy,1.10))
        if a.target_yaw:xf.AddRotateZOp().Set(a.target_yaw)
        (xf.AddRotateXOp() if a.upright_axis=='X' else xf.AddRotateYOp()).Set(a.upright_angle)
        vertices=np.array([[float(x) for x in line.split()[1:4]] for line in (a.model/'object.obj').read_text().splitlines() if line.startswith('v ')])
        def world(path):return np.asarray(UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath(path))).T
        def bottom(t):return float((vertices@t[:3,:3].T+t[:3,3])[:,2].min())
        translate.Set(Gf.Vec3d(*a.target_xy,1.10+table+.0005-bottom(world('/World/Target'))))
        UsdPhysics.RigidBodyAPI.Apply(target).CreateRigidBodyEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(target).CreateMassAttr(a.target_mass)
        for prim in Usd.PrimRange(target):
            if prim.IsA(UsdGeom.Mesh):
                UsdPhysics.CollisionAPI.Apply(prim).CreateCollisionEnabledAttr(True)
                UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr(a.collision_approximation)
        materials={}
        for name,static,dynamic in [('finger',.9,.8),('target',.6,.5),('table',.5,.4)]:
            material=UsdShade.Material.Define(stage,'/World/PhysicsMaterials/'+name)
            api=UsdPhysics.MaterialAPI.Apply(material.GetPrim())
            api.CreateStaticFrictionAttr(static);api.CreateDynamicFrictionAttr(dynamic);api.CreateRestitutionAttr(0)
            materials[name]=material
        for prim in stage.Traverse():
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                api=PhysxSchema.PhysxCollisionAPI.Apply(prim);api.CreateContactOffsetAttr(.001);api.CreateRestOffsetAttr(0)
                path=str(prim.GetPath())
                kind='target' if path.startswith('/World/Target') else 'finger' if 'finger' in path else 'table' if path.startswith('/World/PackingTable/') else None
                if kind:UsdShade.MaterialBindingAPI.Apply(prim).Bind(materials[kind],materialPurpose='physics')
        from data_generation.collision import configure_self_collisions
        self_collision_contract=configure_self_collisions(stage,'/World/Robot',a.enable_self_collisions)
        contact_events=[];self_contact_events=[]
        def on_contact(headers,data):
            for h in headers:
                actors=[str(PhysicsSchemaTools.intToSdfPath(v)) for v in (h.actor0,h.actor1)]
                own=all(path.startswith('/World/Robot/') for path in actors)
                if '/World/Target' not in actors and not own:continue
                points=data[h.contact_data_offset:h.contact_data_offset+h.num_contact_data]
                (self_contact_events if own else contact_events).append({'actors':actors,'type':str(h.type),'point_count':h.num_contact_data,
                                      'minimum_separation_m':float(min((v.separation for v in points),default=0)),
                                      'impulse_norm_sum_Ns':float(sum(np.linalg.norm(v.impulse) for v in points))})
        for prim in stage.Traverse():
            if prim.HasAPI(UsdPhysics.RigidBodyAPI) and (str(prim.GetPath()).startswith('/World/Robot/') or prim==target):
                PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0)
        subscription=get_physx_simulation_interface().subscribe_contact_report_events(on_contact)
        joints={prim.GetName():prim for prim in Usd.PrimRange(robot.GetPrim()) if prim.IsA(UsdPhysics.Joint)}
        arm_names=[f'panda_joint{i}' for i in range(1,8)]
        finger_names=['panda_finger_joint1','panda_finger_joint2']
        neutral=[0,-.7,0,-2.1,0,1.4,.785398]
        for name,q in zip(arm_names,neutral):UsdPhysics.DriveAPI(joints[name],'angular').CreateTargetPositionAttr(float(np.rad2deg(q)))
        for name in finger_names:
            drive=UsdPhysics.DriveAPI.Apply(joints[name],'linear')
            drive.CreateStiffnessAttr(1000);drive.CreateDampingAttr(100);drive.CreateMaxForceAttr(a.grip_force);drive.CreateTargetPositionAttr(.04)
        inventory=inventory_from_stage(stage,robot_path,robot_path+'/panda_link0')
        (a.output/'joint_inventory.json').write_text(json.dumps(inventory,indent=2))
        camera=UsdGeom.Camera(stage.GetPrimAtPath('/World/sensor'))
        UsdGeom.Xformable(camera).MakeMatrixXform().Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(*a.camera_eye),Gf.Vec3d(*a.camera_look),Gf.Vec3d(0,0,1)).GetInverse())
        fx=640*camera.GetFocalLengthAttr().Get()/camera.GetHorizontalApertureAttr().Get()
        (a.output/'camera.json').write_text(json.dumps({'K':[[fx,0,320],[0,fx,240],[0,0,1]],'resolution':[640,480]}))
        rep.modify.semantics([('class','target_object')],input_prims=['/World/Target'],mode='replace')
        product=rep.create.render_product('/World/sensor',(640,480))
        annotators={name:rep.AnnotatorRegistry.get_annotator(name) for name in ['rgb','distance_to_image_plane','semantic_segmentation','ReferenceTime']}
        for ann in annotators.values():ann.attach(product)
        for folder in ['rgb','depth','masks']:(a.output/folder).mkdir()
        record_stream=(a.output/'frames.jsonl').open('x')
        stage.GetRootLayer().Export(str((a.output/'capture_scene.usda').resolve()))
        timeline=omni.timeline.get_timeline_interface();timeline.play()
        for _ in range(8):app.update()
        view=None;records=[];phase='settle';phase_start=0;converged=0;support_frames=0;place_z=None
        max_t=max_r=0.;limit_violations=0;clock=None
        physics_metadata={'gravity_m_s2':9.81,'physics_hz':120,'target_mass_kg':a.target_mass,
                          'self_collision_contract':self_collision_contract,
                          'contact_offset_m':.001,'rest_offset_m':0.,'target_collider':a.collision_approximation,
                          'solver_position_iterations':32,'solver_velocity_iterations':4,
                          'inertia_layout':'9 column-major entries, at COM, expressed in rigid-body frame',
                          'com_frame':'principal_axes_frame_relative_to_rigid_body_root; xyz + quaternion xyzw'}
        offset=np.array([0,0,.1034]);carry=np.array([.06,.04]);lift=.12
        carry_start=None;regrasp_state='first' if a.regrasp_first_force>0 else None;regrasp_events=[];first_grasp=None
        if design:lift=design['parameters']['lift_m']
        for frame in range(a.frames):
            controller_diagnostic=None
            elapsed=frame-phase_start
            if view is not None and phase!='settle':
                q=view.get_dof_positions().cpu().numpy()[0]
                body=view.get_link_transforms().cpu().numpy()[0,hand_index]
                rotation=Rotation.from_quat(body[3:]).as_matrix();rotated=rotation@offset
                smooth=lambda t:float(np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)))
                desired=np.array([*a.target_xy,a.grasp_height+.15])
                progress=0.
                if phase=='approach':desired[:2]+=np.array(a.approach_offset_xy)
                if phase=='descend':
                    desired[2]=a.grasp_height+.15*(1-smooth(elapsed/90))
                    if any(a.approach_offset_xy):
                        # Move in above the object first, then descend: a diagonal descent brushed it aside.
                        desired[2]=a.grasp_height+.15*(1-smooth(max(0,elapsed-45)/90))
                        desired[:2]+=np.array(a.approach_offset_xy)*(1-smooth(elapsed/45))
                elif phase=='close':desired[2]=a.grasp_height
                elif phase=='lift':desired[2]=a.grasp_height+lift*smooth(elapsed/60)
                elif phase in ('carry','place','release','retreat'):
                    progress=smooth(elapsed/90) if phase=='carry' else 1.
                    desired[:2]+=progress*carry;desired[2]=a.grasp_height+lift
                    if design:
                        desired[:2]-=progress*carry
                        xy,progress=displacement(elapsed/design['parameters']['travel_frames'] if phase=='carry' else 1,design)
                        desired[:2]+=xy
                if phase=='place':
                    gap=bottom(world('/World/Target'))-table
                    if place_z is None:place_z=a.grasp_height+lift
                    if design:
                        place_z,supported=feedback_placement_target(gap+table,table,place_z,float((body[:3]+rotated)[2]),contact_events,.0015)
                    else:
                        place_z-=min(max(gap-.0005,0)*.15,.0015)
                        supported=any(e['point_count']>0 and any(x.startswith('/World/PackingTable/') for x in e['actors']) for e in contact_events)
                    desired[2]=place_z
                    support_frames=support_frames+1 if abs(gap)<.003 and supported else 0
                if phase=='release':desired[2]=place_z
                if phase=='reopen':desired[2]=a.grasp_height+lift+(.15-lift)*smooth(elapsed/a.reopen_frames)
                if phase=='retreat':
                    desired[2]=place_z+.17*smooth(elapsed/60)
                    desired[1]+=.12*smooth(elapsed/90)
                    if design:
                        desired[1]-=.12*smooth(elapsed/90)
                        desired[:2]+=np.array(design['parameters']['retreat_xy_m'])*smooth(elapsed/90)
                if sweep:
                    # Sweep across the viewing ray above the stationary box.
                    # The native joint drives follow this target; no body poses are set.
                    centre=np.array([*a.target_xy,1.04])
                    ray=np.array(a.camera_eye)-centre
                    side=np.array([-ray[1],ray[0],0.]) if a.occlusion_side_xy is None else np.array([*a.occlusion_side_xy,0.])
                    side/=np.linalg.norm(side)
                    amount=0. if phase=='approach' else smooth((elapsed-a.occlusion_lead_frames-60)/60)*(1-smooth((elapsed-a.occlusion_lead_frames-180)/60))
                    desired=centre+a.occlusion_ray_fraction*ray+side*(.12+amount*(a.occlusion_offset-.12))
                    if design:
                        cycle=a.occlusion_cycle_override or design['parameters']['occlusion_cycle_frames']
                        amount=0. if phase=='approach' else sweep_coverage(max(0,elapsed-a.occlusion_lead_frames)/cycle,design)
                        distance=max(np.linalg.norm(design['parameters']['sweep_xy_m']),a.occlusion_clear_min_m)
                        desired=centre+a.occlusion_ray_fraction*ray+side*(distance+amount*(a.occlusion_offset-distance))
                        desired[2]+=design['parameters']['clearance_m']*(1-amount)
                yaw=design['parameters']['yaw_deg'] if design else 25
                rdes=(Rotation.from_euler('z',a.grasp_yaw+yaw*progress,degrees=True)*Rotation.from_euler('x',180,degrees=True)).as_matrix()
                error=np.r_[desired-(body[:3]+rotated),Rotation.from_matrix(rdes@rotation.T).as_rotvec()]
                converged=converged+1 if np.linalg.norm(error[:3])<.005 and np.linalg.norm(error[3:])<.06 else 0
                jac=view.get_jacobians().cpu().numpy()[0,hand_index-1,:,:][:,arm_indices].copy()
                skew=np.array([[0,-rotated[2],rotated[1]],[rotated[2],0,-rotated[0]],[-rotated[1],rotated[0],0]])
                if design:
                    com=view.get_coms().cpu().numpy()[0,hand_index]
                    jac=point_jacobian(jac,rotation,com[:3],offset)
                    controller_diagnostic=dict(phase_before_step=phase,target_world_m=desired.tolist(),
                        measured_control_point_before_step_m=(body[:3]+rotated).tolist(),
                        joint_positions_before_step=q.tolist(),requested_orientation_world=rdes.tolist(),
                        body_pose_before_step=body.tolist(),body_com_local=com.tolist(),
                        control_offset_local=offset.tolist(),controlled_link_path=robot_path+'/panda_hand',
                        active_joint_names=arm_names,jacobian_world=jac.tolist())
                else:jac[:3]-=skew@jac[3:]
                delta=jac.T@np.linalg.solve(jac@jac.T+.01*np.eye(6),error)
                command=np.clip(q[arm_indices]+np.clip(a.ik_gain*delta,-.025,.025),limits[arm_indices,0],limits[arm_indices,1])
                for name,value in zip(arm_names,command):UsdPhysics.DriveAPI(joints[name],'angular').GetTargetPositionAttr().Set(float(np.rad2deg(value)))
                opening=.04 if phase in ('approach','descend','retreat','reopen') else .04*(1-smooth(elapsed/45)) if phase=='close' else .04*smooth(elapsed/45) if phase=='release' else 0.
                # A is a non-contact sweep: closing an empty gripper drives the
                # two fingertips into self-contact. Retain a small gap instead:
                # full opening weakened occlusion in the qualification trial.
                # Collision, visibility and target-contact gates still qualify A.
                if sweep:opening=a.occlusion_finger_opening
                grip=a.grip_force
                if regrasp_state=='first' and phase in ('close','lift'):
                    grip=a.regrasp_first_force;opening=max(opening,a.regrasp_first_min_opening)
                if carry_start is not None and a.held_weak_start>=0 and a.held_weak_start<=frame-carry_start<a.held_weak_start+a.held_weak_frames:grip=a.held_weak_force
                for name in finger_names:UsdPhysics.DriveAPI(joints[name],'linear').GetMaxForceAttr().Set(grip)
                if controller_diagnostic is not None:controller_diagnostic['finger_max_force_N']=grip
                if controller_diagnostic is not None:controller_diagnostic['finger_target_per_joint_m']=opening
                for name in finger_names:UsdPhysics.DriveAPI(joints[name],'linear').GetTargetPositionAttr().Set(opening)
            applied_force=[0.,0.,0.]
            if view is not None:
                import torch
                push=phase=='noncontact_sweep' and any(a.disturbance_force_world_n) and a.disturbance_start_frame<=elapsed<a.disturbance_start_frame+a.disturbance_frames
                held=carry_start is not None and a.held_force_start>=0 and a.held_force_start<=frame-carry_start<a.held_force_start+a.held_force_frames
                if push or held:
                    applied_force=list(a.disturbance_force_world_n if push else a.held_force_world_n)
                    state=target_view.get_transforms();indices=torch.zeros(1,dtype=torch.int32,device=state.device)
                    force=torch.tensor([applied_force],dtype=torch.float32,device=state.device)
                    if push:target_view.apply_forces(force,indices,is_global=True)
                    else:
                        position=state[:,:3]+torch.tensor([a.held_force_offset_m],dtype=torch.float32,device=state.device)
                        target_view.apply_forces_and_torques_at_position(force,None,position,indices,True)
            contact_events.clear()
            self_contact_events.clear()
            sensor_time,clock=step_and_check(rep,annotators['ReferenceTime'],SimulationManager,clock)
            if view is None:
                sim=tensors.create_simulation_view('torch',stage_id=context.get_stage_id());sim.set_subspace_roots('/')
                view=sim.create_articulation_view(robot_path)
                if view.count!=1:raise ValueError('Expected exactly one Panda')
                names=list(view.shared_metatype.dof_names);arm_indices=[names.index(n) for n in arm_names]
                hand_index=list(view.shared_metatype.link_names).index('panda_hand')
                limits=view.get_dof_limits().cpu().numpy()[0];tree=KinematicTree(inventory,names)
                target_view=sim.create_rigid_body_view('/World/Target')
                physics_metadata.update(computed_mass_kg=target_view.get_masses().cpu().tolist(),
                    computed_body_com_xyz_quat_xyzw=target_view.get_coms().cpu().tolist(),
                    computed_body_inertia_kg_m2=target_view.get_inertias().cpu().tolist())
            q=view.get_dof_positions().cpu().numpy()[0];dq=view.get_dof_velocities().cpu().numpy()[0]
            if not np.isfinite(q).all() or not np.isfinite(dq).all():raise ValueError('Nonfinite measured states')
            tol=np.array([.0001 if 'finger' in n else .001 for n in names])
            limit_violations+=int(np.any(q<limits[:,0]-tol) or np.any(q>limits[:,1]+tol))
            base=world(inventory['base_link']);predicted=tree.evaluate(q,base,full_paths=True)
            actual={path.rsplit('/',1)[-1]:world(path) for path in tree.links}
            for path,pose in predicted.items():
                reference=actual[path.rsplit('/',1)[-1]]
                max_t=max(max_t,float(np.linalg.norm(pose[:3,3]-reference[:3,3])))
                max_r=max(max_r,float(np.rad2deg(Rotation.from_matrix(pose[:3,:3]@reference[:3,:3].T).magnitude())))
            hand=world(robot_path+'/panda_hand');effector=hand.copy();effector[:3,3]+=hand[:3,:3]@offset
            row={'frame':frame,'phase':phase,'timeline_s':timeline.get_current_time(),'physics_time_s':clock,'render_time_s':sensor_time,
                 'measured_joint_positions':[q.tolist()],'measured_joint_velocities':[dq.tolist()],
                 'T_world_robot_base':base.tolist(),'T_world_robot_links':{n:v.tolist() for n,v in actual.items()},
                 'T_world_camera':(world('/World/sensor')@np.diag([1,-1,-1,1])).tolist(),
                 'T_world_effector':effector.tolist(),'target_usd_world':world('/World/Target').tolist(),
                 'validation_contact_events':list(contact_events),'validation_self_contact_events':list(self_contact_events),
                 'applied_force_world_n':applied_force}
            if phase!='settle':row['controller_error_translation_m']=float(np.linalg.norm(error[:3]))
            if controller_diagnostic is not None:row['controller_diagnostic']=controller_diagnostic
            records.append(row)
            record_stream.write(json.dumps(row)+'\n')
            if frame%120==0:record_stream.flush()
            rgb=annotators['rgb'].get_data(do_array_copy=True)[:,:,:3]
            depth=annotators['distance_to_image_plane'].get_data(do_array_copy=True).reshape(480,640)
            valid=np.isfinite(depth)&(depth>0)&(depth<65.535);mm=np.zeros(depth.shape,dtype=np.uint16);mm[valid]=np.rint(depth[valid]*1000).astype(np.uint16)
            seg=annotators['semantic_segmentation'].get_data(do_array_copy=True)
            ids=[int(k) for k,v in seg['info']['idToLabels'].items() if v.get('class')=='target_object']
            mask=np.isin(seg['data'].reshape(480,640),ids).astype(np.uint8)*255
            for folder,pixels in [('rgb',rgb),('depth',mm),('masks',mask)]:Image.fromarray(pixels).save(a.output/folder/f'{frame:06d}.png',compress_level=1)
            next_phase=None
            if phase=='settle' and elapsed>=59:next_phase='approach'
            elif phase=='approach' and converged>=15:next_phase='noncontact_sweep' if sweep else 'descend'
            elif phase=='noncontact_sweep' and elapsed>=a.sweep_frames-1:break
            elif phase=='descend' and elapsed>=(135 if any(a.approach_offset_xy) else 90) and converged>=15:next_phase='close'
            elif phase=='close' and elapsed>=74:next_phase='lift'
            elif phase=='lift' and elapsed>=89:
                next_phase='carry'
                if regrasp_state=='first':
                    rise=bottom(world('/World/Target'))-first_grasp[1]
                    failed=rise<a.regrasp_lift_check_m
                    regrasp_events.append({'frame':frame,'event':'first_lift_checked','object_rise_m':rise,'failed':bool(failed)})
                    if failed:next_phase='reopen';regrasp_state='reopening'
                    else:regrasp_state='first_held'
            elif phase=='reopen' and elapsed>=a.reopen_frames-1 and converged>=10:
                # Re-aim at the measured object: position, and the yaw change (two-finger grasp is symmetric under a half turn).
                now=world('/World/Target');start=first_grasp[0]
                yaw_change=float(Rotation.from_matrix(now[:3,:3]@start[:3,:3].T).as_euler('zyx',degrees=True)[0])
                yaw_change=(yaw_change+90)%180-90
                a.target_xy=[a.target_xy[0]+float(now[0,3]-start[0,3]),a.target_xy[1]+float(now[1,3]-start[1,3])];a.grasp_yaw+=yaw_change
                regrasp_events.append({'frame':frame,'event':'regrasp_aim','target_xy_m':a.target_xy,'grasp_yaw_deg':a.grasp_yaw,'yaw_change_deg':yaw_change})
                next_phase='approach';regrasp_state='second'
            elif phase=='carry' and elapsed>=(design['parameters']['carry_frames']-1 if design else 149):next_phase='place'
            elif phase=='place' and support_frames>=30:next_phase='release'
            elif phase=='release' and elapsed>=59:next_phase='retreat'
            elif phase=='retreat' and elapsed>=90+a.retreat_tail_frames-1:break
            if next_phase=='close' and regrasp_state=='first' and first_grasp is None:
                start=world('/World/Target');first_grasp=(start,bottom(start))
            if next_phase=='carry':carry_start=frame+1
            if next_phase:
                print('PHASE',frame,next_phase,flush=True);phase=next_phase;phase_start=frame+1;converged=0
            if frame%120==0:print('FRAME',frame,phase,'position_error_m',row.get('controller_error_translation_m'),flush=True)
        diagnostics={'arguments':{k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
                     'joint_names':names,'frames':records,'contact_body_order':list(tree.links),
                     'physics_metadata':physics_metadata,
                     'robot_contract':{'robot':'franka_panda','table_height_m':table,'finger_contact_links':['panda_leftfinger','panda_rightfinger']},
                     'render_settings':{'resolution':[640,480],'synchronized_capture':True,'timestamp_clock':'physics','lighting':lighting,'appearance_seed':a.appearance_seed,'design':design,'context':context_settings}}
        (a.output/'diagnostics.json').write_text(json.dumps(diagnostics))
        record_stream.close()
        provenance={'attachment_used':False,'physics_state_directly_set_during_episode':False,
                    'generator_sha256':hashlib.sha256((a.output/'generator_snapshot.py').read_bytes()).hexdigest(),
                    'asset_sha256':hashlib.sha256(a.asset.read_bytes()).hexdigest(),'physics_seed':a.seed,
                    'source_hashes':source_hashes,
                    'failed_grasp':{'held_weak':{'start_carry_frame':a.held_weak_start,'frames':a.held_weak_frames,'finger_max_force_N':a.held_weak_force},
                                    'held_force':{'force_world_N':a.held_force_world_n,'offset_world_m':a.held_force_offset_m,'start_carry_frame':a.held_force_start,'frames':a.held_force_frames},
                                    'regrasp':{'first_finger_max_force_N':a.regrasp_first_force,'first_min_opening_m':a.regrasp_first_min_opening,'lift_check_m':a.regrasp_lift_check_m,'events':regrasp_events},
                                    'carry_start_frame':carry_start,'grip_force_N':a.grip_force,
                                    'mechanism':'Finger drive force limit and PhysX forces at a point; no pose or velocity teleportation'},
                    'external_disturbance':{'mechanism':'PhysX world-frame force at body transform; no pose or velocity teleportation',
                                            'requested_force_world_N':a.disturbance_force_world_n,'start_sweep_frame':a.disturbance_start_frame,'frames':a.disturbance_frames}}
        (a.output/'capture_provenance.json').write_text(json.dumps(provenance,indent=2))
        behavior=check(a.output,a.model)
        tasks=['A'] if sweep else ['B','C']
        # Relative motion moves the object on purpose; the scenario validator judges that motion.
        report={'passed':(moving or all(behavior.get(task,{}).get('behavior_pass',False) for task in tasks)) and behavior['no_deep_table_penetration'] and max_t<=.001 and max_r<=.1 and limit_violations==0,
                'scope':'Physical manipulation and measured FK; geometry/visibility/tracking qualification remains separate',
                'accepted_for_training':False,'frames':len(records),'max_fk_translation_m':max_t,'max_fk_rotation_deg':max_r,
                'joint_limit_violation_frames':limit_violations,'behavior':behavior}
        (a.output/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
        if not report['passed']:raise RuntimeError('Franka physical task qualification failed')
    except Exception:
        (a.output/'error.txt').write_text(traceback.format_exc());raise
    finally:
        if 'record_stream' in locals():record_stream.close()
        app.close(exit_code=1 if sys.exc_info()[0] is not None else 0)
        gpu_lock.close()


if __name__=='__main__':main()
