"""Robot-representation ablation arms (docs/OMY_ROBOT_REPR_PLAN.md)."""
import sys
from pathlib import Path
import pytest
import torch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from robot_conditioned_pose.model import (RobotConditionedRefiner, architecture, checkpoint_architecture, OMY_LINK_COUNTS,
                                          LinkTokenEncoder)
from test_frame_gate import SmallRefiner

N_ROBOT = sum(OMY_LINK_COUNTS)


def build(mode='geometry', encoder='pointnet2', seed=7):
    torch.manual_seed(seed)
    model = RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode=mode, point_encoder=encoder).eval()
    return model, torch.get_rng_state()


def omy_inputs(batch=3, cad=20, seed=0):
    g = torch.Generator().manual_seed(seed)
    points = torch.randn(batch, N_ROBOT + cad, 11, generator=g) * .1
    points[..., 9] = (torch.arange(N_ROBOT + cad) < N_ROBOT).float()
    points[:, N_ROBOT:, 6:] = 0
    points[:, N_ROBOT:, 9] = 0
    return torch.randn(batch, 6, 32, generator=g), points


def test_link_counts_match_omy_sequence_rule():
    links = 11
    assert OMY_LINK_COUNTS == tuple(512 // links + (i < 512 % links) for i in range(links))
    assert N_ROBOT == 512


@pytest.mark.parametrize('encoder', ['link_tokens', 'pointnet_global'])
def test_metadata_init_and_rng_stream(encoder):
    arch = architecture(point_encoder=encoder, dim=32, counts=(8, 4))
    assert checkpoint_architecture(dict(architecture=arch)) == arch
    ref, rng_ref = build()
    other, rng_other = build(encoder=encoder)
    assert torch.equal(rng_ref, rng_other)
    shared = other.state_dict()
    for k, v in ref.state_dict().items():
        if k.startswith('robot_encoder.'):
            if encoder == 'link_tokens':   # pointnet2 reused for the CAD rows with the reference init
                assert torch.equal(v, shared['robot_encoder.cad_encoder.' + k[len('robot_encoder.'):]])
            continue
        assert torch.equal(v, shared[k]), k


@pytest.mark.parametrize('mode,encoder,tokens', [('geometry', 'link_tokens', 11 + 4), ('geometry', 'pointnet_global', 1),
                                                 ('robot-only', 'pointnet2', 4), ('cad-only', 'pointnet2', 4)])
def test_forward_backward(mode, encoder, tokens):
    model, _ = build(mode, encoder)
    visual, points = omy_inputs()
    seen = {}
    model.robot_encoder.register_forward_hook(lambda m, i, o: seen.update(inp=i[0], out=o))
    out = model.forward_tokens(visual, points)
    assert seen['out'].shape[1] == tokens
    if mode == 'robot-only':
        assert seen['inp'].shape[1] == N_ROBOT and (seen['inp'][..., 9] == 1).all() and (seen['inp'][..., 6:9] == 0).all()
    if mode == 'cad-only':
        assert (seen['inp'][..., 9] == 0).all()
    (out['trans'].square().sum() + out['rot'].square().sum()).backward()
    assert all(p.grad is not None for p in model.robot_encoder.parameters())


def test_link_stats_are_per_link_and_ordered():
    enc = LinkTokenEncoder(torch.nn.Identity(), dim=8)
    _, points = omy_inputs(batch=1)
    stats = enc.link_stats(points)
    assert stats.shape == (1, 11, 12)
    first = points[0, :OMY_LINK_COUNTS[0], :3]
    torch.testing.assert_close(stats[0, 0, :3], first.mean(0))
    torch.testing.assert_close(stats[0, -1, 9:], points[0, N_ROBOT - OMY_LINK_COUNTS[-1]:N_ROBOT, 3:6].mean(0))
    bad = points.clone(); bad[0, 0, 9] = 0
    with pytest.raises(ValueError):
        enc.link_stats(bad)


def test_link_stats_follow_rigid_link_motion():
    """Moving one link's rows changes only that link's statistics."""
    enc = LinkTokenEncoder(torch.nn.Identity(), dim=8)
    _, points = omy_inputs(batch=1)
    moved = points.clone()
    s = OMY_LINK_COUNTS[0]
    moved[0, s:s + OMY_LINK_COUNTS[1], :3] += torch.tensor([.3, 0, 0])
    a, b = enc.link_stats(points), enc.link_stats(moved)
    changed = (a - b).abs().amax(-1) > 1e-6
    assert changed[0].tolist() == [False, True] + [False] * 9
