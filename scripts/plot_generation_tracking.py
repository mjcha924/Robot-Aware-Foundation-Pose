"""Plot measured clip-level results and matched-parent lighting differences."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def plot(results, output):
    data = json.loads(Path(results).read_text())
    if not data['complete']:
        raise ValueError('Cannot plot an incomplete comparison as complete')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    robots = sorted({row['robot'] for row in data['tables']})
    lights = ['baseline', 'weak_diffuse', 'side']
    colors = {'FoundationPose': '#c66b32', 'geometry-none': '#216a91'}
    fig, axes = plt.subplots(1, len(robots), figsize=(11, 4), squeeze=False)
    for ax, robot in zip(axes[0], robots):
        for i, (model, color) in enumerate(colors.items()):
            rows = [next(r for r in data['tables'] if r['robot'] == robot and r['model'] == model and r['lighting'] == light) for light in lights]
            ax.bar(np.arange(3) + (i - .5) * .36, [r['mean_mm'] for r in rows], .36, label=model, color=color)
        ax.set(xticks=range(3), xticklabels=['Baseline', 'Weak diffuse', 'Side'], ylabel='Mean tracked-frame surface error (mm)', title=robot)
        ax.grid(axis='y', alpha=.2)
    axes[0, 0].legend(fontsize=8)
    allocation = 'Reserved validation' if {r['split'] for r in data['rows']} == {'validation'} else 'Development stress test'
    fig.suptitle(f'{allocation}: equal clip weights, oracle first-frame pose')
    fig.tight_layout()
    fig.savefig(output / 'tracking_errors.png', dpi=160)
    plt.close(fig)

    keyed = {(r['sequence_id'], r['model']): r for r in data['rows']}
    fig, axes = plt.subplots(1, len(robots), figsize=(11, 4), squeeze=False)
    for ax, robot in zip(axes[0], robots):
        labels = []
        for light in lights[1:]:
            for family, models in [('FoundationPose', ['foundationpose']), ('geometry-none', [m for m in data['models'] if m != 'foundationpose'])]:
                deltas = {}
                for row in data['rows']:
                    if row['factors']['robot'] != robot or row['lighting'] != light or row['model'] not in models:
                        continue
                    parent = row['physical_parent']
                    deltas.setdefault(parent, []).append(row['mean_mm'] - keyed[(parent, row['model'])]['mean_mm'])
                values = [np.mean(v) for _, v in sorted(deltas.items())]
                x = len(labels)
                labels.append(f'{light}\n{family}\nn={len(values)} parents')
                ax.scatter(x + np.linspace(-.12, .12, len(values)), values, s=16, color=colors[family], alpha=.6)
                ax.scatter([x], [np.mean(values)], marker='_', s=230, color='black', zorder=3)
        ax.axhline(0, color='gray', linewidth=1)
        ax.set(xticks=range(len(labels)), xticklabels=labels, ylabel='Lighting minus parent baseline error (mm)', title=robot)
        ax.tick_params(axis='x', labelsize=7)
        ax.grid(axis='y', alpha=.2)
    fig.suptitle('Matched lighting effect: each dot is one physical parent; black marks the mean')
    fig.tight_layout()
    fig.savefig(output / 'paired_lighting.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    plot(args.results, args.output)
