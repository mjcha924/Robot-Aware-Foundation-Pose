"""SG2 Rev.1 head-camera (left ZED optical frame) RGB-D capture with a fixed base and a fixed box.

Modes
  main:   static -> head_only (yaw out and back) -> arm_only (right hand sweeps in front of the box,
          no contact) -> reappear (hand holds clear of the box). Gripper stays open.
  finger: static -> finger_close -> finger_open with the hand in view; head and arm held still.

Joint drives only (no pose, velocity or attachment setting during recorded frames). The robot and
box state are written as measured simulator values; joint drive targets are written separately as
commands. Frames before `static` (phase `preroll`) bring the arm and head to their start pose and
are not part of the delivered clip.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO/'src'), str(REPO/'scripts')]
from data_generation.gpu import acquire_gpu_lock
from data_generation.capture import SYNC_APP_ARGS, step_and_check
from data_generation import sg2

SEGMENTS = {'main': [('static', 45), ('head_only', 120), ('arm_only', 150), ('reappear', 75)],
            'finger': [('static', 30), ('finger_close', 60), ('finger_hold', 30), ('finger_open', 60)]}


def smooth(t):
    t = min(max(float(t), 0.), 1.)
    return t*t*(3-2*t)


# ZED Mini minimum depth is 0.1 m. A 0.02 m near plane rendered the inside of the camera's own lens
# housing (every depth 20-23 mm in capture_smoke_002).
NEAR_CLIP_M = .1
HIDDEN_MARKER_LINKS = ('end_effector_l_link', 'end_effector_r_link')
# Joint-space unfold before IK (right arm joints 1-7). The arm starts hanging under the shoulder, 0.68 m below
# the tabletop; reaching straight forward jammed the hand against the table front (capture_smoke_002).
# Abduct first (hand rises out to the robot's right, behind the table edge), fold the elbow and wrist, then IK
# adducts to the sweep start. Checked with the tree FK: every right-arm link origin and the control point stay
# >= 84 mm above the tabletop once past the table edge (y > -0.47).
UNFOLD_WAYPOINTS = [[0., -1.57, 0., 0., 0., 0., 0.], [0., -1.57, 0., -2.68, 0., 0., 0.],
                    [-.34, -1.57, .05, -2.68, -1.18, -.06, -1.82]]
UNFOLD_FRAMES = 60

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--asset', type=Path, required=True, help='Imported SG2 top-level .usda')
    p.add_argument('--asset-record', type=Path, required=True)
    p.add_argument('--scene', type=Path, default=REPO/'outputs/omy_workstation_preview_007/workstation.usda')
    p.add_argument('--model', type=Path, default=REPO/'outputs/omy_target_model_001')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--mode', choices=sorted(SEGMENTS), default='main')
    p.add_argument('--base-xy', type=float, nargs=2, default=[-.35, -.705])
    p.add_argument('--base-yaw-deg', type=float, default=90.)
    p.add_argument('--box-xy', type=float, nargs=2, default=[-.22, -.17], help='Right of the robot midline: the right shoulder cannot adduct (arm_r_joint2 <= 0)')
    p.add_argument('--box-yaw-deg', type=float, default=20.)
    p.add_argument('--lift', type=float, default=-.30, help='lift_joint position (m); range [-0.5, 0]')
    p.add_argument('--head-pitch', type=float, default=.50, help='head_joint1 (rad, positive looks down)')
    p.add_argument('--head-yaw-amplitude', type=float, default=-.22, help='head_joint2 excursion in head_only (rad); negative turns right, toward the box')
    p.add_argument('--reappear-rise', type=float, default=.15, help='Hand rise (m) during reappear')
    p.add_argument('--sweep-lateral', type=float, nargs=2, default=[.20, -.10], help='hand start/end offset across the view ray (m, + = robot right)')
    p.add_argument('--sweep-standoff', type=float, default=.13, help='hand distance in front of the box along the view ray (m)')
    p.add_argument('--sweep-height', type=float, default=.04, help='hand height above the box centre (m)')
    p.add_argument('--finger-close', type=float, default=.9, help='gripper_r_joint1 target when closed (rad)')
    p.add_argument('--fx', type=float, default=400., help='Simulation intrinsic; not a measured ZED Mini calibration')
    p.add_argument('--resolution', type=int, nargs=2, default=[640, 480])
    p.add_argument('--preroll-max', type=int, default=600)
    p.add_argument('--ik-iterations', type=int, default=20)
    p.add_argument('--orientation-weight', type=float, default=.05)
    p.add_argument('--max-slew', type=float, default=.03, help='Arm drive target change per frame (rad)')
    p.add_argument('--seed', type=int, default=20261208)
    a = p.parse_args()
    width, height = a.resolution
    gpu_lock = acquire_gpu_lock(REPO)
    a.output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(__file__, a.output/'generator_snapshot.py')
    sources = ['scripts/sg2/capture_sg2_head.py', 'src/data_generation/sg2.py', 'scripts/robot_kinematics.py',
               'scripts/robot_usd_inventory.py', 'src/data_generation/capture.py', 'src/data_generation/control.py']
    source_hashes = {name: hashlib.sha256((REPO/name).read_bytes()).hexdigest() for name in sources}
    from isaacsim import SimulationApp
    app = SimulationApp({'headless': True, 'renderer': 'RaytracedLighting', 'extra_args': SYNC_APP_ARGS})
    try:
        import carb
        import numpy as np
        from scipy.spatial.transform import Rotation
        from PIL import Image
        from pxr import Usd, UsdGeom, UsdPhysics, PhysxSchema, Gf, PhysicsSchemaTools, Sdf
        import omni.usd
        import omni.timeline
        import omni.replicator.core as rep
        import omni.physics.tensors as tensors
        from omni.physx import get_physx_simulation_interface
        from isaacsim.core.simulation_manager import SimulationManager
        from robot_usd_inventory import inventory_from_stage
        from robot_kinematics import KinematicTree
        carb.settings.get_settings().set_bool('/rtx/post/histogram/enabled', False)
        rep.orchestrator.set_capture_on_play(False); rep.set_global_seed(a.seed)
        context = omni.usd.get_context(); context.open_stage(str(a.scene.resolve())); stage = context.get_stage()
        stage.GetPrimAtPath('/World/Robot/OMY').SetActive(False)
        # /World/Robot carries the OMY table-top mount offset; the SG2 stands on the floor.
        UsdGeom.Xformable(stage.GetPrimAtPath('/World/Robot')).ClearXformOpOrder()
        robot_path = '/World/Robot/SG2'
        robot = UsdGeom.Xform.Define(stage, robot_path)
        robot.GetPrim().GetReferences().AddReference(str(a.asset.resolve()))
        robot.GetPrim().GetVariantSet('Physics').SetVariantSelection('physx')
        robot.ClearXformOpOrder()
        robot.AddTranslateOp().Set(Gf.Vec3d(*a.base_xy, 0.)); robot.AddRotateZOp().Set(a.base_yaw_deg)
        while True:  # traversable visuals for export and semantics
            instances = [x for x in Usd.PrimRange(robot.GetPrim()) if x.IsInstance()]
            if not instances:
                break
            for x in instances:
                x.SetInstanceable(False)
        geometry = robot_path+'/Geometry'
        # The official URDF gives end_effector_{l,r}_link a 1 cm red debug box (no collision, no mass). It is not
        # on the real robot, so hide those visuals from the render; physics and kinematics are unchanged.
        hidden_markers = []
        for x in Usd.PrimRange(robot.GetPrim()):
            if x.GetName() in HIDDEN_MARKER_LINKS:
                for y in Usd.PrimRange(x):
                    if y.IsA(UsdGeom.Gprim) and UsdGeom.Imageable(y).ComputePurpose() not in (UsdGeom.Tokens.guide, UsdGeom.Tokens.proxy):
                        UsdGeom.Imageable(y).MakeInvisible(); hidden_markers.append(str(y.GetPath()))
        if len({m.split('/end_effector_')[1].split('/')[0] for m in hidden_markers}) != len(HIDDEN_MARKER_LINKS):
            raise RuntimeError(f'Expected one debug marker visual per end-effector link, found {hidden_markers}')
        physics = UsdPhysics.Scene.Define(stage, '/World/Physics')
        physics.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); physics.CreateGravityMagnitudeAttr(9.81)
        PhysxSchema.PhysxSceneAPI.Apply(physics.GetPrim()).CreateTimeStepsPerSecondAttr(120)
        rigid = {str(x.GetPath()) for x in Usd.PrimRange(robot.GetPrim()) if x.HasAPI(UsdPhysics.RigidBodyAPI)}
        for x in Usd.PrimRange(robot.GetPrim()):
            if x.HasAPI(UsdPhysics.ArticulationRootAPI):
                api = PhysxSchema.PhysxArticulationAPI.Apply(x)
                api.CreateSolverPositionIterationCountAttr(32); api.CreateSolverVelocityIterationCountAttr(4)
                api.CreateEnabledSelfCollisionsAttr(False)
            if str(x.GetPath()) in rigid:  # stands in for the real robot's gravity compensation
                PhysxSchema.PhysxRigidBodyAPI.Apply(x).CreateDisableGravityAttr(True)
                PhysxSchema.PhysxContactReportAPI.Apply(x).CreateThresholdAttr(0)
        joints = {x.GetName(): x for x in Usd.PrimRange(robot.GetPrim()) if x.IsA(UsdPhysics.Joint)}
        gains = {}

        def drive(name, kind, stiffness, damping, max_force, target):
            api = UsdPhysics.DriveAPI.Apply(joints[name], kind)
            scale = np.pi/180 if kind == 'angular' else 1.  # USD angular gains are per degree
            api.CreateStiffnessAttr(stiffness*scale); api.CreateDampingAttr(damping*scale); api.CreateMaxForceAttr(max_force)
            api.CreateTargetPositionAttr(float(np.rad2deg(target)) if kind == 'angular' else float(target))
            gains[name] = {'stiffness': stiffness, 'damping': damping, 'max_force': max_force,
                           'units': 'N m/rad, N m s/rad, N m' if kind == 'angular' else 'N/m, N s/m, N'}
        for i in range(1, 8):
            for side in 'lr':
                drive(f'arm_{side}_joint{i}', 'angular', 4000. if i < 7 else 800., 80. if i < 7 else 16., 500., 0.)
        for name in sg2.HEAD_JOINTS:
            drive(name, 'angular', 600., 12., 200., 0.)
        drive(sg2.LIFT_JOINT, 'linear', 2e5, 4e3, 1e6, 0.)
        for side in 'lr':
            drive(f'gripper_{side}_joint1', 'angular', 100., 4., 30., 0.)
        for name in ('left_wheel_steer', 'right_wheel_steer', 'rear_wheel_steer'):
            drive(name, 'angular', 1e4, 100., 1e5, 0.)
        for name in ('left_wheel_drive', 'right_wheel_drive', 'rear_wheel_drive'):
            drive(name, 'angular', 1e4, 100., 1e5, 0.)
        # Imported mimic coupling is authored for Newton only; express the URDF mimic for PhysX.
        mimic_contract = {}
        for side in 'lr':
            for k in (2, 3, 4):
                name, ref = f'gripper_{side}_joint{k}', f'gripper_{side}_joint1'
                api = PhysxSchema.PhysxMimicJointAPI.Apply(joints[name], UsdPhysics.Tokens.rotX)
                api.CreateReferenceJointRel().SetTargets([joints[ref].GetPath()])
                api.CreateReferenceJointAxisAttr(UsdPhysics.Tokens.rotX)
                api.CreateGearingAttr(-1.); api.CreateOffsetAttr(0.)  # q + gearing*q_ref + offset = 0, URDF multiplier 1
                mimic_contract[name] = {'reference': ref, 'gearing': -1., 'offset': 0., 'urdf_multiplier': 1.}
        # Fixed box on the table: a kinematic rigid body, so it reports contacts but cannot move.
        table = .9940513388652052
        target = stage.GetPrimAtPath('/World/Target'); xf = UsdGeom.Xformable(target)
        xf.ClearXformOpOrder(); translate = xf.AddTranslateOp(); translate.Set(Gf.Vec3d(*a.box_xy, 1.10))
        xf.AddRotateZOp().Set(a.box_yaw_deg); xf.AddRotateYOp().Set(90)
        vertices = np.array([[float(x) for x in line.split()[1:4]] for line in (a.model/'object.obj').read_text().splitlines() if line.startswith('v ')])

        def world(path):
            return np.asarray(UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath(path))).T

        def bottom(t):
            return float((vertices@t[:3, :3].T+t[:3, 3])[:, 2].min())
        translate.Set(Gf.Vec3d(*a.box_xy, 1.10+table+.0005-bottom(world('/World/Target'))))
        body = UsdPhysics.RigidBodyAPI.Apply(target); body.CreateRigidBodyEnabledAttr(True); body.CreateKinematicEnabledAttr(True)
        PhysxSchema.PhysxContactReportAPI.Apply(target).CreateThresholdAttr(0)
        for x in Usd.PrimRange(target):
            if x.IsA(UsdGeom.Mesh):
                UsdPhysics.CollisionAPI.Apply(x).CreateCollisionEnabledAttr(True)
                UsdPhysics.MeshCollisionAPI.Apply(x).CreateApproximationAttr('convexHull')
        contact_events = []

        def on_contact(headers, data):
            for h in headers:
                actors = [str(PhysicsSchemaTools.intToSdfPath(v)) for v in (h.actor0, h.actor1)]
                if '/World/Target' not in actors:
                    continue
                points = data[h.contact_data_offset:h.contact_data_offset+h.num_contact_data]
                contact_events.append({'actors': actors, 'type': str(h.type), 'point_count': h.num_contact_data,
                                       'minimum_separation_m': float(min((v.separation for v in points), default=0))})
        subscription = get_physx_simulation_interface().subscribe_contact_report_events(on_contact)
        # Inventory for the shared tree FK (adapter: world attachment removed, massless parents folded).
        raw_inventory = inventory_from_stage(stage, robot_path, geometry+'/'+sg2.BASE_LINK)  # keeps root_joint (parent = robot Xform)
        xform_paths = {j['relationships']['physics:body0'][0] for j in raw_inventory['joints']}
        cache = UsdGeom.XformCache()
        xform_world = {path: np.asarray(cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))).T
                       for path in xform_paths | rigid}
        inventory = sg2.sg2_inventory(raw_inventory, rigid, xform_world, robot_path)
        (a.output/'joint_inventory.json').write_text(json.dumps(inventory, indent=2))
        right_links = sg2.right_subtree(rigid)
        # Virtual camera on the imported left ZED optical frame (OpenCV axes -> USD camera axes).
        optical_path = next(str(x.GetPath()) for x in Usd.PrimRange(robot.GetPrim()) if x.GetName() == sg2.OPTICAL_FRAME)
        camera_path = optical_path+'/IsaacCamera'
        camera = UsdGeom.Camera.Define(stage, camera_path)
        camera.AddTransformOp().Set(Gf.Matrix4d(sg2.T_USD_CAMERA_OPTICAL.T.tolist()))  # diag: its own inverse
        aperture = 20.955; focal = a.fx*aperture/width
        camera.CreateHorizontalApertureAttr(aperture); camera.CreateVerticalApertureAttr(aperture*height/width)
        camera.CreateFocalLengthAttr(focal); camera.CreateClippingRangeAttr(Gf.Vec2f(NEAR_CLIP_M, 20.))
        camera.CreateProjectionAttr('perspective')
        K = [[width*focal/aperture, 0, width/2], [0, width*focal/aperture, height/2], [0, 0, 1]]
        head2 = next(p for p in rigid if p.endswith('/head_link2'))
        static_optical = np.linalg.inv(world(head2))@world(optical_path)
        camera_record = {'K': K, 'resolution': [width, height], 'K_source': 'Isaac Sim camera settings (pinhole, square pixels, principal point at image centre); not a measured ZED Mini calibration',
                         'horizontal_aperture_mm': aperture, 'focal_length_mm': focal, 'clipping_range_m': [NEAR_CLIP_M, 20.],
                         'camera_prim': camera_path, 'optical_frame_prim': optical_path,
                         'T_usd_camera_optical': sg2.T_USD_CAMERA_OPTICAL.tolist(),
                         'T_world_camera_convention': 'optical (OpenCV: x right, y down, z forward) -> world; p_world = T_world_camera @ p_camera',
                         'head_link2_to_optical_imported': static_optical.tolist(),
                         'head_link2_to_optical_urdf': sg2.T_HEAD2_OPTICAL_URDF.tolist(),
                         'imported_vs_urdf_translation_m': float(np.linalg.norm(static_optical[:3, 3]-sg2.T_HEAD2_OPTICAL_URDF[:3, 3])),
                         'imported_vs_urdf_rotation_deg': float(np.rad2deg(Rotation.from_matrix(static_optical[:3, :3]@sg2.T_HEAD2_OPTICAL_URDF[:3, :3].T).magnitude())),
                         'depth': 'distance_to_image_plane (optical-axis z), metres; packaged as uint16 millimetres, 0 = invalid'}
        (a.output/'camera.json').write_text(json.dumps(camera_record, indent=2))
        rep.modify.semantics([('class', 'target_object')], input_prims=['/World/Target'], mode='replace')
        right_root = next(p for p in rigid if p.endswith('/'+sg2.RIGHT_SUBTREE_ROOT))
        rep.modify.semantics([('class', 'sg2_right_arm_hand')], input_prims=[right_root], mode='replace')
        product = rep.create.render_product(camera_path, (width, height))
        annotators = {n: rep.AnnotatorRegistry.get_annotator(n) for n in ['rgb', 'distance_to_image_plane', 'semantic_segmentation', 'ReferenceTime']}
        for ann in annotators.values():
            ann.attach(product)
        for folder in ['rgb', 'depth', 'masks', 'right_arm_masks']:
            (a.output/folder).mkdir()
        stream = (a.output/'frames.jsonl').open('x')
        stage.GetRootLayer().Export(str((a.output/'capture_scene.usda').resolve()))
        timeline = omni.timeline.get_timeline_interface(); timeline.play()
        for _ in range(8):
            app.update()
        view = None; clock = None; records = []
        segments = SEGMENTS[a.mode]; plan = []
        for name, length in segments:
            plan += [name]*length
        phase = 'preroll'; preroll_frames = 0; converged = 0; clip_index = -1
        control_offset = np.array([0., 0., .10])  # between the fingertips, gripper base frame
        sweep = None; held_orientation = None; head_targets = [a.head_pitch, 0.]; arm_hold = None
        frame = 0
        while True:
            if view is not None:
                q = view.get_dof_positions().cpu().numpy()[0]
                point, R = control_pose(q)
                eye = world(camera_path)[:3, 3]
                if sweep is None:
                    box = world('/World/Target')[:3, 3]
                    ray = eye-box; ray[2] = 0; ray /= np.linalg.norm(ray)
                    side = np.cross([0, 0, 1.], ray)  # horizontal, perpendicular to the view ray: the robot's right
                    aim = (box-eye)/np.linalg.norm(box-eye)
                    zg = aim; xg = np.cross(zg, [0, 0, 1.]); xg /= np.linalg.norm(xg); yg = np.cross(zg, xg)
                    sweep = dict(box=box, ray=ray, side=side, orientation=np.stack([xg, yg, zg], axis=1))

                def hand_target(lateral):
                    return sweep['box']+a.sweep_standoff*(eye-sweep['box'])/np.linalg.norm(eye-sweep['box']) \
                        + lateral*sweep['side']+np.array([0, 0, a.sweep_height])  # side = world direction of the robot's right
                commanded = {}
                unfolding = phase == 'preroll' and preroll_frames < len(UNFOLD_WAYPOINTS)*UNFOLD_FRAMES
                if unfolding:
                    k, s = divmod(preroll_frames, UNFOLD_FRAMES)
                    start = waypoint_from if k == 0 else np.array(UNFOLD_WAYPOINTS[k-1])
                    arm_hold = start+(np.array(UNFOLD_WAYPOINTS[k])-start)*smooth((s+1)/UNFOLD_FRAMES)
                    desired = None
                elif phase == 'preroll':
                    desired = hand_target(a.sweep_lateral[0] if a.mode == 'main' else 0.)
                    if a.mode == 'finger':
                        desired = desired+np.array([0, 0, .06])
                elif phase == 'arm_only':
                    progress = smooth((clip_index-arm_start)/(segments[2][1]-1))
                    desired = hand_target(a.sweep_lateral[0]+(a.sweep_lateral[1]-a.sweep_lateral[0])*progress)
                elif phase == 'reappear':
                    # Lift the hand off the view ray so the forearm no longer crosses the box, then hold.
                    progress = smooth((clip_index-arm_start-segments[2][1])/45)
                    desired = hand_target(a.sweep_lateral[1])+np.array([0, 0, a.reappear_rise*progress])
                else:
                    desired = None
                if desired is not None:
                    converged = converged+1 if np.linalg.norm(desired-point) < .004 else 0
                    # Kinematic solve on the measured-state tree FK (other joints at their measured values),
                    # from the previous command; the drives then follow a slew-limited target.
                    w = a.orientation_weight; qs = q.copy(); qs[arm_indices] = arm_hold
                    for _ in range(a.ik_iterations):
                        ps, Rs = control_pose(qs)
                        error = np.r_[desired-ps, w*Rotation.from_matrix(sweep['orientation']@Rs.T).as_rotvec()]
                        jac = np.zeros((6, len(arm_indices)))
                        for c, k in enumerate(arm_indices):
                            dq = qs.copy(); dq[k] += 1e-5; p2, R2 = control_pose(dq)
                            jac[:3, c] = (p2-ps)/1e-5; jac[3:, c] = w*Rotation.from_matrix(R2@Rs.T).as_rotvec()/1e-5
                        step = jac.T@np.linalg.solve(jac@jac.T+.01*np.eye(6), error)
                        qs[arm_indices] = np.clip(qs[arm_indices]+np.clip(step, -.02, .02), limits[arm_indices, 0], limits[arm_indices, 1])
                    arm_hold = arm_hold+np.clip(qs[arm_indices]-arm_hold, -a.max_slew, a.max_slew)
                if arm_hold is not None:
                    for name, value in zip(sg2.RIGHT_ARM_JOINTS, arm_hold):
                        UsdPhysics.DriveAPI(joints[name], 'angular').GetTargetPositionAttr().Set(float(np.rad2deg(value)))
                    commanded.update(zip(sg2.RIGHT_ARM_JOINTS, map(float, arm_hold)))
                yaw = 0.
                if phase == 'head_only':
                    u = (clip_index-head_start)/(segments[1][1]-1)
                    yaw = a.head_yaw_amplitude*(smooth(2*u) if u < .5 else 1-smooth(2*u-1))
                head_targets = [a.head_pitch, yaw]
                for name, value in zip(sg2.HEAD_JOINTS, head_targets):
                    UsdPhysics.DriveAPI(joints[name], 'angular').GetTargetPositionAttr().Set(float(np.rad2deg(value)))
                commanded.update(zip(sg2.HEAD_JOINTS, map(float, head_targets)))
                UsdPhysics.DriveAPI(joints[sg2.LIFT_JOINT], 'linear').GetTargetPositionAttr().Set(a.lift)
                commanded[sg2.LIFT_JOINT] = a.lift
                grip = 0.
                if phase == 'finger_close':
                    grip = a.finger_close*smooth((clip_index-finger_start)/(segments[1][1]-1))
                elif phase == 'finger_hold':
                    grip = a.finger_close
                elif phase == 'finger_open':
                    grip = a.finger_close*(1-smooth((clip_index-finger_open_start)/(segments[3][1]-1)))
                UsdPhysics.DriveAPI(joints['gripper_r_joint1'], 'angular').GetTargetPositionAttr().Set(float(np.rad2deg(grip)))
                commanded['gripper_r_joint1'] = grip
            contact_events.clear()
            sensor_time, clock = step_and_check(rep, annotators['ReferenceTime'], SimulationManager, clock)
            if view is None:
                sim = tensors.create_simulation_view('torch', stage_id=context.get_stage_id()); sim.set_subspace_roots('/')
                root = next(str(x.GetPath()) for x in Usd.PrimRange(robot.GetPrim()) if x.HasAPI(UsdPhysics.ArticulationRootAPI))
                view = sim.create_articulation_view(root)
                if view.count != 1:
                    raise ValueError('Expected exactly one SG2 articulation')
                names = list(view.shared_metatype.dof_names); link_names = list(view.shared_metatype.link_names)
                arm_indices = [names.index(n) for n in sg2.RIGHT_ARM_JOINTS]
                hand_index = link_names.index(sg2.RIGHT_HAND_LINK)
                limits = view.get_dof_limits().cpu().numpy()[0]
                arm_hold = view.get_dof_positions().cpu().numpy()[0][arm_indices].copy()
                waypoint_from = arm_hold.copy()
                tree = KinematicTree(inventory, names)
                base_world = world(inventory['base_link'])

                def control_pose(qq):
                    T = tree.evaluate(qq, base_world)[sg2.RIGHT_HAND_LINK]
                    return T[:3, 3]+T[:3, :3]@control_offset, T[:3, :3]
                (a.output/'articulation.json').write_text(json.dumps({'dof_names': names, 'link_names': link_names,
                    'dof_limits': limits.tolist(), 'articulation_root': root}, indent=2))
                commanded = {}
                continue
            q = view.get_dof_positions().cpu().numpy()[0]; dq = view.get_dof_velocities().cpu().numpy()[0]
            if not np.isfinite(q).all() or not np.isfinite(dq).all():
                raise ValueError('Nonfinite measured states')
            base = world(inventory['base_link'])
            actual = {path.rsplit('/', 1)[-1]: world(path) for path in tree.links}
            T_world_camera = world(camera_path)@sg2.T_USD_CAMERA_OPTICAL
            row = {'frame': frame, 'phase': phase, 'clip_index': clip_index if phase != 'preroll' else None,
                   'physics_time_s': clock, 'render_time_s': sensor_time,
                   'measured_joint_positions': q.tolist(), 'measured_joint_velocities': dq.tolist(),
                   'commanded_joint_targets': commanded,
                   'T_world_robot_base': base.tolist(), 'T_world_camera': T_world_camera.tolist(),
                   'T_world_optical_frame_xform': world(optical_path).tolist(),
                   'T_world_effector': (actual[sg2.RIGHT_HAND_LINK]@np.block([[np.eye(3), control_offset[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])).tolist(),
                   'validation_T_world_object_gt': world('/World/Target').tolist(),
                   'validation_T_world_robot_links': {n: v.tolist() for n, v in actual.items()},
                   'validation_contact_events': list(contact_events)}
            records.append(row); stream.write(json.dumps(row)+'\n')
            rgb = annotators['rgb'].get_data(do_array_copy=True)[:, :, :3]
            depth = annotators['distance_to_image_plane'].get_data(do_array_copy=True).reshape(height, width)
            valid = np.isfinite(depth) & (depth > 0) & (depth < 65.535)
            mm = np.zeros(depth.shape, dtype=np.uint16); mm[valid] = np.rint(depth[valid]*1000).astype(np.uint16)
            seg = annotators['semantic_segmentation'].get_data(do_array_copy=True)
            labels = seg['data'].reshape(height, width)
            masks = {c: np.isin(labels, [int(k) for k, v in seg['info']['idToLabels'].items() if v.get('class') == c]).astype(np.uint8)*255
                     for c in ('target_object', 'sg2_right_arm_hand')}
            stem = f'{frame:06d}.png'
            for folder, pixels in [('rgb', rgb), ('depth', mm), ('masks', masks['target_object']), ('right_arm_masks', masks['sg2_right_arm_hand'])]:
                Image.fromarray(pixels).save(a.output/folder/stem, compress_level=1)
            if frame % 60 == 0:
                stream.flush(); print('FRAME', frame, phase, flush=True)
            # Phase transitions
            if phase == 'preroll':
                preroll_frames += 1
                if (converged >= 30 and preroll_frames >= len(UNFOLD_WAYPOINTS)*UNFOLD_FRAMES+60) or preroll_frames >= a.preroll_max:
                    if converged < 30:
                        raise RuntimeError('Hand did not reach its start pose during preroll')
                    phase = plan[0]; clip_index = 0
                    sweep['orientation'] = control_pose(q)[1]  # hold the reached hand orientation from here on
                    head_start = segments[0][1]; arm_start = head_start+segments[1][1]
                    finger_start = segments[0][1]; finger_open_start = finger_start+segments[1][1]+segments[2][1]
                    print('CLIP_START', frame+1, flush=True)
            else:
                clip_index += 1
                if clip_index >= len(plan):
                    break
                phase = plan[clip_index]
            frame += 1
        stream.close()
        start = next(r['frame'] for r in records if r['phase'] != 'preroll')
        boundaries, current = [], None
        for r in records:
            if r['phase'] != current:
                boundaries.append({'phase': r['phase'], 'start_frame': r['frame']}); current = r['phase']
            boundaries[-1]['stop_frame'] = r['frame']+1
        diagnostics = {'arguments': {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()},
                       'joint_names': names, 'clip_start_frame': start, 'segments': boundaries,
                       'right_arm_hand_links': right_links, 'drive_gains': gains, 'mimic': mimic_contract,
                       'physics': {'physics_hz': 120, 'capture_hz': 30, 'robot_gravity_disabled': True,
                                   'robot_self_collisions': False, 'box': 'kinematic rigid body (fixed)',
                                   'base': 'fixed by imported root_joint at the authored base pose'},
                       'camera': camera_record}
        (a.output/'diagnostics.json').write_text(json.dumps(diagnostics, indent=2))
        record = json.loads(a.asset_record.read_text())
        provenance = {'attachment_used': False, 'physics_state_directly_set_during_episode': False,
                      'generator_sha256': hashlib.sha256((a.output/'generator_snapshot.py').read_bytes()).hexdigest(),
                      'asset': {'usd': str(a.asset.resolve()), 'sha256': hashlib.sha256(a.asset.read_bytes()).hexdigest(),
                                'record': str(a.asset_record.resolve()), 'importer': record['importer']},
                      'scene_sha256': hashlib.sha256(a.scene.read_bytes()).hexdigest(), 'source_hashes': source_hashes,
                      'render_only_changes': {'hidden_debug_marker_visuals': hidden_markers,
                                              'reason': 'URDF end-effector 1 cm red box markers; not on the physical robot'}}
        (a.output/'capture_provenance.json').write_text(json.dumps(provenance, indent=2))
        print(json.dumps({'frames': len(records), 'clip_start': start, 'segments': boundaries}), flush=True)
    except Exception:
        (a.output/'error.txt').write_text(traceback.format_exc()); raise
    finally:
        if 'stream' in locals() and not stream.closed:
            stream.close()
        app.close(exit_code=1 if sys.exc_info()[0] is not None else 0)
        gpu_lock.close()


if __name__ == '__main__':
    main()
