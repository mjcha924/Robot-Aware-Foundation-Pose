#!/usr/bin/env python3
"""Compatibility check: can upstream FoundationPose register and track OMY expansion sequences?

For each given sequence directory:
  1. open it with the project reader (the same one training/evaluation use);
  2. run upstream FoundationPose.register on frame 0 (RGB, depth, K, CAD mesh, frame-0
     oracle visible mask; no pose GT), seed 0, one try;
  3. record the frame-0 error against GT (reporting only, after the pose is saved).
Tracking is run afterwards with scripts/evaluate_robot_tracker.py --method visual
(upstream refiner weights, no project training) from the registered pose.

This is a data-format/usability check on a handful of clips, not a benchmark.
"""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sequences', type=Path, nargs='+')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--iterations', type=int, default=5)
    a = p.parse_args()
    import numpy as np
    import torch
    from PIL import Image
    a.output.mkdir(parents=True, exist_ok=False)
    up = ROOT/'third_party/FoundationPose'
    sys.path.insert(0, str(up)); sys.path.insert(0, str(up/'learning/models'))
    import nvdiffrast.torch as dr
    from robot_conditioned_pose.mycpp_port import install
    install()
    from estimater import FoundationPose, PoseRefinePredictor, ScorePredictor
    from Utils import set_logging_format, set_seed
    from robot_conditioned_pose.omy_sequence import open_sequence
    from robot_conditioned_pose.contracts import evaluation_surface
    from robot_conditioned_pose.geometry import pose_loss
    set_logging_format()
    scorer, refiner, glctx = ScorePredictor(), PoseRefinePredictor(), dr.RasterizeCudaContext()
    report = {}
    for path in a.sequences:
        reader = open_sequence(path)
        rgb, depth = reader.observation(0)
        depth = depth.copy(); depth[depth < .001] = 0.
        frame_id = reader.frames[0]['frame_id']
        with Image.open(path/'masks'/(frame_id+'.png')) as m:
            mask = np.asarray(m) > 0
        valid_depth = float((depth[mask] > 0).mean()) if mask.any() else 0.
        set_seed(0)
        est = FoundationPose(model_pts=reader.mesh.vertices, model_normals=reader.mesh.vertex_normals, mesh=reader.mesh,
                             scorer=scorer, refiner=refiner, glctx=glctx, debug=0, debug_dir=str(a.output/'debug'/path.name))
        pose = est.register(K=reader.K, rgb=rgb, depth=depth, ob_mask=mask, iteration=a.iterations)
        np.save(a.output/(path.name+'.npy'), np.asarray(pose, dtype=np.float64), allow_pickle=False)
        # Upstream sets CUDA as the default tensor device; evaluate on a fresh reader on CPU.
        with torch.device('cpu'):
            pred = torch.as_tensor(np.load(a.output/(path.name+'.npy')), dtype=torch.float32)
            fresh = open_sequence(path)
            gt = fresh.target(0)
            cad = torch.as_tensor(evaluation_surface(fresh.mesh, 4096), dtype=torch.float32, device='cpu')[None]
            rel = torch.linalg.inv(gt) @ pred
            surface = pose_loss(pred[None], gt[None], cad, [fresh.symmetries]).item()
        rot = float(torch.rad2deg(torch.arccos(((torch.trace(rel[:3, :3])-1)/2).clamp(-1, 1))))
        report[path.name] = dict(frames=len(reader.frames), image=list(rgb.shape), K=np.asarray(reader.K).tolist(),
                                 depth_range_m=[float(depth[depth > 0].min()), float(depth.max())],
                                 frame0_mask_pixels=int(mask.sum()), frame0_mask_valid_depth_fraction=valid_depth,
                                 mesh_vertices=int(len(reader.mesh.vertices)), mesh_extent_m=np.asarray(reader.mesh.extents).tolist(),
                                 register_surface_error_mm=surface*1000,
                                 register_translation_error_mm=float(torch.linalg.norm(rel[:3, 3]))*1000,
                                 register_rotation_error_deg=rot)
        print(path.name, json.dumps(report[path.name]), flush=True)
        torch.cuda.empty_cache()
    (a.output/'register_report.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
