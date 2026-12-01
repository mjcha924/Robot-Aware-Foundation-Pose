"""Measured-state FK with typed joints, SI units, and USD wxyz joint frames.

Every moving joint, including coupled fingers, requires a measured position.
Coupling belongs to the controller; FK never invents passive joint states.
"""
import ast
import numpy as np
from scipy.spatial.transform import Rotation


def rigid_transform(value):
    value = np.asarray(value, dtype=float)
    if (value.shape != (4, 4) or not np.isfinite(value).all()
            or not np.allclose(value[3], [0, 0, 0, 1], atol=1e-8, rtol=0)
            or not np.allclose(value[:3, :3].T @ value[:3, :3], np.eye(3), atol=1e-5, rtol=0)
            or not np.isclose(np.linalg.det(value[:3, :3]), 1, atol=1e-5, rtol=0)):
        raise ValueError('Expected a finite rigid transform')
    return value


def joint_frame(attributes, side):
    def parse(key):
        value = attributes[key]
        return ast.literal_eval(value) if isinstance(value, str) else value
    position = np.asarray(parse('physics:localPos'+str(side)), dtype=float)
    quaternion = np.asarray(parse('physics:localRot'+str(side)), dtype=float)
    if position.shape != (3,) or quaternion.shape != (4,) or not np.isfinite(position).all() or not np.isfinite(quaternion).all():
        raise ValueError('Invalid joint frame')
    if not np.isclose(np.linalg.norm(quaternion), 1, atol=1e-5, rtol=0):
        raise ValueError('Joint frame quaternion must be normalized')
    transform = np.eye(4)
    transform[:3, 3] = position
    transform[:3, :3] = Rotation.from_quat(quaternion[[1, 2, 3, 0]]).as_matrix()
    return transform


class KinematicTree:
    """Compile a tree once; evaluate frames without re-parsing its joint frames.

Inventory extends the existing USD export with base_link and joint type
(revolute/prismatic/fixed). Omit the world attachment joint, since the caller
supplies the measured base transform. Joint positions are radians or metres.
"""
    def __init__(self, inventory, joint_names):
        self.names = tuple(joint_names)
        if len(set(self.names)) != len(self.names):
            raise ValueError('Duplicate measured joint names')
        self.base = inventory['base_link']
        pending = list(inventory['joints'])
        names = [j['path'].rsplit('/', 1)[-1] for j in pending]
        if len(set(names)) != len(names):
            raise ValueError('Ambiguous joint names')
        moving = {n for n, j in zip(names, pending) if j['type'] != 'fixed'}
        if moving != set(self.names):
            raise ValueError(f'Measured joint set differs: missing={moving-set(self.names)}, extra={set(self.names)-moving}')
        reached = {self.base}
        self.edges = []
        while pending:
            remaining = []
            for joint in pending:
                rel = joint['relationships']
                parents, children = rel['physics:body0'], rel['physics:body1']
                if len(parents) != 1 or len(children) != 1:
                    raise ValueError('Each internal joint requires one parent and child')
                parent, child = parents[0], children[0]
                if parent not in reached:
                    remaining.append(joint)
                    continue
                if child in reached:
                    raise ValueError('Duplicate child or cyclic joint graph')
                kind, attrs = joint['type'], joint['attributes']
                if kind not in ('revolute', 'prismatic', 'fixed'):
                    raise ValueError(f'Unsupported joint type: {kind}')
                axis = attrs.get('physics:axis')
                if kind != 'fixed':
                    if 'axis_vector' in joint:
                        axis = np.asarray(joint['axis_vector'], dtype=float)
                    elif axis in ('X', 'Y', 'Z'):
                        axis = np.eye(3)['XYZ'.index(axis)]
                    else:
                        raise ValueError('Moving joints require a declared axis')
                    if axis.shape != (3,) or not np.isfinite(axis).all() or not np.isclose(np.linalg.norm(axis),1,atol=1e-6,rtol=0):
                        raise ValueError('Joint axis must be a finite unit vector')
                name = joint['path'].rsplit('/', 1)[-1]
                index = None if kind == 'fixed' else self.names.index(name)
                self.edges.append((parent, child, kind, axis, index,
                                   joint_frame(attrs, 0), np.linalg.inv(joint_frame(attrs, 1))))
                reached.add(child)
            if len(remaining) == len(pending):
                raise ValueError('Disconnected or cyclic joint graph')
            pending = remaining
        self.links = tuple(sorted(reached))

    def evaluate(self, positions, world_base, *, full_paths=False):
        q = np.asarray(positions, dtype=float)
        if q.shape != (len(self.names),) or not np.isfinite(q).all():
            raise ValueError('Finite measured positions in declared joint order required')
        world = {self.base: rigid_transform(world_base)}
        for parent, child, kind, axis, index, local0, inverse_local1 in self.edges:
            motion = np.eye(4)
            if kind == 'revolute':
                motion[:3, :3] = Rotation.from_rotvec(axis*q[index]).as_matrix()
            elif kind == 'prismatic':
                motion[:3, 3] = axis*q[index]
            world[child] = world[parent] @ local0 @ motion @ inverse_local1
        if full_paths:
            return world
        short = {path.rsplit('/', 1)[-1]: transform for path, transform in world.items()}
        if len(short) != len(world):
            raise ValueError('Ambiguous link names; request full_paths=True')
        return short


def forward_kinematics(inventory, joint_names, positions, world_base, *, full_paths=False):
    return KinematicTree(inventory, joint_names).evaluate(positions, world_base, full_paths=full_paths)
