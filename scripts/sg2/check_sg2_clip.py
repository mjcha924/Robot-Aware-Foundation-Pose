"""Reopen a packaged SG2 clip from disk and check it before handing it to the tracker.

Checks (limits fixed here before any clip was inspected):
- files: one RGB (8-bit, 3+ channels) and one uint16 depth PNG per frame at the manifest size; first-frame mask present.
- clocks: observation and label timestamps identical, strictly increasing at 1/30 s, image time = physics time.
- head_only segment: camera world pose moves (>= 10 mm or >= 2 deg end-to-peak) while the box GT pose is unchanged
  (<= 0.01 mm, <= 0.01 deg), and every other segment keeps the box fixed as well.
- depth units: median observed depth inside the visible box mask lies inside the box's projected camera-z range.
- mask alignment / reprojection: the box is a cuboid, so the convex hull of its projected mesh is its exact
  silhouette. On frames where the box is unoccluded (visible/hull area >= 0.95), hull-vs-mask IoU >= 0.90
  (same limit as the existing geometry audit) and centroid offset <= 2 px; this catches flipped axes,
  transposed K, wrong T_world_camera direction and depth scaling. Corner overlays are written for review.

Revision 2 (2026-12-11, written after batch sg2_realism_001; the batch's recorded results keep revision 1):
an evaluable frame is one where the box's projected mesh lies inside the image and no right-arm mask pixel
falls inside its projected hull (--evaluable no_arm_overlap, now the default). Revision 1 used visible/hull
area >= 0.95, which depends on the box's size in the image: at 672x376 a small, completely unoccluded box
sits at 0.94-0.97 from edge pixels alone. Under revision 2 an evaluable frame whose box mask is empty or
misaligned fails the IoU / centroid limits instead of being dropped from the check. head_only_reprojection
and first_frame_box_visible use the same definition. Revision 1 stays available as --evaluable visible_fraction.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation

LIMITS = {'camera_motion_min_m': .010, 'camera_motion_min_deg': 2., 'box_fixed_max_m': 1e-5, 'box_fixed_max_deg': .01,
          'unoccluded_visible_fraction': .95, 'hull_mask_iou_min': .90, 'centroid_offset_max_px': 2.}


def rot_deg(a, b):
    return float(np.rad2deg(Rotation.from_matrix(np.asarray(a)[:3, :3].T@np.asarray(b)[:3, :3]).magnitude()))


def load_obj_vertices(path):
    return np.array([[float(x) for x in l.split()[1:4]] for l in path.read_text().splitlines() if l.startswith('v ')])


def project(points_world, T_world_camera, K):
    camera = (np.linalg.inv(T_world_camera)@np.c_[points_world, np.ones(len(points_world))].T).T[:, :3]
    uv = (np.asarray(K)@camera.T).T
    return uv[:, :2]/uv[:, 2:3], camera[:, 2]


def hull_mask(uv, size):
    from scipy.spatial import ConvexHull
    hull = uv[ConvexHull(uv).vertices]
    image = Image.new('L', size, 0); ImageDraw.Draw(image).polygon([tuple(p) for p in hull], fill=255)
    return np.asarray(image) > 0, hull


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sample', type=Path)
    p.add_argument('--overlay-every', type=int, default=30)
    p.add_argument('--no-overlays', action='store_true', help='do not write corner overlays (for re-checks)')
    p.add_argument('--evaluable', choices=['no_arm_overlap', 'visible_fraction'], default='no_arm_overlap',
                   help='which frames the reprojection limits apply to (see the module docstring)')
    p.add_argument('--report', type=Path, default=Path('validation/clip_check.json'), help='report path, relative to the sample')
    a = p.parse_args()
    root = a.sample
    if a.evaluable == 'no_arm_overlap' and not (root/'validation/right_arm_masks').is_dir():
        raise SystemExit('--evaluable no_arm_overlap needs validation/right_arm_masks/')
    m = json.loads((root/'manifest.json').read_text()); ext = m['robot_tracking']
    W, H = m['image']['width'], m['image']['height']; K = np.asarray(m['camera']['K'])
    obs = [json.loads(x) for x in (root/ext['robot_observations_file']).read_text().splitlines()]
    labels = [json.loads(x) for x in (root/m['frames_file']).read_text().splitlines()]
    segments = json.loads((root/ext['segments_file']).read_text())
    checks, details = {}, {'limits': LIMITS, 'check_revision': 2 if a.evaluable == 'no_arm_overlap' else 1,
                           'evaluable_definition': a.evaluable}
    # Files
    bad = []
    for o in obs:
        rgb, depth = Image.open(root/'rgb'/(o['frame_id']+'.png')), Image.open(root/'depth'/(o['frame_id']+'.png'))
        if rgb.size != (W, H) or rgb.mode not in ('RGB', 'RGBA') or depth.size != (W, H) or depth.mode not in ('I;16', 'I;16B', 'I'):
            bad.append(o['frame_id'])
        elif depth.mode == 'I' and np.asarray(depth).max() > 65535:
            bad.append(o['frame_id'])
    checks['files'] = (len(obs) == len(labels) == m['frame_count'] == len(list((root/'rgb').glob('*.png')))
                       == len(list((root/'depth').glob('*.png'))) and not bad and (root/'masks'/(obs[0]['frame_id']+'.png')).is_file())
    details['files'] = {'frames': len(obs), 'bad_frames': bad[:10]}
    # Clocks
    t = np.array([o['timestamp_s'] for o in obs]); ts = np.array([o['sensor_timestamp_s'] for o in obs])
    prev = json.loads((root/ext['previous_robot_state_file']).read_text())
    checks['clocks'] = (bool(np.all(np.abs(np.diff(t)-1/30) < 1e-6)) and bool(np.all(np.abs(ts-t) < 1e-6))
                        and all(abs(o['timestamp_s']-l['timestamp_s']) < 1e-9 and o['frame_id'] == l['frame_id'] for o, l in zip(obs, labels))
                        and abs(t[0]-prev['timestamp_s']-1/30) < 1e-6)
    details['clocks'] = {'first_s': float(t[0]), 'last_s': float(t[-1]), 'max_cadence_error_s': float(np.abs(np.diff(t)-1/30).max())}
    # Head-only: camera moves, box fixed; box fixed throughout
    def seg(name):
        s = next(x for x in segments if x['phase'] == name)
        return list(range(int(s['start_frame_id']), int(s['stop_frame_id_exclusive'])))
    head = seg('head_only') if any(s['phase'] == 'head_only' for s in segments) else []
    box = [np.asarray(l['T_world_object_gt']) for l in labels]; cams = [np.asarray(o['T_world_camera']) for o in obs]
    if any(s['phase'] == 'close' for s in segments):  # grasp clip: the box is meant to move; see check_sg2_grasp.py
        details['box_fixed'] = 'not applicable: grasp clip (validation/grasp_check.json covers box motion)'
    else:
        box_t = max(float(np.linalg.norm(b[:3, 3]-box[0][:3, 3])) for b in box); box_r = max(rot_deg(box[0], b) for b in box)
        checks['box_fixed'] = box_t <= LIMITS['box_fixed_max_m'] and box_r <= LIMITS['box_fixed_max_deg']
        details['box_fixed'] = {'max_translation_m': box_t, 'max_rotation_deg': box_r}
    if head:
        cam_t = max(float(np.linalg.norm(cams[i][:3, 3]-cams[head[0]][:3, 3])) for i in head)
        cam_r = max(rot_deg(cams[head[0]], cams[i]) for i in head)
        checks['head_only_camera_moves'] = cam_t >= LIMITS['camera_motion_min_m'] or cam_r >= LIMITS['camera_motion_min_deg']
        others = [i for i in range(len(obs)) if i not in head]
        still = [max(float(np.linalg.norm(cams[i][:3, 3]-cams[j][:3, 3])) for i in s for j in s[:1]) for s in
                 [seg(x['phase']) for x in segments if x['phase'] != 'head_only']]
        details['head_only'] = {'frames': [head[0], head[-1]+1], 'camera_max_translation_m': cam_t, 'camera_max_rotation_deg': cam_r,
                                'camera_max_translation_in_other_segments_m': still}
    # Reprojection, mask alignment and depth units
    vertices = load_obj_vertices(root/m['mesh']['path'])
    T_om = np.asarray(m['mesh']['T_object_mesh'])
    rows, overlays = [], root/'validation/clip_check'
    if not a.no_overlays:
        overlays.mkdir(exist_ok=True)
    for i, (o, l) in enumerate(zip(obs, labels)):
        T = np.asarray(l['T_world_object_gt'])@T_om
        world = (T@np.c_[vertices, np.ones(len(vertices))].T).T[:, :3]
        uv, z = project(world, np.asarray(o['T_world_camera']), K)
        silhouette, hull = hull_mask(uv, (W, H))
        mask = np.asarray(Image.open(root/'validation/masks'/(o['frame_id']+'.png'))) > 0
        depth = np.asarray(Image.open(root/'depth'/(o['frame_id']+'.png'))).astype(np.float64)*m['units']['depth_scale_to_m']
        area = int(silhouette.sum()); visible = float(mask.sum()/area) if area else 0.
        row = {'frame_id': o['frame_id'], 'visible_fraction': visible, 'hull_pixels': area,
               'box_in_image': bool(np.all(z > 0) and np.all((uv[:, 0] >= -.5) & (uv[:, 0] <= W-.5) & (uv[:, 1] >= -.5) & (uv[:, 1] <= H-.5)))}
        arm_path = root/'validation/right_arm_masks'/(o['frame_id']+'.png')
        if arm_path.exists():
            row['arm_overlap_px'] = int(((np.asarray(Image.open(arm_path)) > 0) & silhouette).sum())
        if not mask.any():
            row.update(hull_mask_iou=0., centroid_offset_px=None, depth_in_box_range=False)
        else:
            inter = (mask & silhouette).sum(); union = (mask | silhouette).sum()
            row['hull_mask_iou'] = float(inter/union)
            row['centroid_offset_px'] = float(np.linalg.norm(np.argwhere(mask).mean(0)-np.argwhere(silhouette).mean(0)))
            d = depth[mask & (depth > 0)]
            row['median_depth_m'] = float(np.median(d)) if d.size else None
            row['depth_in_box_range'] = bool(d.size and z.min()-.002 <= np.median(d) <= z.max()+.002)
            row['box_z_range_m'] = [float(z.min()), float(z.max())]
        rows.append(row)
        if not a.no_overlays and (i % a.overlay_every == 0 or i == len(obs)-1):
            image = Image.open(root/'rgb'/(o['frame_id']+'.png')).convert('RGB'); draw = ImageDraw.Draw(image)
            lo, hi = vertices.min(0), vertices.max(0)
            corners = np.array([[x, y, zz] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for zz in (lo[2], hi[2])])
            cuv, _ = project((T@np.c_[corners, np.ones(8)].T).T[:, :3], np.asarray(o['T_world_camera']), K)
            for u, v in cuv:
                draw.ellipse([u-3, v-3, u+3, v+3], outline=(255, 0, 255), width=2)
            for a_, b_ in [(0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7), (4, 5), (4, 6), (5, 7), (6, 7)]:
                draw.line([tuple(cuv[a_]), tuple(cuv[b_])], fill=(255, 0, 255), width=1)
            phase = next(s['phase'] for s in segments if int(s['start_frame_id']) <= i < int(s['stop_frame_id_exclusive']))
            draw.text((6, 6), f"{o['frame_id']} {phase} t={o['timestamp_s']:.2f}s visible={visible:.2f}", fill=(255, 255, 0))
            image.save(overlays/f"corners_{o['frame_id']}.png")
    def evaluable(r):
        if a.evaluable == 'visible_fraction':
            return r['visible_fraction'] >= LIMITS['unoccluded_visible_fraction'] and r.get('centroid_offset_px') is not None
        return r['box_in_image'] and r['arm_overlap_px'] == 0
    clear = [r for r in rows if evaluable(r)]
    checks['reprojection_and_mask_alignment'] = bool(clear) and all(
        r['hull_mask_iou'] >= LIMITS['hull_mask_iou_min'] and r['centroid_offset_px'] is not None
        and r['centroid_offset_px'] <= LIMITS['centroid_offset_max_px'] for r in clear)
    checks['depth_units'] = bool(clear) and all(r['depth_in_box_range'] for r in clear)
    if head:
        checks['head_only_reprojection'] = all(any(r['frame_id'] == f'{i:06d}' for r in clear) for i in head[::10])
    details['reprojection'] = {'unoccluded_frames': len(clear), 'min_iou': min((r['hull_mask_iou'] for r in clear), default=None),
                               'max_centroid_offset_px': max((r['centroid_offset_px'] for r in clear if r['centroid_offset_px'] is not None), default=None),
                               'min_visible_fraction_on_evaluable_frames': min((r['visible_fraction'] for r in clear), default=None),
                               'visible_fraction_range': [min(r['visible_fraction'] for r in rows), max(r['visible_fraction'] for r in rows)],
                               'first_frame_visible_fraction': rows[0]['visible_fraction']}
    checks['first_frame_box_visible'] = evaluable(rows[0])
    report = {'passed': all(checks.values()), 'checks': checks, 'details': details, 'frames': rows}
    report = json.loads(json.dumps(report, default=lambda v: v.item() if hasattr(v, 'item') else str(v)))  # numpy scalars
    checks = report['checks']
    (a.report if a.report.is_absolute() else root/a.report).write_text(json.dumps(report, indent=1))
    print(json.dumps({'passed': report['passed'], 'checks': checks, 'reprojection': details['reprojection'],
                      'head_only': details.get('head_only'), 'box_fixed': details['box_fixed']}, indent=1))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
