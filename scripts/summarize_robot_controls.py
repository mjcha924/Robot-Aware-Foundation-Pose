#!/usr/bin/env python3
"""Tables for the random/shuffled robot training controls (plan: outputs/omy_validation_5080_007/plan.json).

gain_retained = (cad_only - X) / (cad_only - geometry), per seed on a group
mean. 1.0 means X matches geometry; 0 means X is no better than cad-only.
"""
import argparse
import csv
import json
from pathlib import Path
import numpy as np

EASY = ('asymmetric_A_04', 'asymmetric_B_04', 'asymmetric_C_04', 'box_A_04', 'box_B_04', 'box_C_04', 'cylinder_B_04')
GROUPS = {'all9': None, 'easy7': EASY, 'cylinder_A_04': ('cylinder_A_04',), 'cylinder_C_04': ('cylinder_C_04',)}
CONTROLS = {'random_robot': 'random-robot', 'shuffled_robot': 'shuffled-robot'}


def load(root):
    runs = {d.name: json.loads((d/'summary.json').read_text()) for d in sorted(Path(root).iterdir()) if (d/'summary.json').is_file()}
    if len(runs) != 9: raise ValueError(f'expected 9 runs in {root}, got {len(runs)}')
    return runs


def group(runs, names, key='mean_error_m'):
    return float(np.mean([r[key] for n, r in runs.items() if names is None or n in names]))


def training(path):
    rows = [json.loads(s) for s in (Path(path)/'metrics.jsonl').read_text().splitlines()]
    return dict(best_val_mm=min(r['val_surface_error_m'] for r in rows)*1000,
                train_seconds=sum(r['seconds'] for r in rows), peak_cuda_mib=max(r['peak_cuda_bytes'] for r in rows)/2**20)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', type=Path, required=True)
    p.add_argument('--reference-004', type=Path, required=True)
    p.add_argument('--reference-005', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--seeds', nargs='+', default=['42', '43', '44'])
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    table, rows = [], []
    for seed in a.seeds:
        rerun = load(a.stage/f'evaluation/oracle/seed-{seed}/geometry-rerun/none')
        ref = load(a.reference_004/f'evaluation/seed-{seed}/geometry')
        parity = max(abs(rerun[n]['mean_error_m']-ref[n]['mean_error_m']) for n in ref)
        if {r['checkpoint_sha256'] for r in rerun.values()} != {r['checkpoint_sha256'] for r in ref.values()}:
            raise ValueError('geometry rerun uses a different checkpoint')
        refs = {'oracle': (a.reference_004/f'evaluation/seed-{seed}', ''), 'registered': (a.reference_005/f'registered/seed-{seed}', '')}
        for init, (base, _) in refs.items():
            runs = dict(geometry=load(base/'geometry'), cad_only=load(base/'cad-only'))
            for k, label in CONTROLS.items():
                runs[k] = load(a.stage/f'evaluation/{init}/seed-{seed}/{label}/none')
            for model, rs in runs.items():
                for n, r in rs.items():
                    rows.append(dict(seed=int(seed), initialization=init, model=model, sequence=n, model_mode=r.get('model_mode'),
                                     mean_error_m=r['mean_error_m'], final_error_m=r['final_error_m'], source_commit=r['source_commit']))
            e = dict(seed=int(seed), initialization=init, geometry_rerun_max_abs_diff_m=parity)
            for g, names in GROUPS.items():
                geo, cad = group(runs['geometry'], names), group(runs['cad_only'], names)
                e[f'{g}_geometry_mm'], e[f'{g}_cad_only_mm'] = geo*1000, cad*1000
                for k in CONTROLS:
                    x = group(runs[k], names)
                    e[f'{g}_{k}_mm'] = x*1000
                    e[f'{g}_{k}_retained'] = (cad-x)/(cad-geo) if abs(cad-geo) > 1e-9 else float('nan')
            for k in ('geometry', 'cad_only', *CONTROLS):
                e['lost_'+k] = sum(r['final_error_m'] > .05 for r in runs[k].values())
                e['cylC_final_'+k] = runs[k]['cylinder_C_04']['final_error_m']*1000
            table.append(e)
    train = {s: {k: training(a.stage/f'training/temporal-geometry-{label}-s{s}') for k, label in CONTROLS.items()} for s in a.seeds}
    with (a.output/'per_sequence.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    (a.output/'groups.json').write_text(json.dumps(dict(groups=table, training=train), indent=2))
    L = ['# Random / shuffled robot training controls', '',
         'gain retained = (cad-only − X) / (cad-only − geometry), seed-matched; 1 = as good as geometry, 0 = no better than cad-only. mm, frame 0 excluded.', '',
         'geometry rerun vs 004 (max |Δ mean| over sequences, m): ' + ', '.join(
             f"s{e['seed']} {e['geometry_rerun_max_abs_diff_m']:.2e}" for e in table if e['initialization'] == 'oracle'), '']
    for init in ('oracle', 'registered'):
        es = [e for e in table if e['initialization'] == init]
        L += [f'## {init} initialization', '',
              '| seed | group | geometry | cad-only | random-robot | retained | shuffled-robot | retained |', '|---|---|---|---|---|---|---|---|']
        for g in GROUPS:
            for e in es:
                L.append(f"| {e['seed']} | {g} | {e[g+'_geometry_mm']:.2f} | {e[g+'_cad_only_mm']:.2f} | {e[g+'_random_robot_mm']:.2f} | "
                         f"{e[g+'_random_robot_retained']:+.2f} | {e[g+'_shuffled_robot_mm']:.2f} | {e[g+'_shuffled_robot_retained']:+.2f} |")
            m = lambda k: np.mean([e[k] for e in es])
            rng = lambda k: f"{m(k):+.2f} [{min(e[k] for e in es):+.2f}–{max(e[k] for e in es):+.2f}]"
            L.append(f"| **mean** | **{g}** | {m(g+'_geometry_mm'):.2f} | {m(g+'_cad_only_mm'):.2f} | {m(g+'_random_robot_mm'):.2f} | "
                     f"{rng(g+'_random_robot_retained')} | {m(g+'_shuffled_robot_mm'):.2f} | {rng(g+'_shuffled_robot_retained')} |")
        L += ['', 'Lost (final > 50 mm), sum over seeds: ' + ', '.join(f"{k} {sum(e['lost_'+k] for e in es)}/{9*len(es)}" for k in ('geometry', 'cad_only', *CONTROLS)),
              'cylinder_C_04 final (s42/s43/s44): ' + '; '.join(f"{k} " + '/'.join(f"{e['cylC_final_'+k]:.1f}" for e in es) for k in ('geometry', 'cad_only', *CONTROLS)), '']
    L += ['## Training (measured)', '', '| seed | model | best val one-step mm | train s (20 epochs) | peak CUDA MiB |', '|---|---|---|---|---|']
    for s, t in train.items():
        for k, v in t.items():
            L.append(f"| {s} | {k} | {v['best_val_mm']:.3f} | {v['train_seconds']:.0f} | {v['peak_cuda_mib']:.0f} |")
    (a.output/'tables.md').write_text('\n'.join(L)+'\n')
    print('\n'.join(L))


if __name__ == '__main__': main()
