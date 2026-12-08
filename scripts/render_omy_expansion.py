"""Expansion capture with optional explicitly logged physical disturbance.

Derived from the preserved pilot capture; acceptance is a separate step.
"""
import argparse
import json
import traceback
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_generation.capture import SYNC_APP_ARGS,step_and_check
from isaacsim import SimulationApp
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--lighting-config',type=Path,help='Explicit episode-constant light overrides')
p.add_argument('--design-config',type=Path,help='Versioned context and motion recipe')
p.add_argument('--ik-gain',type=float,default=1.,help='Outer-loop IK gain; joint increments and motor force limits remain bounded')
p.add_argument('--start-joints-rad',type=float,nargs=6,help='Bent-arm seed reached using joint drives before Cartesian control')
p.add_argument('--preposition-frames',type=int,default=0)
p.add_argument('--arm-stiffness',type=float,default=120.,help='USD angular drive stiffness, torque per degree')
p.add_argument('--arm-damping',type=float,default=12.,help='USD angular drive damping, torque per degree/second')
p.add_argument('--gripper-max-torque',type=float,default=30.,help='Maximum torque of the actuated gripper joint in Nm')
p.add_argument('--appearance-seed',type=int,help='Separate renderer seed; defaults to physics seed')
p.add_argument('--synchronized-capture',action='store_true',help='Explicit paused capture with render-time checks and two render subframes')
p.add_argument('--enable-self-collisions',action='store_true',help='Enable authored articulation self-collision; requires independent contact qualification')
p.add_argument('--output',type=Path,required=True)
p.add_argument('--frames',type=int,default=120)
p.add_argument('--probe-gripper',action='store_true')
p.add_argument('--settle-target',action='store_true')
p.add_argument('--grasp-probe',action='store_true')
p.add_argument('--upright-target',action='store_true')
p.add_argument('--upright-axis',choices=['X','Y'],default='Y')
p.add_argument('--upright-angle',type=float,default=90)
p.add_argument('--target-usd')
p.add_argument('--target-x',type=float,default=0.22)
p.add_argument('--target-y',type=float,default=-0.16)
p.add_argument('--target-yaw',type=float,default=0)
p.add_argument('--grasp-height',type=float,default=1.05)
p.add_argument('--grasp-offset-x',type=float,default=0)
p.add_argument('--grasp-offset-y',type=float,default=0)
p.add_argument('--grasp-yaw',type=float,default=0)
p.add_argument('--carry-probe',action='store_true')
p.add_argument('--carry-x',type=float,default=0.05)
p.add_argument('--carry-y',type=float,default=0.025)
p.add_argument('--carry-yaw',type=float,default=20)
p.add_argument('--carry-pitch',type=float,default=0)
p.add_argument('--carry-hold-frames',type=int,default=0)
p.add_argument('--place-return-pitch',action='store_true')
p.add_argument('--lift-distance',type=float,default=0.12)
p.add_argument('--moving-pad-centre',action='store_true')
p.add_argument('--tool-inset',type=float,default=0.045)
p.add_argument('--target-mass',type=float,default=0.10)
p.add_argument('--gripper-close',type=float,default=0.8,help='Drive closure in radians, within the authored 1.101 rad limit')
p.add_argument('--release-ramp-frames',type=int,default=0,help='Smooth gripper release over this many 30-Hz frames; zero preserves the diagnostic step command')
p.add_argument('--release-open-angle',type=float,default=0,help='Open target angle in radians during release/retreat')
p.add_argument('--freeze-release-tcp',action='store_true',help='Freeze the closed-grasp control offset while opening and retreating; do not lower the wrist to chase moving fingertips')
p.add_argument('--release-lift-distance',type=float,default=0,help='Raise the open gripper only after target/robot contact clears and table support remains')
p.add_argument('--release-lift-frames',type=int,default=15)
p.add_argument('--collision-approximation',choices=['convexHull','convexDecomposition'],default='convexHull')
p.add_argument('--place-probe',action='store_true')
p.add_argument('--export-observations',action='store_true')
p.add_argument('--occlusion-probe',action='store_true')
p.add_argument('--occlusion-preroll',type=int,default=300)
p.add_argument('--occlusion-cycle-frames',type=int,default=240)
p.add_argument('--occlusion-cycle-override',type=int,default=0,help='Cycle frames applied after any design (full_occlusion short/long)')
p.add_argument('--occlusion-lead-frames',type=int,default=0,help='Clear sweep frames (coverage 0) before the cycle starts')
p.add_argument('--occlusion-centre-x',type=float,default=0.323)
p.add_argument('--occlusion-y',type=float,default=-0.334)
p.add_argument('--occlusion-z',type=float,default=1.135)
p.add_argument('--occlusion-amplitude',type=float,default=0.09)
p.add_argument('--occlusion-sweep-y',type=float,default=0,help='World-Y approach/retreat offset in metres; zero preserves pilot path')
p.add_argument('--occlusion-clearance-rise',type=float,default=0.12)
p.add_argument('--occlusion-gripper-close',type=float,default=0.8)
p.add_argument('--no-gif',action='store_true')
p.add_argument('--pilot-timing',action='store_true',help='Shorter trajectories for 6–10 second task clips; still requires measured validation')
p.add_argument('--stop-after-retreat',action='store_true')
p.add_argument('--retreat-tail-frames',type=int,default=90)
p.add_argument('--solver-position-iterations',type=int,default=32)
p.add_argument('--seed',type=int,default=4100)
p.add_argument('--camera-eye',type=float,nargs=3)
p.add_argument('--camera-look',type=float,nargs=3)
p.add_argument('--approach-clearance',type=float)
p.add_argument('--approach-offset-x',type=float,default=0)
p.add_argument('--approach-offset-y',type=float,default=0)
p.add_argument('--staged-descent',action='store_true',help='Align XY at approach clearance, then descend vertically')
p.add_argument('--retreat-x',type=float,default=0)
p.add_argument('--retreat-y',type=float,default=0)
p.add_argument('--disturbance-force-world-n',type=float,nargs=3,default=[0.,0.,0.])
p.add_argument('--disturbance-start-frame',type=int,default=360)
p.add_argument('--disturbance-frames',type=int,default=6)
# Failed-grasp variants (2026-12-08). All are off by default; frames count from the start of the carry phase.
p.add_argument('--held-weak-start',type=int,default=-1,help='Carry frame at which the grip is weakened (slip); -1 disables')
p.add_argument('--held-weak-frames',type=int,default=0)
p.add_argument('--held-weak-torque',type=float,default=0.,help='Gripper max torque (Nm) during the weak window')
p.add_argument('--held-force-world-n',type=float,nargs=3,default=[0.,0.,0.],help='Force on the held object (twist)')
p.add_argument('--held-force-offset-m',type=float,nargs=3,default=[0.,0.,0.],help='World offset from the object origin where the force acts')
p.add_argument('--held-force-start',type=int,default=-1)
p.add_argument('--held-force-frames',type=int,default=0)
p.add_argument('--regrasp-first-torque',type=float,default=0.,help='>0: first grasp uses this torque and is retried once if the lift fails')
p.add_argument('--regrasp-lift-check-m',type=float,default=.02,help='First grasp failed if the object rose less than this by the end of the lift')
p.add_argument('--reopen-frames',type=int,default=45)
a=p.parse_args()
import math
if any(not math.isfinite(v) or v<=0 for v in (a.arm_stiffness,a.arm_damping)):p.error('Arm stiffness and damping must be positive and finite')
if not math.isfinite(a.gripper_max_torque) or not 0<a.gripper_max_torque<=30:p.error('Gripper maximum torque must lie in (0, 30] Nm')
if not 0<a.ik_gain<=5:p.error('--ik-gain must be finite and in (0, 5]')
if bool(a.start_joints_rad)!=(a.preposition_frames>0):p.error('Supply a start pose and positive preposition duration together')
if a.start_joints_rad and not a.design_config:p.error('Preposition requires an explicit versioned design')
if a.staged_descent and not a.design_config:p.error('Staged descent requires an explicit versioned design')
design=None
if a.design_config:
    from data_generation.diversity import validate_design,apply_context,displacement,sweep_coverage
    from data_generation.placement_feedback import feedback_placement_target
    from data_generation.control import point_jacobian,preposition_target,staged_grasp_target
    design=validate_design(json.loads(a.design_config.read_text()))
    params=design['parameters']
    a.carry_x,a.carry_y=params['carry_xy_m'];a.carry_yaw=params['yaw_deg']
    a.lift_distance=params['lift_m'];a.retreat_x,a.retreat_y=params['retreat_xy_m']
    a.occlusion_amplitude,a.occlusion_sweep_y=params['sweep_xy_m']
    a.occlusion_clearance_rise=params['clearance_m'];a.occlusion_cycle_frames=params['occlusion_cycle_frames']
