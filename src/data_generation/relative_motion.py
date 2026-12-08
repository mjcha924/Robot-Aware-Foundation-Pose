"""Failed-grasp acceptance and the object-in-hand record (2026-12-08 tracking request).

Robot independent: uses the delivered sample only (frames.jsonl effector and object poses, task phases, contacts).
The object-in-hand record (validation/relative_motion.json) is for analysis; it is not a tracker input.
"""
import numpy as np

HELD = ('lift', 'carry', 'place')
THRESHOLDS = {'slip_translation_m': .010, 'twist_rotation_deg': 10., 'onset_translation_m': .003,
              'onset_rotation_deg': 3., 'held_min_height_m': .01, 'regrasp_min_rise_m': .02,
              'rest_translation_m': .002, 'rest_rotation_deg': 2., 'rest_frames': 60}


def rotation_deg(matrix):
    return float(np.degrees(np.arccos(np.clip((np.trace(matrix[:3, :3]) - 1) / 2, -1, 1))))


def in_hand(frames):
    """Object pose in the effector frame for every frame."""
    return [np.linalg.inv(np.asarray(f['T_world_effector'])) @ np.asarray(f['T_world_object_gt']) for f in frames]


def robot_contact(row):
    return any(e['point_count'] > 0 and any(a.startswith('/World/Robot') for a in e['actors']) for e in (row['events'] or []))


def record(frames, contacts):
    """Per-frame object-in-hand change relative to the first carried frame, with contact and phase."""
    relative = in_hand(frames)
    phases = [f['task_phase'] for f in frames]
    carried = [i for i, p in enumerate(phases) if p == 'carry']
    reference = relative[carried[0]] if carried else relative[0]
    rows = []
    for i, (f, r, c) in enumerate(zip(frames, relative, contacts)):
        change = np.linalg.inv(reference) @ r
        rows.append({'frame_id': f['frame_id'], 'phase': phases[i], 'robot_contact': robot_contact(c),
                     'object_in_effector': r.tolist(),
                     'translation_change_m': float(np.linalg.norm(change[:3, 3])),
                     'rotation_change_deg': rotation_deg(change)})
    return rows


def evaluate(mechanism, frames, contacts, provenance, table_height_m):
    """Physical checks for slip, twist and regrasp; returns (checks, details)."""
    if mechanism not in ('slip', 'twist', 'regrasp'):
        raise ValueError('Unknown failed-grasp mechanism')
    if len(frames) != len(contacts):
        raise ValueError('Frames and contacts differ in length')
    t = THRESHOLDS
    rows = record(frames, contacts)
    phases = [r['phase'] for r in rows]
    held = [i for i, p in enumerate(phases) if p in HELD]
    carried = [i for i, p in enumerate(phases) if p == 'carry']
    bottoms = [float(np.asarray(f['T_world_object_gt'])[2, 3]) for f in frames]  # object origin height
    checks, details = {}, {'thresholds': t}
    if not carried:
        return {'carried': False}, details
    moved_t = max(rows[i]['translation_change_m'] for i in held)
    moved_r = max(rows[i]['rotation_change_deg'] for i in held)
    onset = next((rows[i]['frame_id'] for i in held if rows[i]['translation_change_m'] >= t['onset_translation_m']
                  or rows[i]['rotation_change_deg'] >= t['onset_rotation_deg']), None)
    details.update(max_in_hand_translation_m=moved_t, max_in_hand_rotation_deg=moved_r, onset_frame_id=onset)
    if mechanism == 'slip':
        checks['in_hand_slip'] = moved_t >= t['slip_translation_m']
    elif mechanism == 'twist':
        checks['in_hand_rotation'] = moved_r >= t['twist_rotation_deg']
    else:
        events = provenance.get('failed_grasp', {}).get('regrasp', {}).get('events', [])
        first = next((e for e in events if e['event'] == 'first_lift_checked'), None)
        details['regrasp_events'] = events
        checks['first_grasp_failed'] = bool(first and first['failed'])
        checks['regrasp_aimed'] = any(e['event'] == 'regrasp_aim' for e in events)
        checks['second_grasp_lifted'] = max(bottoms[i] for i in carried) - min(bottoms) >= t['regrasp_min_rise_m']
        details['carried_rise_m'] = max(bottoms[i] for i in carried) - min(bottoms)
    # Still held through the end of the carry (not dropped), whatever moved in the hand.
    tail = carried[-10:]
    checks['held_through_carry'] = all(rows[i]['robot_contact'] for i in tail)
    # Settled at the end: object at rest for the final two seconds.
    last = [np.asarray(f['T_world_object_gt']) for f in frames[-t['rest_frames']:]]
    drift_t = max(float(np.linalg.norm(m[:3, 3] - last[0][:3, 3])) for m in last)
    drift_r = max(rotation_deg(np.linalg.inv(last[0]) @ m) for m in last)
    checks['final_rest'] = drift_t <= t['rest_translation_m'] and drift_r <= t['rest_rotation_deg']
    details.update(final_drift_m=drift_t, final_drift_deg=drift_r, table_height_m=table_height_m)
    return checks, details
