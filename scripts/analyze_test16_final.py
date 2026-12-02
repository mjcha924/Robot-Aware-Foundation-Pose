#!/usr/bin/env python3
"""test16 final tables (docs/OMY_TEST16_FINAL_PLAN.md). Same metrics as the validation analyses (analyze_frame_gate.run_row).

Models: FoundationPose and geometry fusion without gate (omy_frame_gate_002 none s42-44 and omy_retrain_5080_001 geometry
s42-44; s44 identical training in both, counted once in the geometry mean). Rules static / hide-hold / hide-carry.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row  # noqa: E402

DATASET = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001')
MODELS = ['foundationpose', 'geometry-none-s42', 'geometry-none-s43', 'geometry-none-s44',
          'temporal-geometry-s42', 'temporal-geometry-s43', 'temporal-geometry-s44']
GEOM_UNIQUE = ['geometry-none-s42', 'geometry-none-s43', 'geometry-none-s44', 'temporal-geometry-s42', 'temporal-geometry-s43']
RULES = ('static', 'hide-hold', 'hide-carry')
VISIBLE_SCEN = ('grasp_transport', 'partial_occlusion', 'relative_motion', 'release_retreat')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT/'outputs/omy_test16_final_001')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    man = json.loads((DATASET/'dataset_manifest.json').read_text())['sequences']
    test = sorted(s for s, m in man.items() if m['split'] == 'test')
    scen = {s: man[s]['scenario'] for s in test}
    truths = {s: Truth(DATASET, s) for s in test}
    rows, identity_fail, missing = {}, [], []
    load = lambda q: np.array([json.loads(l)['T_camera_mesh'] for l in q.read_text().splitlines()])
    for init in ('oracle', 'registered'):
        for m in MODELS:
            for rule in RULES:
                for s in test:
                    f = a.root/'eval'/init/rule/m/s
                    if not (f/'summary.json').is_file():
                        missing.append(str(f)); continue
                    r = run_row(f, truths[s])
                    if rule != 'static':
                        pr = [json.loads(l) for l in (f/'policy.jsonl').read_text().splitlines()]
                        r['hidden_frames'] = int(sum(x['hidden'] for x in pr))
                        if not r['hidden_frames'] and not np.array_equal(load(f/'poses.jsonl'), load(a.root/'eval'/init/'static'/m/s/'poses.jsonl')):
                            identity_fail.append(str(f))
                    rows[(init, m, rule, s)] = r
    scen_names = sorted(set(scen.values()))
    mean = lambda init, m, rule, key='mean_mm', sub=None: float(np.mean([rows[(init, m, rule, s)][key] for s in test if sub is None or scen[s] in sub]))
    fail = lambda init, m, rule: sum(rows[(init, m, rule, s)]['mean_mm'] > 10 or rows[(init, m, rule, s)]['lost_final50'] for s in test)
    out = ['# test16 final: static vs hide-hold vs hide-carry', '',
           f'Test clips: {len(test)}. Missing: {len(missing)}. Clips with no hidden frame that differ from static: {len(identity_fail)}.', '']
    result = dict(test=test, missing=missing, identity_fail=identity_fail, runs={}, summary={})
    for init in ('oracle', 'registered'):
        out += [f'## {init} init: clip-macro surface error mm', '',
                '| model | rule | all | ' + ' | '.join(scen_names) + ' | rot deg | trans mm | ADD-S mm | lost_final50 | clean/rec/spin/lost | failure clips |',
                '|---|---|' + '---:|'*(len(scen_names)+4) + '---:|---|---:|']
        for m in MODELS:
            for rule in RULES:
                rs = [rows[(init, m, rule, s)] for s in test]
                oc = '/'.join(str(sum(r['outcome'] == k for r in rs)) for k in ('clean', 'recovered', 'spin', 'lost'))
                out.append(f'| {m} | {rule} | {mean(init, m, rule):.2f} | ' + ' | '.join(f'{mean(init, m, rule, sub=(c,)):.2f}' for c in scen_names) +
                           f" | {mean(init, m, rule, 'rot_deg'):.2f} | {mean(init, m, rule, 'trans_mm'):.2f} | {mean(init, m, rule, 'adds_mm'):.2f} | {sum(r['lost_final50'] for r in rs)}/{len(test)} | {oc} | {fail(init, m, rule)} |")
                result['runs'][f'{init}/{rule}/{m}'] = {s: rows[(init, m, rule, s)] for s in test}
        out += ['', f'### {init}: summary (geometry = mean ± sd over 5 unique checkpoints)', '',
                '| rule | FoundationPose all | geometry all | FoundationPose full_occlusion | geometry full_occlusion | FP rot deg | geometry rot deg | failure clips FP / geometry (sum of 5) |',
                '|---|---:|---:|---:|---:|---:|---:|---|']
        for rule in RULES:
            g = [mean(init, m, rule) for m in GEOM_UNIQUE]; gf = [mean(init, m, rule, sub=('full_occlusion',)) for m in GEOM_UNIQUE]
            gr = [mean(init, m, rule, 'rot_deg') for m in GEOM_UNIQUE]
            out.append(f"| {rule} | {mean(init, 'foundationpose', rule):.2f} | {np.mean(g):.2f} ± {np.std(g):.2f} | {mean(init, 'foundationpose', rule, sub=('full_occlusion',)):.2f} | "
                       f"{np.mean(gf):.2f} ± {np.std(gf):.2f} | {mean(init, 'foundationpose', rule, 'rot_deg'):.2f} | {np.mean(gr):.2f} ± {np.std(gr):.2f} | "
                       f"{fail(init, 'foundationpose', rule)} / {sum(fail(init, m, rule) for m in GEOM_UNIQUE)} |")
            result['summary'][f'{init}/{rule}'] = dict(fp=mean(init, 'foundationpose', rule), geometry=g, fp_full=mean(init, 'foundationpose', rule, sub=('full_occlusion',)), geometry_full=gf)
        out += ['', f'### {init}: paired rule − static per checkpoint (mm; negative = better)', '',
                '| model | rule | all | full_occlusion | worst visible-scenario change | rot deg |', '|---|---|---:|---:|---:|---:|']
        for m in MODELS:
            for rule in RULES[1:]:
                d = lambda key='mean_mm', sub=None: mean(init, m, rule, key, sub)-mean(init, m, 'static', key, sub)
                worst = max(d(sub=(c,)) for c in VISIBLE_SCEN if c in scen_names)
                out.append(f"| {m} | {rule} | {d():+.2f} | {d(sub=('full_occlusion',)):+.2f} | {worst:+.2f} | {d('rot_deg'):+.2f} |")
        out.append('')
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output/'tables.md').write_text('\n'.join(out)+'\n')
    (a.output/'results.json').write_text(json.dumps(result, indent=1, default=float))
    print('\n'.join(out))
    if identity_fail or missing:
        raise SystemExit(f'identity failures {len(identity_fail)}, missing {len(missing)}')


if __name__ == '__main__':
    main()
