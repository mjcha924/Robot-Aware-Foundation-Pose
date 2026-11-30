#!/usr/bin/env python3
"""Diagnostics for tracking failures in existing evaluation outputs (no training, no GPU).

Definitions are fixed here, before results are looked at:
  bad frame   = exceeds_10pct_diameter (the evaluator's own per-frame flag)
  failure run = has >= ONSET_RUN consecutive bad frames; onset = first frame of that run
  recovered   = after the onset there is a run of >= RECOVER_RUN good frames and the final frame is good

Runtime signals (computable without ground truth, from the prediction and the inputs):
  jump_mm / jump_deg  change of the predicted pose between consecutive frames (camera motion removed)
  free_space          fraction of projected CAD surface points where the observed depth is farther than
                      the predicted surface by > TAU_FRAC*diameter (the sensor sees through where the object
                      should be); computed only over points with valid depth inside the image
  occluded            fraction of projected points with observed depth nearer than predicted - tau
  outside             fraction of projected points outside the image
  effector_mm         distance from predicted object centre to the measured-FK link6 origin
Oracle-only, for description (never a runtime signal): visible_px = mask pixel count.
Supplementary: ADD-S-style nearest-point error, only to check symmetric flips (rotation stays primary).
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
ONSET_RUN, RECOVER_RUN, TAU_FRAC, NPTS = 15, 30, .1, 512


def runs_for(stage_dirs, seq):
    for tag, root in stage_dirs:
        for d in sorted(root.glob(f'*/*/{seq}')):
            if (d/'frame_metrics.jsonl').is_file() and (d/'poses.jsonl').is_file():
                yield f'{tag}/{d.relative_to(root).parent}', d


def events(bad):
    n, onset = len(bad), None
    i = 0
    while i < n:
        if bad[i]:
            j = i
            while j < n and bad[j]:
                j += 1
            if j-i >= ONSET_RUN:
                onset = i
                break
            i = j
        else:
            i += 1
    if onset is None:
        return None
    good_run, longest = 0, 0
    for b in bad[onset:]:
        good_run = 0 if b else good_run+1
        longest = max(longest, good_run)
    return dict(onset=onset, recovered=bool(longest >= RECOVER_RUN and not bad[-1]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dataset', type=Path, required=True)
    p.add_argument('--stage', action='append', required=True, help='tag=path to an evaluation stage root')
    p.add_argument('--splits', nargs='+', default=['train', 'validation'])
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--only', nargs='+', help='restrict to these sequences (smoke test)')
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    from PIL import Image
    from scipy.spatial import cKDTree
    from robot_conditioned_pose.omy_sequence import open_sequence
    from robot_conditioned_pose.contracts import mesh_diameter
    stages = [(s.split('=', 1)[0], Path(s.split('=', 1)[1])) for s in a.stage]
    manifest = json.loads((a.dataset/'dataset_manifest.json').read_text())['sequences']
    seqs = [s for s, m in manifest.items() if m['split'] in a.splits and (not a.only or s in a.only)]
    rows, frame_out = [], (a.output/'frames.jsonl').open('x')
    for si, seq in enumerate(seqs):
        reader = open_sequence(a.dataset/manifest[seq]['path'])
        diameter = float(mesh_diameter(reader.mesh))
        pts, _ = __import__('trimesh').sample.sample_surface(reader.mesh, NPTS, seed=0)
        pts_h = np.c_[pts, np.ones(len(pts))]
        tree = cKDTree(pts)
        K = reader.K
        runs = []
        for label, d in runs_for(stages, seq):
            poses = np.array([json.loads(l)['T_camera_mesh'] for l in (d/'poses.jsonl').read_text().splitlines()])
            metrics = [json.loads(l) for l in (d/'frame_metrics.jsonl').read_text().splitlines()]
            runs.append((label, poses, metrics))
        if not runs:
            continue
        n = len(reader.frames)
        T_wc = np.array([f['T_world_camera'] for f in reader.frames])
        gts = [np.asarray(reader.target(i), dtype=np.float64) for i in range(n)]
        sig = {lab: {k: np.zeros(n) for k in ('jump_mm', 'jump_deg', 'free_space', 'occluded', 'outside', 'effector_mm', 'adds_mm')} for lab, _, _ in runs}
        visible = np.zeros(n)
        for i in range(n):
            fid = reader.frames[i]['frame_id']
            with Image.open(reader.path/'depth'/(fid+'.png')) as im:
                depth = np.asarray(im, dtype=np.float32)*.001
            with Image.open(reader.path/'masks'/(fid+'.png')) as im:
                visible[i] = (np.asarray(im) > 0).sum()
            H, W = depth.shape
            eff_w = np.asarray(reader.effector_pose(i, 'link6'), dtype=np.float64)
            eff_c = np.linalg.inv(T_wc[i]) @ eff_w
            gt_pts = (gts[i] @ pts_h.T).T[:, :3]
            for lab, poses, _ in runs:
                P = poses[i]
                cam = (P @ pts_h.T).T[:, :3]
                z = cam[:, 2]
                u = np.round(K[0, 0]*cam[:, 0]/z + K[0, 2]).astype(int)
                v = np.round(K[1, 1]*cam[:, 1]/z + K[1, 2]).astype(int)
                inside = (z > 0) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
                s = sig[lab]
                s['outside'][i] = 1-inside.mean()
                obs = np.zeros(len(z)); obs[inside] = depth[v[inside], u[inside]]
                valid = inside & (obs > 0)
                tau = TAU_FRAC*diameter
                s['free_space'][i] = ((obs > z+tau) & valid).sum()/max(valid.sum(), 1)
                s['occluded'][i] = ((obs < z-tau) & valid).sum()/max(valid.sum(), 1)
                s['effector_mm'][i] = np.linalg.norm(P[:3, 3]-eff_c[:3, 3])*1000
                # supplementary symmetric error: predicted points to nearest GT-model point, in the object frame
                pred_in_obj = (np.linalg.inv(gts[i]) @ (P @ pts_h.T)).T[:, :3]
                s['adds_mm'][i] = tree.query(pred_in_obj)[0].mean()*1000
                if i:
                    # pose change in world frame, so camera motion is removed
                    A = T_wc[i-1] @ poses[i-1]; B = T_wc[i] @ P
                    R = A[:3, :3].T @ B[:3, :3]
                    s['jump_mm'][i] = np.linalg.norm(B[:3, 3]-A[:3, 3])*1000
                    s['jump_deg'][i] = np.degrees(np.arccos(np.clip((np.trace(R)-1)/2, -1, 1)))
        for lab, poses, metrics in runs:
            err = np.array([m['symmetry_surface_error_m'] for m in metrics])*1000
            bad = [bool(m['exceeds_10pct_diameter']) for m in metrics]
            ev = events(bad)
            s = sig[lab]
            row = dict(sequence=seq, scenario=manifest[seq]['scenario'], object=manifest[seq]['object'], split=manifest[seq]['split'],
                       run=lab, frames=n, diameter_mm=diameter*1000, mean_mm=float(err[1:].mean()), median_mm=float(np.median(err[1:])),
                       final_mm=float(err[-1]), final_adds_mm=float(s['adds_mm'][-1]), mean_adds_mm=float(s['adds_mm'][1:].mean()),
                       bad_fraction=float(np.mean(bad[1:])), failure=ev is not None)
            if ev:
                o = ev['onset']
                w = slice(max(1, o-30), o+1)
                row.update(onset=o, onset_s=o/30, recovered=ev['recovered'],
                           visible_px_at_onset=float(visible[o]), visible_px_min_prev_30=float(visible[w].min()),
                           visible_px_median_clip=float(np.median(visible)),
                           max_jump_mm_prev_30=float(s['jump_mm'][w].max()), max_jump_deg_prev_30=float(s['jump_deg'][w].max()),
                           free_space_at_onset=float(s['free_space'][o]), effector_mm_at_onset=float(s['effector_mm'][o]))
            rows.append(row)
            for i in range(n):
                frame_out.write(json.dumps(dict(sequence=seq, run=lab, i=i, err_mm=round(float(err[i]), 3), bad=bad[i],
                                                visible_px=int(visible[i]), **{k: round(float(v[i]), 4) for k, v in s.items()})) + '\n')
        print(f'[{si+1}/{len(seqs)}] {seq}: {len(runs)} runs, failures {sum(r["failure"] for r in rows if r["sequence"] == seq)}', flush=True)
    frame_out.close()
    (a.output/'runs.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
