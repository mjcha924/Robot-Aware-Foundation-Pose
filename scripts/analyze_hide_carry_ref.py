#!/usr/bin/env python3
"""hide-carry vs hide-hold on the reference checkpoints (docs/OMY_HIDE_CARRY_REF_PLAN.md).

Per seed and init: val16 clip-macro of the metrics in scripts/analyze_symmetry_errors.py (existing surface,
ADD-S, existing rotation, rot sym). Δ = hide-carry − hide-hold paired by seed, exact two-sided sign-flip p
over the seeds, Holm over {ADD-S, rot sym} of the oracle init. Also per-clip Δ and failure clips.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from analyze_fusion_ablation import signflip_p  # noqa: E402
from analyze_symmetry_errors import clip_metrics  # noqa: E402
from analyze_frame_gate import run_row  # noqa: E402

POL = ('hide-hold', 'hide-carry')
F = [('surf_mm', 'surface (existing)'), ('adds_mm', 'ADD-S'), ('rot_deg', 'rot (existing)'), ('rot_sym_deg', 'rot sym')]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--workers', type=int, default=8)
    a = p.parse_args()
    rp = json.loads((a.output_root/'resolved_plan.json').read_text())
    base, plan = rp['base'], rp['plan']
    seqs, seeds, inits = base['validation_sequences'], plan['seeds'], plan['inits']
    folder = lambda pol, init, k, s: a.output_root/'eval'/pol/init/'reference'/f's{k}'/s
    tasks = [(base['dataset'], str(folder(pol, init, k, s)), s) for pol in POL for init in inits for k in seeds for s in seqs]
    tasks.sort(key=lambda x: x[2])
    with ProcessPoolExecutor(a.workers) as ex:
        res = dict(ex.map(clip_metrics, tasks, chunksize=8))
    get = lambda pol, init, k, s: res[str(folder(pol, init, k, s))]

    from analyze_frame_gate import Truth
    truths = {s: Truth(base['dataset'], s) for s in seqs}
    fails = {}
    for pol in POL:
        for init in inits:
            for k in seeds:
                for s in seqs:
                    r = run_row(folder(pol, init, k, s), truths[s])
                    if r['mean_mm'] > 10 or r['final_mm'] > 50:
                        fails.setdefault(f'{pol}/{init}', []).append(dict(seed=k, clip=s, mean_mm=r['mean_mm'], final_mm=r['final_mm']))

    out = dict(seeds=seeds, summary={}, per_clip={}, failures=fails)
    md = ['# hide-carry vs hide-hold, reference checkpoints', '',
          f'Seeds {seeds}. Δ = hide-carry − hide-hold (negative = better). p = exact two-sided sign-flip over {len(seeds)} seeds. '
          'Metric definitions: scripts/analyze_symmetry_errors.py. Test16 not opened.', '']
    for init in inits:
        md += [f'## {init} init' + (' (PRIMARY)' if init == 'oracle' else ''), '',
               '| metric | hide-hold | hide-carry | Δ mean | improved | p | Δ per seed |', '|---|---:|---:|---:|---:|---:|---|']
        for f, label in F:
            v = {pol: np.array([np.mean([get(pol, init, k, s)[f] for s in seqs]) for k in seeds]) for pol in POL}
            d = v['hide-carry'] - v['hide-hold']
            e = dict(hide_hold=float(v['hide-hold'].mean()), hide_carry=float(v['hide-carry'].mean()), mean=float(d.mean()),
                     improved=int((d < 0).sum()), p=signflip_p(d), per_seed=dict(zip(map(str, seeds), d.tolist())))
            out['summary'][f'{init}/{f}'] = e
            md.append(f'| {label} | {e["hide_hold"]:.3f} | {e["hide_carry"]:.3f} | {e["mean"]:+.3f} | {e["improved"]}/{len(seeds)} | '
                      f'{e["p"]:.4f} | {" ".join(f"{x:+.2f}" for x in d)} |')
        md += ['', '| clip | ADD-S hold | ADD-S carry | Δ ADD-S | rot sym hold | rot sym carry | worse seeds (ADD-S) |', '|---|---:|---:|---:|---:|---:|---:|']
        for s in seqs:
            h = [get('hide-hold', init, k, s) for k in seeds]; c = [get('hide-carry', init, k, s) for k in seeds]
            dd = np.array([y['adds_mm'] - x['adds_mm'] for x, y in zip(h, c)])
            row = dict(adds_hold=float(np.mean([x['adds_mm'] for x in h])), adds_carry=float(np.mean([x['adds_mm'] for x in c])),
                       rot_hold=float(np.mean([x['rot_sym_deg'] for x in h])), rot_carry=float(np.mean([x['rot_sym_deg'] for x in c])),
                       worse=int((dd > 1e-9).sum()))
            out['per_clip'][f'{init}/{s}'] = row
            md.append(f'| {s} | {row["adds_hold"]:.2f} | {row["adds_carry"]:.2f} | {row["adds_carry"]-row["adds_hold"]:+.2f} | '
                      f'{row["rot_hold"]:.2f} | {row["rot_carry"]:.2f} | {row["worse"]} |')
        md.append('')
    prim = sorted(((f, out['summary'][f'oracle/{f}']['p']) for f in ('adds_mm', 'rot_sym_deg')), key=lambda x: x[1])
    running = 0.
    md += ['## Primary decision (oracle)', '', '| metric | Δ mean | p | Holm p | improvement (Δ<0, p<0.05) |', '|---|---:|---:|---:|---|']
    for i, (f, pv) in enumerate(prim):
        running = max(running, min(1., (len(prim) - i) * pv)); e = out['summary'][f'oracle/{f}']; e['holm_p'] = running
        md.append(f'| {f} | {e["mean"]:+.3f} | {pv:.4f} | {running:.4f} | {"yes" if e["mean"] < 0 and pv < .05 else "no"} |')
    md += ['', '## Failure clips (mean > 10 mm or final > 50 mm, existing metric)', '']
    for key in sorted(fails):
        md.append(f'- {key}: ' + ', '.join(f'{x["clip"]} s{x["seed"]} ({x["mean_mm"]:.1f} / {x["final_mm"]:.1f} mm)' for x in fails[key]))
    if not fails:
        md.append('- none')
    a.output.mkdir(parents=True, exist_ok=False)
    (a.output/'tables.md').write_text('\n'.join(md) + '\n')
    (a.output/'results.json').write_text(json.dumps(out, indent=1))
    print('wrote', a.output)


if __name__ == '__main__':
    main()
