#!/usr/bin/env python3
"""Build the fixed IMM parameters (docs/OMY_IMM_FILTER_PLAN.md) from the TRAIN-only statistics. Usage: <out_dir>"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
F = ROOT/'outputs/omy_filter_001/measurement_noise/frames.jsonl'
MS = ROOT/'docs/results/omy_filter_001/mode_stats.json'
BINS = [0, .2, .4, .6, .7, .8, .85, .9, .95]
CORR = [(0, .4, .81), (.4, .7, .74), (.7, .85, .56), (.85, 1.01, .54)]   # lag-3 correlations (plan)
rows = [json.loads(l) for l in F.read_text().splitlines()]
ms = json.loads(MS.read_text())
r_t, r_r = [], []
hi = BINS[1:]+[1.0001]
for lo, up in zip(BINS, hi):
    s = [r for r in rows if lo <= r['h'] < up and r['p_t'] < 5]
    r_t.append(float(np.concatenate([r['z_res'] for r in s]).std()))
    rot = [r['z_r'] for r in s if r['obj'] == 'asymmetric']
    r_r.append(float(np.percentile(rot, 50)*1.4826) if rot else None)
for k in range(len(r_r)):           # nearest populated bin
    if r_r[k] is None:
        r_r[k] = next(r_r[j] for j in sorted(range(len(r_r)), key=lambda j: abs(j-k)) if r_r[j] is not None)
scale = []
for lo in BINS:
    c = next(c for a, b, c in CORR if a <= lo < b); rho = c**(1/3); scale.append((1+rho)/(1-rho))
t = ms['transitions']
sw = lambda d: [[1-d['p_static_to_attached'], d['p_static_to_attached']], [d['p_attached_to_static'], 1-d['p_attached_to_static']]]
base = dict(switch_closed=sw(t['closed']), switch_open=sw(t['open']),
            q_rot_deg={0: ms['process_static']['rot_std_deg'], 1: ms['process_attached']['rot_std_deg']},
            q_trans_mm={0: ms['process_static']['trans_std_mm'], 1: ms['process_attached']['trans_std_mm']},
            r_bins=BINS, r_trans_mm=r_t, r_rot_deg=r_r)
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for name, extra in (('imm', {}), ('imm-corr', dict(r_scale=scale))):
    with open(out/f'{name}.json', 'x') as f:
        json.dump(dict(base, **extra, note='TRAIN only; docs/OMY_IMM_FILTER_PLAN.md'), f, indent=1)
print(json.dumps(dict(base, r_scale=scale), indent=1))
