"""Package an SG2 head-camera capture in the existing sample format (manifest + robot_tracking extension).

Tracker inputs (what the readers open for inference):
  rgb/, depth/ (uint16 mm), cam_K.txt, manifest.json, robot_observations.jsonl, previous_robot_state.json,
  robot/joint_inventory.json, robot/<link>.obj (right arm and hand), mesh/object.obj, masks/<first frame>.png
Evaluation only (never tracker input):
  frames.jsonl (object GT pose, simulator link poses; same role as in earlier samples),
  validation/ (per-frame target and right-arm masks, contacts, segment labels, capture records; with --right-camera
  captures also validation/right_camera/{rgb,depth}/, the right ZED view used to derive the stereo depth model).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def link(source, target):
    os.link(source, target)  # same filesystem: no second copy of frames


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('raw', type=Path)
    p.add_argument('sample', type=Path)
    p.add_argument('--robot-geometry', type=Path, required=True, help='export_robot_geometry.py output for the right arm/hand')
    p.add_argument('--model', type=Path, required=True, help='Box model directory (object.obj, .mtl, texture)')
    p.add_argument('--sequence-id', required=True)
    p.add_argument('--split', default='development')
    a = p.parse_args()
    raw, out = a.raw, a.sample
    diag = json.loads((raw/'diagnostics.json').read_text())
    rows = [json.loads(x) for x in (raw/'frames.jsonl').read_text().splitlines()]
    clip = [r for r in rows if r['phase'] != 'preroll']
    previous = [r for r in rows if r['phase'] == 'preroll'][-1]
    if previous['frame']+1 != clip[0]['frame'] or [r['frame'] for r in clip] != list(range(clip[0]['frame'], clip[-1]['frame']+1)):
        raise ValueError('Clip frames are not contiguous with their preceding state')
    names = diag['joint_names']
    geometry = json.loads((a.robot_geometry/'manifest.json').read_text())
    right = diag['right_arm_hand_links']
    exported = [l['name'] for l in geometry['links']]
    frame_only = geometry.get('links_without_visual_geometry', [])
    if sorted(exported+frame_only) != sorted(right):
        raise ValueError(f'Exported links differ from the right arm/hand set: {sorted(set(exported+frame_only) ^ set(right))}')
    camera = diag['camera']
    has_right_camera = (raw/'right_rgb').is_dir()
    out.mkdir(parents=True, exist_ok=False)
    for folder in ['rgb', 'depth', 'masks', 'mesh', 'robot', 'validation', 'validation/masks', 'validation/right_arm_masks'] + \
            (['validation/right_camera', 'validation/right_camera/rgb', 'validation/right_camera/depth'] if has_right_camera else []):
        (out/folder).mkdir()
    t0 = clip[0]['physics_time_s']

    def observation(r, frame_id):
        return {'frame_id': frame_id, 'timestamp_s': r['physics_time_s']-t0, 'sensor_timestamp_s': r['render_time_s']-t0,
                'source_frame': r['frame'], 'joint_positions': r['measured_joint_positions'],
                'joint_velocities': r['measured_joint_velocities'], 'T_world_camera': r['T_world_camera'],
                'T_world_robot_base': r['T_world_robot_base']}
    with (out/'robot_observations.jsonl').open('x') as obs, (out/'frames.jsonl').open('x') as labels, \
            (out/'validation/contacts.jsonl').open('x') as contacts:
        for index, r in enumerate(clip):
            fid = f'{index:06d}'; stem = f"{r['frame']:06d}.png"
            for folder in ('rgb', 'depth'):
                link(raw/folder/stem, out/folder/(fid+'.png'))
            link(raw/'masks'/stem, out/'validation/masks'/(fid+'.png'))
            link(raw/'right_arm_masks'/stem, out/'validation/right_arm_masks'/(fid+'.png'))
            if has_right_camera:
                link(raw/'right_rgb'/stem, out/'validation/right_camera/rgb'/(fid+'.png'))
                link(raw/'right_depth'/stem, out/'validation/right_camera/depth'/(fid+'.png'))
            if index == 0:
                link(raw/'masks'/stem, out/'masks'/(fid+'.png'))
            obs.write(json.dumps(observation(r, fid))+'\n')
            labels.write(json.dumps({'frame_id': fid, 'timestamp_s': r['physics_time_s']-t0, 'phase': r['phase'],
                                     'T_world_camera': r['T_world_camera'], 'T_world_effector': r['T_world_effector'],
                                     'T_world_object_gt': r['validation_T_world_object_gt'],
                                     'T_world_robot_links': {n: r['validation_T_world_robot_links'][n] for n in exported}})+'\n')
            contacts.write(json.dumps({'frame_id': fid, 'events': r['validation_contact_events'],
                                       'robot_environment_events': r.get('validation_robot_environment_contacts', [])})+'\n')
    prev = observation(previous, 'previous')
    (out/'previous_robot_state.json').write_text(json.dumps(prev))
    for name in ('object.obj', 'object.mtl', 'texture.png'):
        if (a.model/name).exists():
            shutil.copy2(a.model/name, out/'mesh'/name)
    shutil.copy2(raw/'joint_inventory.json', out/'robot/joint_inventory.json')
    links = []
    for l in geometry['links']:
        shutil.copy2(a.robot_geometry/l['path'], out/'robot'/l['path'])
        links.append({'name': l['name'], 'path': 'robot/'+l['path'], 'sha256': l['sha256'],
                      'vertex_count': l['vertices'], 'triangle_count': l['triangles']})
    K = camera['K']
    (out/'cam_K.txt').write_text('\n'.join(' '.join(repr(float(v)) for v in row) for row in K)+'\n')
    segments = []
    for s in diag['segments']:
        if s['phase'] == 'preroll':
            continue
        segments.append({'phase': s['phase'], 'start_frame_id': f"{s['start_frame']-clip[0]['frame']:06d}",
                         'stop_frame_id_exclusive': f"{s['stop_frame']-clip[0]['frame']:06d}",
                         'start_s': (s['start_frame']-clip[0]['frame'])/30, 'stop_s': (s['stop_frame']-clip[0]['frame'])/30})
    (out/'validation/segments.json').write_text(json.dumps(segments, indent=2))
    for name in ('capture_provenance.json', 'generator_snapshot.py', 'camera.json', 'articulation.json', 'diagnostics.json'):
        shutil.copy2(raw/name, out/'validation'/name)
    width, height = camera['resolution']
    manifest = {
        'schema_version': '1.0', 'sequence_id': a.sequence_id, 'frame_count': len(clip), 'frames_file': 'frames.jsonl',
        'units': {'length': 'meter', 'depth_encoding': 'uint16_mm', 'depth_scale_to_m': .001},
        'image': {'width': width, 'height': height, 'rgb_format': 'png_rgb8', 'depth_format': 'png_uint16', 'mask_format': 'png_uint8_binary'},
        'camera': {'model': 'pinhole', 'convention': 'opencv_x_right_y_down_z_forward', 'K': K, 'fixed_within_episode': True,
                   'intrinsics_fixed_extrinsics_per_frame': True, 'mount': 'SG2 left ZED Mini optical frame (moves with the head)',
                   'K_source': camera['K_source'], 'depth': camera['depth'], 'T_world_camera_convention': camera['T_world_camera_convention']},
        'mesh': {'path': 'mesh/object.obj', 'units': 'meter', 'origin': 'object root frame (T_world_object_gt applies directly)',
                 'T_object_mesh': [[1., 0, 0, 0], [0, 1., 0, 0], [0, 0, 1., 0], [0, 0, 0, 1.]]},
        'segmentation': {'object_id': 1, 'initial_mask_only': True,
                         'protocol': 'first-frame visible mask from the simulator segmentation (ground-truth mask supplied for initialization)'},
        'robot_geometry': {'version': 1, 'units': 'meter', 'pose_convention': 'T_world_link_origin',
                           'pose_source': 'measured_simulator_link_transforms_validation_only', 'links': links,
                           'scope': 'SG2 right arm and hand (subtree of arm_r_link1)'},
        'robot_tracking': {
            'version': 1, 'robot': 'ffw_sg2_rev1_follower', 'status': 'development_clip', 'accepted': False,
            'split': a.split, 'parent_group': a.sequence_id, 'capture_hz': 30, 'physics_hz': 120,
            'joint_names': names, 'joint_units': ['m' if n == 'lift_joint' else 'rad' for n in names],
            'joint_inventory': 'robot/joint_inventory.json', 'robot_observations_file': 'robot_observations.jsonl',
            'previous_robot_state_file': 'previous_robot_state.json',
            'render_settings': {'resolution': [width, height], 'synchronized_capture': True, 'timestamp_clock': 'physics, zero at first clip frame'},
            'effector_link': 'gripper_r_rh_p12_rn_base', 'effector_offset_m': [0, 0, .10],
            'segments_file': 'validation/segments.json', 'right_arm_hand_links': right,
            'links_without_visual_geometry': frame_only, 'source_parent_interval': [clip[0]['frame'], clip[-1]['frame']+1]},
        'source': {'raw_capture': str(raw.resolve()), 'raw_diagnostics_sha256': sha(raw/'diagnostics.json')},
    }
    (out/'manifest.json').write_text(json.dumps(manifest, indent=1))
    files = sorted(x for x in out.rglob('*') if x.is_file() and x.name != 'file_hashes.json')
    (out/'file_hashes.json').write_text(json.dumps({str(x.relative_to(out)): sha(x) for x in files}, indent=0))
    print(json.dumps({'sample': str(out), 'frames': len(clip), 'segments': segments}))


if __name__ == '__main__':
    main()
