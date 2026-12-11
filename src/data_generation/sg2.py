"""ROBOTIS AI Worker SG2 Rev.1 follower: link mapping and inventory adapter for the shared tree FK.

Only what is SG2-specific lives here; FK itself is scripts/robot_kinematics.py.

Imported-asset facts this adapter handles (see outputs/.../asset_record.json):
- The importer anchors the fixed base with `root_joint` whose parent is the robot Xform, not a link.
  The caller supplies the measured base_link pose instead, as for the other robots.
- Massless URDF links (zed_camera_link, *_bottom_screw_frame, optical frames) become plain Xforms
  inside their parent link. Three fixed joints name such an Xform as parent; they are re-expressed
  on the nearest rigid-body ancestor with the static Xform transform folded in.
- Gripper joints 2-4 mimic joint 1 (URDF multiplier 1). FK still takes all four measured values.
"""
import numpy as np
from scipy.spatial.transform import Rotation

ROBOT = 'ffw_sg2_rev1_follower'
BASE_LINK = 'base_link'
HEAD_JOINTS = ('head_joint1', 'head_joint2')
LIFT_JOINT = 'lift_joint'
RIGHT_ARM_JOINTS = tuple(f'arm_r_joint{i}' for i in range(1, 8))
RIGHT_GRIPPER_JOINTS = ('gripper_r_joint1', 'gripper_r_joint2', 'gripper_r_joint3', 'gripper_r_joint4')
RIGHT_GRIPPER_MIMIC = {'gripper_r_joint2': ('gripper_r_joint1', 1.0), 'gripper_r_joint3': ('gripper_r_joint1', 1.0),
                       'gripper_r_joint4': ('gripper_r_joint1', 1.0)}
# Right arm and hand: every rigid link in the subtree of arm_r_link1 (includes the D405 wrist camera body).
RIGHT_SUBTREE_ROOT = 'arm_r_link1'
RIGHT_HAND_LINK = 'gripper_r_rh_p12_rn_base'
FINGER_LINKS = ('gripper_r_rh_p12_rn_r1', 'gripper_r_rh_p12_rn_r2', 'gripper_r_rh_p12_rn_l1', 'gripper_r_rh_p12_rn_l2')
OPTICAL_FRAME = 'zed_left_camera_optical_frame'
# Official URDF chain head_link2 -> zed_camera_link -> zed_camera_center -> zed_left_camera_frame -> optical frame
# (zedm.urdf.xacro and zed_joint, ai_worker 05ccdf91). Used to check the imported Xforms, not to replace them.
_T_HEAD2_OPTICAL = np.eye(4)
_T_HEAD2_OPTICAL[:3, 3] = [0.0238122, -0.00651797 + 0.0315, -0.0242094 + 0.01325]
_T_HEAD2_OPTICAL[:3, :3] = Rotation.from_euler('xyz', [-np.pi/2, 0, -np.pi/2]).as_matrix()
T_HEAD2_OPTICAL_URDF = _T_HEAD2_OPTICAL
# Isaac/USD cameras look along -Z with +Y up; the optical (OpenCV) frame looks along +Z with +Y down.
T_USD_CAMERA_OPTICAL = np.diag([1., -1., -1., 1.])


def quat_wxyz(matrix):
    x, y, z, w = Rotation.from_matrix(matrix[:3, :3]).as_quat()
    return [float(w), float(x), float(y), float(z)]


def joint_pose(attributes, side):
    pose = np.eye(4)
    pose[:3, 3] = attributes['physics:localPos'+str(side)]
    w, x, y, z = attributes['physics:localRot'+str(side)]
    pose[:3, :3] = Rotation.from_quat([x, y, z, w]).as_matrix()
    return pose


def fold_to_rigid_parents(raw_joints, rigid_paths, xform_world):
    """Re-express joints whose parent is a non-rigid Xform on the nearest rigid ancestor.

    raw_joints: inventory rows as written by robot_usd_inventory (USD wxyz frames).
    rigid_paths: set of rigid-body prim paths. xform_world: path -> 4x4 world transform at authoring time.
    Returns (joints, folds) where folds records each change."""
    joints, folds = [], []
    for row in raw_joints:
        parent = row['relationships']['physics:body0'][0]
        if parent in rigid_paths:
            joints.append(row)
            continue
        ancestor = parent.rsplit('/', 1)[0]
        while ancestor and ancestor not in rigid_paths:
            ancestor = ancestor.rsplit('/', 1)[0]
        if not ancestor:
            raise ValueError('No rigid ancestor for joint parent '+parent)
        static = np.linalg.inv(xform_world[ancestor]) @ xform_world[parent]
        frame = static @ joint_pose(row['attributes'], 0)
        if not np.allclose(static[3], [0, 0, 0, 1]) or not np.isclose(np.linalg.det(static[:3, :3]), 1, atol=1e-6):
            raise ValueError('Scaled or non-rigid Xform between joint parent and rigid ancestor')
        folded = {**row, 'relationships': {**row['relationships'], 'physics:body0': [ancestor]},
                  'attributes': {**row['attributes'], 'physics:localPos0': frame[:3, 3].tolist(),
                                 'physics:localRot0': quat_wxyz(frame)}}
        joints.append(folded)
        folds.append({'joint': row['path'], 'authored_parent': parent, 'rigid_parent': ancestor,
                      'static_transform': static.tolist()})
    return joints, folds


def sg2_inventory(raw_inventory, rigid_paths, xform_world, robot_path):
    """Typed inventory for robot_kinematics.KinematicTree with the world attachment removed."""
    base = robot_path+'/Geometry/'+BASE_LINK
    attachment = [j for j in raw_inventory['joints'] if j['relationships']['physics:body1'] == [base]]
    if len(attachment) != 1 or attachment[0]['relationships']['physics:body0'] != [robot_path]:
        raise ValueError('Expected one fixed root_joint from the robot Xform to base_link')
    rest = [j for j in raw_inventory['joints'] if j is not attachment[0]]
    joints, folds = fold_to_rigid_parents(rest, rigid_paths, xform_world)
    inventory = {'base_link': base, 'joints': joints, 'position_units': raw_inventory['position_units'],
                 'robot': ROBOT, 'world_attachment': {'joint': attachment[0]['path'], 'handled_as': 'measured T_world_robot_base'},
                 'folded_massless_parents': folds,
                 'mimic': {k: {'reference': v[0], 'multiplier': v[1], 'fk_input': 'measured position'} for k, v in RIGHT_GRIPPER_MIMIC.items()}}
    return inventory


def right_subtree(link_paths):
    """Short names of the rigid links under arm_r_link1 (inclusive), from full prim paths."""
    marker = '/'+RIGHT_SUBTREE_ROOT
    names = sorted({p.rsplit('/', 1)[-1] for p in link_paths if marker+'/' in p+'/'})
    if RIGHT_SUBTREE_ROOT not in names or RIGHT_HAND_LINK not in names or not set(FINGER_LINKS) <= set(names):
        raise ValueError('Right arm/hand links missing from the imported asset')
    return names
