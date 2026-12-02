#!/usr/bin/env python3
"""TRAIN-only measurement-noise study for the stage-3 filter design (CPU, no GPU, no validation/test files).

Source: the train rollouts of omy_rollout_cand_001 (producer geometry-none-s42, static tracker, oracle init). In those runs
every frame's output is refine(prediction), with prediction = static propagation of the previous output, recorded in
hypotheses.jsonl. So per frame we have prediction p, measurement z (the refined output) and GT g.

Per frame: hidden fraction h of the probe at p (SurfaceProbe, tau = 0.1 diameter, as the runtime flag), errors of z and p
against GT (translation mm, rotation deg; rotation summarised on the asymmetric object only), symmetric surface error of z
from frame_metrics, and the measurement residual in camera-frame translation for the tail-shape check (Gaussian vs Student-t).
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from robot_conditioned_pose.tracking_policy import SurfaceProbe  # noqa: E402

BANK = Path('/home/a09/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/bank/rollouts/geometry-none')
SEQS = Path('/home/a09/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/train_sequences.json')
BINS = [0, .2, .4, .6, .7, .8, .85, .9, .95, 1.0001]


def rot_deg(r):
    return float(np.degrees(np.arccos(np.clip((np.trace(r)-1)/2, -1, 1))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--stride', type=int, default=3)
    a = p.parse_args()
    from robot_conditioned_pose.omy_sequence import open_sequence
    from robot_conditioned_pose.contracts import mesh_diameter
    seqs = json.loads(SEQS.read_text())
    rows = []
    for name, path in seqs.items():
        run = BANK/name
        assert json.loads((run/'run.json').read_text())['split'] in ('train', 'legacy'), name   # never validation/test
        reader = open_sequence(Path(path))
        probe = SurfaceProbe(reader.mesh)
        diam = float(mesh_diameter(reader.mesh)); tau = .1*diam
        hyp = {r['frame_index']: np.array(r['T_camera_mesh']) for r in map(json.loads, (run/'hypotheses.jsonl').read_text().splitlines())}
        out = {r['frame_index']: np.array(r['T_camera_mesh']) for r in map(json.loads, (run/'poses.jsonl').read_text().splitlines())}
        sym = {r['frame_index']: r['symmetry_surface_error_m'] for r in map(json.loads, (run/'frame_metrics.jsonl').read_text().splitlines())}
        replay = Path(path)/'validation/geometry_replay.json'
        vis = [f['visible_fraction'] for f in json.loads(replay.read_text())['frames']] if replay.is_file() else None
        for i in range(1, len(reader.frames), a.stride):
            if i not in hyp:
                continue
            _, depth = reader.observation(i)
            g = np.asarray(reader.target(i), dtype=np.float64); pr = hyp[i]; z = out[i]
            h, n = probe.hidden_fraction(pr, depth, reader.K, tau)
            rows.append(dict(seq=name, obj=name.split('_')[0], frame=i, h=h, probe_points=n, diameter_mm=diam*1000,
                             visible=None if vis is None else vis[i],
                             z_t=float(np.linalg.norm(z[:3, 3]-g[:3, 3])*1000), p_t=float(np.linalg.norm(pr[:3, 3]-g[:3, 3])*1000),
                             z_r=rot_deg(g[:3, :3].T @ z[:3, :3]), p_r=rot_deg(g[:3, :3].T @ pr[:3, :3]),
                             z_sym=sym[i]*1000, z_res=((z[:3, 3]-g[:3, 3])*1000).tolist(),
                             innov_t=float(np.linalg.norm(z[:3, 3]-pr[:3, 3])*1000)))
        print(name, len(rows), flush=True)
    a.output.mkdir(parents=True, exist_ok=False)
    (a.output/'frames.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    summarize(rows, a.output)


def summarize(rows, out):
    from scipy import stats
    h = np.array([r['h'] for r in rows])
    lines = ['# TRAIN measurement noise vs probe hidden fraction (prediction pose)', '',
             f'{len(rows)} frames, {len({r["seq"] for r in rows})} train sequences, producer geometry-none-s42, stride 3.', '',
             '| hidden fraction h | frames | meas trans mm p50 / p90 / p99 | pred trans mm p50 | meas sym-surface mm p50 / p90 | meas rot deg p50 / p90 (asymmetric) | meas worse than pred (trans) | Student-t dof (per-axis residual) | t vs Gaussian loglik gain / frame |',
             '|---|---:|---|---:|---|---|---:|---:|---:|']
    table = []
    for lo, hi in zip(BINS[:-1], BINS[1:]):
        sel = [r for r, x in zip(rows, h) if lo <= x < hi]
        if not sel:
            continue
        zt = np.array([r['z_t'] for r in sel]); pt = np.array([r['p_t'] for r in sel]); zs = np.array([r['z_sym'] for r in sel])
        zr = np.array([r['z_r'] for r in sel if r['obj'] == 'asymmetric'])
        res = np.concatenate([r['z_res'] for r in sel])
        dof, loc, sc = stats.t.fit(res, floc=0)
        g_ll = stats.norm.logpdf(res, 0, res.std()).sum(); t_ll = stats.t.logpdf(res, dof, 0, sc).sum()
        q = lambda v, k: float(np.percentile(v, k)) if len(v) else float('nan')
        row = dict(bin=f'{lo:.2f}-{min(hi, 1):.2f}', n=len(sel), zt=[q(zt, 50), q(zt, 90), q(zt, 99)], pt50=q(pt, 50),
                   zs=[q(zs, 50), q(zs, 90)], zr=[q(zr, 50), q(zr, 90)], worse=float(np.mean(zt > pt)), dof=float(dof),
                   t_gain=float((t_ll-g_ll)/len(sel)), axis_std_mm=float(res.std()), t_scale_mm=float(sc))
        table.append(row)
        lines.append(f"| {row['bin']} | {row['n']} | {row['zt'][0]:.1f} / {row['zt'][1]:.1f} / {row['zt'][2]:.1f} | {row['pt50']:.1f} | "
                     f"{row['zs'][0]:.1f} / {row['zs'][1]:.1f} | {row['zr'][0]:.1f} / {row['zr'][1]:.1f} | {row['worse']:.2f} | {row['dof']:.1f} | {row['t_gain']:.2f} |")
    vis = [r for r in rows if r['visible'] is not None]
    lines += ['', f'GT visibility check (expansion train clips with labels, {len(vis)} frames): corr(h, visible) = '
              f"{np.corrcoef([r['h'] for r in vis], [r['visible'] for r in vis])[0, 1]:.2f}"]
    (out/'tables.md').write_text('\n'.join(lines)+'\n')
    (out/'summary.json').write_text(json.dumps(table, indent=1))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
