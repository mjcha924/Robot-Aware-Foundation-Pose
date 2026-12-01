#!/usr/bin/env python3
"""Frame-level analysis of tracking failures on selected validation clips.

For every (init, arm, seed) rollout of the given clips: per-frame surface error aligned with
task_phase, visible fraction, GT object speed and gripper opening. Reports where the first
sustained failure (>= RUN consecutive frames above 0.1 diameter) starts and what the scene
looked like at that moment, plus per-phase mean error. Reads existing rollouts only.
"""
import argparse
import json
from collections import OrderedDict
from pathlib import Path

import numpy as np

ARMS = ('pointnet2', 'point_transformer_local')
SHORT = dict(pointnet2='PN2', point_transformer_local='PT')
RUN = 15


def rot_deg(R):
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


def load_clip(dataset, seq):
    d = Path(dataset) / seq
    frames = [json.loads(l) for l in open(d / 'frames.jsonl')]
    replay = json.loads((d / 'validation/geometry_replay.json').read_text())['frames']
    assert len(replay) == len(frames)
    t = np.array([f['timestamp_s'] for f in frames])
    T = np.array([f['T_world_object_gt'] for f in frames], dtype=float)
    dt = np.diff(t, prepend=t[0] - (t[1] - t[0]))
    lin = np.r_[0, np.linalg.norm(np.diff(T[:, :3, 3], axis=0), axis=1)] / dt * 1000  # mm/s
    ang = np.r_[0, [rot_deg(a[:3, :3].T @ b[:3, :3]) for a, b in zip(T[:-1], T[1:])]] / dt  # deg/s
    grip = np.array([f['joint_positions'][6] for f in frames])
    return dict(phase=[f['task_phase'] for f in frames], visible=np.array([r['visible_fraction'] for r in replay]),
                lin=lin, ang=ang, grip=grip, hz=float(1 / np.median(dt[1:])))


def errors(folder):
    rows = [json.loads(l) for l in open(folder / 'frame_metrics.jsonl')]
    return np.array([r['symmetry_surface_error_m'] for r in rows]) * 1000


def onset(err, thr):
    bad = err > thr
    for i in range(1, len(bad) - RUN + 1):
        if bad[i:i + RUN].all():
            return i
    return None


