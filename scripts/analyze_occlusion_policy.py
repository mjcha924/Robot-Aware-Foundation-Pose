#!/usr/bin/env python3
"""Tables for the inference-only occlusion policy evaluation (scripts/run_occlusion_policy_experiment.py).

Primary: oracle-init val16 clip-macro surface error (frames 1..), policy - baseline paired by
checkpoint (16 checkpoints = 8 seeds x 2 encoders, same weights, same initial poses).
Baseline = the existing policy-none rollouts. Also: registered init, per clip, lost/outcome
counts (analyze_tracking_failures definitions via analyze_frame_gate.run_row), PT - PN2 under
each policy, hold/attach frame statistics and estimator agreement with the simulator visibility,
and rollout time. All checkpoints and clips are kept.
"""
import argparse
import itertools
import json
import sys
import time
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row
ARMS = ('pointnet2', 'point_transformer_local')
SHORT = {'pointnet2': 'PN2', 'point_transformer_local': 'PT'}


def signflip_p(d):
    d = np.asarray(d, float)
    if len(d) > 16:
        rng = np.random.default_rng(0); signs = rng.choice([-1, 1], size=(200000, len(d)))
    else:
        signs = np.array(list(itertools.product([1, -1], repeat=len(d))))
    stats = np.abs((signs*d).mean(1))
    return float(np.mean(stats >= abs(d.mean())-1e-12))


