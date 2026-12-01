#!/usr/bin/env python3
"""Tables for the point-encoder experiment (docs/OMY_POINT_TRANSFORMER_DESIGN.md 6).

Primary: oracle-init validation-16 clip-macro surface error (frames 1..; frame 0 excluded),
point_transformer_local - pointnet2 paired by seed. Auxiliary: registered init (oracle-mask
assisted registration). Reported: per seed / clip / scenario / object, translation mm,
rotation deg (no symmetry), ADD-S, bad-frame fraction, final>50 mm lost, failure outcome
(clean/recovered/spin/lost, scripts/analyze_tracking_failures.py), re-appearance recovery,
outcome transitions, parameter counts, VRAM, training and rollout time, repeatability.
All seeds and all clips are kept; nothing is filtered by performance. Smoke outputs are
reported separately and never enter the result tables.
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row  # same metric definitions as the gate experiment
ARMS = ('pointnet2', 'point_transformer_local')
SHORT = {'pointnet2': 'PN2', 'point_transformer_local': 'PT'}


def mean(xs):
    return float(np.mean(xs)) if len(xs) else float('nan')


def training_record(folder):
    folder = Path(folder)
    if not (folder/'metrics.jsonl').is_file():
        return None
    m = [json.loads(l) for l in (folder/'metrics.jsonl').read_text().splitlines()]
    run = json.loads((folder/'run.json').read_text())
    best = min(range(len(m)), key=lambda i: (m[i]['val_surface_error_m'], i))
    return dict(epochs=len(m), best_epoch=m[best]['epoch'], best_val_mm=m[best]['val_surface_error_m']*1000,
                final_train_mm=m[-1]['train_surface_error_m']*1000, first_train_mm=m[0]['train_surface_error_m']*1000,
                train_seconds=float(sum(x['seconds'] for x in m)), epoch_seconds_mean=mean([x['seconds'] for x in m]),
                peak_allocated_MiB=max(x['peak_cuda_bytes'] for x in m)/2**20, parameters=run.get('parameters'),
                source_commit=run.get('source_commit'), val_curve_mm=[x['val_surface_error_m']*1000 for x in m])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resolved-plan', type=Path, required=True)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    r = json.loads(a.resolved_plan.read_text())
    base = Path(r['output_root'])
    out = a.output or base/'analysis'
    if out.exists():
        out = out.with_name(out.name + '-' + time.strftime('%Y%m%d-%H%M%S'))
    out.mkdir(parents=True)
    manifest = json.loads((Path(r['dataset'])/'dataset_manifest.json').read_text())['sequences']
    seqs = r['validation_sequences']
    truths = {s: Truth(r['dataset'], s) for s in seqs}
    status = json.loads((base/'status.json').read_text()) if (base/'status.json').is_file() else dict(jobs={})
    groups = {'all': seqs}
    for k in ('scenario', 'object'):
        for v in sorted({manifest[s][k] for s in seqs}):
            groups[f'{k}={v}'] = [s for s in seqs if manifest[s][k] == v]

    runs, missing = {}, []
    for init in ('oracle', 'registered'):
        for seed in r['seeds']:
            for arm in ARMS:
                key = f'{init}/{arm}/s{seed}'
                folder = base/'eval'/init/'learned'/f'geometry-{arm}-s{seed}'
                if not all((folder/s/'summary.json').is_file() for s in seqs):
                    missing.append(key); continue
                runs[key] = {s: run_row(folder/s, truths[s]) for s in seqs}

    def agg(rows, names, field):
        return mean([rows[s][field] for s in names])

    table = {}
    for key, rows in runs.items():
        table[key] = {g: dict(mean_mm=agg(rows, n, 'mean_mm'), trans_mm=agg(rows, n, 'trans_mm'), rot_deg=agg(rows, n, 'rot_deg'),
                              adds_mm=agg(rows, n, 'adds_mm'), final_mm=agg(rows, n, 'final_mm'), bad_fraction=agg(rows, n, 'bad_fraction'),
                              lost_final50=int(sum(rows[s]['lost_final50'] for s in n)), clips=len(n)) for g, n in groups.items()}
        table[key]['outcomes'] = dict(Counter(rows[s]['outcome'] for s in seqs))
        rec = [e for s in seqs for e in rows[s]['recovery']]
        table[key]['reappearance'] = {o: sum(e['outcome'] == o for e in rec) for o in ('recovered', 'not_recovered', 'insufficient_observation')}
        secs = [e['seconds'] for e in rec if e['outcome'] == 'recovered']
        table[key]['reappearance']['median_recovery_s'] = float(np.median(secs)) if secs else None

    # Paired PT - PN2 by seed (same init); per clip and per group; outcome transitions.
    paired = {}
    for init in ('oracle', 'registered'):
        by_seed = {}
        for seed in r['seeds']:
            pn2, pt = runs.get(f'{init}/pointnet2/s{seed}'), runs.get(f'{init}/point_transformer_local/s{seed}')
            if pn2 is None or pt is None:
                continue
            d = {g: agg(pt, n, 'mean_mm') - agg(pn2, n, 'mean_mm') for g, n in groups.items()}
            for field in ('trans_mm', 'rot_deg', 'adds_mm', 'bad_fraction'):
                d['all_' + field] = agg(pt, seqs, field) - agg(pn2, seqs, field)
            d['per_clip'] = {s: pt[s]['mean_mm'] - pn2[s]['mean_mm'] for s in seqs}
            d['clips_better'] = int(sum(v < 0 for v in d['per_clip'].values()))
            d['transitions'] = {s: f'{pn2[s]["outcome"]}->{pt[s]["outcome"]}' for s in seqs if pn2[s]['outcome'] != pt[s]['outcome']}
            d['lost_final50'] = dict(pn2=int(sum(pn2[s]['lost_final50'] for s in seqs)), pt=int(sum(pt[s]['lost_final50'] for s in seqs)))
            by_seed[str(seed)] = d
        if by_seed:
            vals = {g: [by_seed[s][g] for s in sorted(by_seed)] for g in groups}
            summary = {g: dict(mean=mean(v), std=float(np.std(v, ddof=1)) if len(v) > 1 else None, per_seed=v) for g, v in vals.items()}
            clip_mean = {s: mean([by_seed[k]['per_clip'][s] for k in by_seed]) for s in seqs}
            paired[init] = dict(by_seed=by_seed, summary=summary, seeds=sorted(by_seed), clip_mean_delta=clip_mean,
                                clips_better_on_seed_mean=int(sum(v < 0 for v in clip_mean.values())))

    # Cost: parameters, VRAM, training time, rollout time.
    cost = {}
    for arm in ARMS:
        rows = {}
        for seed in r['seeds']:
            tr = training_record(base/'training'/f'geometry-{arm}-s{seed}')
            job = status['jobs'].get(f'eval-oracle-{arm}-s{seed}', {})
            frames = sum(len(truths[s].gt) for s in seqs)
            roll = sum(job.get('command_seconds', [])) if job.get('state') == 'completed' else None
            rows[str(seed)] = dict(training=tr, oracle_eval_seconds=roll,
                                   oracle_eval_seconds_per_frame=(roll / frames) if roll else None)
        cost[arm] = rows
    bench = sorted((base/'benchmark').glob('*.json')) if (base/'benchmark').is_dir() else []
    benchmark = json.loads(bench[-1].read_text()) if bench else None

    # Repeatability: the same reference checkpoint evaluated twice.
    repeat = None
    rep = r.get('repeatability')
    if rep and all((base/'repeatability'/f'run{k}'/s/'summary.json').is_file() for k in (1, 2) for s in rep['sequences']):
        repeat = {}
        for s in rep['sequences']:
            p1, p2 = ([json.loads(l)['T_camera_mesh'] for l in (base/'repeatability'/f'run{k}'/s/'poses.jsonl').read_text().splitlines()] for k in (1, 2))
            m1, m2 = (json.loads((base/'repeatability'/f'run{k}'/s/'summary.json').read_text()) for k in (1, 2))
            key = next(k for k in ('mean_surface_error_m', 'symmetry_surface_error_mean_m', 'mean_symmetry_surface_error_m') if k in m1) if any(
                k in m1 for k in ('mean_surface_error_m', 'symmetry_surface_error_mean_m', 'mean_symmetry_surface_error_m')) else None
            repeat[s] = dict(max_abs_pose_difference=float(np.abs(np.array(p1) - np.array(p2)).max()), bit_identical=p1 == p2,
                             summary_metric=key, run1=m1.get(key) if key else None, run2=m2.get(key) if key else None)

    smoke = {}
    for kind in ('training', 'overfit'):
        for arm in ARMS:
            tr = training_record(base/'smoke'/kind/f'geometry-{arm}-s{r["smoke"]["seed"]}')
            if tr:
                smoke[f'{kind}/{arm}'] = {k: tr[k] for k in ('epochs', 'first_train_mm', 'final_train_mm', 'best_val_mm', 'peak_allocated_MiB', 'epoch_seconds_mean')}

    result = dict(experiment_id=r['experiment_id'], plan_hash=r['plan_hash'], code_commit=r['code_commit'], groups=groups, runs=runs,
                  table=table, paired=paired, cost=cost, benchmark=benchmark, repeatability=repeat, smoke_excluded_from_results=smoke,
                  missing=missing)
    (out/'results.json').write_text(json.dumps(result, indent=1))

    # ------------------------------------------------------------ markdown
    L = [f'# Point encoder comparison: validation-16 tables ({r["experiment_id"]})', '',
         f'Plan hash `{r["plan_hash"]}`, code `{r["code_commit"][:7]}`. Evaluations read: {len(runs)}; missing: {missing or "none"}. Test16 not opened.', '']
    gnames = ['all'] + [g for g in groups if g.startswith('scenario=')]
    for init in ('oracle', 'registered'):
        L += [f'## {init} init: surface error mm (clip macro, frames 1..)', '',
              '| arm | seed | ' + ' | '.join(gnames) + ' | trans mm | rot deg | ADD-S | bad frac | lost>50mm | clean/rec/spin/lost |',
              '|---|---|' + '---:|' * (len(gnames) + 6)]
        for arm in ARMS:
            for seed in r['seeds']:
                key = f'{init}/{arm}/s{seed}'
                if key not in table:
                    L.append(f'| {SHORT[arm]} | {seed} | missing |'); continue
                t = table[key]; o = t['outcomes']; al = t['all']
                L.append(f'| {SHORT[arm]} | {seed} | ' + ' | '.join(f'{t[g]["mean_mm"]:.2f}' for g in gnames) +
                         f' | {al["trans_mm"]:.2f} | {al["rot_deg"]:.2f} | {al["adds_mm"]:.2f} | {al["bad_fraction"]:.3f} | {al["lost_final50"]}/16 | '
                         f'{o.get("clean", 0)}/{o.get("recovered", 0)}/{o.get("spin", 0)}/{o.get("lost", 0)} |')
            keys = [f'{init}/{arm}/s{s}' for s in r['seeds'] if f'{init}/{arm}/s{s}' in table]
            if keys:
                L.append(f'| **{SHORT[arm]} mean** | {len(keys)} | ' + ' | '.join(f'{mean([table[k][g]["mean_mm"] for k in keys]):.2f}' for g in gnames) +
                         f' | {mean([table[k]["all"]["trans_mm"] for k in keys]):.2f} | {mean([table[k]["all"]["rot_deg"] for k in keys]):.2f} | '
                         f'{mean([table[k]["all"]["adds_mm"] for k in keys]):.2f} | {mean([table[k]["all"]["bad_fraction"] for k in keys]):.3f} | '
                         f'{sum(table[k]["all"]["lost_final50"] for k in keys)}/{16*len(keys)} | |')
        L.append('')
        if init in paired:
            pr = paired[init]
            L += [f'### {init}: paired PT - PN2, same seed (mm; negative = PT better)', '',
                  '| group | mean ± sd | per seed |', '|---|---:|---|']
            for g in groups:
                sm = pr['summary'][g]
                L.append(f'| {g} | {sm["mean"]:+.2f}' + (f' ± {sm["std"]:.2f}' if sm['std'] is not None else '') +
                         ' | ' + ' / '.join(f'{v:+.2f}' for v in sm['per_seed']) + ' |')
            L += ['', '| seed | Δ trans mm | Δ rot deg | Δ ADD-S | Δ bad frac | clips PT better | lost>50 PN2→PT | outcome changes |', '|---|---:|---:|---:|---:|---:|---|---|']
            for seed, d in pr['by_seed'].items():
                L.append(f'| {seed} | {d["all_trans_mm"]:+.2f} | {d["all_rot_deg"]:+.2f} | {d["all_adds_mm"]:+.2f} | {d["all_bad_fraction"]:+.3f} | '
                         f'{d["clips_better"]}/16 | {d["lost_final50"]["pn2"]}→{d["lost_final50"]["pt"]} | '
                         + ('; '.join(f'{s}: {t}' for s, t in d['transitions'].items()) or 'none') + ' |')
            L += ['', f'#### {init}: per clip (mm; PN2 / PT per seed, Δ = PT − PN2)', '',
                  '| clip | ' + ' | '.join(f's{s} PN2 / PT (Δ)' for s in pr['seeds']) + ' | mean Δ |', '|---|' + '---:|' * (len(pr['seeds']) + 1)]
            for s in seqs:
                cells = []
                for seed in pr['seeds']:
                    a_, b_ = runs[f'{init}/pointnet2/s{seed}'][s], runs[f'{init}/point_transformer_local/s{seed}'][s]
                    cells.append(f'{a_["mean_mm"]:.1f} [{a_["outcome"][0]}] / {b_["mean_mm"]:.1f} [{b_["outcome"][0]}] ({b_["mean_mm"]-a_["mean_mm"]:+.1f})')
                L.append(f'| {s} | ' + ' | '.join(cells) + f' | {pr["clip_mean_delta"][s]:+.2f} |')
            L += ['', 'Outcome letters: c=clean, r=recovered, s=spin, l=lost (scripts/analyze_tracking_failures.py).', '']
    L += ['## Cost', '', '| arm | seed | encoder params | trainable params | peak alloc MiB (train) | train s | s/epoch | best epoch | best val mm | oracle rollout s | s/frame |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for arm in ARMS:
        for seed, row in cost[arm].items():
            tr = row['training']
            if tr is None:
                L.append(f'| {SHORT[arm]} | {seed} | missing |'); continue
            pa = tr['parameters'] or {}
            L.append(f'| {SHORT[arm]} | {seed} | {pa.get("point_encoder", "-"):,} | {pa.get("trainable", "-"):,} | {tr["peak_allocated_MiB"]:.0f} | '
                     f'{tr["train_seconds"]:.0f} | {tr["epoch_seconds_mean"]:.1f} | {tr["best_epoch"]} | {tr["best_val_mm"]:.3f} | '
                     + (f'{row["oracle_eval_seconds"]:.0f} | {row["oracle_eval_seconds_per_frame"]:.3f} |' if row['oracle_eval_seconds'] else '- | - |'))
    if benchmark:
        L += ['', '### Isolated encoder benchmark (synthetic inputs of the real shapes)', '', '```json', json.dumps(benchmark, indent=1), '```']
    L += ['', '## Repeatability (same reference checkpoint evaluated twice)', '']
    if repeat:
        for s, v in repeat.items():
            L.append(f'- {s}: bit-identical poses {v["bit_identical"]}, max |Δpose| {v["max_abs_pose_difference"]:.3g}, '
                     f'{v["summary_metric"]}: {v["run1"]} vs {v["run2"]}')
    else:
        L.append('not available')
    L += ['', '## Smoke / overfit diagnostics (excluded from the result tables)', '', '```json', json.dumps(smoke, indent=1), '```', '',
          'Clip counts: ' + ', '.join(f'{g} {len(n)}' for g, n in groups.items()), '']
    (out/'tables.md').write_text('\n'.join(L))
    print('\n'.join(L)); print('wrote', out)


if __name__ == '__main__':
    main()
