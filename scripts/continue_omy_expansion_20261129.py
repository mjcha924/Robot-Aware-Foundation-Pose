"""Continue the 90-slot expansion after the Codex session stopped (2026-11-29).

Serial GPU work, at most --attempts new captures per open slot. Every attempt uses a
fresh directory; failed attempts are kept. Acceptance is never decided here: the
existing validators write the reports and the cohort audit reads them.

Amendment (user decision 2026-11-29): full_occlusion slots may pass with near-full
occlusion. Retries aim at the 5% definition (visible/amodal <= 0.05); a slot that has
no 5% pass after its attempts may be filled by a 10% pass. All other checks unchanged.
"""
import argparse
import json
import subprocess
import time
from pathlib import Path

from audit_omy_expansion_cohort import audit
from audit_omy_recovery_window import summarize

CONFIG = Path('configs/omy_tracking/expansion_90_20261129.json')
HZ = 30
# Measured on existing captures: hidden frames at 5% ~= slope*cycle - offset.
FULL_MODEL = {'box': (0.43, 7.0), 'cylinder': (0.58, 32.5), 'asymmetric': (0.58, 24.6)}
CAMERA = {'cylinder': 'camera_qualification_001/cylinder_camera_1_A_diagnostic',
          'asymmetric': 'camera_qualification_001/asymmetric_camera_2_A_diagnostic'}
VARIANT_AMP = [-.09, -.07, -.11, -.08, -.10, -.12]
VARIANT_RISE = [.08, .10, .07, .09, .06, .11]


def log(state, path, **row):
    row['unix'] = time.time()
    state.append(row)
    path.write_text(json.dumps(state, indent=2))
    print(json.dumps(row), flush=True)


def accepted(config, root, tiers=('strict', 'near_full_005', 'near_full_010')):
    return audit(config, root, tiers=tiers)['accepted']


def run(cmd, logfile, timeout=3600):
    started = time.monotonic()
    with logfile.open('x') as f:
        code = subprocess.run(list(map(str, cmd)), stdout=f, stderr=subprocess.STDOUT, timeout=timeout).returncode
    return code, time.monotonic() - started


def visibility(sample):
    g = sample/'validation/geometry_replay.json'
    if not g.exists():
        return None
    frames = json.loads(g.read_text())['frames']
    v5 = summarize(frames, hidden_max_visible_fraction=.05)
    return {'hidden5_frames': round(v5['longest_full_occlusion_s']*HZ), 'final_clear_s': v5['final_clear_duration_s'],
            'first15_min': min(r['visible_fraction'] for r in frames[:15]), 'minimum_visible': v5['minimum_visible_fraction']}


def full_stage(slot, out, config, root, state, status, attempts):
    sid, obj = slot['run_id'], slot['object']
    variant = int(sid.rsplit('_', 1)[1])
    low, high = slot['occlusion_duration_stratum_s']
    target = (low+high)/2*HZ
    slope, offset = FULL_MODEL[obj]
    cycle = max(40, round((target+offset)/slope))
    amp, rise = VARIANT_AMP[variant], VARIANT_RISE[variant]
    if obj == 'box' and sid in ('box_full_occlusion_00', 'box_full_occlusion_03'):
        cycle = 45  # measured 0.43/0.47 s at 5% with cycle 45 (rejected only for the 270-frame preroll start)
    if obj == 'cylinder':
        amp = -max(abs(amp), .10)  # amplitudes .07/.08 left <80% visibility at the clear pose
    if obj == 'asymmetric':
        amp, rise = -.20, .16  # clear pose at amplitude .09 left the banana 58-73% visible
    for attempt in range(attempts):
        if sid in accepted(config, root, ('strict', 'near_full_005')):
            break
        dest = out/f'{sid}_attempt_{attempt:02d}'
        cmd = ['python3', 'scripts/run_omy_expansion_full_batch.py', '--output', dest, '--run-id', sid, '--cycle-frames', cycle,
               '--sweep-amplitude', amp, '--clearance-rise', rise, '--hold-frames', 30, '--start-frame', 300, '--near-full']
        if obj in CAMERA:
            cmd += ['--camera-source', root/CAMERA[obj]]
        code, wall = run(cmd, out/f'{sid}_attempt_{attempt:02d}.log')
        vis = visibility(dest/sid)
        tier = accepted(config, root).get(sid, {}).get('tier')
        log(state, status, stage='full_occlusion', run_id=sid, attempt=attempt, cycle=cycle, amplitude=amp, rise=rise,
            exit_code=code, wall_s=round(wall, 1), visibility=vis, accepted_tier=tier)
        if vis is None:
            continue
        if vis['first15_min'] < .8 or vis['final_clear_s'] < 2:
            amp = -min(.24, abs(amp)*1.25)
            rise = min(.20, rise+.03)
        if vis['hidden5_frames'] and not low*HZ <= vis['hidden5_frames'] <= high*HZ:
            cycle = min(600, max(40, round(cycle+(target-vis['hidden5_frames'])/slope)))


