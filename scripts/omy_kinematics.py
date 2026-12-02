"""Compatibility adapter for historical OMY inventories."""
from robot_kinematics import KinematicTree, joint_frame


def typed_inventory(inventory, joint_names):
    names = set(joint_names)
    return {'base_link': '/World/Robot/OMY/world',
            'joints': [dict(joint, type='revolute') for joint in inventory['joints']
                       if joint['path'].rsplit('/', 1)[-1] in names]}


def forward_kinematics(inventory, joint_names, positions, world_base):
    typed = inventory if 'base_link' in inventory else typed_inventory(inventory, joint_names)
    return KinematicTree(typed, joint_names).evaluate(positions, world_base)
