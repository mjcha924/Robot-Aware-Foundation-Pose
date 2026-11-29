"""Amendment 2026-11-29: score full-occlusion samples under near-full occlusion.

Writes validation/expansion_acceptance_near_full_005.json and _010.json next to the
original strict report. Existing files are never replaced (open mode 'x'); a sample
that already has a report for a tier is skipped. All other checks are unchanged:
the validator reuses the sample's own technical acceptance and recovery-tail checks.
"""
import argparse
import json
from pathlib import Path

from validate_omy_expansion import evaluate

TIERS = ((0.05, 'expansion_acceptance_near_full_005.json'), (0.10, 'expansion_acceptance_near_full_010.json'))


def reevaluate(sample, stratum):
    rows = []
    for limit, name in TIERS:
        out = sample/'validation'/name
        if out.exists():
            rows.append({'sample': str(sample), 'tier': name, 'status': 'exists', 'passed': json.loads(out.read_text()).get('passed')})
            continue
        report = evaluate(sample, 'full_occlusion', stratum, limit)
        with out.open('x') as f:
            json.dump(report, f, indent=2)
        rows.append({'sample': str(sample), 'tier': name, 'status': 'written', 'passed': report['passed'],
                     'hidden_s': report['details']['hidden_interval_summary']['longest_full_occlusion_s'],
                     'failed': [k for k, v in report['checks'].items() if not v]})
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, default=Path('configs/omy_tracking/expansion_90_20261129.json'))
    p.add_argument('--run-id', action='append')
    p.add_argument('--log', type=Path)
    a = p.parse_args()
    config = json.loads(a.config.read_text())
    slots = {r['run_id']: r for r in config['runs'] if r['scenario'] == 'full_occlusion'}
    rows = []
    for manifest in sorted(Path(config['output_root']).rglob('manifest.json')):
        sid = json.loads(manifest.read_text()).get('sequence_id')
        sample = manifest.parent
        if sid not in slots or (a.run_id and sid not in a.run_id):
            continue
        if not (sample/'validation/acceptance.json').exists() or not (sample/'validation/geometry_replay.json').exists():
            continue
        rows += reevaluate(sample, slots[sid]['occlusion_duration_stratum_s'])
    text = '\n'.join(json.dumps(r) for r in rows)
    print(text)
    if a.log:
        with a.log.open('a') as f:
            f.write(text + '\n')


if __name__ == '__main__':
    main()
