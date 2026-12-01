#!/usr/bin/env python3
"""Isolated cost of the two point encoders on real cached inputs (not a result-table metric).

Measures, per arm, on the same cached samples: encoder / trainable / total parameters,
training step time (batch 4: forward + backward + AdamW step, clip as in training) and
inference latency of one refinement forward (batch 1 = one hypothesis per frame, as in the
rollout), with peak allocated and reserved CUDA memory. Weights are fresh (seed 0); timing
does not depend on trained values.
"""
import argparse
import json
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache', required=True, help='training feature cache (manifest.json, heads.pt)')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--steps', type=int, default=50)
    p.add_argument('--warmup', type=int, default=10)
    a = p.parse_args()
    import torch
    from torch.utils.data import DataLoader
    from robot_conditioned_pose.data import FeatureDataset, collate
    from robot_conditioned_pose.model import RobotConditionedRefiner
    from robot_conditioned_pose.trainer import CachedHeads, device_batch, batch_loss, parameter_counts
    data = FeatureDataset(a.cache)
    cfg = data.manifest['cfg']
    raw4 = next(iter(DataLoader(data, batch_size=4, collate_fn=collate)))
    raw1 = next(iter(DataLoader(data, batch_size=1, collate_fn=collate)))
    result = dict(gpu=torch.cuda.get_device_name(0), torch=torch.__version__, cache=str(a.cache),
                  visual_tokens=list(raw4['visual'].shape), points=list(raw4['points'].shape), arms={})
    for arm in ('pointnet2', 'point_transformer_local'):
        torch.manual_seed(0)
        heads = CachedHeads(); heads.load_state_dict(torch.load(Path(a.cache)/'heads.pt', weights_only=True, map_location='cpu'))
        model = RobotConditionedRefiner(heads, mode='geometry', point_encoder=arm).cuda()
        head_ids = {id(q) for q in list(heads.trans_head.parameters()) + list(heads.rot_head.parameters())}
        opt = torch.optim.AdamW([{'params': [q for q in model.parameters() if id(q) not in head_ids and q.requires_grad], 'lr': 1e-4},
                                 {'params': [q for q in model.parameters() if id(q) in head_ids], 'lr': 1e-5}])
        b4, b1 = device_batch(raw4, 'cuda'), device_batch(raw1, 'cuda')
        model.train()
        def step():
            opt.zero_grad(set_to_none=True)
            batch_loss(model, b4, cfg).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step()
        for _ in range(a.warmup):
            step()
        torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats(); t = time.perf_counter()
        for _ in range(a.steps):
            step()
        torch.cuda.synchronize()
        train = dict(ms_per_step=(time.perf_counter()-t)/a.steps*1000, peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                     peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20)
        model.eval()
        with torch.no_grad():
            for _ in range(a.warmup):
                model.forward_tokens(b1['visual'], b1['points'])
            torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats(); t = time.perf_counter()
            for _ in range(a.steps):
                model.forward_tokens(b1['visual'], b1['points'])
            torch.cuda.synchronize()
        infer = dict(ms_per_forward=(time.perf_counter()-t)/a.steps*1000, peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                     peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20,
                     note='robot-conditioned tokens->heads only; rendering and the frozen CNN are identical across arms')
        result['arms'][arm] = dict(parameters=parameter_counts(model), train_step_batch4=train, inference_batch1=infer)
        del model, opt; torch.cuda.empty_cache()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
