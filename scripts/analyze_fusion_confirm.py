#!/usr/bin/env python3
"""Stage-2 confirmation of omy_fusion_ablation (docs/OMY_FUSION_ABLATION_PLAN.md).

Combines the stage-1 root (seeds 42-45) and the stage-2 root (seeds 46-49) for the arms carried into
stage 2 and reports, per policy/init and metric, the 8 paired seed differences arm - reference, their
mean, the number of improving seeds and the two-sided exact sign-flip p (minimum 2/256 = 0.0078).
The plan did not fix a significance level; p < 0.05 is used as the conventional threshold and a Holm
correction over the arms x {surface, rotation} of the primary comparison is reported alongside.
"""
import argparse
import itertools
import json
import time
from pathlib import Path
import numpy as np
from analyze_fusion_ablation import Truth, row, signflip_p


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output-roots', type=Path, nargs='+', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    plans = [json.loads((r/'resolved_plan.json').read_text()) for r in a.output_roots]
    base = plans[0]['base']; seqs = base['validation_sequences']
    arms = list(plans[-1]['plan']['arms']); inits = plans[0]['plan']['inits']; policies = list(plans[0]['plan']['policies'])
    where = {s: r for r, pl in zip(a.output_roots, plans) for s in pl['plan']['seeds']}
    seeds = sorted(where)
    truths = {s: Truth(base['dataset'], s) for s in seqs}
    cache = {}

    def macro(policy, init, name, seed, field):
        key = (policy, init, name, seed)
        if key not in cache:
            folder = where[seed]/'eval'/policy/init/name/f's{seed}'
            cache[key] = {s: row(folder/s, truths[s]) for s in seqs}
        return float(np.nanmean([cache[key][s][field] for s in seqs]))

    metrics = [('mean_mm', 'surface mm'), ('rot_deg', 'rotation deg'), ('visible_mm', 'visible surface mm'), ('visible_rot_deg', 'visible rotation deg')]
    res, md = {}, ['# Fusion ablation stage 2: seeds ' + ', '.join(map(str, seeds)) + ' combined', '',
                   'Δ = arm − reference per seed (negative = better). p = exact two-sided sign-flip over 8 seeds (minimum 0.0078). '
                   'Holm is applied over the arms × {surface, rotation} of the primary comparison only.', '']
    for policy, init in itertools.product(policies[::-1], inits):
        tag = f'{policy}/{init}'
        md += [f'## {policy}, {init} init' + (' (PRIMARY)' if tag == 'hide-hold/oracle' else ''), '',
               '| arm | metric | reference | arm | Δ mean | Δ sd | improved seeds | p | Δ per seed |', '|---|---|---:|---:|---:|---:|---:|---:|---|']
        for name, (f, label) in itertools.product(arms, metrics):
            ref = np.array([macro(policy, init, 'reference', s, f) for s in seeds])
            arm = np.array([macro(policy, init, name, s, f) for s in seeds])
            d = arm - ref
            e = dict(reference=float(ref.mean()), arm=float(arm.mean()), mean=float(d.mean()), sd=float(d.std(ddof=1)),
                     improved=int((d < 0).sum()), p=signflip_p(d), per_seed=dict(zip(map(str, seeds), d.tolist())))
            res[f'{tag}/{name}/{f}'] = e
            md.append(f'| {name} | {label} | {e["reference"]:.2f} | {e["arm"]:.2f} | {e["mean"]:+.3f} | {e["sd"]:.3f} | {e["improved"]}/{len(seeds)} | '
                      f'{e["p"]:.4f} | {" ".join(f"{x:+.2f}" for x in d)} |')
        md.append('')
    prim = sorted(((k, v['p']) for k, v in res.items() if k.startswith('hide-hold/oracle/') and k.endswith(('/mean_mm', '/rot_deg'))), key=lambda x: x[1])
    m, holm, running = len(prim), {}, 0.
    for i, (k, pv) in enumerate(prim):
        running = max(running, min(1., (m - i) * pv)); holm[k] = running
    md += ['## Primary decision (hide-hold, oracle)', '', '| arm / metric | Δ mean | improved | p | Holm p | p < 0.05 |', '|---|---:|---:|---:|---:|---|']
    for k, pv in prim:
        res[k]['holm_p'] = holm[k]
        md.append(f'| {k.split("/", 2)[2]} | {res[k]["mean"]:+.3f} | {res[k]["improved"]}/{len(seeds)} | {pv:.4f} | {holm[k]:.4f} | {"yes" if pv < .05 else "no"} |')
    out = a.output
    if out.exists():
        out = out.with_name(out.name + '-' + time.strftime('%Y%m%d-%H%M%S'))
    out.mkdir(parents=True)
    (out/'tables.md').write_text('\n'.join(md) + '\n')
    (out/'results.json').write_text(json.dumps(dict(seeds=seeds, roots={str(s): str(r) for s, r in where.items()}, results=res), indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
