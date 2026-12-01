#!/usr/bin/env python3
"""GPU: validated Isaac exports -> fixed-perturbation frozen-visual-feature cache."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sequences', type=Path, nargs='+')
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--stride', type=int, default=5)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--max-frames-per-sequence', type=int)
    p.add_argument('--hypothesis', choices=['perturbed', 'previous', 'rollout'], default='perturbed')
    p.add_argument('--rollout-dir', type=Path, help='rollout: <dir>/<sequence>/poses.jsonl from a fixed producer checkpoint')
    p.add_argument('--max-drift-diameters', type=float, default=2.,
                   help='rollout: samples whose hypothesis centre is farther than this many diameters from GT are excluded and counted (never reset to GT)')
    p.add_argument('--translation-std', type=float, default=.01)
    p.add_argument('--rotation-std-deg', type=float, default=10)
    a = p.parse_args()
    if a.stride < 1 or a.translation_std < 0 or a.rotation_std_deg < 0:
        p.error('invalid sampling/perturbation settings')
    if (a.hypothesis == 'rollout') != bool(a.rollout_dir):
        p.error('--rollout-dir goes with --hypothesis rollout')
    from validate_isaac_export import validate_sequence
    for seq in a.sequences:
        errors = validate_sequence(seq)
        if errors:
            raise ValueError(str(errors))
    import numpy as np
    import torch
    from robot_conditioned_pose.geometry import axis_angle_matrix
    from robot_conditioned_pose.model import RobotConditionedRefiner
    from robot_conditioned_pose.upstream import load_upstream, RenderBridge
    from robot_conditioned_pose.contracts import GEOMETRY_VERSION, geometry_record
    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    a.output.mkdir(parents=True, exist_ok=False)
    predictor, cfg = load_upstream(ROOT / 'third_party/FoundationPose')
    model = RobotConditionedRefiner(predictor.model).cuda().eval()
    weight = Path(cfg['ckpt_dir'])
    meta = dict(format_version=3, geometry_version=GEOMETRY_VERSION, geometries=[], cfg=cfg, sequence_ids=[], parent_groups=[], splits=[], samples=[],
        hypothesis_mode=a.hypothesis, sample_records=[],
        upstream_commit=subprocess.check_output(['git', '-C', str(ROOT / 'third_party/FoundationPose'), 'rev-parse', 'HEAD'], text=True).strip(),
        weight_sha256=hashlib.sha256(weight.read_bytes()).hexdigest(), seed=a.seed,
        translation_std_m=a.translation_std, rotation_std_deg=a.rotation_std_deg,
        provenance='OMY: measured joints plus FK; legacy: ideal link poses',
        rollout=dict(dir=str(a.rollout_dir), max_drift_diameters=a.max_drift_diameters, excluded=[],
                     rule='hypothesis_i = camera-compensated producer prediction at i-1 (what the tracker refines first at frame i); no noise, no GT reset') if a.rollout_dir else None,
        symmetry_note='identity unless mesh.symmetries_mesh explicitly supplied')
    count = 0
    from robot_conditioned_pose.omy_sequence import open_sequence
    for seq in a.sequences:
        reader = open_sequence(seq)
        ext = reader.manifest.get("omy_tracking", {})
        meta["parent_groups"].append(ext.get("parent_group", str(seq.resolve())))
        meta["splits"].append(ext.get("split", "legacy"))
        # Content identity catches copied sequences at different paths.
        frames_path = seq / reader.manifest['frames_file']
        meta['sequence_ids'].append(hashlib.sha256(frames_path.read_bytes()).hexdigest())
        bridge = RenderBridge(predictor, reader.mesh)
        meta['geometries'].append(dict(sequence=seq.name, **geometry_record(reader.mesh, bridge.diameter)))
        indices = list(range(1 if a.hypothesis in ("previous", "rollout") else 0, len(reader.frames), a.stride))
        if a.hypothesis == 'rollout':
            rows = [json.loads(l) for l in (a.rollout_dir/seq.name/'poses.jsonl').read_text().splitlines()]
            if len(rows) != len(reader.frames) or any(r['frame_id'] != f['frame_id'] for r, f in zip(rows, reader.frames)):
                raise ValueError('rollout poses do not align with ' + seq.name)
            produced = [torch.as_tensor(r['T_camera_mesh'], dtype=torch.float32) for r in rows]
        if a.max_frames_per_sequence is not None:
            if a.max_frames_per_sequence < 1: raise ValueError("max frames must be positive")
            indices = [indices[j] for j in np.linspace(0, len(indices)-1, min(len(indices), a.max_frames_per_sequence), dtype=int)]
        for i in indices:
            gt = reader.target(i)
            hypothesis = gt.clone()
            if a.hypothesis == "previous":
                previous = reader.target(i-1)
                current_camera = torch.as_tensor(reader.frames[i]["T_world_camera"], dtype=torch.float32)
                previous_camera = torch.as_tensor(reader.frames[i-1]["T_world_camera"], dtype=torch.float32)
                hypothesis = torch.linalg.inv(current_camera) @ previous_camera @ previous
            if a.hypothesis == 'rollout':
                current_camera = torch.as_tensor(reader.frames[i]["T_world_camera"], dtype=torch.float32)
                previous_camera = torch.as_tensor(reader.frames[i-1]["T_world_camera"], dtype=torch.float32)
                hypothesis = torch.linalg.inv(current_camera) @ previous_camera @ produced[i-1]
                hypothesis[3] = torch.tensor([0., 0., 0., 1.])
                drift = float(torch.linalg.norm(hypothesis[:3, 3]-gt[:3, 3]))
                if drift > a.max_drift_diameters*bridge.diameter:
                    meta['rollout']['excluded'].append(dict(sequence=seq.name, frame_index=i, drift_m=drift)); continue
            else:
                hypothesis[:3, :3] = axis_angle_matrix(torch.randn(1, 3) * np.deg2rad(a.rotation_std_deg))[0] @ hypothesis[:3, :3]
                hypothesis[:3, 3] += torch.randn(3) * a.translation_std
            if hypothesis[2, 3] <= 0:
                continue
            points = reader.points(i, hypothesis, bridge.diameter)
            rgb, depth = reader.observation(i)
            va, vb = bridge.pair(rgb, depth, reader.K, hypothesis[None].cuda())
            visual = model.encode_visual(va, vb).cpu()[0]
            sample = dict(visual=visual, points=points, hypothesis=hypothesis, target=gt,
                cad=reader.cad, diameter=torch.tensor(bridge.diameter), symmetries=reader.symmetries)
            name = f'{count:07d}.pt'; torch.save(sample, a.output / name)
            meta['samples'].append(name)
            rec = dict(sequence=seq.name, frame_index=i)
            if a.hypothesis == 'rollout':
                rec['hypothesis_error_m'] = float(torch.linalg.norm(hypothesis[:3, 3]-gt[:3, 3]))
            meta['sample_records'].append(rec)
            count += 1
    if not count:
        raise ValueError('no samples generated')
    torch.save({k: v.cpu() for k, v in predictor.model.state_dict().items()
                if k.startswith(('trans_head.', 'rot_head.'))}, a.output / 'heads.pt')
    (a.output / 'manifest.json').write_text(json.dumps(meta, indent=2))
    print(f'Prepared {count} examples in {a.output}')

if __name__ == '__main__':
    main()
