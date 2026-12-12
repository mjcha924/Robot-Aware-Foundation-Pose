#!/usr/bin/env python3
"""TRAIN-only measurement collection for the learned-R study (docs/OMY_LEARNED_R_PLAN.md). GPU.

For every frame k >= 1 of every train sequence: start pose s = GT_k boxplus eps (fixed seeded mixture), one refinement
z = refine(k, s) with the evaluation settings, and runtime-only features. GT is used only to build s and the error label;
features never read GT except through s (as a filter prior would be near GT). Validation/test sequences are refused.

Output per sequence: <output>/<refiner>/<sequence>.jsonl (one row per frame); <output>/<refiner>/run.json.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))

SEQS = Path('/home/a09/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/train_sequences.json')
CAL = ROOT/'outputs/omy_filter_001/calibration.json'
MIX = dict(p_tracking=.7, tracking=dict(rot_deg=1., trans_mm=2.), drifted=dict(rot_deg=4., trans_mm=8.))   # fixed in the plan


def probe_stats(probe, pose, depth, K, tau, diameter):
    """hidden fraction, counted fraction, median / p90 |obs - predicted| depth over valid probe points (/ diameter)."""
    cam = (pose @ probe.points.T).T[:, :3]
    n = probe.normals @ pose[:3, :3].T
    front = (n*cam).sum(1) < 0
    z = cam[:, 2]; H, W = depth.shape
    with np.errstate(divide='ignore', invalid='ignore'):
        u = np.round(K[0, 0]*cam[:, 0]/z+K[0, 2]).astype(int); v = np.round(K[1, 1]*cam[:, 1]/z+K[1, 2]).astype(int)
    inside = front & (z > 0) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
    obs = np.zeros(len(z)); obs[inside] = depth[v[inside], u[inside]]
    valid = inside & (obs > 0)
    if not valid.any():
        return dict(h=1., counted=0., res_med=1., res_p90=1.)
    r = np.abs(obs[valid]-z[valid])/diameter
    return dict(h=float(((obs < z-tau) & valid).sum()/valid.sum()), counted=float(valid.sum()/len(z)),
                res_med=float(np.median(r)), res_p90=float(np.percentile(r, 90)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--refiner', required=True, help="'foundationpose' or a checkpoint name under omy_frame_gate_002/training")
    p.add_argument('--checkpoint', type=Path, help='best.pt path; --refiner is then only the output label (default: omy_frame_gate_002/training/<refiner>/best.pt)')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--iterations', type=int, default=2)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--sequences', type=Path, default=SEQS, help='JSON {name: path} of TRAIN sequences (default: the 86 of omy_rollout_cand_001)')
    p.add_argument('--limit-sequences', type=int, help='smoke test only')
    p.add_argument('--limit-frames', type=int, help='smoke test only')
    a = p.parse_args()
    import torch
    from robot_conditioned_pose.omy_sequence import open_sequence
    from robot_conditioned_pose.contracts import mesh_diameter, check_checkpoint
    from robot_conditioned_pose.upstream import load_upstream, RenderBridge
    from robot_conditioned_pose.model import RobotConditionedRefiner, checkpoint_architecture, CAD_INPUT_POINTS, MODES
    from robot_conditioned_pose.tracking_policy import SurfaceProbe, finger_closure
    from robot_conditioned_pose.imm_filter import so3_exp, so3_log
    out = a.output/a.refiner
    out.mkdir(parents=True, exist_ok=False)
    cal = json.loads(CAL.read_text())
    predictor, cfg = load_upstream(ROOT/'third_party/FoundationPose')
    if a.refiner == 'foundationpose':
        ckpt, saved = None, None
        model = RobotConditionedRefiner(predictor.model, mode='visual', fusion_gate='none').cuda().eval()
    else:
        ckpt = a.checkpoint if a.checkpoint else ROOT/'outputs/omy_frame_gate_002/training'/a.refiner/'best.pt'
        saved = torch.load(ckpt, map_location='cuda', weights_only=True)
        arch = checkpoint_architecture(saved)
        model = RobotConditionedRefiner(predictor.model, mode=saved['mode'] if arch['fusion_gate'] != 'none' else 'visual',
                                        fusion_gate=arch['fusion_gate']).cuda().eval()
        check_checkpoint(saved, cfg)
        missing, unexpected = model.load_state_dict(saved['model'], strict=False)
        if unexpected or any(not k.startswith(('upstream.encodeA.', 'upstream.encodeAB.', 'upstream.pos_embed.')) for k in missing):
            raise ValueError((missing, unexpected))
        assert saved['mode'] in MODES
        model.mode = saved['mode']
    seqs = json.loads(a.sequences.read_text())
    names = sorted(seqs)[:a.limit_sequences]
    (out/'run.json').write_text(json.dumps(dict(refiner=a.refiner, checkpoint=str(ckpt) if ckpt else None, iterations=a.iterations,
        seed=a.seed, mixture=MIX, sequences=names, sequences_file=str(a.sequences), calibration=str(CAL), source_commit=subprocess.check_output(
            ['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(), note='TRAIN only; GT used for start pose and label'), indent=1))
    for si, name in enumerate(names):
        reader = open_sequence(Path(seqs[name]))
        assert reader.manifest.get('omy_tracking', {}).get('split') in ('train', 'legacy') if a.sequences != SEQS else reader.manifest.get('omy_tracking', {}).get('split', 'train') in ('train', 'legacy'), name
        if model.mode in CAD_INPUT_POINTS:
            reader.set_input_cad_points(CAD_INPUT_POINTS[model.mode])
        diameter = float(mesh_diameter(reader.mesh)); tau = cal['hidden_tau_fraction_of_diameter']*diameter
        bridge = RenderBridge(predictor, reader.mesh); probe = SurfaceProbe(reader.mesh)
        rng = np.random.default_rng([a.seed, si])
        rows = []
        n = len(reader.frames) if a.limit_frames is None else min(len(reader.frames), a.limit_frames)
        for k in range(1, n):
            g = np.asarray(reader.target(k), dtype=np.float64)
            kind = 'tracking' if rng.random() < MIX['p_tracking'] else 'drifted'
            w = np.radians(MIX[kind]['rot_deg'])*rng.standard_normal(3); t = MIX[kind]['trans_mm']/1000*rng.standard_normal(3)
            s = g.copy(); s[:3, :3] = g[:3, :3] @ so3_exp(w); s[:3, 3] = g[:3, 3]+t
            rgb, depth = reader.observation(k)
            pose = torch.as_tensor(s, dtype=torch.float32, device='cuda')[None]
            def points(hyp):
                if model.mode == 'visual':
                    return hyp.new_zeros((1, 1, 11))
                return reader.points(k, hyp[0], diameter)[None]
            z = bridge.refine(model, rgb, depth, reader.K, pose, points, cfg, a.iterations)[0].detach().double().cpu().numpy()
            fs, fz = probe_stats(probe, s, depth, reader.K, tau, diameter), probe_stats(probe, z, depth, reader.K, tau, diameter)
            state = reader.robot_state(k)
            closed = finger_closure(list(reader.joint_names), state['joint_positions'], cal['fingers']) > cal['gripper_closed_threshold']
            E = reader.effector_pose(k, 'link6').double().numpy()
            ow = np.array(reader.frames[k]['T_world_camera'], dtype=np.float64) @ s
            innov_r = so3_log(s[:3, :3].T @ z[:3, :3]); innov_t = z[:3, 3]-s[:3, 3]
            rows.append(dict(seq=name, frame=k, kind=kind, diameter_m=diameter, s=s.tolist(), z=z.tolist(), gt=g.tolist(),
                             feat=dict(h_s=fs['h'], h_z=fz['h'], counted_s=fs['counted'], counted_z=fz['counted'],
                                       res_med_z=fz['res_med'], res_p90_z=fz['res_p90'],
                                       innov_rot_deg=float(np.degrees(np.linalg.norm(innov_r))),
                                       innov_trans_rel=float(np.linalg.norm(innov_t)/diameter), closed=float(closed),
                                       eff_dist_rel=float(np.linalg.norm(E[:3, 3]-ow[:3, 3])/diameter)),
                             err_rot_body=so3_log(g[:3, :3].T @ z[:3, :3]).tolist(), err_trans_cam=(z[:3, 3]-g[:3, 3]).tolist()))
        with open(out/f'{name}.jsonl', 'x') as f:
            f.write(''.join(json.dumps(r)+'\n' for r in rows))
        print(name, len(rows), flush=True)
    print('COLLECT_DONE', flush=True)


if __name__ == '__main__':
    main()
