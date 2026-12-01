#!/usr/bin/env python3
"""Rollout bank statistics and freeze (design doc section 9.6).

Writes the freeze file only when every producer's check report shows zero mismatches; otherwise
exits non-zero so training cannot start. Error sizes are diagnostics only (never used to select).
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resolved-plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    r = json.loads(a.resolved_plan.read_text())
    root = Path(r['output_root'])
    E = Path(r['dataset']); em = json.loads((E/'dataset_manifest.json').read_text())['sequences']
    base = json.loads((Path(r['train_cache'])/'manifest.json').read_text())
    anchors = {(x['sequence'], x['frame_index']) for x in base['sample_records']}
    scen = {s: em[s]['scenario'] if s in em else 'pilot' for s in r['train_sequences']}
    report, problems = dict(producers={}, base_anchors=len(anchors)), []
    vis_cache = {}
    def visible(seq, i):
        if seq not in em:
            return None
        if seq not in vis_cache:
            vis_cache[seq] = [f['visible_fraction'] for f in json.loads((E/em[seq]['path']/'validation/geometry_replay.json').read_text())['frames']]
        return vis_cache[seq][i]
    for prod in r['producers']:
        cache = root/'bank'/'cache'/f'{prod}-rollout-train'
        m = json.loads((cache/'manifest.json').read_text())
        check = json.loads((root/'bank'/f'check-{prod}.json').read_text())
        mism = check['cache']['mismatches']
        if any(mism.values()):
            problems.append(f'{prod}: cache mismatches {mism}')
        worst_link = max(v['max_abs_diff_vs_propagated_previous_prediction'] for v in check['rollout'].values())
        if worst_link > 1e-5:
            problems.append(f'{prod}: hypothesis linkage differs by {worst_link}')
        recs = m['sample_records']
        keys = {(x['sequence'], x['frame_index']) for x in recs}
        t = np.array([x['hypothesis_translation_error_m'] for x in recs])*1000
        rot = np.array([x['hypothesis_rotation_error_deg'] for x in recs])
        diam = {g['sequence']: g['diameter_m']*1000 for g in m['geometries']}
        far = np.array([x['hypothesis_translation_error_m']*1000 > .1*diam[x['sequence']] for x in recs])
        by = defaultdict(list)
        for x, f in zip(recs, far):
            by[scen[x['sequence']]].append(f)
        hidden = [visible(x['sequence'], x['frame_index']) for x in recs]
        hv = [h for h in hidden if h is not None]
        report['producers'][prod] = dict(
            samples=len(recs), anchors_covered=len(keys & anchors), anchors_missing=len(anchors - keys),
            invalid=dict(Counter(x['reason'] for x in m['rollout']['invalid'])),
            translation_error_mm={q: float(np.quantile(t, q)) for q in (.5, .9, .99, 1.)},
            rotation_error_deg={q: float(np.quantile(rot, q)) for q in (.5, .9, .99, 1.)},
            fraction_beyond_10pct_diameter=float(far.mean()),
            beyond_10pct_by_scenario={k: dict(fraction=float(np.mean(v)), samples=len(v)) for k, v in sorted(by.items())},
            samples_with_object_hidden_lt5pct=int(sum(h < .05 for h in hv)), samples_with_visibility_known=len(hv),
            check=dict(mismatches=mism, heads_equal_base=check['cache']['heads_equal_base'], rerender=check['cache']['rerender'],
                       max_link_diff=worst_link),
            manifest_sha256=sha(cache/'manifest.json'), heads_sha256=sha(cache/'heads.pt'))
        if not check['cache']['heads_equal_base']:
            problems.append(f'{prod}: heads.pt differs from the base cache (must be the original pretrained heads)')
    report['previous_perturbation_reference'] = 'base cache: previous GT + N(0, 1 cm) translation, N(0, 10 deg) rotation'
    report['problems'] = problems
    print(json.dumps(report, indent=1))
    if problems:
        (a.output.with_name('bank_summary_FAILED.json')).write_text(json.dumps(report, indent=1))
        raise SystemExit('bank checks failed: ' + '; '.join(problems))
    with a.output.open('x') as f:
        json.dump(dict(report, frozen_at=__import__('time').strftime('%Y-%m-%dT%H:%M:%S%z')), f, indent=1)


if __name__ == '__main__':
    main()
