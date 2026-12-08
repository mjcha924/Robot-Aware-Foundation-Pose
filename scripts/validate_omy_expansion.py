"""Additional scenario acceptance for the 90-source expansion.

Retains the existing common technical checks. Relative motion has its own physical
behavior check because stationary-object task A is inapplicable to a force pulse.
"""
import argparse
import json
from pathlib import Path
from audit_omy_recovery_window import summarize
from check_omy_task_behavior import drift


HIDDEN_GRASP = {'max_visible_fraction': .05, 'min_hidden_s': .5}  # near-full definition as in the 2026-11-29 amendment


def evaluate(sample, scenario, duration_bounds=None, near_full_max_visible=None, mechanism=None):
    sample = Path(sample)
    old = json.loads((sample/'validation/acceptance.json').read_text())
    checks = dict(old['checks'])
    required = json.loads((Path(__file__).resolve().parents[1]/'configs/omy_tracking/acceptance.json').read_text())['required_checks']
    for name in required + ['clip_duration', 'physics_configuration', 'seed_provenance', 'finite_states_and_joint_limits']:
        checks.setdefault(name, False)
    manifest = json.loads((sample/'manifest.json').read_text())
    frames = [json.loads(x) for x in (sample/'frames.jsonl').read_text().splitlines()]
    geometry = json.loads((sample/'validation/geometry_replay.json').read_text())['frames']
    visibility = summarize(geometry)
    checks['two_second_reappearance'] = visibility['two_second_final_clear_pass']
    detail = {'visibility': visibility}
    if scenario == 'full_occlusion':
        hidden = visibility if near_full_max_visible is None else summarize(geometry, hidden_max_visible_fraction=near_full_max_visible)
        detail['occlusion_definition'] = hidden['clear_definition']
        detail['hidden_interval_summary'] = {k: hidden[k] for k in ('full_occlusion_intervals', 'longest_full_occlusion_s', 'hidden_max_visible_fraction')}
        checks['full_occlusion_duration'] = bool(duration_bounds and duration_bounds[0] <= hidden['longest_full_occlusion_s'] <= duration_bounds[1])
    elif scenario == 'partial_occlusion':
        checks['partial_only'] = visibility['longest_full_occlusion_s'] == 0 and visibility['minimum_visible_fraction'] <= .6
    elif scenario == 'relative_motion' and mechanism in ('slip', 'twist', 'regrasp'):
        # Failed grasp (2026-12-08): the object moves in or out of the hand; shared, robot-independent checks.
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
        from data_generation import relative_motion
        provenance = json.loads((sample/'validation/capture_provenance.json').read_text())
        contacts = [json.loads(x) for x in (sample/'validation/contacts.jsonl').read_text().splitlines()]
        behavior = json.loads((sample/'validation/task_behavior.json').read_text())
        found, info = relative_motion.evaluate(mechanism, frames, contacts, provenance, behavior.get('table_height_m'))
        checks.update({'failed_grasp_' + k: bool(v) for k, v in found.items()})
        checks['no_deep_table_penetration'] = bool(behavior['no_deep_table_penetration'])
        detail['failed_grasp'] = info
        with (sample/'validation/relative_motion.json').open('x') as f:
            json.dump({'mechanism': mechanism, 'reference': 'first carried frame',
                       'frames': relative_motion.record(frames, contacts)}, f)
    elif scenario == 'relative_motion':
        provenance = json.loads((sample/'validation/capture_provenance.json').read_text())
        force = provenance.get('external_disturbance', {})
        contacts = [json.loads(x) for x in (sample/'validation/contacts.jsonl').read_text().splitlines()]
        noncontact = all(r['events'] is not None and not any(e['point_count'] > 0 and any(a.startswith('/World/Robot') for a in e['actors']) for e in r['events']) for r in contacts)
        motion = drift([r['T_world_object_gt'] for r in frames])
        tail = drift([r['T_world_object_gt'] for r in frames[-60:]])
        checks['task_behavior'] = bool(force.get('requested_force_world_N') and any(force['requested_force_world_N']) and noncontact and motion['translation_m'] >= .01 and tail['translation_m'] <= .002 and tail['rotation_deg'] <= 2)
        behavior = json.loads((sample/'validation/task_behavior.json').read_text())
        checks['task_behavior'] &= bool(behavior['no_deep_table_penetration'])
        detail['independent_motion'] = {'motion': motion, 'final_two_second_drift': tail, 'robot_noncontact': noncontact, 'mechanism': force}
    elif scenario == 'grasp_transport' and mechanism == 'hidden':
        # Hidden grasp (2026-12-08): seen from above, the gripper covers the object while holding it.
        hidden = summarize(geometry, hidden_max_visible_fraction=HIDDEN_GRASP['max_visible_fraction'])
        detail['hidden_grasp'] = {**HIDDEN_GRASP, 'longest_hidden_s': hidden['longest_full_occlusion_s'],
                                  'hidden_intervals': hidden['full_occlusion_intervals']}
        checks['hidden_while_grasped'] = hidden['longest_full_occlusion_s'] >= HIDDEN_GRASP['min_hidden_s']
    elif scenario not in ('grasp_transport','release_retreat'):
        raise ValueError('Unknown scenario')
    expected = {'partial_occlusion':'A','full_occlusion':'A','relative_motion':'A','grasp_transport':'B','release_retreat':'C'}[scenario]
    if scenario == 'relative_motion' and mechanism in ('slip', 'twist', 'regrasp'):
        expected = 'B'
    checks['scenario_task_match'] = manifest.get('robot_tracking',manifest.get('omy_tracking'))['task'] == expected
    tier = 'strict' if near_full_max_visible is None else f'near_full_{round(near_full_max_visible*100):03d}'
    return {'passed': all(checks.values()), 'scenario': scenario, 'mechanism': mechanism, 'occlusion_tier': tier if scenario == 'full_occlusion' else 'strict', 'checks': checks, 'details': detail,
            'original_technical_pass': old['technical_pass'],
            'note': 'For relative_motion only, stationary task A behavior is replaced by explicit externally forced independent-motion criteria; all other technical checks retained.'}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('sample',type=Path);p.add_argument('--scenario',required=True)
    p.add_argument('--duration-bounds',type=float,nargs=2)
    p.add_argument('--mechanism',choices=['push','slip','twist','regrasp','short','long','hidden'],help='Variant within the scenario (2026-12-08)')
    p.add_argument('--near-full-max-visible',type=float,help='Amendment 2026-11-29: hidden means visible/amodal <= this value (full_occlusion only)')
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();report=evaluate(a.sample,a.scenario,a.duration_bounds,a.near_full_max_visible,a.mechanism)
    with a.output.open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)
