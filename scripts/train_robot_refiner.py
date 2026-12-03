#!/usr/bin/env python3
"""Train robot-conditioned heads using prepare_robot_refiner.py feature caches."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train', required=True)
    p.add_argument('--val', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--mode', choices=['visual', 'cad-only', 'cad-only-768', 'geometry', 'geometry-random-robot', 'geometry-shuffled-robot', 'motion', 'robot-only'], default='motion')
    p.add_argument('--cad-dataset', help='Dataset root with sequence meshes; required for cad-only-768')
    p.add_argument('--device', default='cuda')
    p.add_argument('--epochs', type=int, default=20)
    p.add_argument('--warmup-epochs', type=int, default=0)
    p.add_argument('--batch-size', type=int, default=4)
    p.add_argument('--lr', type=float, default=1e-4)
    p.add_argument('--head-lr', type=float, default=1e-5)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--resume')
    p.add_argument('--mix-bank', action='append', help='Rollout candidate cache (repeat per producer); same anchors as --train')
    p.add_argument('--mix-fraction', type=float, default=0., help='Target fraction of batch slots replaced by rollout candidates')
    p.add_argument('--mix-seed', type=int, default=0, help='Separate RNG for slot/producer choice (not the learner RNG)')
    p.add_argument('--anchor-log', action='store_true', help='Use the anchor sampler without banks and log anchors (legacy order)')
    p.add_argument('--fusion-gate', choices=['none', 'frame', 'constant'], default='none',
                   help='Geometry fusion gate (docs/OMY_FRAME_GATE_HANDOFF.md); none = legacy F=V+alpha*C')
    p.add_argument('--point-encoder', choices=['pointnet2', 'point_transformer_local', 'link_tokens', 'pointnet_global'], default='pointnet2',
                   help='Point encoder (docs/OMY_POINT_TRANSFORMER_DESIGN.md); pointnet2 = legacy')
    p.add_argument('--fusion', choices=['cross_attention', 'film', 'concat', 'joint', 'bicross', 'late'], default='cross_attention',
                   help='Fusion ablation (docs/OMY_FUSION_ABLATION_PLAN.md); cross_attention = legacy')
    p.add_argument('--freeze-heads', action='store_true', help='Train only the geometry branch/fusion; pretrained heads stay fixed')
    p.add_argument('--branch-dropout', type=float, default=0., help='Per-sample probability of dropping the geometry contribution (training only)')
    p.add_argument('--rotation-weight', type=float, default=0., help='Adds weight*diameter*geodesic rotation angle to the training loss')
    p.add_argument('--aux-weight', type=float, default=0., help='Adds an auxiliary robot-object proximity head and loss (training only)')
    p.add_argument('--no-tensorboard', dest='tensorboard', action='store_false',
                   help='Do not write <output>/tensorboard event files (logging only)')
    from robot_conditioned_pose.trainer import run
    run(p.parse_args())
