#!/usr/bin/env python3
"""Stage-3c bias parameters (docs/OMY_BIAS_FILTER_PLAN.md). CPU, TRAIN teacher-forced measurements only.

Per refiner and h bin (bin of frame k by h at the start pose), over consecutive frames of the same sequence:
c_l = mean over axes and pairs of e_k * e_{k-l} (l = 0, 1, 2), e = refinement error (rotation body deg, translation mm).
AR(1) bias + white noise: a = c2/c1 (clipped [0, 0.999]), s_b^2 = c1/a, s_v^2 = max(c0 - s_b^2, floor^2).
Writes params with the stage-3 IMM fields (Q, switching from imm.json) plus the bias tables, and an old-vs-new stability table.
"""
import argparse
import glob
import json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
BINS = [0, .2, .4, .6, .7, .8, .85, .9, .95]
FLOOR = dict(rot=.05, trans=.1)


def load(dirs):
    seqs = {}
    for d in dirs:
        for f in sorted(glob.glob(str(Path(d)/'*.jsonl'))):
            rows = [json.loads(l) for l in open(f)]
            seqs[Path(f).stem] = rows
    return seqs


def fit(seqs):
    acc = {g: [[[] for _ in range(3)] for _ in BINS] for g in ('rot', 'trans')}
    for rows in seqs.values():
        rows = sorted(rows, key=lambda r: r['frame'])
        idx = {r['frame']: r for r in rows}
        for r in rows:
            k = min(max(int(np.searchsorted(BINS, r['feat']['h_s'], side='right'))-1, 0), len(BINS)-1)
            e = dict(rot=np.degrees(r['err_rot_body']), trans=np.asarray(r['err_trans_cam'])*1000)
            for lag in (0, 1, 2):
                p = idx.get(r['frame']-lag)
                if p is None:
                    continue
                ep = dict(rot=np.degrees(p['err_rot_body']), trans=np.asarray(p['err_trans_cam'])*1000)
                for g in ('rot', 'trans'):
                    acc[g][k][lag].append(float(np.mean(e[g]*ep[g])))
    out = dict(bins=BINS)
    for g in ('rot', 'trans'):
        a_, sb, sv, n, c = [], [], [], [], []
        for k in range(len(BINS)):
            cs = [np.mean(acc[g][k][l]) if acc[g][k][l] else np.nan for l in range(3)]
            c0, c1, c2 = cs
            if not np.isfinite(c0):
                a_.append(np.nan); sb.append(np.nan); sv.append(np.nan); n.append(0); c.append(cs); continue
            a = float(np.clip(c2/c1, 0, .999)) if c1 > 0 and c2 > 0 else 0.
            b2 = c1/a if a > 0 else 0.
            b2 = min(b2, c0)
            a_.append(a); sb.append(float(np.sqrt(b2))); sv.append(float(np.sqrt(max(c0-b2, FLOOR[g]**2)))); n.append(len(acc[g][k][0])); c.append([float(x) for x in cs])
        out[g] = dict(a=a_, s_b=sb, s_v=sv, n=n, c012=c)
    # empty bins: nearest populated bin below
    for g in ('rot', 'trans'):
        for key in ('a', 's_b', 's_v'):
            v = out[g][key]
            for k in range(len(v)):
                if not np.isfinite(v[k]):
                    v[k] = next(v[j] for j in range(k-1, -1, -1) if np.isfinite(v[j]))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--refiner', required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--old', type=Path, help='measurement dir of the 86 old TRAIN sequences (default: omy_learned_r_001/measurements/<refiner>)')
    p.add_argument('--new', type=Path, help='measurement dir of the 31 extra TRAIN sequences (default: omy_bias_filter_001/measurements_extra/<refiner>)')
    a = p.parse_args()
    old = [a.old or ROOT/'outputs/omy_learned_r_001/measurements'/a.refiner]
    new = [a.new or ROOT/'outputs/omy_bias_filter_001/measurements_extra'/a.refiner]
    fo, fn, fa = fit(load(old)), fit(load(new)), fit(load(old+new))
    base = json.loads((ROOT/'docs/results/omy_filter_001/params/imm.json').read_text())
    params = dict(base, bias=dict(bins=BINS, a_rot=fa['rot']['a'], a_trans=fa['trans']['a'], s_b_rot_deg=fa['rot']['s_b'],
                                  s_b_trans_mm=fa['trans']['s_b'], s_v_rot_deg=fa['rot']['s_v'], s_v_trans_mm=fa['trans']['s_v'],
                                  n=fa['trans']['n']),
                  note=f'TRAIN only; docs/OMY_BIAS_FILTER_PLAN.md; refiner {a.refiner}; {len(load(old))} old + {len(load(new))} new sequences')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with open(a.output, 'x') as f:
        f.write(json.dumps(params, indent=1))
    lines = [f'# Bias fit, {a.refiner}: all / old-only / new-only', '',
             '| h bin | n (all) | a trans all / old / new | s_b trans mm all / old / new | s_v trans mm all / old / new | a rot all | s_b rot deg all | s_v rot deg all |',
             '|---|---:|---|---|---|---:|---:|---:|']
    for k, lo in enumerate(BINS):
        t = lambda key: ' / '.join(f"{f['trans'][key][k]:.2f}" for f in (fa, fo, fn))
        lines.append(f"| {lo:.2f} | {fa['trans']['n'][k]} | {t('a')} | {t('s_b')} | {t('s_v')} | {fa['rot']['a'][k]:.2f} | {fa['rot']['s_b'][k]:.2f} | {fa['rot']['s_v'][k]:.2f} |")
    txt = '\n'.join(lines)+'\n'
    (a.output.with_suffix('.md')).write_text(txt)
    print(txt)


if __name__ == '__main__':
    main()
