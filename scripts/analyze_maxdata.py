#!/usr/bin/env python3
"""Tables for the max-data retrain (docs/OMY_MAXDATA_PLAN.md): validation16 and test16 (SECOND USE).

Families: A = geometry-none, C = stage-4b C, D = max-data (seeds 42/43/44, mean over seeds), FoundationPose (original
pretrained refiner). validation16: D from this run, A / C from earlier runs; test16: all from this run.
Rows: analyze_frame_gate.run_row. c1 / c2 as in earlier stages (each family against its own static).
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row  # noqa: E402

O = ROOT/'outputs/omy_maxdata_001'
DATASET = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001')
POLICIES = ('static', 'hide-carry', 'imm-corr', 'imm-bias-sf')
FAM = {'A': [f'geometry-none-s{s}' for s in (42, 43, 44)], 'C': [f'geometry-C-s{s}' for s in (42, 43, 44)],
       'D': [f'geometry-D-s{s}' for s in (42, 43, 44)], 'FoundationPose': ['foundationpose']}
A_VAL = {'static': lambda i, m: ROOT/'outputs/omy_frame_gate_002/eval'/i/'learned'/m,
         'hide-carry': lambda i, m: ROOT/'outputs/omy_hidden_policy_001/eval'/i/'hide-carry'/m,
         'imm-corr': lambda i, m: ROOT/'outputs/omy_filter_001/eval'/i/'imm-corr'/m,
         'imm-bias-sf': lambda i, m: ROOT/'outputs/omy_bias_filter_002/eval'/i/'imm-bias-sf'/m}
VISIBLE = ('grasp_transport', 'partial_occlusion', 'relative_motion', 'release_retreat')


def folder(setname, init, pol, m):
    if setname == 'val16':
        if m.startswith('geometry-none'):
            return A_VAL[pol](init, m)
        if m.startswith('geometry-C'):
            return ROOT/'outputs/omy_scaleup_001/eval/val16'/init/pol/m
    return O/'eval'/setname/init/pol/m


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    man = json.loads((DATASET/'dataset_manifest.json').read_text())['sequences']
    seqs = {'val16': sorted(s for s, m in man.items() if m['split'] == 'validation'),
            'test16': sorted(s for s, m in man.items() if m['split'] == 'test')}
    scen = {s: man[s]['scenario'] for v in seqs.values() for s in v}
    truths = {s: Truth(DATASET, s) for v in seqs.values() for s in v}
    rows, missing = {}, []
    for setname, sl in seqs.items():
        for init in ('oracle', 'registered'):
            for fam, models in FAM.items():
                if setname == 'val16' and fam == 'FoundationPose':
                    continue
                for pol in POLICIES:
                    for m in models:
                        for s in sl:
                            f = folder(setname, init, pol, m)/s
                            if not (f/'summary.json').is_file():
                                missing.append(str(f)); continue
                            rows[(setname, init, pol, m, s)] = run_row(f, truths[s])

    def fm(setname, init, pol, fam, sel, key='mean_mm', per_seed=False):
        vals = []
        for m in FAM[fam]:
            v = [rows.get((setname, init, pol, m, s)) for s in sel]
            if not sel or any(x is None for x in v):
                return None
            vals.append(float(np.mean([x[key] for x in v])))
        return vals if per_seed else float(np.mean(vals))
    f2 = lambda v: '—' if v is None else f'{v:.2f}'
    out = ['# Max-data retrain: validation16 and test16 (test16 = SECOND USE, approved 2026-12-06)', '',
           f'Missing evaluations: {len(missing)}.', '']
    summary = {}
    for setname, sl in seqs.items():
        sc = sorted({scen[s] for s in sl})
        for init in ('oracle', 'registered'):
            out += [f'## {setname} ({init})' + (' — SECOND USE of test16' if setname == 'test16' else ''), '',
                    '| family | policy | all mm (s42/s43/s44) | ' + ' | '.join(sc) + ' | rot deg | ADD-S mm | failure clips |',
                    '|---|---|---|' + '---:|'*len(sc) + '---:|---:|---:|']
            for fam in FAM:
                if setname == 'val16' and fam == 'FoundationPose':
                    continue
                for pol in POLICIES:
                    ps = fm(setname, init, pol, fam, sl, per_seed=True)
                    if ps is None:
                        out.append(f'| {fam} | {pol} | incomplete |'); continue
                    seeds = '' if len(ps) == 1 else ' (' + '/'.join(f'{x:.2f}' for x in ps) + ')'
                    fails = sum(rows[(setname, init, pol, m, s)]['mean_mm'] > 10 or rows[(setname, init, pol, m, s)]['lost_final50']
                                for m in FAM[fam] for s in sl)
                    rot = fm(setname, init, pol, fam, sl, 'rot_deg')
                    out.append(f'| {fam} | {pol} | {np.mean(ps):.2f}{seeds} | ' +
                               ' | '.join(f2(fm(setname, init, pol, fam, [s for s in sl if scen[s] == c])) for c in sc) +
                               f" | {rot:.2f} | {fm(setname, init, pol, fam, sl, 'adds_mm'):.2f} | {fails} |")
                    summary[f'{setname}/{init}/{fam}/{pol}'] = dict(mean=float(np.mean(ps)), seeds=ps, rot=rot, fails=int(fails),
                        scenario={c: fm(setname, init, pol, fam, [s for s in sl if scen[s] == c]) for c in sc})
            out += ['', 'Paired by seed (same policy), mm, negative = better', '', '| policy | D − A | D − C | C − A |', '|---|---|---|---|']
            for pol in POLICIES:
                cells = []
                for x, y in (('D', 'A'), ('D', 'C'), ('C', 'A')):
                    px, py = fm(setname, init, pol, x, sl, per_seed=True), fm(setname, init, pol, y, sl, per_seed=True)
                    if px is None or py is None:
                        cells.append('—'); continue
                    d = [u-v for u, v in zip(px, py)]
                    cells.append(f"{np.mean(d):+.2f} ({'/'.join(f'{v:+.2f}' for v in d)})")
                out.append(f'| {pol} | ' + ' | '.join(cells) + ' |')
            out += ['', '| family | policy | c1 (full_occlusion better than own static, every seed) | c2 (worst visible scenario change ≤ 0.5 mm) |',
                    '|---|---|---|---|']
            for fam in FAM:
                if setname == 'val16' and fam == 'FoundationPose':
                    continue
                for pol in POLICIES[1:]:
                    full = [s for s in sl if scen[s] == 'full_occlusion']
                    ds, st = fm(setname, init, pol, fam, full, per_seed=True), fm(setname, init, 'static', fam, full, per_seed=True)
                    if ds is None or st is None:
                        continue
                    worst = max(u-v for c in VISIBLE if any(scen[s] == c for s in sl)
                                for u, v in zip(fm(setname, init, pol, fam, [s for s in sl if scen[s] == c], per_seed=True),
                                                fm(setname, init, 'static', fam, [s for s in sl if scen[s] == c], per_seed=True)))
                    out.append(f"| {fam} | {pol} | {'Y' if all(u < v for u, v in zip(ds, st)) else 'n'} | {'Y' if worst <= .5 else 'n'} ({worst:+.2f}) |")
            out.append('')
    out += ['## Failure clips (mean > 10 mm or lost in final 50 frames)', '',
            '| set | init | policy | model | sequence | mean mm | rot deg |', '|---|---|---|---|---|---:|---:|']
    for k, r in sorted(rows.items()):
        if r['mean_mm'] > 10 or r['lost_final50']:
            out.append(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {k[4]} | {r['mean_mm']:.1f} | {r['rot_deg']:.1f} |")
    (a.output/'tables.md').write_text('\n'.join(out)+'\n')
    (a.output/'results.json').write_text(json.dumps(dict(missing=missing, summary=summary,
        rows={'/'.join(k): v for k, v in rows.items()}), indent=1, default=str))
    print('\n'.join(out))


if __name__ == '__main__':
    main()
