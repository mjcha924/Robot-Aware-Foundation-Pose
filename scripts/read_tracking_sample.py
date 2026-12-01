"""Load inference-available RGB-D and robot observations from a packaged sample.

The previous T_camera_object estimate is supplied by the estimator. This module
never opens frames.jsonl, contact records, phase labels or simulator object truth.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from robot_kinematics import rigid_transform


def read_tracking_input(root, index, previous_estimated_pose, *, oracle_mask=False):
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text())
    extension = manifest.get('robot_tracking', manifest.get('omy_tracking'))
    if extension is None:
        raise ValueError('Missing robot observation metadata')
    for key, expected in [('robot_observations_file','robot_observations.jsonl'),
                          ('previous_robot_state_file','previous_robot_state.json')]:
        if extension[key] != expected:
            raise ValueError('Observation metadata must point to the public observation files')
    hz = float(extension['capture_hz'])
    if not np.isfinite(hz) or hz <= 0:
        raise ValueError('Invalid capture frequency')
    rows = [json.loads(line) for line in (root / extension['robot_observations_file']).read_text().splitlines()]
    if not 0 <= index < len(rows):
        raise IndexError(index)
    current = rows[index]
    previous = rows[index-1] if index else json.loads((root / extension['previous_robot_state_file']).read_text())
    names = tuple(extension['joint_names'])
    if not names or len(set(names)) != len(names):
        raise ValueError('Joint names must be nonempty and unique')
    for row in (current, previous):
        for key in ('joint_positions','joint_velocities'):
            values = np.asarray(row[key],dtype=float)
            if values.shape != (len(names),) or not np.isfinite(values).all():
                raise ValueError('Invalid measured joint state')
        rigid_transform(row['T_world_camera'])
        rigid_transform(row['T_world_robot_base'])
        if not np.isfinite(row['timestamp_s']):
            raise ValueError('Invalid timestamp')
        if extension.get('render_settings',{}).get('synchronized_capture') and 'sensor_timestamp_s' not in row:
            raise ValueError('Synchronized capture is missing its image timestamp')
        if 'sensor_timestamp_s' in row and (not np.isfinite(row['sensor_timestamp_s']) or abs(row['sensor_timestamp_s']-row['timestamp_s'])>1e-6):
            raise ValueError('Image and measured state timestamps differ')
    pose = np.asarray(previous_estimated_pose, dtype=np.float64)
    if (pose.shape != (4, 4) or not np.isfinite(pose).all()
            or not np.allclose(pose[3], [0, 0, 0, 1])
            or not np.allclose(pose[:3, :3].T @ pose[:3, :3], np.eye(3), atol=1e-5)
            or not np.isclose(np.linalg.det(pose[:3, :3]), 1, atol=1e-5)):
        raise ValueError('Supply a rigid caller-estimated T_camera_object, not a simulator label')
    if not np.isclose(current['timestamp_s']-previous['timestamp_s'], 1/hz, atol=1e-6, rtol=0):
        raise ValueError('Missing or discontinuous preceding robot state')
    frame_id = current['frame_id']
    if not isinstance(frame_id,str) or not frame_id.isascii() or not frame_id.isdigit():
        raise ValueError('Expected numeric frame ID')
    stem = frame_id+'.png'
    sample = {
        'rgb': np.asarray(Image.open(root/'rgb'/stem))[:, :, :3],
        'depth_m': np.asarray(Image.open(root/'depth'/stem), dtype=np.float32)*.001,
        'previous_estimated_T_camera_object': pose,
        'joint_names': tuple(extension['joint_names']),
        'joint_positions': np.asarray(current['joint_positions']),
        'previous_joint_positions': np.asarray(previous['joint_positions']),
        'joint_velocities': np.asarray(current['joint_velocities']),
        'timestamp_s': current['timestamp_s'], 'previous_timestamp_s': previous['timestamp_s'],
        'K': np.asarray(manifest['camera']['K']),
        'T_world_camera': np.asarray(current['T_world_camera']),
        'T_world_robot_base': np.asarray(current['T_world_robot_base']),
        'previous_T_world_robot_base': np.asarray(previous['T_world_robot_base']),
        'robot_geometry': {link['name']: root/link['path'] for link in manifest['robot_geometry']['links']},
        'robot_joint_inventory': root/extension['joint_inventory'],
        'object_model': root/manifest['mesh']['path'],
    }
    if oracle_mask:
        sample['oracle_visible_mask'] = np.asarray(Image.open(root/'masks'/stem))>0
    return sample
