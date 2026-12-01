#!/usr/bin/env python3
"""Mean raw gate g of a gated checkpoint over a TRAIN feature cache, eval mode (for the fixed train-mean intervention).

Uses cached one-step inputs only; never validation or test data. The value describes the cached
one-step distribution, not the closed-loop rollout distribution.
"""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', type=Path, required=True)
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    import numpy as np
    import torch
    from torch.utils.data import DataLoader
    from robot_conditioned_pose.data import FeatureDataset, collate
    from robot_conditioned_pose.model import RobotConditionedRefiner, checkpoint_architecture
    from robot_conditioned_pose.trainer import CachedHeads, device_batch
    saved = torch.load(a.checkpoint, map_location='cpu', weights_only=True)
    arch = checkpoint_architecture(saved)
    if arch['fusion_gate'] == 'none':
        raise ValueError('checkpoint has no gate')
    data = FeatureDataset(a.cache)
    if set(data.manifest.get('splits', [])) - {'train'}:
        raise ValueError('train-only cache required')
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = RobotConditionedRefiner(CachedHeads(), mode=saved['mode'], fusion_gate=arch['fusion_gate'],
                                    point_encoder=arch['point_encoder'])
    model.load_state_dict(saved['model'], strict=True)
    model.to(device).eval()
    model.gate_log = []
    with torch.no_grad():
        for raw in DataLoader(data, batch_size=16, collate_fn=collate):
            b = device_batch(raw, device)
            model.forward_tokens(b['visual'], b['points'])
    g = np.concatenate([r['g'] for r in model.gate_log])
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x') as f:
        json.dump(dict(checkpoint=str(a.checkpoint), cache=str(a.cache), samples=int(len(g)), g_mean=float(g.mean()),
                       g_std=float(g.std()), g_p05=float(np.percentile(g, 5)), g_p95=float(np.percentile(g, 95)),
                       note='eval-mode mean over cached one-step train samples'), f, indent=1)
    print(json.dumps(dict(g_mean=float(g.mean()), samples=len(g))))


if __name__ == '__main__':
    main()
