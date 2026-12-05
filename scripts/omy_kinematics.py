"""Rigid-link FK from the pinned USD joint inventory (OMY; also Franka-style inventories with base_link, fixed and
prismatic joints and list-valued attributes)."""
import ast
import numpy as np
from scipy.spatial.transform import Rotation


def joint_frame(attributes, side):
    transform = np.eye(4)
    value = lambda v: ast.literal_eval(v) if isinstance(v, str) else v
    transform[:3, 3] = value(attributes['physics:localPos'+str(side)])
    w, x, y, z = value(attributes['physics:localRot'+str(side)])
    transform[:3, :3] = Rotation.from_quat([x, y, z, w]).as_matrix()
    return transform


def forward_kinematics(inventory, joint_names, positions, world_base):
    if len(joint_names) != len(positions) or len(set(joint_names)) != len(joint_names):
        raise ValueError('Joint names and positions must have matching unique order')
    angles = dict(zip(joint_names, positions))
    world = {inventory.get('base_link', '/World/Robot/OMY/world'): np.asarray(world_base)}
    # OMY: joints listed in joint_names only. Other inventories: fixed joints too (no measured value).
    pending = [j for j in inventory['joints'] if j['path'].rsplit('/', 1)[-1] in angles or j.get('type') == 'fixed']
    while pending:
        remaining = []
        for joint in pending:
            parent = joint['relationships']['physics:body0'][0]
            if parent not in world:
                remaining.append(joint)
                continue
            child = joint['relationships']['physics:body1'][0]
            attributes = joint['attributes']
            kind = joint.get('type', 'revolute')
            rotation = np.eye(4)
            if kind == 'revolute':
                angle = angles[joint['path'].rsplit('/', 1)[-1]]
                rotation[:3, :3] = Rotation.from_euler(attributes['physics:axis'].lower(), angle).as_matrix()
            elif kind == 'prismatic':
                rotation[:3, 3] = np.eye(3)['xyz'.index(attributes['physics:axis'].lower())]*angles[joint['path'].rsplit('/', 1)[-1]]
            elif kind != 'fixed':
                raise ValueError(f'Unsupported joint type {kind!r}')
            world[child] = world[parent] @ joint_frame(attributes, 0) @ rotation @ np.linalg.inv(joint_frame(attributes, 1))
        if len(remaining) == len(pending):
            raise ValueError('Disconnected or cyclic joint graph')
        pending = remaining
    return {path.rsplit('/', 1)[-1]: transform for path, transform in world.items()}
