#!/usr/bin/env python3
"""Tables for omy_fusion_ablation (docs/OMY_FUSION_ABLATION_PLAN.md).

Primary (screening): hide-hold, oracle init, val16 clip-macro surface error (frames 1..) and mean
rotation error, arm - reference paired by seed. Secondary: static policy, registered init,
visible-frame-only errors (simulator visible >= 0.5, analysis only), per scenario, failure clips,
lost/outcomes, one-step validation. Screening rule (fixed before the run): an arm is PROMISING if
every seed improves and the mean improvement is >= 0.1 mm (surface) or >= 0.3 deg (rotation);
HARMFUL if every seed is worse by the same margins; otherwise NO CLEAR EFFECT. With 4 seeds the
smallest two-sided sign-flip p is 0.125, so p is reported but not used to declare effects.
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
SCEN = ('full_occlusion', 'grasp_transport', 'release_retreat', 'relative_motion', 'partial_occlusion')


def scenario(clip):
    return next(s for s in SCEN if s in clip)


def signflip_p(d):
    d = np.asarray(d, float)
    signs = np.array(list(itertools.product([1, -1], repeat=len(d))))
    return float(np.mean(np.abs((signs*d).mean(1)) >= abs(d.mean())-1e-12))


def row(folder, truth):
    r = run_row(folder, truth)
    fm = [json.loads(l) for l in (folder/'frame_metrics.jsonl').read_text().splitlines()]
    err = np.array([m['symmetry_surface_error_m'] for m in fm])*1000
    poses = np.array([json.loads(l)['T_camera_mesh'] for l in (folder/'poses.jsonl').read_text().splitlines()])
    _, rot, _ = truth.errors(poses)
    vis = truth.visible >= .5; vis[0] = False
    r.update(visible_mm=float(err[vis].mean()) if vis.any() else float('nan'),
             visible_rot_deg=float(rot[vis].mean()) if vis.any() else float('nan'),
             failure_clip=bool(r['mean_mm'] > 10 or r['final_mm'] > 50),
             s_per_frame=json.loads((folder/'summary.json').read_text())['mean_tracking_seconds'])
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output-root', type=Path, required=True, help='experiment output_root (resolved_plan.json, eval/, training/)')
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    resolved = json.loads((a.output_root/'resolved_plan.json').read_text())
    plan, base = resolved['plan'], resolved['base']
    seqs, seeds, inits, policies = base['validation_sequences'], plan['seeds'], plan['inits'], list(plan['policies'])
    names = ['reference'] + list(plan['arms'])
    out = a.output or a.output_root/'analysis'
    if out.exists():
        out = out.with_name(out.name+'-'+time.strftime('%Y%m%d-%H%M%S'))
    out.mkdir(parents=True)
    truths = {s: Truth(base['dataset'], s) for s in seqs}
    runs, missing = {}, []
    for policy, init, name, seed in itertools.product(policies, inits, names, seeds):
        folder = a.output_root/'eval'/policy/init/name/f's{seed}'
        if not all((folder/s/'summary.json').is_file() for s in seqs):
            missing.append(f'{policy}/{init}/{name}/s{seed}'); continue
        runs[(policy, init, name, seed)] = {s: row(folder/s, truths[s]) for s in seqs}

    def macro(key, field, clips=seqs):
        return float(np.nanmean([runs[key][s][field] for s in clips]))

    metrics = [('mean_mm', 'surface mm', .1), ('rot_deg', 'rotation deg', .3), ('visible_mm', 'visible-frame surface mm', .1),
               ('visible_rot_deg', 'visible-frame rotation deg', .3)]
    res = dict(missing=missing, tables={}, verdicts={}, training={})
    md = ['# Fusion / training ablation: validation-16 tables', '',
          f'Output root `{a.output_root}`; code `{resolved["code_commit"][:8]}`. Seeds {seeds}; reference = existing pointnet2 checkpoints. Test16 not opened.',
          f'Missing runs: {missing or "none"}.', '',
          'Screening rule (fixed before the run): PROMISING = every seed improves and mean improvement >= 0.1 mm / 0.3 deg; '
          'HARMFUL = every seed worse by the same margins; p = two-sided sign-flip over seeds (minimum 0.125 with 4 seeds, not used for decisions).', '']
    for policy, init in itertools.product(policies[::-1], inits):
        tag = f'{policy}/{init}'
        md += [f'## {policy}, {init} init' + (' (PRIMARY)' if (policy, init) == ('hide-hold', 'oracle') else ''), '',
               '| arm | surface mm | rot deg | visible surface | visible rot | failure clips | lost>50 | clean/rec/spin/lost | s/frame | Δ surface [per seed] | Δ rot [per seed] | Δ visible surface | Δ visible rot | verdict (surface / rot) |',
               '|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|---|']
        for name in names:
            keys = [(policy, init, name, s) for s in seeds if (policy, init, name, s) in runs]
            if not keys:
                continue
            m = {f: np.mean([macro(k, f) for k in keys]) for f, _, _ in metrics}
            fail = sum(runs[k][s]['failure_clip'] for k in keys for s in seqs)
            lost = sum(runs[k][s]['lost_final50'] for k in keys for s in seqs)
            oc = Counter(runs[k][s]['outcome'] for k in keys for s in seqs)
            spf = np.mean([runs[k][s]['s_per_frame'] for k in keys for s in seqs])
            cells, verdict = [], []
            entry = dict(n=len(keys), **{f: float(m[f]) for f, _, _ in metrics}, failure_clips=fail, lost=lost, outcomes=dict(oc), s_per_frame=spf)
            for f, label, margin in metrics:
                pairs = [(macro((policy, init, name, s), f), macro((policy, init, 'reference', s), f)) for s in seeds
                         if (policy, init, name, s) in runs and (policy, init, 'reference', s) in runs]
                if name == 'reference' or len(pairs) < 2:
                    cells.append(''); continue
                d = np.array([x-y for x, y in pairs])
                v = 'PROMISING' if (d < 0).all() and -d.mean() >= margin and len(d) == len(seeds) else \
                    'HARMFUL' if (d > 0).all() and d.mean() >= margin and len(d) == len(seeds) else 'no clear effect'
                entry[f'delta_{f}'] = dict(mean=float(d.mean()), sd=float(d.std(ddof=1)), per_seed=d.tolist(), p=signflip_p(d), verdict=v)
                cells.append(f'{d.mean():+.2f} [{" ".join(f"{x:+.2f}" for x in d)}]')
                if f in ('mean_mm', 'rot_deg'):
                    verdict.append(v)
            res['tables'][f'{tag}/{name}'] = entry
            if verdict:
                res['verdicts'][f'{tag}/{name}'] = verdict
            md.append(f'| {name} | {m["mean_mm"]:.2f} | {m["rot_deg"]:.2f} | {m["visible_mm"]:.2f} | {m["visible_rot_deg"]:.2f} | {fail} | {lost} | '
                      f'{oc.get("clean",0)}/{oc.get("recovered",0)}/{oc.get("spin",0)}/{oc.get("lost",0)} | {spf:.3f} | ' + ' | '.join(cells) +
                      f' | {" / ".join(verdict)} |')
        md += ['', f'### {policy}, {init}: per scenario surface mm / rotation deg (mean over seeds)', '',
               '| arm | ' + ' | '.join(SCEN) + ' |', '|---|' + '---:|'*len(SCEN)]
        for name in names:
            keys = [(policy, init, name, s) for s in seeds if (policy, init, name, s) in runs]
            if not keys:
                continue
            cells = []
            for sc in SCEN:
                clips = [s for s in seqs if scenario(s) == sc]
                cells.append(f'{np.mean([macro(k, "mean_mm", clips) for k in keys]):.2f} / {np.mean([macro(k, "rot_deg", clips) for k in keys]):.1f}')
            md.append(f'| {name} | ' + ' | '.join(cells) + ' |')
        md.append('')
    md += ['## Training (one-step validation; best.pt = minimum, unchanged rule)', '', '| arm | seed | best epoch | best val mm | trainable params | minutes |', '|---|---:|---:|---:|---:|---:|']
    for name in plan['arms']:
        for seed in seeds:
            folder = a.output_root/'training'/f'{name}-s{seed}'
            if not (folder/'metrics.jsonl').is_file():
                continue
            rec = [json.loads(l) for l in (folder/'metrics.jsonl').read_text().splitlines()]
            best = min(rec, key=lambda r: r['val_surface_error_m'])
            params = json.loads((folder/'run.json').read_text()).get('parameters', {}).get('trainable')
            res['training'][f'{name}/s{seed}'] = dict(best_epoch=best['epoch'], best_val_mm=best['val_surface_error_m']*1000, params=params,
                                                      minutes=sum(r['seconds'] for r in rec)/60)
            md.append(f'| {name} | {seed} | {best["epoch"]} | {best["val_surface_error_m"]*1000:.3f} | {params:,} | {sum(r["seconds"] for r in rec)/60:.1f} |')
    md += ['', 'Visible-frame columns use the simulator visible fraction for analysis only (never an input).', '']
    (out/'tables.md').write_text('\n'.join(md)+'\n')
    (out/'results.json').write_text(json.dumps(res, indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
