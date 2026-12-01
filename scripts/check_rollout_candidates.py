#!/usr/bin/env python3
"""Checks for rollout candidate collection and caches (design doc sections 4-5, 9.2-9.3).

rollout   for each sequence: hypothesis_1 = camera-compensated frame-0 init; hypothesis_i =
          camera-compensated producer prediction at i-1 (continuity, i.e. no GT reset)
cache     every cached sample: hypothesis equals the recorded first-refinement input bit for bit,
          target equals the reader GT, geometry points equal a fresh reader.points(), anchors are
          a subset of the base cache anchors, heads.pt equals the base cache's (pretrained) heads;
          optionally re-render the visual tokens of a few samples and compare
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sequences', type=Path, nargs='+', required=True)
    p.add_argument('--rollout-dir', type=Path, required=True)
    p.add_argument('--initial-poses', type=Path, required=True)
    p.add_argument('--cache', type=Path)
    p.add_argument('--base-cache', type=Path)
    p.add_argument('--rerender', type=int, default=0, help='re-render visual tokens for this many samples (GPU)')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    import torch
    from robot_conditioned_pose.omy_sequence import open_sequence
    from robot_conditioned_pose.motion_prior import propagate_pose
    report = dict(rollout={}, cache=None)
    readers = {s.name: open_sequence(s) for s in a.sequences}
    for name, r in readers.items():
        hyp = {json.loads(l)['frame_index']: torch.tensor(json.loads(l)['T_camera_mesh'], dtype=torch.float32) for l in (a.rollout_dir/name/'hypotheses.jsonl').read_text().splitlines()}
        pred = [torch.tensor(json.loads(l)['T_camera_mesh'], dtype=torch.float32) for l in (a.rollout_dir/name/'poses.jsonl').read_text().splitlines()]
        init = torch.as_tensor(np.load(a.initial_poses/f'{name}.npy'), dtype=torch.float32)
        cams = [torch.tensor(f['T_world_camera'], dtype=torch.float32) for f in r.frames]
        worst = 0.
        for i in range(1, len(r.frames)):
            prev = init if i == 1 else pred[i-1]
            expect = propagate_pose(prev, cams[i-1], cams[i])
            worst = max(worst, float((expect - hyp[i]).abs().max()))
        gt_err = [float(torch.linalg.norm(hyp[i][:3, 3] - r.target(i)[:3, 3])) for i in range(1, len(r.frames))]
        report['rollout'][name] = dict(frames=len(r.frames), hypotheses=len(hyp), max_abs_diff_vs_propagated_previous_prediction=worst,
                                       first_frame_pose_equals_init=bool(torch.equal(pred[0], init)),
                                       hypothesis_translation_error_mm=dict(median=1000*float(np.median(gt_err)), max=1000*float(np.max(gt_err))))
    if a.cache:
        from robot_conditioned_pose.data import FeatureDataset
        cache = FeatureDataset(a.cache)
        base_keys = None
        if a.base_cache:
            base = FeatureDataset(a.base_cache)
            base_keys = {(x['sequence'], x['frame_index']) for x in base.manifest['sample_records']}
            heads_same = hashlib.sha256((a.cache/'heads.pt').read_bytes()).hexdigest() == hashlib.sha256((a.base_cache/'heads.pt').read_bytes()).hexdigest()
        bad = dict(hypothesis=0, target=0, points=0, anchor=0, file_sha=0)
        checked = 0
        for k, rec in enumerate(cache.manifest['sample_records']):
            if rec['sequence'] not in readers:
                continue  # only the listed sequences are re-derived; file hashes are checked below for all
            checked += 1
            s = cache[k]; r = readers[rec['sequence']]; i = rec['frame_index']
            line = next(json.loads(l) for l in (a.rollout_dir/rec['sequence']/'hypotheses.jsonl').read_text().splitlines() if json.loads(l)['frame_index'] == i)
            bad['hypothesis'] += not torch.equal(s['hypothesis'], torch.tensor(line['T_camera_mesh'], dtype=torch.float32))
            bad['target'] += not torch.equal(s['target'], r.target(i))
            bad['points'] += not torch.equal(s['points'], r.points(i, s['hypothesis'], float(s['diameter'])))
            bad['anchor'] += base_keys is not None and (rec['sequence'], i) not in base_keys
        for k, rec in enumerate(cache.manifest['sample_records']):
            bad['file_sha'] += hashlib.sha256((a.cache/cache.files[k]).read_bytes()).hexdigest() != rec['file_sha256']
            bad['anchor'] += base_keys is not None and rec['sequence'] not in readers and (rec['sequence'], rec['frame_index']) not in base_keys
        rerender = []
        if a.rerender:
            import torch as T
            from robot_conditioned_pose.upstream import load_upstream, RenderBridge
            from robot_conditioned_pose.model import RobotConditionedRefiner
            predictor, cfg = load_upstream(ROOT/'third_party/FoundationPose')
            model = RobotConditionedRefiner(predictor.model).cuda().eval()
            listed = [k for k, rec in enumerate(cache.manifest['sample_records']) if rec['sequence'] in readers]
            for k in [listed[j] for j in np.linspace(0, len(listed)-1, a.rerender, dtype=int)]:
                rec = cache.manifest['sample_records'][k]; r = readers[rec['sequence']]; s = cache[int(k)]
                bridge = RenderBridge(predictor, r.mesh)
                rgb, depth = r.observation(rec['frame_index'])
                with T.no_grad():
                    va, vb = bridge.pair(rgb, depth, r.K, s['hypothesis'][None].cuda())
                    v = model.encode_visual(va, vb).cpu()[0]
                rerender.append(dict(sample=int(k), max_abs_diff=float((v - s['visual']).abs().max()), scale=float(s['visual'].abs().max())))
        report['cache'] = dict(samples=len(cache), samples_rederived=checked, mismatches=bad, heads_equal_base=heads_same if a.base_cache else None,
                               invalid=cache.manifest['rollout']['invalid'], rerender=rerender)
    a.output.write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1)[:3000])


if __name__ == '__main__':
    main()
