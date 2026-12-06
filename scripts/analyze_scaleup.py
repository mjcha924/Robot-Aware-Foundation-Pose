#!/usr/bin/env python3
"""Tables for the stage-4b scale-up (docs/OMY_SCALEUP_PLAN.md).

Families: A = geometry-none (existing), B = + new OMY, C = + new OMY + Franka (seeds 42/43/44, mean over seeds), and
FoundationPose (reference, not retrained). Held-out sets from outputs/omy_scaleup_001/pool_v2/pool.json; validation16 for
B/C from this run and for A from the existing stage-3/3d runs (paths in A_VAL). Rows: analyze_frame_gate.run_row.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row  # noqa: E402
from analyze_newdata import DerivedTruth  # noqa: E402

O = ROOT/'outputs/omy_scaleup_001'
DATASET = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001')
POLICIES = ('static', 'hide-carry', 'imm-corr', 'imm-bias-sf')
FAM = {'A': [f'geometry-none-s{s}' for s in (42, 43, 44)], 'B': [f'geometry-B-s{s}' for s in (42, 43, 44)],
       'C': [f'geometry-C-s{s}' for s in (42, 43, 44)], 'FoundationPose': ['foundationpose']}
A_VAL = {'static': lambda i, m: ROOT/'outputs/omy_frame_gate_002/eval'/i/'learned'/m,
         'hide-carry': lambda i, m: ROOT/'outputs/omy_hidden_policy_001/eval'/i/'hide-carry'/m,
         'imm-corr': lambda i, m: ROOT/'outputs/omy_filter_001/eval'/i/'imm-corr'/m,
         'imm-bias-sf': lambda i, m: ROOT/'outputs/omy_bias_filter_002/eval'/i/'imm-bias-sf'/m}
SCEN = ('grasp_transport', 'partial_occlusion', 'release_retreat', 'full_occlusion', 'relative_motion')


def scenario(name):
    return next(c for c in SCEN if c in name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    pool = json.loads((O/'pool_v2/pool.json').read_text())['sequences']
    by_name = {r['name']: r for r in pool}
    held = [r for r in pool if r['split'] == 'heldout']
    sets = {'heldout-OMY': [r['name'] for r in held if r['robot'] == 'omy'],
            'heldout-Franka': [r['name'] for r in held if r['robot'] == 'franka']}
    truths = {}
    for r in held:
        parent = by_name[r['name'].split('__lighting_')[0]]
        truths[r['name']] = DerivedTruth(r['path'], parent['path'])
    man = json.loads((DATASET/'dataset_manifest.json').read_text())['sequences']
    val = sorted(s for s, m in man.items() if m['split'] == 'validation')    # split field only; test16 never read
    for s in val:
        truths[s] = Truth(DATASET, s)
    vscen = {s: man[s]['scenario'] for s in val}
    rows, missing = {}, []

    def folder(setname, init, pol, m):
        if setname == 'val16' and m.startswith('geometry-none'):
            return A_VAL[pol](init, m)
        return O/'eval'/('heldout' if setname.startswith('heldout') else 'val16')/init/pol/m
    plan = [(k, 'oracle', seqs) for k, seqs in sets.items()] + [('val16', i, val) for i in ('oracle', 'registered')]
    for setname, init, seqs in plan:
        for fam, models in FAM.items():
            if setname == 'val16' and fam == 'FoundationPose':
                continue
            for pol in POLICIES:
                for m in models:
                    for s in seqs:
                        f = folder(setname, init, pol, m)/s
                        if not (f/'summary.json').is_file():
                            missing.append(str(f)); continue
                        rows[(setname, init, pol, m, s)] = run_row(f, truths[s])
    scen_of = lambda s: vscen.get(s) or scenario(s)

    def fmean(setname, init, pol, fam, sel, key='mean_mm', per_seed=False):
        vals = []
        for m in FAM[fam]:
            v = [rows.get((setname, init, pol, m, s)) for s in sel]
            if not sel or any(x is None for x in v):
                return None
            vals.append(float(np.mean([x[key] for x in v])))
        return vals if per_seed else float(np.mean(vals))
    f2 = lambda v: '—' if v is None else f'{v:.2f}'
    out = ['# Stage 4b scale-up: held-out data and validation16', '', f'Missing evaluations: {len(missing)}.',
           'All held-out runs use oracle-first-frame init. FoundationPose is not retrained (reference).', '']
    summary = {}
    for setname, init, seqs in plan:
        sc = sorted({scen_of(s) for s in seqs})
        views = [('all', seqs)]
        if setname == 'heldout-OMY':
            views.append(('without overhead camera (supplementary)', [s for s in seqs if 'view_overhead' not in s]))
        for vname, sel in views:
            out += [f'## {setname} ({init}), {vname}: {len(sel)} sequences', '',
                    '| family | policy | all mm (s42/s43/s44) | ' + ' | '.join(sc) + ' | rot deg | ADD-S mm | failure clips |',
                    '|---|---|---|' + '---:|'*len(sc) + '---:|---:|---:|']
            for fam in FAM:
                if setname == 'val16' and fam == 'FoundationPose':
                    continue
                for pol in POLICIES:
                    ps = fmean(setname, init, pol, fam, sel, per_seed=True)
                    if ps is None:
                        out.append(f'| {fam} | {pol} | incomplete |'); continue
                    seeds = '' if len(ps) == 1 else ' (' + '/'.join(f'{x:.2f}' for x in ps) + ')'
                    fails = sum(rows[(setname, init, pol, m, s)]['mean_mm'] > 10 or rows[(setname, init, pol, m, s)]['lost_final50']
                                for m in FAM[fam] for s in sel)
                    out.append(f'| {fam} | {pol} | {np.mean(ps):.2f}{seeds} | ' +
                               ' | '.join(f2(fmean(setname, init, pol, fam, [s for s in sel if scen_of(s) == c])) for c in sc) +
                               f" | {fmean(setname, init, pol, fam, sel, 'rot_deg'):.2f} | {fmean(setname, init, pol, fam, sel, 'adds_mm'):.2f} | {fails} |")
                    summary[f'{setname}/{init}/{vname}/{fam}/{pol}'] = dict(mean=float(np.mean(ps)), seeds=ps,
                        rot=fmean(setname, init, pol, fam, sel, 'rot_deg'), fails=int(fails))
            out += ['', f'Paired by seed (same policy), mm, negative = better: B − A, C − B, C − A', '',
                    '| policy | B − A | C − B | C − A |', '|---|---|---|---|']
            for pol in POLICIES:
                cells = []
                for x, y in (('B', 'A'), ('C', 'B'), ('C', 'A')):
                    px, py = fmean(setname, init, pol, x, sel, per_seed=True), fmean(setname, init, pol, y, sel, per_seed=True)
                    if px is None or py is None:
                        cells.append('—'); continue
                    d = [u-v for u, v in zip(px, py)]
                    cells.append(f"{np.mean(d):+.2f} ({'/'.join(f'{v:+.2f}' for v in d)})")
                out.append(f'| {pol} | ' + ' | '.join(cells) + ' |')
            out.append('')
    # validation16 c1 / c2 per family (each family against its own static)
    out += ['## validation16 criteria per family (own static): c1 full_occlusion better for every seed; c2 no visible scenario worse by > 0.5 mm', '',
            '| init | family | policy | c1 | c2 (worst visible change) |', '|---|---|---|---|---|']
    for init in ('oracle', 'registered'):
        for fam in ('A', 'B', 'C'):
            for pol in POLICIES[1:]:
                full = [s for s in val if vscen[s] == 'full_occlusion']
                ds = fmean('val16', init, pol, fam, full, per_seed=True); st = fmean('val16', init, 'static', fam, full, per_seed=True)
                if ds is None or st is None:
                    out.append(f'| {init} | {fam} | {pol} | incomplete | |'); continue
                c1 = all(u < v for u, v in zip(ds, st))
                worst = max(u-v for c in ('grasp_transport', 'partial_occlusion', 'relative_motion', 'release_retreat')
                            for u, v in zip(fmean('val16', init, pol, fam, [s for s in val if vscen[s] == c], per_seed=True),
                                            fmean('val16', init, 'static', fam, [s for s in val if vscen[s] == c], per_seed=True)))
                out.append(f"| {init} | {fam} | {pol} | {'Y' if c1 else 'n'} | {'Y' if worst <= .5 else 'n'} ({worst:+.2f}) |")
    out += ['', '## Failure clips (mean > 10 mm or lost in final 50 frames)', '',
            '| set | init | policy | model | sequence | mean mm | rot deg |', '|---|---|---|---|---|---:|---:|']
    for k, r in sorted(rows.items()):
        if r['mean_mm'] > 10 or r['lost_final50']:
            out.append(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {k[4]} | {r['mean_mm']:.1f} | {r['rot_deg']:.1f} |")
    (a.output/'tables.md').write_text('\n'.join(out)+'\n')
    (a.output/'results.json').write_text(json.dumps(dict(missing=missing, summary=summary,
        rows={'/'.join(k): v for k, v in rows.items()}), indent=1, default=str))
    print('\n'.join(out[:400]))


if __name__ == '__main__':
    main()