def phase_spans(phase):
    spans, start = [], 0
    for i in range(1, len(phase) + 1):
        if i == len(phase) or phase[i] != phase[start]:
            spans.append((phase[start], start, i - 1)); start = i
    return spans


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dataset', required=True)
    p.add_argument('--eval-root', action='append', required=True, help='<output_root>/eval (repeatable)')
    p.add_argument('--seeds', type=int, nargs='+', required=True)
    p.add_argument('--clips', nargs='+', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    diam = {}
    md, out = [], {}
    for seq in a.clips:
        clip = load_clip(a.dataset, seq)
        summ = None
        md += [f'## {seq}', '', f'{len(clip["phase"])} frames @ {clip["hz"]:.0f} Hz. Phases (frame range, mean visible, mean GT speed mm/s · deg/s):', '']
        spans = phase_spans(clip['phase'])
        for name, s, e in spans:
            md.append(f'- `{name}` {s}–{e}: visible {clip["visible"][s:e+1].mean():.2f} (min {clip["visible"][s:e+1].min():.2f}), '
                      f'speed {clip["lin"][s:e+1].mean():.0f} mm/s · {clip["ang"][s:e+1].mean():.0f} deg/s')
        md.append('')
        series = OrderedDict()
        for init in ('oracle', 'registered'):
            md += [f'### {init} init', '', '| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |',
                   '|---|---:|---:|---:|---|---|---|---:|']
            for seed in a.seeds:
                for arm in ARMS:
                    folder = next((Path(r) / init / 'learned' / f'geometry-{arm}-s{seed}' / seq for r in a.eval_root
                                   if (Path(r) / init / 'learned' / f'geometry-{arm}-s{seed}' / seq / 'frame_metrics.jsonl').is_file()), None)
                    if folder is None:
                        md.append(f'| {SHORT[arm]} s{seed} | missing | | | | | | |'); continue
                    if summ is None:
                        summ = json.loads((folder / 'summary.json').read_text()); diam[seq] = summ['diameter_m'] * 1000
                    err = errors(folder); thr = 0.1 * diam[seq]
                    i = onset(err, thr)
                    series[f'{init}/{SHORT[arm]}/s{seed}'] = err
                    row = dict(mean=float(err[1:].mean()), final=float(err[-1]), onset=i)
                    if i is None:
                        md.append(f'| {SHORT[arm]} s{seed} | {row["mean"]:.2f} | {row["final"]:.1f} | — | | | | |')
                    else:
                        lo = max(0, i - 30)
                        row.update(phase=clip['phase'][i], visible=float(clip['visible'][i]), visible_min_prev30=float(clip['visible'][lo:i + 1].min()),
                                   lin=float(clip['lin'][i]), ang=float(clip['ang'][i]), grip=float(clip['grip'][i]))
                        md.append(f'| {SHORT[arm]} s{seed} | {row["mean"]:.2f} | {row["final"]:.1f} | {i} | `{row["phase"]}` | {row["visible"]:.2f} ({row["visible_min_prev30"]:.2f}) | '
                                  f'{row["lin"]:.0f} · {row["ang"]:.0f} | {row["grip"]:.3f} |')
                    row['phase_mean_mm'] = {name: float(err[max(s, 1):e + 1].mean()) for name, s, e in spans if e >= 1}
                    out[f'{seq}/{init}/{SHORT[arm]}/s{seed}'] = row
            md.append('')
            md += ['Per-phase mean error (mm), mean over seeds:', '', '| phase | ' + ' | '.join(SHORT[x] for x in ARMS) + ' |', '|---|---:|---:|']
            for name, s, e in spans:
                vals = []
                for arm in ARMS:
                    v = [out[k]['phase_mean_mm'].get(name) for k in out if k.startswith(f'{seq}/{init}/{SHORT[arm]}/')]
                    v = [x for x in v if x is not None]
                    vals.append(f'{np.mean(v):.1f}' if v else '')
                md.append(f'| `{name}` {s}–{e} | ' + ' | '.join(vals) + ' |')
            md.append('')
        try:
            import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
            fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=True)
            for ax, init in zip(axes[:2], ('oracle', 'registered')):
                for k, e in series.items():
                    if k.startswith(init):
                        ax.plot(e, lw=.8, color='tab:blue' if '/PN2/' in k else 'tab:orange', alpha=.8)
                ax.axhline(0.1 * diam[seq], color='k', lw=.6, ls='--'); ax.set_yscale('log'); ax.set_ylabel(f'{init} err mm'); ax.set_title(f'{seq} {init} (blue PN2, orange PT)')
                for name, s, e in spans:
                    ax.axvline(s, color='gray', lw=.4)
            axes[2].plot(clip['visible'], label='visible fraction'); axes[2].plot(clip['grip'] / max(clip['grip'].max(), 1e-9), label='gripper (norm)')
            axes[2].plot(clip['lin'] / max(clip['lin'].max(), 1e-9), label='GT speed (norm)', lw=.6)
            for name, s, e in spans:
                axes[2].axvline(s, color='gray', lw=.4); axes[2].text(s, 1.02, name, fontsize=7, rotation=20)
            axes[2].legend(fontsize=7); axes[2].set_xlabel('frame')
            fig.tight_layout(); fig.savefig(a.output / f'{seq}.png', dpi=110); plt.close(fig)
            md.append(f'![{seq}]({seq}.png)\n')
        except ImportError:
            pass
    (a.output / 'failure_clips.json').write_text(json.dumps(out, indent=1))
    (a.output / 'failure_clips.md').write_text('# Failure clip frame analysis\n\n' + '\n'.join(md) + '\n')
    print(a.output / 'failure_clips.md')


if __name__ == '__main__':
    main()
