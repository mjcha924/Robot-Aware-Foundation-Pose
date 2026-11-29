#!/usr/bin/env python3
"""Tables for the cad-only-768 point-count control (plan: outputs/omy_validation_5080_006/plan.json).

gap_closed = (cad_only - cad_only_768) / (cad_only - geometry), per seed on a
group mean. 1.0 means 768 CAD points alone reach geometry; 0 means no change
from cad-only; negative means worse than cad-only.
"""
import argparse
import csv
import json
from pathlib import Path
import numpy as np

EASY = ('asymmetric_A_04', 'asymmetric_B_04', 'asymmetric_C_04', 'box_A_04', 'box_B_04', 'box_C_04', 'cylinder_B_04')
GROUPS = {'all9': None, 'easy7': EASY, 'cylinder_A_04': ('cylinder_A_04',), 'cylinder_C_04': ('cylinder_C_04',)}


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
    p.add_argument('--stage', type=Path, required=True, help='outputs/omy_validation_5080_006')
    p.add_argument('--reference-004', type=Path, required=True)
    p.add_argument('--reference-005', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--seeds', nargs='+', default=['42', '43', '44'])
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    table, rows = [], []
    for seed in a.seeds:
        sources = {
            'oracle': dict(geometry=a.reference_004/f'evaluation/seed-{seed}/geometry', cad_only=a.reference_004/f'evaluation/seed-{seed}/cad-only',
                           cad_only_768=a.stage/f'evaluation/oracle/seed-{seed}/cad-only-768/none'),
            'registered': dict(geometry=a.reference_005/f'registered/seed-{seed}/geometry', cad_only=a.reference_005/f'registered/seed-{seed}/cad-only',
                               cad_only_768=a.stage/f'evaluation/registered/seed-{seed}/cad-only-768/none')}
        rerun = load(a.stage/f'evaluation/oracle/seed-{seed}/cad-only-rerun/none')
        ref = load(sources['oracle']['cad_only'])
        parity = max(abs(rerun[n]['mean_error_m']-ref[n]['mean_error_m']) for n in ref)
        if {r['checkpoint_sha256'] for r in rerun.values()} != {r['checkpoint_sha256'] for r in ref.values()}:
            raise ValueError('cad-only rerun uses a different checkpoint')
        for init, src in sources.items():
            runs = {k: load(v) for k, v in src.items()}
            for model, rs in runs.items():
                for n, r in rs.items():
                    rows.append(dict(seed=int(seed), initialization=init, model=model, sequence=n, mean_error_m=r['mean_error_m'],
                                     final_error_m=r['final_error_m'], input_cad_points=r.get('input_cad_points'),
                                     mean_tracking_seconds=r['mean_tracking_seconds'], source_commit=r['source_commit']))
            e = dict(seed=int(seed), initialization=init, cad_only_rerun_max_abs_diff_m=parity)
            for g, names in GROUPS.items():
                geo, cad, c768 = (group(runs[k], names) for k in ('geometry', 'cad_only', 'cad_only_768'))
                e.update({f'{g}_geometry_mm': geo*1000, f'{g}_cad_only_mm': cad*1000, f'{g}_cad_only_768_mm': c768*1000,
                          f'{g}_gap_closed': (cad-c768)/(cad-geo) if abs(cad-geo) > 1e-9 else float('nan')})
            e['cylinder_C_04_final_cad_only_768_mm'] = runs['cad_only_768']['cylinder_C_04']['final_error_m']*1000
            e['lost_cad_only_768'] = sum(r['final_error_m'] > .05 for r in runs['cad_only_768'].values())
            e['lost_cad_only'] = sum(r['final_error_m'] > .05 for r in runs['cad_only'].values())
            e['lost_geometry'] = sum(r['final_error_m'] > .05 for r in runs['geometry'].values())
            table.append(e)
    train = {s: dict(cad_only_768=training(a.stage/f'training/temporal-cad-only-768-s{s}'),
                     cad_only=training(a.reference_004/f'training/temporal-cad-only-s{s}'),
                     geometry=training(a.reference_004/f'training/temporal-geometry-s{s}')) for s in a.seeds}
    with (a.output/'per_sequence.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    (a.output/'groups.json').write_text(json.dumps(dict(groups=table, training=train), indent=2))
    L = ['# cad-only-768 point-count control', '',
         'gap closed = (cad-only − cad-only-768) / (cad-only − geometry), seed-matched; 1 = reaches geometry, 0 = no change. mm, frame 0 excluded.', '',
         'cad-only rerun vs 004 (max |Δ mean| over sequences, m): ' + ', '.join(
             f"s{e['seed']} {e['cad_only_rerun_max_abs_diff_m']:.2e}" for e in table if e['initialization'] == 'oracle'), '']
    for init in ('oracle', 'registered'):
        L += [f'## {init} initialization', '',
              '| seed | group | geometry | cad-only | cad-only-768 | gap closed |', '|---|---|---|---|---|---|']
        es = [e for e in table if e['initialization'] == init]
        for g in GROUPS:
            for e in es:
                L.append(f"| {e['seed']} | {g} | {e[g+'_geometry_mm']:.2f} | {e[g+'_cad_only_mm']:.2f} | {e[g+'_cad_only_768_mm']:.2f} | {e[g+'_gap_closed']:+.2f} |")
            m = lambda k: np.mean([e[k] for e in es])
            L.append(f"| **mean** | **{g}** | {m(g+'_geometry_mm'):.2f} | {m(g+'_cad_only_mm'):.2f} | {m(g+'_cad_only_768_mm'):.2f} | "
                     f"{m(g+'_gap_closed'):+.2f} [{min(e[g+'_gap_closed'] for e in es):+.2f}–{max(e[g+'_gap_closed'] for e in es):+.2f}] |")
        L += ['', 'Lost (final > 50 mm), sum over seeds: ' + ', '.join(f"{k} {sum(e['lost_'+k] for e in es)}/{9*len(es)}" for k in ('geometry', 'cad_only', 'cad_only_768')),
              'cylinder_C_04 final, cad-only-768: ' + ', '.join(f"s{e['seed']} {e['cylinder_C_04_final_cad_only_768_mm']:.1f}" for e in es), '']
    L += ['## Training (measured)', '', '| seed | model | best val one-step mm | train s (20 epochs) | peak CUDA MiB |', '|---|---|---|---|---|']
    for s, t in train.items():
        for k, v in t.items():
            L.append(f"| {s} | {k} | {v['best_val_mm']:.3f} | {v['train_seconds']:.0f} | {v['peak_cuda_mib']:.0f} |")
    (a.output/'tables.md').write_text('\n'.join(L)+'\n')
    print('\n'.join(L))


if __name__ == '__main__': main()