def summarize(d):
    d = np.asarray(d, float)
    se = d.std(ddof=1)/np.sqrt(len(d))
    return dict(mean=float(d.mean()), sd=float(d.std(ddof=1)), se=float(se), n=len(d), p=signflip_p(d),
                better=int((d < 0).sum()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True, help='root with eval/<init>/learned/<run> (policy none) and resolved_plan.json')
    p.add_argument('--policy-root', type=Path, required=True)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    r = json.loads((a.baseline/'resolved_plan.json').read_text())
    seqs, seeds = r['validation_sequences'], r['seeds']
    out = a.output or a.policy_root/'analysis'
    if out.exists():
        out = out.with_name(out.name+'-'+time.strftime('%Y%m%d-%H%M%S'))
    out.mkdir(parents=True)
    truths = {s: Truth(r['dataset'], s) for s in seqs}
    variants = sorted(x.name for x in (a.policy_root/'eval').iterdir() if x.is_dir())
    conds = ['baseline'] + variants
    runs, missing, holds = {}, [], {}
    for cond in conds:
        for init in ('oracle', 'registered'):
            for seed in seeds:
                for arm in ARMS:
                    run = f'geometry-{arm}-s{seed}'
                    folder = (a.baseline/'eval'/init/'learned'/run) if cond == 'baseline' else (a.policy_root/'eval'/cond/init/'learned'/run)
                    key = (cond, init, arm, seed)
                    if not all((folder/s/'summary.json').is_file() for s in seqs):
                        missing.append('/'.join(map(str, key))); continue
                    runs[key] = {s: run_row(folder/s, truths[s]) for s in seqs}
                    for s in seqs:
                        sm = json.loads((folder/s/'summary.json').read_text())
                        runs[key][s]['s_per_frame'] = sm['mean_tracking_seconds']
                        if cond != 'baseline':
                            rows = [json.loads(l) for l in (folder/s/'poses.jsonl').read_text().splitlines()]
                            dec = [x['occlusion'] for x in rows[1:]]
                            vis_gt = truths[s].visible[1:]
                            est = np.array([x['visibility'] for x in dec]); act = np.array([x['decision'] for x in dec])
                            holds[key+(s,)] = dict(hold=int((act == 'hold').sum()), attach=int((act == 'attach').sum()), frames=len(act),
                                                   gated_while_gt_visible=int(((act != 'refine') & (vis_gt >= .5)).sum()),
                                                   est_minus_gt_abs_mean=float(np.abs(est-vis_gt).mean()))

    def macro(key, field='mean_mm', names=seqs):
        return float(np.mean([runs[key][s][field] for s in names]))

    md = [f'# Occlusion policy: validation-16 tables', '',
          f'Baseline `{a.baseline}`; policies `{a.policy_root}`. Checkpoints: {len(seeds)} seeds x 2 encoders. Test16 not opened.',
          f'Missing: {missing or "none"}.', '']
    res = dict(conds=conds, missing=missing, summary={}, per_clip={}, encoder_paired={}, holds={})
    for init in ('oracle', 'registered'):
        md += [f'## {init} init', '', '| condition | PN2 mean | PT mean | all 16 ckpt mean | lost>50 mm | clean/rec/spin/lost | s/frame |  Δ vs baseline (paired by ckpt) | p | ckpt better |',
               '|---|---:|---:|---:|---:|---|---:|---:|---:|---:|']
        for cond in conds:
            keys = [(cond, init, arm, s) for arm in ARMS for s in seeds if (cond, init, arm, s) in runs]
            if not keys:
                continue
            arm_mean = {arm: np.mean([macro(k) for k in keys if k[2] == arm]) for arm in ARMS}
            allm = np.mean([macro(k) for k in keys])
            lost = sum(runs[k][s]['lost_final50'] for k in keys for s in seqs)
            oc = Counter(runs[k][s]['outcome'] for k in keys for s in seqs)
            spf = np.mean([runs[k][s]['s_per_frame'] for k in keys for s in seqs])
            row = dict(pn2=arm_mean['pointnet2'], pt=arm_mean['point_transformer_local'], all=allm, lost=lost, n=len(keys)*len(seqs),
                       outcomes=dict(oc), s_per_frame=spf)
            delta = ''
            if cond != 'baseline':
                pairs = [(k, ('baseline',)+k[1:]) for k in keys if ('baseline',)+k[1:] in runs]
                d = [macro(k)-macro(b) for k, b in pairs]
                st = summarize(d); row['delta_vs_baseline'] = st
                delta = f'{st["mean"]:+.2f} ± {st["sd"]:.2f} | {st["p"]:.4f} | {st["better"]}/{st["n"]}'
            else:
                delta = ' | | '
            res['summary'][f'{init}/{cond}'] = row
            md.append(f'| {cond} | {row["pn2"]:.2f} | {row["pt"]:.2f} | **{allm:.2f}** | {lost}/{row["n"]} | '
                      f'{oc.get("clean",0)}/{oc.get("recovered",0)}/{oc.get("spin",0)}/{oc.get("lost",0)} | {spf:.3f} | {delta} |')
        md += ['', f'### {init}: PT − PN2 paired by seed under each condition', '', '| condition | mean ± sd | p | PT better |', '|---|---:|---:|---:|']
        for cond in conds:
            d = [macro((cond, init, 'point_transformer_local', s))-macro((cond, init, 'pointnet2', s)) for s in seeds
                 if (cond, init, 'point_transformer_local', s) in runs and (cond, init, 'pointnet2', s) in runs]
            if len(d) > 1:
                st = summarize(d); res['encoder_paired'][f'{init}/{cond}'] = st
                md.append(f'| {cond} | {st["mean"]:+.2f} ± {st["sd"]:.2f} | {st["p"]:.3f} | {st["better"]}/{st["n"]} |')
        md += ['', f'### {init}: per clip, mean over checkpoints (mm) [lost count]', '',
               '| clip | ' + ' | '.join(conds) + ' |', '|---|' + '---:|'*len(conds)]
        for s in seqs:
            cells = []
            for cond in conds:
                keys = [k for k in runs if k[0] == cond and k[1] == init]
                if keys:
                    v = np.mean([runs[k][s]['mean_mm'] for k in keys]); l = sum(runs[k][s]['lost_final50'] for k in keys)
                    cells.append(f'{v:.2f} [{l}]'); res['per_clip'][f'{init}/{cond}/{s}'] = dict(mean=float(v), lost=int(l))
                else:
                    cells.append('')
            md.append(f'| {s} | ' + ' | '.join(cells) + ' |')
        md.append('')
    md += ['## Gating statistics (frames 1.., summed over checkpoints and both inits)', '',
           '| condition | clip | hold frames | attach frames | gated while simulator visible ≥ 0.5 | mean abs(estimate − simulator visible) |', '|---|---|---:|---:|---:|---:|']
    for cond in variants:
        for s in seqs:
            hs = [v for k, v in holds.items() if k[0] == cond and k[4] == s]
            if not hs:
                continue
            tot = dict(hold=sum(h['hold'] for h in hs), attach=sum(h['attach'] for h in hs), fp=sum(h['gated_while_gt_visible'] for h in hs),
                       frames=sum(h['frames'] for h in hs), err=float(np.mean([h['est_minus_gt_abs_mean'] for h in hs])))
            res['holds'][f'{cond}/{s}'] = tot
            if tot['hold'] or tot['attach'] or tot['fp']:
                md.append(f'| {cond} | {s} | {tot["hold"]} | {tot["attach"]} | {tot["fp"]} | {tot["err"]:.3f} |')
    md += ['', 'Clips not listed had no gated frames. Estimate − simulator difference is measured along the rollout\'s own (possibly wrong) pose.', '']
    (out/'tables.md').write_text('\n'.join(md)+'\n')
    (out/'results.json').write_text(json.dumps(res, indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
