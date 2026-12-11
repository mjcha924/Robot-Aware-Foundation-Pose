"""SG2 Rev.1 head-camera (left ZED optical frame) RGB-D capture with a fixed base and a fixed box.

Modes
  main:   static -> head_only (yaw out and back) -> arm_only (right hand sweeps in front of the box,
          no contact) -> reappear (hand holds clear of the box). Gripper stays open.
  finger: static -> finger_close -> finger_open with the hand in view; head and arm held still.
  grasp:  the right hand picks the box up and carries it: static -> reach -> descend -> close -> hold -> lift ->
          transport -> place -> release -> retreat -> settle. The box is a dynamic rigid body with gravity and
          friction; it is held only by finger contact (no attachment, no pose or velocity setting). The head is still.

Realism options (all off by default, so the delivered clips reproduce):
  --camera-preset zedm_vga   672x376 rectified ZED Mini VGA image (the stock AI Worker grab resolution), nominal K.
  --right-camera             also render the right ZED optical frame (RGB + depth) for the stereo depth model.
  --robot-gravity            gravity on for the robot links (default off: stands in for gravity compensation).
  --drive-limits dynamixel   joint torque limits from the actuator datasheets instead of the simulation values.
  --servo-integral-gain K    integral action on the arm, head and lift goals, as the Dynamixel-Y velocity-loop I gain
                             gives the real servos: removes steady-state sag under gravity (per-frame gain, 0 = off).
  --carry-head-yaw RAD       grasp mode: the head turns out and back while the box is lifted, carried and placed.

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
            'finger': [('static', 30), ('finger_close', 60), ('finger_hold', 30), ('finger_open', 60)],
            'grasp': [('static', 30), ('reach', 60), ('descend', 45), ('close', 36), ('hold', 15), ('lift', 60),
                      ('transport', 90), ('place', 60), ('release', 36), ('retreat', 60), ('settle', 30)]}
GRIP_PHASES = ('hold', 'lift', 'transport', 'place')
# Friction as in the OMY grasp captures (scripts/render_omy_expansion.py); simulation assumptions, not measured.
# Camera presets. sim_640 is the delivered clips' setting. zedm_vga follows the stock AI Worker config
# (ffw_bringup/config/common/zedm.yaml: grab_resolution VGA = 672x376; the ZED SDK publishes rectified images, so
# no distortion). fx = fy = 350 px: 87.6 x 56.5 deg, inside the ZED Mini datasheet's maximum 102 x 57 deg (a rectified
# image cannot exceed the vertical maximum, which needs fx >= 346), and close to a published ZED VGA calibration
# example (fx ~ 349.8). Not a per-unit calibration: a real unit's rectified K should replace it.
CAMERA_PRESETS = {
    'sim_640': {'resolution': [640, 480], 'fx': 400.,
                'K_source': 'Isaac Sim camera settings (pinhole, square pixels, principal point at image centre); not a measured ZED Mini calibration'},
    'zedm_vga': {'resolution': [672, 376], 'fx': 350.,
                 'K_source': ('Nominal rectified ZED Mini VGA (672x376, stock AI Worker grab_resolution): pinhole, no distortion '
                              '(the ZED SDK publishes rectified images), square pixels, principal point at image centre, fx = fy = 350 px '
                              '(87.6 x 56.5 deg); not a per-unit calibration')}}
RIGHT_OPTICAL_FRAME = 'zed_right_camera_optical_frame'
# Torque limits for --drive-limits dynamixel (N m). FFW-SG2 spec sheet: arm joints 1-6 DYNAMIXEL-Y, joint 7
# DYNAMIXEL-P. ROBOTIS e-manual peak torques: YM080-230-R099 61.4, YM070-210 geared 31.7. Which Y model sits on
# which joint is not published: assumed YM080 on joints 1-3 and YM070 on 4-6. Joint 7 assumed PH42-020 class (5.1).
# Head: assumed DYNAMIXEL-X class (10). Stiffness and damping stay as in the simulation setting (a stiff servo).
DYNAMIXEL_TORQUE_LIMITS = {1: 61.4, 2: 61.4, 3: 61.4, 4: 31.7, 5: 31.7, 6: 31.7, 7: 5.1}
HEAD_TORQUE_LIMIT = 10.
MATERIALS = {'target': {'static_friction': .6, 'dynamic_friction': .5, 'restitution': 0.},
             'finger': {'static_friction': .9, 'dynamic_friction': .8, 'restitution': 0.},
             'table': {'static_friction': .5, 'dynamic_friction': .4, 'restitution': 0.}}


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
    g = p.add_argument_group('grasp mode (offline design: tree-FK reachability, joint margin >= 0.17 rad, arm >= 49 mm above the table)')
    g.add_argument('--grasp-tilt-deg', type=float, default=45., help='Approach axis tilt from straight down, away from the robot')
    g.add_argument('--grasp-height', type=float, default=.025, help='Control point (between the fingertips) above the box centre (m)')
    g.add_argument('--grasp-depth', type=float, default=0., help='Control point back from the box centre along the approach axis (m); keeps the centre of mass in the finger plane')
    g.add_argument('--pregrasp-backoff', type=float, default=.10, help='Pre-grasp distance back along the approach axis (m)')
    g.add_argument('--ready-offset', type=float, nargs=3, default=[0., -.12, .06], help='Start pose from the pre-grasp, robot base frame (forward, left, up; m)')
    g.add_argument('--lift-height', type=float, default=.12)
    g.add_argument('--transport', type=float, nargs=2, default=[-.08, .06], help='Carry displacement, robot base frame (forward, left; m)')
    g.add_argument('--place-clearance', type=float, default=.004, help='Hand stops this far above the grasp height when placing (m)')
    g.add_argument('--retreat-backoff', type=float, default=.10); g.add_argument('--retreat-rise', type=float, default=.08)
    g.add_argument('--grip-close', type=float, default=1.0, help='gripper_r_joint1 command when grasping (rad); pads meet a 30 mm box near 0.85')
    g.add_argument('--grip-max-torque', type=float, default=10., help='gripper_r_joint1 drive force limit in grasp mode (N m)')
    g.add_argument('--target-mass', type=float, default=.10, help='Box mass (kg); simulation assumption')
    g.add_argument('--torsional-patch-radius', type=float, default=0., help='Finger and box contact patch radius for torsional friction (m); 0 = PhysX point contacts, which let a held box pivot about the grip axis')
    g.add_argument('--grasp-orientation-weight', type=float, default=.5)
    g.add_argument('--carry-head-yaw', type=float, default=0., help='Head yaw excursion (rad) out and back over lift, transport and place; negative turns right')
    p.add_argument('--camera-preset', choices=sorted(CAMERA_PRESETS), default='sim_640')
    p.add_argument('--fx', type=float, default=None, help='Override the preset focal length (px)')
    p.add_argument('--resolution', type=int, nargs=2, default=None, help='Override the preset resolution')
    p.add_argument('--right-camera', action='store_true', help='Also render the right ZED optical frame (RGB + depth); derivation data, not tracker input')
    p.add_argument('--robot-gravity', action='store_true', help='Gravity on for the robot links')
    p.add_argument('--drive-limits', choices=['sim', 'dynamixel'], default='sim')
    p.add_argument('--servo-integral-gain', type=float, default=0., help='Per-frame integral gain on arm/head/lift goal error (0 = off; 0.25 settles in ~0.15 s)')
    p.add_argument('--servo-integral-limit', type=float, default=.05, help='Integral correction clamp (rad, or m for the lift)')
    p.add_argument('--preroll-max', type=int, default=600)
    p.add_argument('--ik-iterations', type=int, default=20)
    p.add_argument('--orientation-weight', type=float, default=.05)
    p.add_argument('--max-slew', type=float, default=.03, help='Arm drive target change per frame (rad)')
    p.add_argument('--seed', type=int, default=20261208)
    a = p.parse_args()
    preset = CAMERA_PRESETS[a.camera_preset]
    a.fx = preset['fx'] if a.fx is None else a.fx
    a.resolution = preset['resolution'] if a.resolution is None else a.resolution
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
            if str(x.GetPath()) in rigid:
                PhysxSchema.PhysxRigidBodyAPI.Apply(x).CreateDisableGravityAttr(not a.robot_gravity)  # off: stands in for gravity compensation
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
        dxl = a.drive_limits == 'dynamixel'
        for i in range(1, 8):
            for side in 'lr':
                drive(f'arm_{side}_joint{i}', 'angular', 4000. if i < 7 else 800., 80. if i < 7 else 16.,
                      DYNAMIXEL_TORQUE_LIMITS[i] if dxl else 500., 0.)
        for name in sg2.HEAD_JOINTS:
            drive(name, 'angular', 600., 12., HEAD_TORQUE_LIMIT if dxl else 200., 0.)
        drive(sg2.LIFT_JOINT, 'linear', 2e5, 4e3, 1e6, 0.)
        for side in 'lr':
            drive(f'gripper_{side}_joint1', 'angular', 100., 4., a.grip_max_torque if (a.mode == 'grasp' and side == 'r') else 30., 0.)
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
        grasp_mode = a.mode == 'grasp'
        body = UsdPhysics.RigidBodyAPI.Apply(target); body.CreateRigidBodyEnabledAttr(True); body.CreateKinematicEnabledAttr(not grasp_mode)
        PhysxSchema.PhysxContactReportAPI.Apply(target).CreateThresholdAttr(0)
        for x in Usd.PrimRange(target):
            if x.IsA(UsdGeom.Mesh):
                UsdPhysics.CollisionAPI.Apply(x).CreateCollisionEnabledAttr(True)
                UsdPhysics.MeshCollisionAPI.Apply(x).CreateApproximationAttr('convexHull')
        material_bindings = {}
        if grasp_mode:  # gravity stays on for the box (only robot links have gravity disabled)
            UsdPhysics.MassAPI.Apply(target).CreateMassAttr(a.target_mass)
            from pxr import UsdShade
            materials = {}
            for name, values in MATERIALS.items():
                m = UsdShade.Material.Define(stage, '/World/PhysicsMaterials/'+name); api = UsdPhysics.MaterialAPI.Apply(m.GetPrim())
                api.CreateStaticFrictionAttr(values['static_friction']); api.CreateDynamicFrictionAttr(values['dynamic_friction'])
                api.CreateRestitutionAttr(values['restitution']); materials[name] = m
            finger_roots = tuple('/'+n+'/' for n in sg2.FINGER_LINKS)
            for x in stage.Traverse():
                if not x.HasAPI(UsdPhysics.CollisionAPI):
                    continue
                path = str(x.GetPath())
                kind = ('target' if path.startswith('/World/Target') else 'table' if path.startswith('/World/PackingTable')
                        else 'finger' if any(r in path+'/' for r in finger_roots) else None)
                if kind:
                    UsdShade.MaterialBindingAPI.Apply(x).Bind(materials[kind], materialPurpose='physics')
                    col = PhysxSchema.PhysxCollisionAPI.Apply(x); col.CreateContactOffsetAttr(.001); col.CreateRestOffsetAttr(0.)
                    if a.torsional_patch_radius > 0 and kind in ('finger', 'target'):
                        col.CreateTorsionalPatchRadiusAttr(a.torsional_patch_radius); col.CreateMinTorsionalPatchRadiusAttr(a.torsional_patch_radius)
                    material_bindings.setdefault(kind, []).append(path)
            if not material_bindings.get('table') or not material_bindings.get('finger') or not material_bindings.get('target'):
                raise RuntimeError(f'Missing colliders for grasp physics: { {k: len(v) for k, v in material_bindings.items()} }')
        contact_events = []; environment_contacts = []

        def on_contact(headers, data):
            for h in headers:
                actors = [str(PhysicsSchemaTools.intToSdfPath(v)) for v in (h.actor0, h.actor1)]
                own = [x.startswith(robot_path+'/') for x in actors]
                if '/World/Target' not in actors and not (any(own) and not all(own)):
                    continue
                points = data[h.contact_data_offset:h.contact_data_offset+h.num_contact_data]
                (contact_events if '/World/Target' in actors else environment_contacts).append(
                    {'actors': actors, 'type': str(h.type), 'point_count': h.num_contact_data,
                     'impulse_norm_sum_Ns': float(sum(np.linalg.norm(v.impulse) for v in points)),
                     'position_mean_world_m': np.mean([list(v.position) for v in points], axis=0).tolist() if len(points) else None,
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
        right_record = None
        if a.right_camera:
            right_optical = next(str(x.GetPath()) for x in Usd.PrimRange(robot.GetPrim()) if x.GetName() == RIGHT_OPTICAL_FRAME)
            right_path = right_optical+'/IsaacCamera'
            rcam = UsdGeom.Camera.Define(stage, right_path)
            rcam.AddTransformOp().Set(Gf.Matrix4d(sg2.T_USD_CAMERA_OPTICAL.T.tolist()))
            rcam.CreateHorizontalApertureAttr(aperture); rcam.CreateVerticalApertureAttr(aperture*height/width)
            rcam.CreateFocalLengthAttr(focal); rcam.CreateClippingRangeAttr(Gf.Vec2f(NEAR_CLIP_M, 20.)); rcam.CreateProjectionAttr('perspective')
            T_left_right = np.linalg.inv(world(optical_path))@world(right_optical)
            right_record = {'camera_prim': right_path, 'optical_frame_prim': right_optical, 'K': K,
                            'T_left_optical_right_optical': T_left_right.tolist(), 'baseline_m': float(np.linalg.norm(T_left_right[:3, 3])),
                            'use': 'derivation data for the stereo depth model (occlusion in the right view); not tracker input'}
        head2 = next(p for p in rigid if p.endswith('/head_link2'))
        static_optical = np.linalg.inv(world(head2))@world(optical_path)
        camera_record = {'K': K, 'resolution': [width, height], 'preset': a.camera_preset,
                         'K_source': preset['K_source'] if a.fx == preset['fx'] and list(a.resolution) == preset['resolution']
                         else 'Isaac Sim camera settings (pinhole, square pixels, principal point at image centre), overridden from preset '+a.camera_preset,
                         'horizontal_aperture_mm': aperture, 'focal_length_mm': focal, 'clipping_range_m': [NEAR_CLIP_M, 20.],
                         'camera_prim': camera_path, 'optical_frame_prim': optical_path,
                         'T_usd_camera_optical': sg2.T_USD_CAMERA_OPTICAL.tolist(),
                         'T_world_camera_convention': 'optical (OpenCV: x right, y down, z forward) -> world; p_world = T_world_camera @ p_camera',
                         'head_link2_to_optical_imported': static_optical.tolist(),
                         'head_link2_to_optical_urdf': sg2.T_HEAD2_OPTICAL_URDF.tolist(),
                         'imported_vs_urdf_translation_m': float(np.linalg.norm(static_optical[:3, 3]-sg2.T_HEAD2_OPTICAL_URDF[:3, 3])),
                         'imported_vs_urdf_rotation_deg': float(np.rad2deg(Rotation.from_matrix(static_optical[:3, :3]@sg2.T_HEAD2_OPTICAL_URDF[:3, :3].T).magnitude())),
                         'depth': 'distance_to_image_plane (optical-axis z), metres; packaged as uint16 millimetres, 0 = invalid',
                         'right': right_record}
        (a.output/'camera.json').write_text(json.dumps(camera_record, indent=2))
        rep.modify.semantics([('class', 'target_object')], input_prims=['/World/Target'], mode='replace')
        right_root = next(p for p in rigid if p.endswith('/'+sg2.RIGHT_SUBTREE_ROOT))
        rep.modify.semantics([('class', 'sg2_right_arm_hand')], input_prims=[right_root], mode='replace')
        product = rep.create.render_product(camera_path, (width, height))
        annotators = {n: rep.AnnotatorRegistry.get_annotator(n) for n in ['rgb', 'distance_to_image_plane', 'semantic_segmentation', 'ReferenceTime']}
        for ann in annotators.values():
            ann.attach(product)
        right_annotators = {}
        if a.right_camera:
            right_product = rep.create.render_product(right_path, (width, height))
            right_annotators = {n: rep.AnnotatorRegistry.get_annotator(n) for n in ['rgb', 'distance_to_image_plane']}
            for ann in right_annotators.values():
                ann.attach(right_product)
        for folder in ['rgb', 'depth', 'masks', 'right_arm_masks']+(['right_rgb', 'right_depth'] if a.right_camera else []):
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
        grasp_plan = None; seg_start = {}; seg_len = dict(segments)
        servo_goal = {}; servo_correction = {}  # goal sent last frame; integral correction per joint

        def set_goal(name, kind, goal):
            """Send a joint goal; with --servo-integral-gain the drive target carries the servo's integral correction."""
            servo_goal[name] = goal
            target = goal+servo_correction.get(name, 0.)
            UsdPhysics.DriveAPI(joints[name], kind).GetTargetPositionAttr().Set(float(np.rad2deg(target)) if kind == 'angular' else float(target))

        def solve(q_full, seed, desired, target_R, iterations=400):
            """Damped least squares on the measured-state tree FK; returns arm joints, position and angle error."""
            qs = q_full.copy(); qs[arm_indices] = seed; w = a.grasp_orientation_weight
            for _ in range(iterations):
                ps, Rs = control_pose(qs)
                error = np.r_[desired-ps, w*Rotation.from_matrix(target_R@Rs.T).as_rotvec()]
                jac = np.zeros((6, len(arm_indices)))
                for c_, k in enumerate(arm_indices):
                    dq_ = qs.copy(); dq_[k] += 1e-5; p2, R2 = control_pose(dq_)
                    jac[:3, c_] = (p2-ps)/1e-5; jac[3:, c_] = w*Rotation.from_matrix(R2@Rs.T).as_rotvec()/1e-5
                step = jac.T@np.linalg.solve(jac@jac.T+.001*np.eye(6), error)
                qs[arm_indices] = np.clip(qs[arm_indices]+np.clip(step, -.05, .05), limits[arm_indices, 0], limits[arm_indices, 1])
            ps, Rs = control_pose(qs)
            return (qs[arm_indices].copy(), float(np.linalg.norm(desired-ps)),
                    float(np.rad2deg(Rotation.from_matrix(target_R@Rs.T).magnitude())))

        def joint_margin(arm_q):
            return float(np.min(np.minimum(arm_q-limits[arm_indices, 0], limits[arm_indices, 1]-arm_q)))

        def plan_grasp(q_meas, seed):
            """Grasp across the box's thinnest horizontal side; every waypoint solved on the grasp's IK branch."""
            T = world('/World/Target'); centre = T[:3, 3]
            extent = vertices.max(0)-vertices.min(0)
            thin_index = min((i for i in range(3) if abs(T[2, i]) < .3), key=lambda i: extent[i])
            thin = T[:3, thin_index].copy(); thin[2] = 0.; thin /= np.linalg.norm(thin)
            B = world(inventory['base_link'])
            candidates = []
            for sign in (1., -1.):
                y = sign*thin; forward = np.cross(y, [0, 0, 1.]); forward /= np.linalg.norm(forward)
                if forward@(centre-B[:3, 3]) < 0:
                    forward = -forward
                tilt = np.deg2rad(a.grasp_tilt_deg); z = np.cos(tilt)*np.array([0, 0, -1.])+np.sin(tilt)*forward
                Rg = np.stack([np.cross(y, z), y, z], axis=1)
                point = centre+np.array([0, 0, a.grasp_height])-z*a.grasp_depth
                qg, e, r = solve(q_meas, seed, point, Rg)
                candidates.append({'finger_axis_sign': sign, 'R': Rg, 'grasp_point': point, 'q_grasp': qg, 'error_m': e, 'error_deg': r, 'margin_rad': joint_margin(qg)})
            reachable = [c_ for c_ in candidates if c_['error_m'] < 1e-3 and c_['error_deg'] < .5]
            if not reachable:
                raise RuntimeError('No reachable grasp: '+str([(c_['error_m'], c_['error_deg']) for c_ in candidates]))
            best = max(reachable, key=lambda c_: c_['margin_rad']); Rg = best['R']; z = Rg[:, 2]; Bt = B[:3, :3]
            grasp_point = best['grasp_point']
            carry = Bt@np.array([*a.transport, 0.])
            way = {'grasp': grasp_point, 'pregrasp': grasp_point-z*a.pregrasp_backoff}
            way['ready'] = way['pregrasp']+Bt@np.array(a.ready_offset)
            way['lifted'] = grasp_point+np.array([0, 0, a.lift_height]); way['carried'] = way['lifted']+carry
            way['placed'] = grasp_point+carry+np.array([0, 0, a.place_clearance])
            way['retreated'] = way['placed']-z*a.retreat_backoff+np.array([0, 0, a.retreat_rise])
            chain = {'grasp': best['q_grasp']}; checks = {}
            for name, previous in [('pregrasp', 'grasp'), ('ready', 'pregrasp'), ('lifted', 'grasp'), ('carried', 'lifted'),
                                   ('placed', 'carried'), ('retreated', 'placed')]:
                chain[name], e, r = solve(q_meas, chain[previous], way[name], Rg, 200)
                checks[name] = {'error_m': e, 'error_deg': r, 'margin_rad': joint_margin(chain[name])}
                if e > 1e-3 or r > .5:
                    raise RuntimeError(f'Grasp waypoint {name} unreachable on the grasp IK branch: {e*1000:.1f} mm, {r:.2f} deg')
            frames = int(max(60, np.ceil(1.5*np.abs(chain['ready']-seed).max()/.025)))
            return {'R': Rg, 'waypoints': way, 'q_ready': chain['ready'], 'ready_frames': frames,
                    'record': {'box_centre_world': centre.tolist(), 'thin_axis_object_index': int(thin_index), 'thin_axis_world': thin.tolist(),
                               'box_extent_object_m': extent.tolist(), 'R_world_hand_target': Rg.tolist(),
                               'candidates': [{k: (v.tolist() if hasattr(v, 'tolist') else v) for k, v in c_.items()} for c_ in candidates],
                               'waypoints_world': {k: v.tolist() for k, v in way.items()},
                               'ik_chain_arm_joints': {k: v.tolist() for k, v in chain.items()}, 'waypoint_checks': checks,
                               'ready_joint_move_frames': frames}}

        def grasp_target(phase, u):
            way = grasp_plan['waypoints']
            start, end = {'static': ('ready', 'ready'), 'reach': ('ready', 'pregrasp'), 'descend': ('pregrasp', 'grasp'),
                          'close': ('grasp', 'grasp'), 'hold': ('grasp', 'grasp'), 'lift': ('grasp', 'lifted'),
                          'transport': ('lifted', 'carried'), 'place': ('carried', 'placed'), 'release': ('placed', 'placed'),
                          'retreat': ('placed', 'retreated'), 'settle': ('retreated', 'retreated')}[phase]
            return way[start]+(way[end]-way[start])*smooth(u)
        frame = 0
        while True:
            if view is not None:
                q = view.get_dof_positions().cpu().numpy()[0]
                if a.servo_integral_gain > 0:
                    for name, goal in servo_goal.items():
                        e = goal-q[names.index(name)]
                        if abs(e) < .02:  # integrate near the goal only (anti-windup during large moves)
                            servo_correction[name] = float(np.clip(servo_correction.get(name, 0.)+a.servo_integral_gain*e,
                                                                   -a.servo_integral_limit, a.servo_integral_limit))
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
                u = (clip_index-seg_start[phase])/max(seg_len[phase]-1, 1) if phase != 'preroll' else 0.
                unfolding = phase == 'preroll' and preroll_frames < len(UNFOLD_WAYPOINTS)*UNFOLD_FRAMES
                if unfolding:
                    k, s = divmod(preroll_frames, UNFOLD_FRAMES)
                    start = waypoint_from if k == 0 else np.array(UNFOLD_WAYPOINTS[k-1])
                    arm_hold = start+(np.array(UNFOLD_WAYPOINTS[k])-start)*smooth((s+1)/UNFOLD_FRAMES)
                    desired = None
                elif grasp_mode and phase == 'preroll':
                    if grasp_plan is None:
                        grasp_plan = plan_grasp(q, arm_hold); ready_from = arm_hold.copy(); ready_start = preroll_frames
                        print('GRASP_PLAN', json.dumps({k: v for k, v in grasp_plan['record'].items() if k in ('waypoint_checks', 'ready_joint_move_frames')}), flush=True)
                    k = preroll_frames-ready_start
                    if k < grasp_plan['ready_frames']:  # joint-space move onto the grasp's IK branch
                        arm_hold = ready_from+(grasp_plan['q_ready']-ready_from)*smooth((k+1)/grasp_plan['ready_frames']); desired = None
                    else:
                        desired = grasp_plan['waypoints']['ready']
                elif grasp_mode:
                    desired = grasp_target(phase, u)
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
                    target_R = grasp_plan['R'] if grasp_mode else sweep['orientation']
                    aligned = not grasp_mode or Rotation.from_matrix(target_R@R.T).magnitude() < np.deg2rad(1.)
                    converged = converged+1 if np.linalg.norm(desired-point) < .004 and aligned else 0
                    # Kinematic solve on the measured-state tree FK (other joints at their measured values),
                    # from the previous command; the drives then follow a slew-limited target.
                    w = a.grasp_orientation_weight if grasp_mode else a.orientation_weight; qs = q.copy(); qs[arm_indices] = arm_hold
                    for _ in range(a.ik_iterations):
                        ps, Rs = control_pose(qs)
                        error = np.r_[desired-ps, w*Rotation.from_matrix(target_R@Rs.T).as_rotvec()]
                        jac = np.zeros((6, len(arm_indices)))
                        for c, k in enumerate(arm_indices):
                            dq = qs.copy(); dq[k] += 1e-5; p2, R2 = control_pose(dq)
                            jac[:3, c] = (p2-ps)/1e-5; jac[3:, c] = w*Rotation.from_matrix(R2@Rs.T).as_rotvec()/1e-5
                        step = jac.T@np.linalg.solve(jac@jac.T+.01*np.eye(6), error)
                        qs[arm_indices] = np.clip(qs[arm_indices]+np.clip(step, -.02, .02), limits[arm_indices, 0], limits[arm_indices, 1])
                    arm_hold = arm_hold+np.clip(qs[arm_indices]-arm_hold, -a.max_slew, a.max_slew)
                if arm_hold is not None:
                    for name, value in zip(sg2.RIGHT_ARM_JOINTS, arm_hold):
                        set_goal(name, 'angular', float(value))
                    commanded.update(zip(sg2.RIGHT_ARM_JOINTS, map(float, arm_hold)))
                yaw = 0.
                if phase == 'head_only':
                    u = (clip_index-head_start)/(segments[1][1]-1)
                    yaw = a.head_yaw_amplitude*(smooth(2*u) if u < .5 else 1-smooth(2*u-1))
                elif grasp_mode and a.carry_head_yaw and phase in ('lift', 'transport', 'place'):
                    span = seg_len['lift']+seg_len['transport']+seg_len['place']
                    u = (clip_index-seg_start['lift'])/(span-1)
                    yaw = a.carry_head_yaw*(smooth(2*u) if u < .5 else 1-smooth(2*u-1))
                head_targets = [a.head_pitch, yaw]
                for name, value in zip(sg2.HEAD_JOINTS, head_targets):
                    set_goal(name, 'angular', float(value))
                commanded.update(zip(sg2.HEAD_JOINTS, map(float, head_targets)))
                set_goal(sg2.LIFT_JOINT, 'linear', float(a.lift))
                commanded[sg2.LIFT_JOINT] = a.lift
                grip = 0.
                if grasp_mode:
                    grip = (a.grip_close*smooth(u) if phase == 'close' else a.grip_close if phase in GRIP_PHASES
                            else a.grip_close*(1-smooth(u)) if phase == 'release' else 0.)
                elif phase == 'finger_close':
                    grip = a.finger_close*smooth((clip_index-finger_start)/(segments[1][1]-1))
                elif phase == 'finger_hold':
                    grip = a.finger_close
                elif phase == 'finger_open':
                    grip = a.finger_close*(1-smooth((clip_index-finger_open_start)/(segments[3][1]-1)))
                UsdPhysics.DriveAPI(joints['gripper_r_joint1'], 'angular').GetTargetPositionAttr().Set(float(np.rad2deg(grip)))
                commanded['gripper_r_joint1'] = grip
            contact_events.clear(); environment_contacts.clear()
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
                   'servo_integral_correction': dict(servo_correction),
                   'T_world_robot_base': base.tolist(), 'T_world_camera': T_world_camera.tolist(),
                   'T_world_optical_frame_xform': world(optical_path).tolist(),
                   'T_world_effector': (actual[sg2.RIGHT_HAND_LINK]@np.block([[np.eye(3), control_offset[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])).tolist(),
                   'validation_T_world_object_gt': world('/World/Target').tolist(),
                   'validation_T_world_robot_links': {n: v.tolist() for n, v in actual.items()},
                   'validation_contact_events': list(contact_events),
                   'validation_robot_environment_contacts': list(environment_contacts)}
            records.append(row); stream.write(json.dumps(row)+'\n')
            rgb = annotators['rgb'].get_data(do_array_copy=True)[:, :, :3]
            depth = annotators['distance_to_image_plane'].get_data(do_array_copy=True).reshape(height, width)
            valid = np.isfinite(depth) & (depth > 0) & (depth < 65.535)
            mm = np.zeros(depth.shape, dtype=np.uint16); mm[valid] = np.rint(depth[valid]*1000).astype(np.uint16)
            if right_annotators:
                rdepth = right_annotators['distance_to_image_plane'].get_data(do_array_copy=True).reshape(height, width)
                rvalid = np.isfinite(rdepth) & (rdepth > 0) & (rdepth < 65.535)
                rmm = np.zeros(rdepth.shape, dtype=np.uint16); rmm[rvalid] = np.rint(rdepth[rvalid]*1000).astype(np.uint16)
                Image.fromarray(right_annotators['rgb'].get_data(do_array_copy=True)[:, :, :3]).save(a.output/'right_rgb'/f'{frame:06d}.png', compress_level=1)
                Image.fromarray(rmm).save(a.output/'right_depth'/f'{frame:06d}.png', compress_level=1)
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
                preroll_min = len(UNFOLD_WAYPOINTS)*UNFOLD_FRAMES+60+(grasp_plan['ready_frames'] if grasp_plan else 0)
                if (converged >= 30 and preroll_frames >= preroll_min) or preroll_frames >= a.preroll_max:
                    if converged < 30:
                        raise RuntimeError('Hand did not reach its start pose during preroll')
                    phase = plan[0]; clip_index = 0
                    n = 0
                    for name, length in segments:
                        seg_start[name] = n; n += length
                    if not grasp_mode:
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
                       'physics': {'physics_hz': 120, 'capture_hz': 30, 'robot_gravity_disabled': not a.robot_gravity,
                                   'drive_limits': ('datasheet peak torques (assumed joint-to-model mapping, see DYNAMIXEL_TORQUE_LIMITS)'
                                                    if a.drive_limits == 'dynamixel' else 'simulation values'),
                                   'servo_integral': ({'gain_per_frame': a.servo_integral_gain, 'limit': a.servo_integral_limit,
                                                       'joints': 'right arm, head, lift', 'stands_in_for': 'Dynamixel-Y velocity-loop integral (Velocity I Gain)'}
                                                      if a.servo_integral_gain > 0 else None),
                                   'robot_self_collisions': False,
                                   'box': (f'dynamic rigid body, {a.target_mass} kg (simulation assumption), gravity on, convex hull collider; '
                                           'held only by finger contact') if grasp_mode else 'kinematic rigid body (fixed)',
                                   'materials': MATERIALS if grasp_mode else None,
                                   'material_bindings': {k: len(v) for k, v in material_bindings.items()},
                                   'contact_offset_m': .001 if grasp_mode else None,
                                   'torsional_patch_radius_m': a.torsional_patch_radius if grasp_mode else None,
                                   'base': 'fixed by imported root_joint at the authored base pose'},
                       'grasp_plan': grasp_plan['record'] if grasp_plan else None,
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
