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
    p.add_argument('--rollout-dir', type=Path, help='rollout: <dir>/<sequence>/hypotheses.jsonl recorded by evaluate_robot_tracker.py --record-hypotheses')
    p.add_argument('--producer', help='rollout: producer name recorded in the manifest')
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
        rollout=dict(dir=str(a.rollout_dir), producer=a.producer, cache_semantic_version='rollout-candidate-v2', invalid=[], sources={},
                     rule='hypothesis_i = recorded input of the first refinement at frame i of a continuous oracle-first-frame rollout (no GT reset); no noise; no GT-error filtering; only technically invalid candidates are skipped with a reason') if a.rollout_dir else None,
        symmetry_note='identity unless mesh.symmetries_mesh explicitly supplied')
    count = 0
    from robot_conditioned_pose.omy_sequence import open_sequence
    for seq in a.sequences:
        reader = open_sequence(seq)
        ext = reader.manifest.get("omy_tracking", reader.manifest.get("robot_tracking", {}))
        meta["parent_groups"].append(ext.get("parent_group", str(seq.resolve())))
        meta["splits"].append(ext.get("split", "legacy"))
        # Content identity catches copied sequences at different paths.
        frames_path = seq / reader.manifest['frames_file']
        meta['sequence_ids'].append(hashlib.sha256(frames_path.read_bytes()).hexdigest())
        bridge = RenderBridge(predictor, reader.mesh)
        meta['geometries'].append(dict(sequence=seq.name, **geometry_record(reader.mesh, bridge.diameter)))
        indices = list(range(1 if a.hypothesis in ("previous", "rollout") else 0, len(reader.frames), a.stride))
        if a.hypothesis == 'rollout':
            hfile = a.rollout_dir/seq.name/'hypotheses.jsonl'
            rows = {json.loads(l)['frame_index']: json.loads(l) for l in hfile.read_text().splitlines()}
            if sorted(rows) != list(range(1, len(reader.frames))) or any(rows[i]['frame_id'] != reader.frames[i]['frame_id'] for i in rows):
                raise ValueError('recorded hypotheses do not align with ' + seq.name)
            run = json.loads((a.rollout_dir/seq.name/'run.json').read_text())
            meta['rollout']['sources'][seq.name] = dict(hypotheses_sha256=hashlib.sha256(hfile.read_bytes()).hexdigest(),
                checkpoint_sha256=run.get('checkpoint_sha256'), initialization=run.get('initialization'),
                initial_pose_sha256=run.get('initial_pose_sha256'), iterations=run.get('iterations'), source_commit=run.get('source_commit'))
            final = {json.loads(l)['frame_index']: json.loads(l)['T_camera_mesh'] for l in (a.rollout_dir/seq.name/'poses.jsonl').read_text().splitlines()}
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
                hypothesis = torch.as_tensor(rows[i]['T_camera_mesh'], dtype=torch.float32)
                reason = None
                if not torch.isfinite(hypothesis).all():
                    reason = 'nonfinite'
                else:
                    try:
                        from robot_conditioned_pose.motion_prior import validate_pose
                        validate_pose(hypothesis)
                    except ValueError:
                        reason = 'invalid_homogeneous'
                if reason is None and hypothesis[2, 3] <= 0:
                    reason = 'nonpositive_depth'
                if reason:
                    meta['rollout']['invalid'].append(dict(sequence=seq.name, frame_index=i, reason=reason)); continue
            else:
                hypothesis[:3, :3] = axis_angle_matrix(torch.randn(1, 3) * np.deg2rad(a.rotation_std_deg))[0] @ hypothesis[:3, :3]
                hypothesis[:3, 3] += torch.randn(3) * a.translation_std
            if hypothesis[2, 3] <= 0:
                continue
            points = reader.points(i, hypothesis, bridge.diameter)
            rgb, depth = reader.observation(i)
            try:
                va, vb = bridge.pair(rgb, depth, reader.K, hypothesis[None].cuda())
            except Exception as error:
                if a.hypothesis != 'rollout':
                    raise
                meta['rollout']['invalid'].append(dict(sequence=seq.name, frame_index=i, reason='crop_or_render_failed', error=repr(error)[:200])); continue
            visual = model.encode_visual(va, vb).cpu()[0]
            sample = dict(visual=visual, points=points, hypothesis=hypothesis, target=gt,
                cad=reader.cad, diameter=torch.tensor(bridge.diameter), symmetries=reader.symmetries)
            name = f'{count:07d}.pt'; torch.save(sample, a.output / name)
            sample_sha = hashlib.sha256((a.output / name).read_bytes()).hexdigest()
            meta['samples'].append(name)
            rec = dict(sequence=seq.name, frame_index=i)
            if a.hypothesis == 'rollout':
                # diagnostics only (never used for selection)
                rel = torch.linalg.inv(gt) @ hypothesis
                rec.update(producer=a.producer, timestamp_s=reader.frames[i].get('timestamp_s'),
                           hypothesis_translation_error_m=float(torch.linalg.norm(rel[:3, 3])),
                           hypothesis_rotation_error_deg=float(torch.rad2deg(torch.arccos(((torch.trace(rel[:3, :3])-1)/2).clamp(-1, 1)))),
                           producer_final_pose=final[i], file_sha256=None)
            if a.hypothesis == 'rollout':
                rec['file_sha256'] = sample_sha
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
