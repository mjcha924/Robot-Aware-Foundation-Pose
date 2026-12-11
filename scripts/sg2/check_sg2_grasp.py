"""Check a packaged SG2 grasp-and-transport clip: contact and hand-object relative motion.

Reads only the packaged sample (frames.jsonl, validation/contacts.jsonl, validation/segments.json,
validation/diagnostics.json, manifest). Limits: configs/sg2/grasp_acceptance.json, written before any grasp
capture was run. Writes validation/grasp_check.json and validation/grasp_relative_motion.png.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

REPO = Path(__file__).resolve().parents[2]
LEFT, RIGHT = ('gripper_r_rh_p12_rn_l1', 'gripper_r_rh_p12_rn_l2'), ('gripper_r_rh_p12_rn_r1', 'gripper_r_rh_p12_rn_r2')


def rot_deg(a, b):
    return float(np.rad2deg(Rotation.from_matrix(np.asarray(a)[:3, :3].T@np.asarray(b)[:3, :3]).magnitude()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sample', type=Path)
    p.add_argument('--limits', type=Path, default=REPO/'configs/sg2/grasp_acceptance.json')
    a = p.parse_args()
    root = a.sample; L = json.loads(a.limits.read_text())
    m = json.loads((root/'manifest.json').read_text()); ext = m['robot_tracking']
    labels = [json.loads(x) for x in (root/m['frames_file']).read_text().splitlines()]
    contacts = [json.loads(x) for x in (root/'validation/contacts.jsonl').read_text().splitlines()]
    segments = json.loads((root/ext['segments_file']).read_text())
    plan = json.loads((root/'validation/diagnostics.json').read_text())['grasp_plan']
    right_links = set(ext['right_arm_hand_links'])
    W, H = m['image']['width'], m['image']['height']; K = np.asarray(m['camera']['K'])
    vertices = np.array([[float(x) for x in l.split()[1:4]] for l in (root/m['mesh']['path']).read_text().splitlines() if l.startswith('v ')])
    hand = L['hand_object_relative_motion']['hand_link']

    def frames(*phases):
        out = []
        for s in segments:
            if s['phase'] in phases:
                out += list(range(int(s['start_frame_id']), int(s['stop_frame_id_exclusive'])))
        return out

    def last(phase):
        return frames(phase)[-1]
    box = [np.asarray(l['T_world_object_gt']) for l in labels]
    hands = [np.asarray(l['T_world_robot_links'][hand]) for l in labels]
    robot_box = []; left = []; right = []; table = []
    for c in contacts:
        names = [{x.rsplit('/', 1)[-1] for x in e['actors']} for e in c['events']]
        touching = set().union(*names) if names else set()
        robot_box.append(any(x.startswith('/World/Robot/') for e in c['events'] for x in e['actors']))
        left.append(bool(touching & set(LEFT))); right.append(bool(touching & set(RIGHT)))
        table.append(sum(1 for e in c.get('robot_environment_events', []) if any(x.startswith('/World/PackingTable') for x in e['actors'])
                         and any(x.rsplit('/', 1)[-1] in right_links for x in e['actors'])))
    checks, details = {}, {'limits_file': str(a.limits.relative_to(REPO)) if a.limits.is_relative_to(REPO) else str(a.limits)}

    def drift(idx):
        return (max(float(np.linalg.norm(box[i][:3, 3]-box[idx[0]][:3, 3])) for i in idx)*1000,
                max(rot_deg(box[idx[0]], box[i]) for i in idx))
    # Pre-contact
    P = L['pre_contact']; idx = frames(*P['phases'])
    n = sum(robot_box[i] for i in idx); dm, dd = drift(idx)
    checks['pre_contact'] = n <= P['robot_box_contact_frames_max'] and dm <= P['box_drift_max_mm'] and dd <= P['box_drift_max_deg']
    details['pre_contact'] = {'frames': len(idx), 'robot_box_contact_frames': n, 'box_drift_mm': dm, 'box_drift_deg': dd}
    # Grip
    G = L['grip']; idx = frames(*G['phases'])
    both = [left[i] and right[i] for i in idx]; fraction = float(np.mean(both))
    checks['grip_contact'] = fraction >= G['both_fingers_in_contact_min_fraction']
    first_contact = next((i for i in range(len(contacts)) if left[i] or right[i]), None)
    details['grip'] = {'frames': len(idx), 'both_fingers_fraction': fraction, 'frames_missing_contact': [f'{i:06d}' for i, b in zip(idx, both) if not b][:20],
                       'first_finger_contact_frame': None if first_contact is None else f'{first_contact:06d}',
                       'first_finger_contact_phase': None if first_contact is None else labels[first_contact]['phase']}
    # Hand-object relative motion
    R = L['hand_object_relative_motion']; ref_i = last('hold')
    rel = [np.linalg.inv(h)@b for h, b in zip(hands, box)]
    idx = frames(*R['phases'])
    slip_mm = [float(np.linalg.norm(rel[i][:3, 3]-rel[ref_i][:3, 3]))*1000 for i in idx]
    slip_deg = [rot_deg(rel[ref_i], rel[i]) for i in idx]
    checks['hand_object_relative_motion'] = max(slip_mm) <= R['max_translation_mm'] and max(slip_deg) <= R['max_rotation_deg']
    close = frames('close'); close_ref = close[0]
    details['hand_object_relative_motion'] = {
        'reference_frame': f'{ref_i:06d}', 'max_translation_mm': max(slip_mm), 'max_rotation_deg': max(slip_deg),
        'worst_frame': f'{idx[int(np.argmax(slip_mm))]:06d}',
        'per_phase': {ph: {'max_translation_mm': max(float(np.linalg.norm(rel[i][:3, 3]-rel[ref_i][:3, 3]))*1000 for i in frames(ph)),
                           'max_rotation_deg': max(rot_deg(rel[ref_i], rel[i]) for i in frames(ph))} for ph in R['phases']},
        'during_close_reported_only': {'translation_mm': float(np.linalg.norm(rel[close[-1]][:3, 3]-rel[close_ref][:3, 3]))*1000,
                                       'rotation_deg': rot_deg(rel[close_ref], rel[close[-1]])}}
    # Lift
    way = {k: np.asarray(v) for k, v in plan['waypoints_world'].items()}
    commanded_rise = float(way['lifted'][2]-way['grasp'][2]); rise = float(box[last('lift')][2, 3]-box[0][2, 3])
    checks['lift'] = rise >= L['lift']['min_fraction_of_commanded']*commanded_rise
    details['lift'] = {'commanded_hand_rise_m': commanded_rise, 'box_rise_m': rise}
    # Placement
    PL = L['placement']; end = len(labels)-1; settle = frames('settle')
    carry = way['carried']-way['lifted']
    moved = box[end][:3, 3]-box[0][:3, 3]
    position_error = float(np.linalg.norm(moved[:2]-carry[:2]))*1000

    def bottom(T):
        return float((vertices@T[:3, :3].T+T[:3, 3])[:, 2].min())
    bottom_error = abs(bottom(box[end])-bottom(box[0]))*1000; tilt = rot_deg(box[0], box[end])
    sm, sd = drift(settle)
    checks['placement'] = (position_error <= PL['position_error_max_mm'] and bottom_error <= PL['bottom_height_error_max_mm']
                           and tilt <= PL['tilt_max_deg'] and sm <= PL['settle_drift_max_mm'] and sd <= PL['settle_drift_max_deg'])
    details['placement'] = {'commanded_carry_m': carry[:2].tolist(), 'box_displacement_m': moved.tolist(), 'position_error_mm': position_error,
                            'bottom_height_error_mm': bottom_error, 'tilt_deg': tilt, 'settle_drift_mm': sm, 'settle_drift_deg': sd}
    # Release
    idx = frames(*L['release']['phases']); n = sum(robot_box[i] for i in idx)
    checks['release'] = n <= L['release']['robot_box_contact_frames_max']
    last_contact = max((i for i in range(len(contacts)) if robot_box[i]), default=None)
    details['release'] = {'robot_box_contact_frames_in_settle': n, 'last_robot_box_contact_frame': None if last_contact is None else f'{last_contact:06d}',
                          'last_robot_box_contact_phase': None if last_contact is None else labels[last_contact]['phase']}
    # Table clearance
    table_frames = sum(1 for x in table if x)
    checks['table_clearance'] = table_frames <= L['table_clearance']['right_arm_hand_table_contact_frames_max']
    details['table_clearance'] = {'right_arm_hand_table_contact_frames': table_frames}
    # Box in image
    outside = []
    for i, l in enumerate(labels):
        T = np.asarray(l['T_world_object_gt'])@np.asarray(m['mesh']['T_object_mesh'])
        pc = (np.linalg.inv(np.asarray(l['T_world_camera']))@np.c_[vertices@T[:3, :3].T+T[:3, 3], np.ones(len(vertices))].T).T[:, :3]
        uv = (K@pc.T).T; uv = uv[:, :2]/uv[:, 2:3]
        if (pc[:, 2] <= 0).any() or (uv < 0).any() or (uv[:, 0] >= W).any() or (uv[:, 1] >= H).any():
            outside.append(l['frame_id'])
    checks['box_in_image'] = not outside
    details['box_in_image'] = {'frames_outside': outside[:20]}
    report = {'passed': all(checks.values()), 'checks': checks, 'details': details,
              'per_frame': [{'frame_id': l['frame_id'], 'phase': l['phase'], 'left_finger_contact': left[i], 'right_finger_contact': right[i],
                             'robot_box_contact': robot_box[i], 'rel_translation_mm': float(np.linalg.norm(rel[i][:3, 3]-rel[ref_i][:3, 3]))*1000,
                             'rel_rotation_deg': rot_deg(rel[ref_i], rel[i]), 'box_height_m': float(box[i][2, 3])} for i, l in enumerate(labels)]}
    (root/'validation/grasp_check.json').write_text(json.dumps(report, indent=1))
    try:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        t = np.arange(len(labels))/30
        fig, ax = plt.subplots(3, 1, figsize=(9, 6.5), sharex=True)
        ax[0].plot(t, [r['rel_translation_mm'] for r in report['per_frame']], color='#2a6fdb'); ax[0].set_ylabel('box in hand\nshift (mm)')
        ax[0].axhline(R['max_translation_mm'], color='#999', lw=.8, ls='--')
        ax[1].plot(t, [(r['box_height_m']-report['per_frame'][0]['box_height_m'])*1000 for r in report['per_frame']], color='#2a6fdb'); ax[1].set_ylabel('box rise (mm)')
        ax[2].plot(t, left, label='left finger', color='#2a6fdb'); ax[2].plot(t, [0.95*x for x in right], label='right finger', color='#d9822b')
        ax[2].set_ylabel('finger contact'); ax[2].set_yticks([0, 1]); ax[2].legend(loc='upper right', frameon=False); ax[2].set_xlabel('time (s)')
        for s in segments:
            for x in ax:
                x.axvline(int(s['start_frame_id'])/30, color='#ddd', lw=.6)
            ax[0].text(int(s['start_frame_id'])/30+.05, ax[0].get_ylim()[1]*.92, s['phase'], fontsize=7, color='#666')
        for x in ax:
            x.spines[['top', 'right']].set_visible(False)
        fig.tight_layout(); fig.savefig(root/'validation/grasp_relative_motion.png', dpi=120); plt.close(fig)
    except ImportError:
        pass
    print(json.dumps({'passed': report['passed'], 'checks': checks, 'details': details}, indent=1))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