def relative_stage(slot, out, config, root, state, status, attempts, schedule):
    sid = slot['run_id']
    for attempt in range(attempts):
        if sid in accepted(config, root):
            break
        scale = schedule['next']()
        dest = out/f'{sid}_attempt_{attempt:02d}'
        code, wall = run(['python3', 'scripts/run_omy_expansion_relative_batch.py', '--output', dest, '--run-id', sid,
                          '--force-scale', scale], out/f'{sid}_attempt_{attempt:02d}.log')
        report = dest/sid/'validation/expansion_acceptance.json'
        detail = json.loads(report.read_text()) if report.exists() else None
        moved = detail['details']['independent_motion']['motion']['translation_m'] if detail else None
        failed = [k for k, v in detail['checks'].items() if not v] if detail else ['no_report']
        log(state, status, stage='relative_motion', run_id=sid, attempt=attempt, force_scale=scale, exit_code=code,
            wall_s=round(wall, 1), moved_m=moved, failed=failed, accepted=sid in accepted(config, root))
        schedule['update'](scale, moved, failed)


def bisect_schedule(low, high, start):
    s = {'low': low, 'high': high, 'current': start}

    def nxt():
        return round(s['current'], 3)

    def update(scale, moved, failed):
        if not failed:
            return  # keep a scale that worked for the next slot
        if moved is not None and moved < .01:
            s['low'] = scale
        else:
            s['high'] = scale  # too strong: lost occlusion or penetrated
        s['current'] = (s['low']+s['high'])/2
    return {'next': nxt, 'update': update}


def list_schedule(values):
    it = iter(values)
    return {'next': lambda: next(it), 'update': lambda *a: None}


def manipulation_stage(slot, out, config, root, state, status, pitches):
    sid = slot['run_id']
    for attempt, pitch in enumerate(pitches):
        if sid in accepted(config, root):
            break
        dest = out/f'{sid}_attempt_{attempt:02d}'
        code, wall = run(['python3', 'scripts/run_omy_expansion_manipulation.py', '--scenario', slot['scenario'], '--output', dest,
                          '--run-id', sid, '--limit', 1, '--carry-pitch', pitch], out/f'{sid}_attempt_{attempt:02d}.log')
        log(state, status, stage=slot['scenario'], run_id=sid, attempt=attempt, carry_pitch=pitch, exit_code=code,
            wall_s=round(wall, 1), accepted=sid in accepted(config, root))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--attempts', type=int, default=3)
    p.add_argument('--only', choices=['full', 'relative', 'manipulation'], action='append')
    a = p.parse_args()
    config = json.loads(CONFIG.read_text())
    root = Path(config['output_root'])
    a.output.mkdir(parents=True, exist_ok=False)
    status, state = a.output/'continuation_status.json', []
    open_slots = [s for s in config['runs'] if s['run_id'] not in accepted(config, root)]
    log(state, status, stage='start', open_slots=[s['run_id'] for s in open_slots])
    stages = a.only or ['full', 'relative', 'manipulation']
    if 'full' in stages:
        out = a.output/'full_occlusion'; out.mkdir()
        for obj in ('box', 'cylinder', 'asymmetric'):
            for slot in open_slots:
                if slot['scenario'] == 'full_occlusion' and slot['object'] == obj:
                    full_stage(slot, out, config, root, state, status, a.attempts)
    if 'relative' in stages:
        out = a.output/'relative_motion'; out.mkdir()
        banana = bisect_schedule(1.0, 3.0, 2.0)  # measured: 1x moved 1.7 mm, 3x moved 123 mm and lost the occlusion
        box = list_schedule([.9, .8, .95])       # measured: 1x penetrated the table by 5.29 mm (limit 5 mm)
        for slot in open_slots:
            if slot['scenario'] == 'relative_motion':
                relative_stage(slot, out, config, root, state, status, a.attempts, banana if slot['object'] == 'asymmetric' else box)
    if 'manipulation' in stages:
        out = a.output/'manipulation'; out.mkdir()
        for slot in open_slots:
            if slot['scenario'] == 'grasp_transport':
                manipulation_stage(slot, out, config, root, state, status, [-18, -30, -5][:a.attempts])
            elif slot['scenario'] == 'release_retreat':
                manipulation_stage(slot, out, config, root, state, status, [-20, -30, -15][:a.attempts])
    final = audit(config, root)
    with (a.output/'cohort_after_continuation.json').open('x') as f:
        json.dump(final, f, indent=2)
    log(state, status, stage='done', accepted_count=final['accepted_count'], tier_counts=final['tier_counts'],
        split_counts=final['split_counts'], missing=final['missing_slots'], issues=final['issues'])


if __name__ == '__main__':
    main()
