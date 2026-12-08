"""SG2 right-hand FK from recorded measured joints, compared with independent simulator link poses.

Input is the packaged clip's public observations (joint names/positions, base pose, camera pose) and its
inventory. The simulator link poses (raw capture, validation only) are the reference. Limits come from
configs/sg2/fk_acceptance.json (fixed before any capture was inspected).

Outputs in <sample>/validation/fk/: fk_report.json (per link, per segment errors; camera chain; mimic
coupling), link_errors.md, and RGB overlays of FK surface points for representative and worst frames of
each segment, so head-only (camera transform) and arm-only (arm FK) errors can be told apart.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO/'scripts'), str(REPO/'src')]
from robot_kinematics import KinematicTree
from robot_surface import canonical_surface_points
from data_generation import sg2


def errors(a, b):
    return float(np.linalg.norm(a[:3, 3]-b[:3, 3])*1000), float(np.rad2deg(Rotation.from_matrix(a[:3, :3].T@b[:3, :3]).magnitude()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sample', type=Path)
    p.add_argument('--raw', type=Path, required=True, help='Raw capture (simulator link poses for every link)')
    p.add_argument('--limits', type=Path, default=REPO/'configs/sg2/fk_acceptance.json')
    p.add_argument('--points-per-link', type=int, default=400)
    a = p.parse_args()
    limits = json.loads(a.limits.read_text())
    root = a.sample; m = json.loads((root/'manifest.json').read_text()); ext = m['robot_tracking']
    out = root/'validation/fk'; out.mkdir(parents=True, exist_ok=True)
    names = ext['joint_names']; inventory = json.loads((root/ext['joint_inventory']).read_text())
    obs = [json.loads(x) for x in (root/ext['robot_observations_file']).read_text().splitlines()]
    segments = json.loads((root/ext['segments_file']).read_text())
    raw = {r['frame']: r for r in map(json.loads, (a.raw/'frames.jsonl').read_text().splitlines())}
    camera = json.loads((root/'validation/camera.json').read_text())
    T_head_optical = np.asarray(camera['head_link2_to_optical_imported'])
    K = np.asarray(m['camera']['K']); W, H = m['image']['width'], m['image']['height']
    tree = KinematicTree(inventory, names)
    right = ext.get('right_arm_hand_links') or [l['name'] for l in m['robot_geometry']['links']]  # incl. frame-only links
    chain = [n for n in ('base_link', 'arm_base_link', 'head_link1', 'head_link2') if n in {x.rsplit('/', 1)[-1] for x in tree.links}]
    checked = chain+right
    # Missing joints: every moving joint must be measured (inventory and recorded names agree).
    moving = {j['path'].rsplit('/', 1)[-1] for j in inventory['joints'] if j['type'] != 'fixed'}
    missing = sorted(moving-set(names))
    nonfinite = [o['frame_id'] for o in obs if not np.isfinite(o['joint_positions']).all()]
    index = {n: i for i, n in enumerate(names)}
    coupling = {k: float(max(abs(o['joint_positions'][index[k]]-v[1]*o['joint_positions'][index[v[0]]]) for o in obs))
                for k, v in sg2.RIGHT_GRIPPER_MIMIC.items()}
    per_link = {n: [] for n in checked}; cam_err = []; per_frame = []
    for i, o in enumerate(obs):
        fk = tree.evaluate(o['joint_positions'], o['T_world_robot_base'])
        sim = raw[o['source_frame']]['validation_T_world_robot_links']
        worst = (0., 0., None)
        for n in checked:
            e = errors(fk[n], np.asarray(sim[n])); per_link[n].append(e)
            if e[0] > worst[0]:
                worst = (e[0], e[1], n)
        c = errors(fk['head_link2']@T_head_optical, np.asarray(o['T_world_camera'])); cam_err.append(c)
        per_frame.append({'frame_id': o['frame_id'], 'max_link_translation_mm': max(per_link[n][-1][0] for n in right),
                          'max_link_rotation_deg': max(per_link[n][-1][1] for n in right), 'worst_link': worst[2],
                          'camera_chain_mm': c[0], 'camera_chain_deg': c[1]})
    L, C = limits['link_pose'], limits['camera_chain']
    table = {n: {'max_mm': max(e[0] for e in v), 'p95_mm': float(np.percentile([e[0] for e in v], 95)),
                 'max_deg': max(e[1] for e in v), 'p95_deg': float(np.percentile([e[1] for e in v], 95))} for n, v in per_link.items()}
    seg_table = {}
    for s in segments:
        frames = range(int(s['start_frame_id']), int(s['stop_frame_id_exclusive']))
        seg_table[s['phase']] = {'frames': [frames.start, frames.stop],
                                 'max_link_mm': max(per_frame[i]['max_link_translation_mm'] for i in frames),
                                 'max_link_deg': max(per_frame[i]['max_link_rotation_deg'] for i in frames),
                                 'max_camera_chain_mm': max(per_frame[i]['camera_chain_mm'] for i in frames),
                                 'max_camera_chain_deg': max(per_frame[i]['camera_chain_deg'] for i in frames)}
    checks = {'all_moving_joints_measured': not missing and not nonfinite,
              'link_pose': all(t['max_mm'] <= L['max_translation_mm'] and t['max_deg'] <= L['max_rotation_deg'] for t in table.values()),
              'camera_chain': max(c[0] for c in cam_err) <= C['max_translation_mm'] and max(c[1] for c in cam_err) <= C['max_rotation_deg']}
    # Overlays: FK surface points of the right arm/hand projected into the recorded camera.
    geometry = {l['name']: root/l['path'] for l in m['robot_geometry']['links']}
    canonical = canonical_surface_points(geometry, a.points_per_link, seed=0)
    palette = {n: tuple(int(255*c) for c in np.array([np.sin(k*1.3)*.4+.6, np.sin(k*1.3+2)*.4+.6, np.sin(k*1.3+4)*.4+.6]))
               for k, n in enumerate(sorted(canonical))}
    overlays = {}

    def overlay(i, tag):
        o = obs[i]; fk = tree.evaluate(o['joint_positions'], o['T_world_robot_base'])
        inv = np.linalg.inv(np.asarray(o['T_world_camera']))
        image = Image.open(root/'rgb'/(o['frame_id']+'.png')).convert('RGB'); draw = ImageDraw.Draw(image)
        for n, s in canonical.items():
            t = inv@fk[n]; pts = s['points_link_m']@t[:3, :3].T+t[:3, 3]
            pts = pts[pts[:, 2] > .02]; uv = (K@pts.T).T; uv = uv[:, :2]/uv[:, 2:3]
            for u, v in uv:
                if 0 <= u < W and 0 <= v < H:
                    draw.point((u, v), fill=palette[n])
        f = per_frame[i]
        draw.rectangle([0, 0, W, 18], fill=(0, 0, 0))
        draw.text((4, 3), f"{tag} {o['frame_id']}  FK vs sim max {f['max_link_translation_mm']:.3f} mm / {f['max_link_rotation_deg']:.3f} deg  camera chain {f['camera_chain_mm']:.3f} mm", fill=(255, 255, 0))
        path = out/f"{tag}_{o['frame_id']}.png"; image.save(path); return path.name
    min_px = limits['visible_mask_iou']['min_reference_pixels']
    arm_px = [int((np.asarray(Image.open(root/'validation/right_arm_masks'/(o['frame_id']+'.png'))) > 0).sum()) for o in obs]
    for s in segments:
        frames = list(range(int(s['start_frame_id']), int(s['stop_frame_id_exclusive'])))
        visible = [i for i in frames if arm_px[i] >= min_px]
        frames = visible or frames  # prefer frames where the arm is in view, so the overlay shows it
        ranked = sorted(frames, key=lambda i: per_frame[i]['max_link_translation_mm'])
        overlays[s['phase']] = {'representative': overlay(ranked[len(ranked)//2], s['phase']+'_median'),
                                'worst': overlay(ranked[-1], s['phase']+'_worst')}
    report = {'passed': all(checks.values()), 'checks': checks, 'limits': limits, 'fk_input': 'recorded measured joint positions and base pose (robot_observations.jsonl)',
              'reference': 'simulator link world transforms (raw capture, validation only)',
              'missing_joints': missing, 'nonfinite_frames': nonfinite, 'mimic_coupling_max_abs_rad': coupling,
              'links': table, 'segments': seg_table,
              'camera_chain': {'max_mm': max(c[0] for c in cam_err), 'max_deg': max(c[1] for c in cam_err)},
              'overlays': overlays, 'frames': per_frame}
    (out/'fk_report.json').write_text(json.dumps(report, indent=1))
    lines = ['| link | max mm | p95 mm | max deg | p95 deg |', '|---|---:|---:|---:|---:|']
    lines += [f"| {n} | {t['max_mm']:.4f} | {t['p95_mm']:.4f} | {t['max_deg']:.4f} | {t['p95_deg']:.4f} |" for n, t in table.items()]
    lines += ['', '| segment | frames | max link mm | max link deg | camera chain mm | camera chain deg |', '|---|---|---:|---:|---:|---:|']
    lines += [f"| {k} | {v['frames'][0]}–{v['frames'][1]-1} | {v['max_link_mm']:.4f} | {v['max_link_deg']:.4f} | {v['max_camera_chain_mm']:.4f} | {v['max_camera_chain_deg']:.4f} |" for k, v in seg_table.items()]
    (out/'link_errors.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'passed': report['passed'], 'checks': checks, 'camera_chain': report['camera_chain'],
                      'segments': seg_table, 'mimic': coupling, 'missing': missing}, indent=1))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
