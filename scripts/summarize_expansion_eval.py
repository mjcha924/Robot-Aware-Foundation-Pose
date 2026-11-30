#!/usr/bin/env python3
"""Tables for pilot checkpoints evaluated on the OMY expansion (plan: outputs/omy_expansion_eval_5080_001/plan.json).

Reads <stage>/<init>/{baselines,seed-*}/<label>/<sequence>/summary.json. Every
sequence has equal weight; frame 0 is excluded upstream. lost = final error > 50 mm.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

LOST_M = .05


def load(stage, init, manifest):
    """rows[label][seed][sequence] = summary"""
    rows = defaultdict(dict)
    for group in sorted((stage/init).iterdir()):
        if not group.is_dir():
            continue
        seed = group.name.split('-', 1)[1] if group.name.startswith('seed-') else 'none'
        for label in sorted(p for p in group.iterdir() if p.is_dir()):
            runs = {d.name: json.loads((d/'summary.json').read_text()) for d in label.iterdir() if (d/'summary.json').is_file()}
            missing = set(manifest) - set(runs)
            if missing:
                raise ValueError(f'{label}: missing {len(missing)} of {len(manifest)} sequences')
            runs = {n: runs[n] for n in manifest}  # a 66-sequence stage can be read on a subset split
            rows[label.name][seed] = runs
    return rows


def groups(manifest):
    out = {'all': list(manifest)}
    for key in ('split', 'scenario', 'object'):
        for value in sorted({m[key] for m in manifest.values()}):
            out[f'{key}={value}'] = [s for s, m in manifest.items() if m[key] == value]
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', type=Path, required=True)
    p.add_argument('--dataset-manifest', type=Path, required=True)
    p.add_argument('--splits', nargs='+', default=['train', 'validation'])
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--inits', nargs='+', default=['oracle', 'registered-r2'], help='stage subdirectories; registered/ is the run interrupted by power loss')
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    full = json.loads(a.dataset_manifest.read_text())['sequences']
    manifest = {s: m for s, m in full.items() if m['split'] in a.splits}
    G = groups(manifest)
    result, md = {}, ['# Pilot checkpoints on the OMY expansion', '',
                      f'{len(manifest)} sequences ({", ".join(a.splits)}); test withheld. Mean error mm, frame 0 excluded, equal sequence weight. '
                      'Learned models: mean of seeds 42/43/44, with the per-seed values in brackets. lost = final > 50 mm, summed over seeds.', '']
    for init in a.inits:
        if not (a.stage/init).is_dir():
            continue
        rows = load(a.stage, init, manifest)
        result[init] = {}
        md += [f'## {init} initialization', '', '| model | ' + ' | '.join(G) + ' | lost |', '|---|' + '---:|'*(len(G)+1)]
        for label, seeds in rows.items():
            entry = {'seeds': sorted(seeds)}
            cells = []
            for g, names in G.items():
                per_seed = [float(np.mean([seeds[s][n]['mean_error_m'] for n in names]))*1000 for s in sorted(seeds)]
                entry[g] = {'mean_mm': float(np.mean(per_seed)), 'per_seed_mm': per_seed,
                            'final_mm': float(np.mean([np.mean([seeds[s][n]['final_error_m'] for n in names]) for s in seeds]))*1000}
                cells.append(f'{entry[g]["mean_mm"]:.2f}' + (' [' + '/'.join(f'{v:.1f}' for v in per_seed) + ']' if len(per_seed) > 1 else ''))
            lost = sum(r['final_error_m'] > LOST_M for s in seeds.values() for r in s.values())
            entry['lost'] = lost
            entry['lost_of'] = len(seeds)*len(manifest)
            entry['lost_sequences'] = sorted({n for s in seeds.values() for n, r in s.items() if r['final_error_m'] > LOST_M})
            result[init][label] = entry
            md.append(f'| {label} | ' + ' | '.join(cells) + f' | {lost}/{entry["lost_of"]} |')
        md.append('')
    md += ['Group sizes: ' + ', '.join(f'{g} {len(n)}' for g, n in G.items()), '']
    (a.output/'groups.json').write_text(json.dumps(dict(sequences=sorted(manifest), group_sizes={g: len(n) for g, n in G.items()}, results=result), indent=2))
    (a.output/'tables.md').write_text('\n'.join(md)+'\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
