#!/usr/bin/env python3
"""TRAIN-only motion-model statistics for the stage-3 IMM filter (CPU, GT poses, no validation/test files).

Per consecutive frame pair (k-1, k) of every train sequence, with world object pose O and world effector pose E (link6):
  static residual   r_S = displacement of O_k vs O_{k-1}
  attached residual r_A = displacement of O_k vs E_k E_{k-1}^-1 O_{k-1}
(displacement = mean distance of 512 CAD surface points). Mode label: attached if r_A < r_S and the two models differ by
>= 0.5 mm (otherwise undetermined, the previous label is kept; sequences start static). Reports, split by gripper closed
/ open (TRAIN calibration threshold): mode transition rates per frame (for the IMM switching matrix) and the residual of
the matching model per mode (for process noise Q: per-axis translation std mm, rotation std deg).
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from robot_conditioned_pose.tracking_policy import SurfaceProbe, finger_closure  # noqa: E402

SEQS = Path('/home/a09/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/train_sequences.json')
CAL = ROOT/'docs/results/omy_hidden_policy_001/calibration.json'


def log_se3(T):
    R = T[:3, :3]; t = T[:3, 3]
    th = np.arccos(np.clip((np.trace(R)-1)/2, -1, 1))
    w = np.zeros(3) if th < 1e-9 else th/(2*np.sin(th))*np.array([R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1]])
    return w, t


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    from robot_conditioned_pose.omy_sequence import open_sequence
    cal = json.loads(CAL.read_text())
    seqs = json.loads(SEQS.read_text())
    trans = {c: np.zeros((2, 2), int) for c in ('closed', 'open')}      # [from, to], 0 static 1 attached
    resid = {m: dict(w=[], t=[]) for m in ('static', 'attached')}
    labels_by_grip = {c: np.zeros(3, int) for c in ('closed', 'open')}  # static / attached / undetermined-kept
    for name, path in seqs.items():
        r = open_sequence(Path(path))
        assert r.manifest.get('omy_tracking', {}).get('split', 'train') in ('train', 'legacy'), name
        probe = SurfaceProbe(r.mesh)
        n = len(r.frames)
        O = [np.array(f['T_world_camera'], dtype=np.float64) @ r.target(i).double().numpy() for i, f in enumerate(r.frames)]
        E = [r.effector_pose(i, 'link6').double().numpy() for i in range(n)]
        prev = 0
        for k in range(1, n):
            pa = E[k] @ np.linalg.inv(E[k-1]) @ O[k-1]
            rs = probe.displacement(O[k], O[k-1]); ra = probe.displacement(O[k], pa)
            closed = finger_closure(list(r.joint_names), r.robot_state(k)['joint_positions'], cal['fingers']) > cal['gripper_closed_threshold']
            c = 'closed' if closed else 'open'
            if abs(rs-ra) >= .0005:
                lab = int(ra < rs); labels_by_grip[c][lab] += 1
            else:
                lab = prev; labels_by_grip[c][2] += 1
            trans[c][prev, lab] += 1
            pred = pa if lab else O[k-1]
            w, t = log_se3(np.linalg.inv(pred) @ O[k])
            resid['attached' if lab else 'static']['w'].append(np.degrees(w)); resid['attached' if lab else 'static']['t'].append(t*1000)
            prev = lab
        print(name, flush=True)
    out = dict(note='TRAIN only, GT poses; validation/test never read', effector_link='link6', label_rule=__doc__.split('\n\n')[1].strip(),
               transitions={c: dict(counts=m.tolist(), p_static_to_attached=float(m[0, 1]/max(m[0].sum(), 1)),
                                    p_attached_to_static=float(m[1, 0]/max(m[1].sum(), 1))) for c, m in trans.items()},
               label_counts={c: dict(static=int(v[0]), attached=int(v[1]), undetermined_kept=int(v[2])) for c, v in labels_by_grip.items()})
    for m, d in resid.items():
        W = np.array(d['w']); T = np.array(d['t'])
        out[f'process_{m}'] = dict(frames=len(W), rot_std_deg=W.std(0).tolist(), trans_std_mm=T.std(0).tolist(),
                                   rot_p99_deg=float(np.percentile(np.linalg.norm(W, axis=1), 99)),
                                   trans_p99_mm=float(np.percentile(np.linalg.norm(T, axis=1), 99)))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with open(a.output, 'x') as f:
        f.write(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
