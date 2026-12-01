#!/usr/bin/env python3
"""Calibrate stage-1 policy thresholds on TRAIN sequences only (never validation/test).

gripper_closed_threshold: two-class Otsu split of the mean finger-joint value over all train frames.
hidden_threshold: on expansion train sequences (they carry visible/amodal fractions), the
  SurfaceProbe hidden fraction at the GT pose is compared with the label visible/amodal < 0.1;
  the threshold with the best balanced accuracy on a fixed grid is kept. GT is used here only
  to calibrate on train data; at inference the probe runs on the tracker's own pose.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
FINGERS = ('rh_l1', 'rh_r1_joint', 'rh_l2', 'rh_r2')
TAU_FRAC, HIDDEN_LABEL, STRIDE = .1, .1, 3


def otsu(values, bins=256):
    hist, edges = np.histogram(values, bins=bins)
    centers = (edges[:-1]+edges[1:])/2
    w = np.cumsum(hist); w2 = w[-1]-w
    m = np.cumsum(hist*centers); mt = m[-1]
    with np.errstate(divide='ignore', invalid='ignore'):
        between = (mt*w/w[-1] - m)**2 / (w*w2)
    between[~np.isfinite(between)] = 0
    return float(centers[np.argmax(between)])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--expansion', type=Path, required=True)
    p.add_argument('--pilot', type=Path, required=True, help='pilot dataset root')
    p.add_argument('--pilot-manifest', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    from PIL import Image
    from robot_conditioned_pose.omy_sequence import open_sequence
    from robot_conditioned_pose.contracts import mesh_diameter
    from robot_conditioned_pose.tracking_policy import finger_closure, SurfaceProbe
    em = json.loads((a.expansion/'dataset_manifest.json').read_text())['sequences']
    pm = json.loads(a.pilot_manifest.read_text())['sequences']
    exp_train = sorted(s for s, m in em.items() if m['split'] == 'train')
    pilot_train = sorted(s for s, m in pm.items() if m['split'] == 'train')
    closure = []
    for root, names, paths in ((a.expansion, exp_train, {s: em[s]['path'] for s in exp_train}),
                               (a.pilot, pilot_train, {s: pm[s]['path'] for s in pilot_train})):
        for s in names:
            r = open_sequence(root/paths[s])
            closure += [finger_closure(list(r.joint_names), f['joint_positions'], FINGERS) for f in r.frames]
    closure = np.array(closure)
    thr = otsu(closure)
    rows = []
    for s in exp_train:
        r = open_sequence(a.expansion/em[s]['path'])
        vis = [f['visible_fraction'] for f in json.loads((a.expansion/em[s]['path']/'validation/geometry_replay.json').read_text())['frames']]
        probe = SurfaceProbe(r.mesh)
        tau = TAU_FRAC*float(mesh_diameter(r.mesh))
        for i in range(0, len(r.frames), STRIDE):
            with Image.open(r.path/'depth'/(r.frames[i]['frame_id']+'.png')) as im:
                depth = np.asarray(im, dtype=np.float32)*.001
            h, n = probe.hidden_fraction(np.asarray(r.target(i), dtype=np.float64), depth, r.K, tau)
            rows.append((s, i, h, n, vis[i]))
    h = np.array([x[2] for x in rows]); y = np.array([x[4] < HIDDEN_LABEL for x in rows])
    grid = np.round(np.arange(.05, .96, .05), 2)
    scores = {float(t): float(((h > t) & y).sum()/max(y.sum(), 1)/2 + ((h <= t) & ~y).sum()/max((~y).sum(), 1)/2) for t in grid}
    best = max(scores, key=scores.get)
    out = dict(fingers=FINGERS, gripper_closed_threshold=thr,
               closure_quantiles={q: float(np.quantile(closure, q)) for q in (.01, .1, .5, .9, .99)},
               closed_fraction_train=float((closure > thr).mean()), closure_frames=int(len(closure)),
               hidden_tau_fraction_of_diameter=TAU_FRAC, hidden_label='visible/amodal < 0.1 (train labels)',
               hidden_threshold=best, hidden_balanced_accuracy=scores[best], hidden_grid=scores,
               hidden_frames=int(len(h)), hidden_positive_frames=int(y.sum()), stride=STRIDE,
               train_sequences=dict(expansion=exp_train, pilot=pilot_train),
               note='train data only; validation/test never read')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x') as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ('gripper_closed_threshold', 'closure_quantiles', 'closed_fraction_train', 'hidden_threshold', 'hidden_balanced_accuracy', 'hidden_positive_frames', 'hidden_frames')}, indent=1))


if __name__ == '__main__':
    main()