if a.occlusion_cycle_override>0:a.occlusion_cycle_frames=a.occlusion_cycle_override  # full occlusion length (2026-12-08); design keeps sweep shape
if any(a.disturbance_force_world_n) and not a.occlusion_probe:
    p.error('Physical disturbance currently supported only for free-object occlusion probes')
if (a.held_weak_start>=0 or a.held_force_start>=0 or a.regrasp_first_torque>0) and not (a.grasp_probe and a.carry_probe):
    p.error('Failed-grasp variants require --grasp-probe and --carry-probe')
if a.held_weak_start>=0 and (a.held_weak_frames<1 or a.held_weak_torque<=0):
    p.error('A weak-grip window needs positive frames and torque')
if a.held_force_start>=0 and (a.held_force_frames<1 or not any(a.held_force_world_n)):
    p.error('A held-object force needs positive frames and a nonzero force')
if a.disturbance_start_frame < 1 or a.disturbance_frames < 1:
    p.error('Disturbance requires a preceding physical state and positive duration')
if not 0 <= a.gripper_close <= 1.10:
    p.error('--gripper-close must lie in [0, 1.10] radians')
if bool(a.camera_eye) != bool(a.camera_look):p.error('Supply both camera eye and look positions')
if a.camera_eye:
    from data_generation.cameras import validate_camera
    validate_camera(a.camera_eye,a.camera_look)
a.output.mkdir(parents=True,exist_ok=False)
import shutil,hashlib,time
shutil.copy2(__file__,a.output/'generator_snapshot.py')
generator_sha256=hashlib.sha256((a.output/'generator_snapshot.py').read_bytes()).hexdigest()
capture_wall_start=time.monotonic()
sync_args=SYNC_APP_ARGS if a.synchronized_capture else []
app=SimulationApp({'headless':True,'renderer':'RaytracedLighting','extra_args':sync_args})
try:
    import carb
    carb.settings.get_settings().set_bool('/rtx/post/histogram/enabled',False)
    import omni.usd
    import omni.replicator.core as rep
    if a.synchronized_capture:
        rep.orchestrator.set_capture_on_play(False)
    import omni.timeline
    from isaacsim.core.simulation_manager import SimulationManager
    import numpy as np
    np.random.seed(a.seed)
    rep.set_global_seed(a.seed if a.appearance_seed is None else a.appearance_seed)
    import cv2
    from pxr import UsdPhysics, PhysxSchema, UsdGeom, Usd, Gf, UsdShade
    omni.usd.get_context().open_stage(str(a.scene.resolve()))
    stage=omni.usd.get_context().get_stage()
    context_settings=apply_context(stage,design) if design else None
    if design:shutil.copy2(a.design_config,a.output/'design_config.json')
    lighting_variant=None
    if a.lighting_config:
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
        from data_generation.lighting import apply_lighting
        lighting_variant=apply_lighting(stage,json.loads(a.lighting_config.read_text()))
        shutil.copy2(a.lighting_config,a.output/'lighting_config.json')
    if a.camera_eye:
        camera=UsdGeom.Xformable(stage.GetPrimAtPath('/World/sensor'))
        camera.MakeMatrixXform().Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(*a.camera_eye),Gf.Vec3d(*a.camera_look),Gf.Vec3d(0,0,1)).GetInverse())
    if a.target_usd:
        reference=stage.GetPrimAtPath('/World/Target/Asset').GetReferences()
        reference.ClearReferences();reference.AddReference(a.target_usd)
    physics=UsdPhysics.Scene.Define(stage,'/World/Physics')
    physics.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1))
    physics.CreateGravityMagnitudeAttr(9.81)
    PhysxSchema.PhysxSceneAPI.Apply(physics.GetPrim()).CreateTimeStepsPerSecondAttr(120)
    for prim in stage.Traverse():
        if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
            api=PhysxSchema.PhysxArticulationAPI.Apply(prim)
            api.CreateSolverPositionIterationCountAttr(a.solver_position_iterations)
            api.CreateSolverVelocityIterationCountAttr(4)
    material_settings={'target':{'static_friction':0.6,'dynamic_friction':0.5,'restitution':0.0},
                       'finger':{'static_friction':0.9,'dynamic_friction':0.8,'restitution':0.0},
                       'table':{'static_friction':0.5,'dynamic_friction':0.4,'restitution':0.0}}
    physics_materials={}
    for name,values in material_settings.items():
        material=UsdShade.Material.Define(stage,'/World/PhysicsMaterials/'+name)
        api=UsdPhysics.MaterialAPI.Apply(material.GetPrim())
        api.CreateStaticFrictionAttr(values['static_friction']);api.CreateDynamicFrictionAttr(values['dynamic_friction']);api.CreateRestitutionAttr(values['restitution'])
        physics_materials[name]=material
    if a.settle_target or a.grasp_probe or a.occlusion_probe:
        target=stage.GetPrimAtPath('/World/Target')
        xf=UsdGeom.Xformable(target)
        for op in xf.GetOrderedXformOps():
            if op.GetOpType()==UsdGeom.XformOp.TypeTranslate:
                value=op.Get();value[0]=a.target_x;value[1]=a.target_y;op.Set(value)
        xf.AddRotateZOp().Set(a.target_yaw)
        if a.upright_target:
            xf=UsdGeom.Xformable(target)
            (xf.AddRotateXOp() if a.upright_axis=='X' else xf.AddRotateYOp()).Set(a.upright_angle)
            bounds=UsdGeom.BBoxCache(Usd.TimeCode.Default(),['default','render']).ComputeWorldBound(target).ComputeAlignedRange()
            for op in xf.GetOrderedXformOps():
                if op.GetOpType()==UsdGeom.XformOp.TypeTranslate:
                    value=op.Get();value[2]+=0.9951-bounds.GetMin()[2];op.Set(value)
        UsdPhysics.RigidBodyAPI.Apply(target).CreateRigidBodyEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(target).CreateMassAttr(a.target_mass)
        for prim in Usd.PrimRange(target):
            if prim.IsA(UsdGeom.Mesh):
                UsdPhysics.CollisionAPI.Apply(prim).CreateCollisionEnabledAttr(True)
                UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr(a.collision_approximation)
        for path in ['/World/Background/Floor','/World/Background/Wall']:
            UsdPhysics.CollisionAPI.Apply(stage.GetPrimAtPath(path))
    for prim in stage.Traverse():
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            collision=PhysxSchema.PhysxCollisionAPI.Apply(prim)
            collision.CreateContactOffsetAttr(0.001)
            collision.CreateRestOffsetAttr(0.0)
            path=str(prim.GetPath())
            kind='target' if path.startswith('/World/Target') else 'finger' if '/gripper/' in path else 'table' if path.startswith('/World/PackingTable') else None
            if kind:UsdShade.MaterialBindingAPI.Apply(prim).Bind(physics_materials[kind],materialPurpose='physics')
    from data_generation.collision import configure_self_collisions
    self_collision_contract=configure_self_collisions(stage,'/World/Robot',a.enable_self_collisions)
    contact_bodies=[]
    for prim in stage.Traverse():
        if prim.HasAPI(UsdPhysics.RigidBodyAPI) and str(prim.GetPath()).startswith('/World/Robot/'):
            PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.0)
            contact_bodies.append(str(prim.GetPath()))
    # Accumulate every physics-substep event, not only the final 120-Hz
    # contact-force sample visible at each 30-Hz image.
    from omni.physx import get_physx_simulation_interface
    from pxr import PhysicsSchemaTools
    contact_events=[];self_contact_events=[]
    def on_contact(headers, data):
        for header in headers:
            actors=[str(PhysicsSchemaTools.intToSdfPath(v)) for v in (header.actor0,header.actor1)]
            own=all(path.startswith('/World/Robot/') for path in actors)
            if '/World/Target' not in actors and not own:continue
            points=data[header.contact_data_offset:header.contact_data_offset+header.num_contact_data]
            (self_contact_events if own else contact_events).append({'actors':actors,'type':str(header.type),'point_count':header.num_contact_data,
                                   'impulse_norm_sum_Ns':float(sum(np.linalg.norm(v.impulse) for v in points)),
                                   'minimum_separation_m':float(min((v.separation for v in points),default=0))})
    if a.settle_target or a.grasp_probe or a.occlusion_probe:
        PhysxSchema.PhysxContactReportAPI.Apply(stage.GetPrimAtPath('/World/Target')).CreateThresholdAttr(0.0)
    contact_subscription=get_physx_simulation_interface().subscribe_contact_report_events(on_contact)
    joints={p.GetName():p for p in stage.Traverse() if p.IsA(UsdPhysics.RevoluteJoint)}
    names=['joint1','joint2','joint3','joint4','joint5','joint6']
    for name in names:
        drive=UsdPhysics.DriveAPI.Apply(joints[name],'angular')
        drive.CreateStiffnessAttr(a.arm_stiffness)
        drive.CreateDampingAttr(a.arm_damping)
        drive.CreateMaxForceAttr(61.4 if name in names[:2] else 31.7)
    lighting=[]
    light_cache=UsdGeom.XformCache()
    for prim in stage.Traverse():
        if str(prim.GetTypeName()).endswith('Light'):
            lighting.append({'path':str(prim.GetPath()),'type':str(prim.GetTypeName()),
                             'inputs':{attr.GetName():str(attr.Get()) for attr in prim.GetAttributes() if attr.GetName().startswith('inputs:') and attr.Get() is not None},
                             'T_world_light':np.array(light_cache.GetLocalToWorldTransform(prim)).T.tolist()})
    render_settings={'auto_exposure':False,'renderer':'RaytracedLighting','resolution':[640,480],
                     'design':design,'context':context_settings,
                     'lighting':lighting,'replicator_subframes':2 if a.synchronized_capture else 1,'lighting_variant':lighting_variant,
                     'synchronized_capture':a.synchronized_capture,
                     'timestamp_clock':'physics' if a.synchronized_capture else 'timeline',
                     'async_rendering_disabled':a.synchronized_capture,
                     'physics_seed':a.seed,'appearance_seed':a.seed if a.appearance_seed is None else a.appearance_seed}
    product=rep.create.render_product('/World/sensor',(640,480))
    rgb=rep.AnnotatorRegistry.get_annotator('rgb'); rgb.attach(product)
    reference_time=rep.AnnotatorRegistry.get_annotator('ReferenceTime');reference_time.attach(product)
    if a.export_observations:
        rep.modify.semantics([('class','target_object')],input_prims=['/World/Target'],mode='replace')
        depth=rep.AnnotatorRegistry.get_annotator('distance_to_image_plane');depth.attach(product)
        segmentation=rep.AnnotatorRegistry.get_annotator('semantic_segmentation',init_params={'colorize':False});segmentation.attach(product)
        for name in ['rgb','depth','masks']:(a.output/name).mkdir()
        camera=UsdGeom.Camera(stage.GetPrimAtPath('/World/sensor'))
        focal=camera.GetFocalLengthAttr().Get();aperture=camera.GetHorizontalApertureAttr().Get()
        fx=640*focal/aperture
        stage.GetRootLayer().Export(str((a.output/'capture_scene.usda').resolve()))
        (a.output/'camera.json').write_text(json.dumps({'K':[[fx,0,320],[0,fx,240],[0,0,1]],'resolution':[640,480],'depth':'optical_axis_uint16_mm_zero_invalid','status':'diagnostic_calibration_pending_overlay_validation'},indent=2))
    pad_centres={}
    target_points=[]
    xc=UsdGeom.XformCache()
    target_root=stage.GetPrimAtPath('/World/Target')
    target_inverse=xc.GetLocalToWorldTransform(target_root).GetInverse()
    for prim in Usd.PrimRange(target_root):
        if prim.IsA(UsdGeom.Mesh):
            transform=xc.GetLocalToWorldTransform(prim)*target_inverse
            target_points.extend(list(transform.Transform(v)) for v in UsdGeom.Mesh(prim).GetPointsAttr().Get())
    target_points=np.asarray(target_points)

    def object_pose_now():
        transform=np.array(UsdGeom.XformCache().GetLocalToWorldTransform(target_root)).T
        bottom=(target_points@transform[:3,:3].T+transform[:3,3])[:,2].min()
        return transform,float(bottom)
    if a.moving_pad_centre:
        xc=UsdGeom.XformCache()
        for side in ['l','r']:
            body_path=f'/World/Robot/OMY/gripper/rh_p12_rn_{side}2'
            mesh_path=body_path+f'/visuals/{side}2/mesh'
            mesh=UsdGeom.Mesh(stage.GetPrimAtPath(mesh_path))
            transform=xc.GetLocalToWorldTransform(mesh.GetPrim())*xc.GetLocalToWorldTransform(stage.GetPrimAtPath(body_path)).GetInverse()
            points=np.array([list(transform.Transform(v)) for v in mesh.GetPointsAttr().Get()])
            pad_centres[f'rh_p12_rn_{side}2']=(points.min(0)+points.max(0))/2
    timeline=omni.timeline.get_timeline_interface()
    timeline.play()
    for _ in range(8):
        app.update()
    from PIL import Image
    images=[]
    records=[]
    articulation=None
    physics_metadata={'gravity_m_s2':9.81,'physics_hz':120,'contact_offset_m':0.001,'rest_offset_m':0.0,
                      'materials':material_settings,'target_mass_kg':a.target_mass,
                      'target_collider':a.collision_approximation,'mass_source':'explicit_simulation_assumption_not_measured_real_object'}
    physics_metadata['solver_position_iterations']=a.solver_position_iterations
    physics_metadata['self_collision_contract']=self_collision_contract
    physics_metadata['solver_velocity_iterations']=4
    physics_metadata['gripper_max_torque_Nm']=a.gripper_max_torque
    physics_metadata['inertia_layout']='9 column-major entries, at COM, expressed in rigid-body frame'
    physics_metadata['com_frame']='principal_axes_frame_relative_to_rigid_body_root; xyz + quaternion xyzw'
    offset=None
    phase='preposition' if a.preposition_frames else 'approach'
    preposition_start=None
    phase_start=0
    converged=0
    place_z=None
    support_frames=0
    release_clear_frames=0
    release_lift_start=None
    carry_start=None
    regrasp_state='first' if a.regrasp_first_torque>0 else None
    regrasp_events=[]
    regrasp_start_transform=None
    first_grasp_bottom=None
    descend_frames=60 if a.pilot_timing else 120
    close_frames=75 if a.pilot_timing else 90
    close_ramp=60
    lift_frames=75 if a.pilot_timing else 210
    carry_frames=(75 if a.pilot_timing else 180)+a.carry_hold_frames
    if design:carry_frames=design['parameters']['carry_frames']
    release_frames=45 if a.pilot_timing else 90
    for i in range(a.frames):
        controller_diagnostic=None
        grip_torque=a.gripper_max_torque
        # Small reversible joint sweep from authored straight posture.
        s=np.sin(np.pi*i/(a.frames-1))**2
        commands=[0,0,0,0,0,0] if a.settle_target else [25*s,-25*s,35*s,-10*s,0,0]
        if phase=='preposition' and i>=a.preposition_frames:
            phase='approach';phase_start=i;converged=0
        if phase=='preposition' and articulation is not None:
            if preposition_start is None:preposition_start=articulation.get_dof_positions().cpu().numpy()[0,:6].copy()
            commands=np.rad2deg(preposition_target(preposition_start,a.start_joints_rad,
                articulation.get_dof_limits().cpu().numpy()[0,:6],i,a.preposition_frames)).tolist()
        if phase!='preposition' and (a.grasp_probe or a.occlusion_probe) and articulation is not None:
            from scipy.spatial.transform import Rotation
            q=articulation.get_dof_positions().cpu().numpy()[0]
            bodies=list(articulation.shared_metatype.link_names)
            idx=bodies.index('link6')
            pose=articulation.get_link_transforms().cpu().numpy()[0,idx]
            rotation=Rotation.from_quat(pose[3:]).as_matrix()
            if offset is None:
                xc=UsdGeom.XformCache()
                root=xc.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/Robot/OMY/link6'))
                tip=xc.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/Robot/OMY/link6/end_effector_flange_link/end_effector_link'))
                offset=np.array((tip*root.GetInverse()).ExtractTranslation())
                offset[1]+=a.tool_inset  # contact-pad centre, 45 mm behind authored tool tip
            if a.moving_pad_centre and not (a.freeze_release_tcp and phase in ('release','retreat')):
                poses=articulation.get_link_transforms().cpu().numpy()[0]
                contacts=[]
                for body,centre in pad_centres.items():
                    bp=poses[bodies.index(body)]
                    contacts.append(bp[:3]+Rotation.from_quat(bp[3:]).as_matrix()@centre)
                offset=rotation.T@(np.mean(contacts,axis=0)-pose[:3])
            grasp_z=a.grasp_height if a.upright_target else 1.025
            approach_z=grasp_z+a.approach_clearance if a.approach_clearance is not None else 1.20
            if phase=='descend':
                z=approach_z+(grasp_z-approach_z)*min((i-phase_start)/descend_frames,1)
            else:
                z=approach_z if phase=='approach' else 1.20 if phase=='retreat' else grasp_z if phase in ('close','release') else grasp_z+a.lift_distance
            if phase=='release' and place_z is not None:z=place_z
            if phase=='reopen':z=approach_z
            if phase=='release' and a.release_lift_distance>0:
                touching_robot=any(e['point_count']>0 and any(actor.startswith('/World/Robot/') for actor in e['actors']) for e in contact_events)
                supported=any(e['point_count']>0 and any(actor.startswith('/World/PackingTable/') for actor in e['actors']) for e in contact_events)
                release_clear_frames=release_clear_frames+1 if supported and not touching_robot else 0
                if release_lift_start is None and release_clear_frames>=2:release_lift_start=i
                if release_lift_start is not None:
                    progress=min((i-release_lift_start)/max(a.release_lift_frames,1),1)
                    z+=a.release_lift_distance*progress*progress*(3-2*progress)

            if phase=='lift' and a.pilot_timing:
                progress=min((i-phase_start)/45,1)
                z=grasp_z+a.lift_distance*progress*progress*(3-2*progress)
            if phase=='place':
                target_transform=np.array(UsdGeom.XformCache().GetLocalToWorldTransform(target_root)).T
                bottom=(target_points@target_transform[:3,:3].T+target_transform[:3,3])[:,2].min()
                if place_z is None:place_z=grasp_z+a.lift_distance
                if design:
                    measured_tcp_z=float((pose[:3]+rotation@offset)[2])
                    place_z,table_contact=feedback_placement_target(bottom,.9940513388652052,place_z,measured_tcp_z,contact_events,.002 if a.pilot_timing else .001)
                else:
                    place_z-=min(max(bottom-0.99455,0)*0.15,0.002 if a.pilot_timing else 0.001)
                    table_contact=any(e['point_count']>0 and any(actor.startswith('/World/PackingTable/') for actor in e['actors']) for e in contact_events)
                z=place_z
                support_frames=support_frames+1 if abs(bottom-0.99405)<0.003 and table_contact else 0
            desired=np.array([a.target_x+a.grasp_offset_x,a.target_y+a.grasp_offset_y,z])
            if phase in ('approach','descend'):
                weight=1 if phase=='approach' else 1-min((i-phase_start)/descend_frames,1)
                desired[:2]+=weight*np.array([a.approach_offset_x,a.approach_offset_y])
                if phase=='descend' and a.staged_descent:
                    desired=staged_grasp_target([a.target_x+a.grasp_offset_x,a.target_y+a.grasp_offset_y,grasp_z],
                        [a.approach_offset_x,a.approach_offset_y],approach_z-grasp_z,(i-phase_start)/descend_frames)
            carry_progress=0
            if phase=='carry':
                progress=min((i-phase_start)/(45 if a.pilot_timing else 120),1)
                carry_progress=progress*progress*(3-2*progress)
            elif a.carry_probe and phase in ('place','release','retreat'):
                carry_progress=1
            desired[:2]+=carry_progress*np.array([a.carry_x,a.carry_y])
            if design and phase in ('carry','place','release','retreat'):
                desired[:2]-=carry_progress*np.array([a.carry_x,a.carry_y])
                xy,carry_progress=displacement((i-phase_start)/params['travel_frames'] if phase=='carry' else 1,design)
                desired[:2]+=xy
            if phase=='retreat':
                progress=min((i-phase_start)/45,1)
                desired[:2]+=progress*progress*(3-2*progress)*np.array([a.retreat_x,a.retreat_y])
            if a.occlusion_probe:
                phase='noncontact_preroll' if i<a.occlusion_preroll else 'noncontact_sweep'
                progress=max(0,i-a.occlusion_preroll-a.occlusion_lead_frames)/a.occlusion_cycle_frames
                ramp=np.clip((progress-.125)/.25,0,1) if progress<.5 else 1-np.clip((progress-.625)/.25,0,1)
                coverage=ramp*ramp*(3-2*ramp)
                if design:coverage=sweep_coverage(progress,design)
                desired=np.array([a.occlusion_centre_x+a.occlusion_amplitude*(1-coverage),a.occlusion_y+a.occlusion_sweep_y*(1-coverage),a.occlusion_z+a.occlusion_clearance_rise*(1-coverage)])
            pitch_progress=carry_progress
            if a.place_return_pitch:
                if phase=='place':
                    progress=min((i-phase_start)/45,1)
                    pitch_progress=1-progress*progress*(3-2*progress)
                elif phase in ('release','retreat'):pitch_progress=0
            rdes=(Rotation.from_euler('z',a.grasp_yaw+carry_progress*a.carry_yaw,degrees=True)*Rotation.from_euler('x',90+pitch_progress*a.carry_pitch,degrees=True)).as_matrix()
            rotated=rotation@offset
            if design:
                controller_diagnostic={'phase_before_step':phase,'target_world_m':desired.tolist(),
                    'measured_control_point_before_step_m':(pose[:3]+rotated).tolist(),
                    'object_bottom_before_step_m':float(bottom) if phase=='place' else None,
                    'note':'Controller observations precede this frame physics step; these are privileged diagnostics, not inference inputs.'}
            error=np.r_[desired-(pose[:3]+rotated),Rotation.from_matrix(rdes@rotation.T).as_rotvec()]
            converged=converged+1 if np.linalg.norm(error[:3])<0.005 and np.linalg.norm(error[3:])<0.06 else 0
            if phase=='approach' and converged>=15:
                phase='descend';phase_start=i;converged=0
            elif phase=='descend' and i-phase_start>=descend_frames and converged>=15:
                phase='close';phase_start=i;converged=0
            elif phase=='close' and i-phase_start>=close_frames:
                phase='lift';phase_start=i;converged=0
            if phase=='close' and regrasp_state=='first' and first_grasp_bottom is None:
                regrasp_start_transform,first_grasp_bottom=object_pose_now()
            if regrasp_state=='first' and phase=='lift' and i-phase_start>=lift_frames:
                rise=object_pose_now()[1]-first_grasp_bottom
                regrasp_events.append({'frame':i,'event':'first_lift_checked','object_rise_m':rise,'failed':rise<a.regrasp_lift_check_m})
                if rise<a.regrasp_lift_check_m:
                    phase='reopen';phase_start=i;converged=0;regrasp_state='reopening'
                else:regrasp_state='first_held'
            elif phase=='reopen' and i-phase_start>=a.reopen_frames and converged>=10:
                transform,_=object_pose_now()
                # Re-aim at the measured object: position, and yaw change for the box/marker/banana grasp.
                start_transform=regrasp_start_transform
                yaw_change=np.degrees(np.arctan2(transform[1,0],transform[0,0])-np.arctan2(start_transform[1,0],start_transform[0,0]))
                yaw_change=(yaw_change+90)%180-90  # two-finger grasp is symmetric under a half turn
                a.target_x+=float(transform[0,3]-start_transform[0,3]);a.target_y+=float(transform[1,3]-start_transform[1,3])
                a.grasp_yaw+=float(yaw_change)
                regrasp_events.append({'frame':i,'event':'regrasp_aim','target_xy_m':[a.target_x,a.target_y],'grasp_yaw_deg':a.grasp_yaw,'yaw_change_deg':float(yaw_change)})
                phase='approach';phase_start=i;converged=0;regrasp_state='second'
            if a.carry_probe and phase=='lift' and i-phase_start>=lift_frames:
                phase='carry';phase_start=i;carry_start=i
            elif a.place_probe and ((phase=='lift' and not a.carry_probe and i-phase_start>=lift_frames) or (phase=='carry' and i-phase_start>=carry_frames)):
                phase='place';phase_start=i
            elif phase=='place' and support_frames>=(10 if a.pilot_timing else 30) and (not a.place_return_pitch or i-phase_start>=60):
                phase='release';phase_start=i
            elif phase=='release' and i-phase_start>=release_frames:
                phase='retreat';phase_start=i
            jac=articulation.get_jacobians().cpu().numpy()[0,idx-1,:,:6].copy()
            skew=np.array([[0,-rotated[2],rotated[1]],[rotated[2],0,-rotated[0]],[-rotated[1],rotated[0],0]])
            if design:
                com=articulation.get_coms().cpu().numpy()[0,idx]
                jac=point_jacobian(jac,rotation,com[:3],offset)
            else:jac[:3]-=skew@jac[3:]
            if controller_diagnostic is not None:
                controller_diagnostic.update(jacobian_world=jac.tolist(),joint_positions_before_step=q.tolist(),
                    requested_orientation_world=rdes.tolist(),body_pose_before_step=pose.tolist(),
                    body_com_local=com.tolist(),control_offset_local=offset.tolist(),
                    controlled_link_path='/World/Robot/OMY/link6',active_joint_names=names)
            delta=a.ik_gain*(jac.T@np.linalg.solve(jac@jac.T+0.01*np.eye(6),error))
            command=np.clip(q[:6]+np.clip(delta,-0.025,0.025),articulation.get_dof_limits().cpu().numpy()[0,:6,0],articulation.get_dof_limits().cpu().numpy()[0,:6,1])
            commands=np.rad2deg(command).tolist()
        for name, value in zip(names,commands):
            UsdPhysics.DriveAPI(joints[name],'angular').GetTargetPositionAttr().Set(float(value))
        if a.probe_gripper or a.grasp_probe or a.occlusion_probe:
            finger_drive=UsdPhysics.DriveAPI.Apply(joints['rh_r1_joint'],'angular')
            finger_drive.CreateStiffnessAttr(100)
            finger_drive.CreateDampingAttr(4)
            grip_torque=a.gripper_max_torque
            # Weak only while the first attempt closes and lifts; full torque keeps the open gripper in shape.
            if regrasp_state=='first' and phase in ('close','lift'):grip_torque=a.regrasp_first_torque
            weak_active=carry_start is not None and a.held_weak_start>=0 and a.held_weak_start<=i-carry_start<a.held_weak_start+a.held_weak_frames
            if weak_active:grip_torque=a.held_weak_torque
            finger_drive.CreateMaxForceAttr(grip_torque)
            closure=a.occlusion_gripper_close*min(i/60,1) if a.occlusion_probe else a.gripper_close*((min((i-phase_start)/close_ramp,1) if phase=='close' else int(phase in ('lift','carry','place'))) if a.grasp_probe else s)
            if a.grasp_probe and phase in ('release','retreat'):
                progress=1 if phase=='retreat' or a.release_ramp_frames<=0 else min((i-phase_start)/a.release_ramp_frames,1)
                weight=progress*progress*(3-2*progress)
                closure=a.gripper_close+(a.release_open_angle-a.gripper_close)*weight
            finger_drive.CreateTargetPositionAttr(float(closure*180/np.pi))
        applied_force_world_n=[0.,0.,0.]
        held_force_active=carry_start is not None and a.held_force_start>=0 and a.held_force_start<=i-carry_start<a.held_force_start+a.held_force_frames
        if held_force_active:
            import torch
            state=target_view.get_transforms()
            applied_force_world_n=list(a.held_force_world_n)
            force=torch.tensor([applied_force_world_n],dtype=torch.float32,device=state.device)
            position=state[:,:3]+torch.tensor([a.held_force_offset_m],dtype=torch.float32,device=state.device)
            indices=torch.zeros(1,dtype=torch.int32,device=state.device)
            target_view.apply_forces_and_torques_at_position(force,None,position,indices,True)
        if any(a.disturbance_force_world_n) and a.disturbance_start_frame <= i < a.disturbance_start_frame+a.disturbance_frames:
            import torch
            applied_force_world_n=list(a.disturbance_force_world_n)
            state=target_view.get_transforms()
            force=torch.tensor([applied_force_world_n],dtype=torch.float32,device=state.device)
            indices=torch.zeros(1,dtype=torch.int32,device=state.device)
            target_view.apply_forces(force,indices,is_global=True)
        contact_events.clear()
        self_contact_events.clear()
        if a.synchronized_capture:
            previous_time=records[-1]['physics_time_s'] if records else None
            render_time_s,physics_time_s=step_and_check(rep,reference_time,SimulationManager,previous_time)
        else:
            rep.orchestrator.step(delta_time=1/30,rt_subframes=1,pause_timeline=False,wait_for_render=True)
            render_clock=reference_time.get_data()
            render_time_s=render_clock['referenceTimeNumerator']/render_clock['referenceTimeDenominator']
        if articulation is None:
            import omni.physics.tensors as tensors
            simulation_view=tensors.create_simulation_view('torch', stage_id=omni.usd.get_context().get_stage_id())
            simulation_view.set_subspace_roots('/')
            articulation=simulation_view.create_articulation_view('/World/Robot/OMY')
            contact_view=simulation_view.create_rigid_contact_view(contact_bodies,filter_patterns=[['/World/Target'] for _ in contact_bodies],max_contact_data_count=256)
            if a.settle_target or a.grasp_probe or a.occlusion_probe:
                target_view=simulation_view.create_rigid_body_view('/World/Target')
                physics_metadata['computed_mass_kg']=target_view.get_masses().cpu().tolist()
                physics_metadata['computed_body_com_xyz_quat_xyzw']=target_view.get_coms().cpu().tolist()
                physics_metadata['computed_body_inertia_kg_m2']=target_view.get_inertias().cpu().tolist()
            physics_metadata['effective_dof_limits_rad']=articulation.get_dof_limits().cpu().tolist()
            if design:
                physics_metadata['effective_dof_stiffnesses']=articulation.get_dof_stiffnesses().cpu().tolist()
                physics_metadata['effective_dof_dampings']=articulation.get_dof_dampings().cpu().tolist()
            if articulation.count != 1:
                raise RuntimeError('Expected exactly one OMY articulation')
        pixels=rgb.get_data(do_array_copy=True)
        if pixels.size==0: raise RuntimeError('Empty image')
        if a.export_observations:
            stem=f'{i:06d}.png'
            Image.fromarray(pixels[:,:,:3]).save(a.output/'rgb'/stem,compress_level=1)
            d=depth.get_data(do_array_copy=True).reshape(480,640)
            valid=np.isfinite(d)&(d>0)&(d<65.535)
            mm=np.zeros(d.shape,dtype=np.uint16);mm[valid]=np.rint(d[valid]*1000).astype(np.uint16)
            Image.fromarray(mm).save(a.output/'depth'/stem,compress_level=1)
            seg=segmentation.get_data(do_array_copy=True);ids=[int(k) for k,v in seg['info']['idToLabels'].items() if v.get('class')=='target_object']
            mask=np.isin(seg['data'].reshape(480,640),ids).astype(np.uint8)*255
            Image.fromarray(mask).save(a.output/'masks'/stem,compress_level=1)
        elif not a.no_gif:
            images.append(Image.fromarray(pixels[:,:,:3].copy()))
        cache=UsdGeom.XformCache(Usd.TimeCode.Default())
        link=stage.GetPrimAtPath('/World/Robot/OMY/link6')
        records.append({'frame':i,'phase':phase,'release_lift_start':release_lift_start,'timeline_s':timeline.get_current_time(),'command_degrees':commands,'measured_joint_positions':articulation.get_dof_positions().cpu().tolist(),'measured_joint_velocities':articulation.get_dof_velocities().cpu().tolist(),'link6_usd_world':np.array(cache.GetLocalToWorldTransform(link)).T.tolist(),'gripper_max_torque_Nm':grip_torque,'held_force_world_N':applied_force_world_n if held_force_active else [0.,0.,0.],'regrasp_state':regrasp_state})
        records[-1]['validation_external_force_world_N']=applied_force_world_n
        if controller_diagnostic is not None:records[-1]['controller_diagnostic']=controller_diagnostic
        if design:
            records[-1]['measured_drive_position_targets_rad']=articulation.get_dof_position_targets().cpu().tolist()
            records[-1]['measured_projected_joint_forces_Nm']=articulation.get_dof_projected_joint_forces().cpu().tolist()
        records[-1]['render_time_s']=render_time_s
        if a.synchronized_capture:records[-1]['physics_time_s']=physics_time_s
        records[-1]['validation_contact_normal_forces_N']=contact_view.get_normal_contact_force_matrix(1/120).cpu().tolist()
        records[-1]['validation_contact_events']=list(contact_events)
        records[-1]['validation_self_contact_events']=list(self_contact_events)
        records[-1]['T_world_robot_base']=np.array(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/Robot/OMY/world'))).T.tolist()
        records[-1]['T_world_camera']=(np.array(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/sensor'))).T@np.diag([1,-1,-1,1])).tolist()
        records[-1]['T_world_effector']=np.array(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/Robot/OMY/link6/end_effector_flange_link/end_effector_link'))).T.tolist()
        records[-1]['T_world_robot_links']={path.rsplit('/',1)[-1]:np.array(cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))).T.tolist() for path in contact_bodies}
        records[-1]['target_usd_world']=np.array(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/Target'))).T.tolist()
        if i%30==0:
            progress={'frame':i,'phase':phase,'wall_seconds':time.monotonic()-capture_wall_start}
            if controller_diagnostic is not None:
                progress['position_error_m']=float(np.linalg.norm(np.asarray(controller_diagnostic['target_world_m'])-controller_diagnostic['measured_control_point_before_step_m']))
                progress['controller']=controller_diagnostic
                progress['measured_drive_position_targets_rad']=records[-1]['measured_drive_position_targets_rad']
                progress['measured_joint_positions']=records[-1]['measured_joint_positions']
                progress['measured_projected_joint_forces_Nm']=records[-1]['measured_projected_joint_forces_Nm']
            (a.output/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
        if i in (0,a.frames//2,a.frames-1): cv2.imwrite(str(a.output/f'frame_{i:04d}.png'),cv2.cvtColor(pixels[:,:,:3],cv2.COLOR_RGB2BGR))
        if a.stop_after_retreat and phase=='retreat' and i-phase_start>=a.retreat_tail_frames:
            cv2.imwrite(str(a.output/f'frame_{i:04d}.png'),cv2.cvtColor(pixels[:,:,:3],cv2.COLOR_RGB2BGR))
            break
    if images:
        images[0].save(a.output/'motion.gif',save_all=True,append_images=images[1:],duration=33,loop=0)
    if a.export_observations:
        with (a.output/'frames.jsonl').open('w') as stream:
            for row in records:
                stream.write(json.dumps(row)+'\n')
    (a.output/'capture_provenance.json').write_text(json.dumps({'generator_sha256':generator_sha256,'wall_seconds_including_startup':time.monotonic()-capture_wall_start,'frames':len(records),'physics_state_directly_set_during_episode':False,'attachment_used':False,'failed_grasp':{'held_weak':{'start_carry_frame':a.held_weak_start,'frames':a.held_weak_frames,'torque_Nm':a.held_weak_torque},'held_force':{'force_world_N':a.held_force_world_n,'offset_world_m':a.held_force_offset_m,'start_carry_frame':a.held_force_start,'frames':a.held_force_frames},'regrasp':{'first_torque_Nm':a.regrasp_first_torque,'lift_check_m':a.regrasp_lift_check_m,'events':regrasp_events},'carry_start_frame':carry_start,'mechanism':'Gripper drive torque limit and PhysX forces at a point; no pose or velocity teleportation'},'external_disturbance':{'mechanism':'PhysX world-frame force at body transform; no pose or velocity teleportation','requested_force_world_N':a.disturbance_force_world_n,'start_frame':a.disturbance_start_frame,'frames':a.disturbance_frames},'controller_timing_frames':{'descend':descend_frames,'close':close_frames,'close_ramp':close_ramp,'lift':lift_frames,'carry':carry_frames,'release':release_frames,'retreat':91}},indent=2))
    timeline.stop()
    (a.output/'diagnostics.json').write_text(json.dumps({'arguments':{k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},'physics_metadata':physics_metadata,'render_settings':render_settings,'protocol':'joint_drive_motion_debug_only','validated_task_a':False,'gripper_probe':a.probe_gripper,'target_settling_probe':a.settle_target,'upright_target':a.upright_target,'target_override':a.target_usd,'upright_axis':a.upright_axis,'occlusion_probe':a.occlusion_probe,'contact_body_order':contact_bodies,'joint_names':list(articulation.shared_metatype.dof_names),'frames':records},indent=2))
    print('MOTION_PREVIEW_COMPLETE',flush=True)
except Exception:
    traceback.print_exc()
    (a.output/'error.txt').write_text(traceback.format_exc())
    if 'records' in locals():
        (a.output/'failed_diagnostics.json').write_text(json.dumps({
            'status':'failed_partial_capture','error':traceback.format_exc(),
            'arguments':{k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
            'frames':records},indent=2))
    raise
finally:
    app.close(exit_code=1 if sys.exc_info()[0] is not None else 0)
