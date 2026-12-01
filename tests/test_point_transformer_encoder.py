"""PTv1-inspired local vector-attention encoder (docs/OMY_POINT_TRANSFORMER_DESIGN.md 7).

CPU-only, synthetic tensors; the real-data smoke/rollout checks are separate runner stages.
"""
import importlib.util
import json
import sys
from argparse import Namespace
from pathlib import Path
import pytest
import torch
from torch import nn
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))
from robot_conditioned_pose.model import (RobotConditionedRefiner, RobotEncoder, PointTransformerEncoder,
    LocalVectorAttentionAbstraction, SetAbstraction, group, gather, architecture, checkpoint_architecture,
    encoder_architecture, gate_architecture)
from test_robot_conditioned_pose import SmallRefiner
from test_frame_gate import _cache, _args


def _legacy_module():
    spec = importlib.util.spec_from_file_location('legacy_model', ROOT / 'tests/fixtures/legacy_model_efef29a.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def _points(batch=2, count=768, seed=0, scale=.25):
    g = torch.Generator().manual_seed(seed)
    p = torch.randn(batch, count, 11, generator=g) * scale
    p[..., 9] = (torch.arange(count) < min(512, count)).float()
    return p


# 1. legacy regression ------------------------------------------------------------------------

def test_default_pointnet2_is_bit_identical_to_legacy_model():
    legacy = _legacy_module()
    points = _points()
    a, b = torch.randn(2, 3, 4, 4), torch.randn(2, 3, 4, 4)
    torch.manual_seed(7); old = legacy.RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry').eval()
    rng_old = torch.get_rng_state()
    torch.manual_seed(7); new = RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry').eval()
    assert torch.equal(rng_old, torch.get_rng_state())  # same downstream shuffle/dropout stream
    so, sn = old.state_dict(), new.state_dict()
    assert list(so) == list(sn)
    assert all(torch.equal(so[k], sn[k]) for k in so)
    with torch.no_grad():
        for k, v in old(a, b, points).items():
            assert torch.equal(v, new(a, b, points)[k])
    # Full-size production encoder too.
    torch.manual_seed(1); e_old = legacy.RobotEncoder()
    torch.manual_seed(1); e_new = RobotEncoder()
    with torch.no_grad():
        assert torch.equal(e_old(points), e_new(points))


def test_legacy_and_gate_only_checkpoints_are_pointnet2():
    assert checkpoint_architecture({}) == architecture('none')
    assert checkpoint_architecture({'architecture': {'fusion_gate': 'none'}})['point_encoder'] == 'pointnet2'
    gate_only = gate_architecture('frame')  # frame-gate era metadata (no encoder keys)
    arch = checkpoint_architecture({'architecture': gate_only})
    assert arch == architecture('frame') and arch['point_encoder'] == 'pointnet2'
    pt = architecture('none', point_encoder='point_transformer_local')
    assert checkpoint_architecture({'architecture': pt}) == pt


@pytest.mark.parametrize('change', [
    dict(point_encoder='point_transformer_v3'), dict(point_encoder_version='ptv1-local-vector-attention-v0'),
    dict(point_radii=[.2, .35]), dict(point_neighbors=32), dict(point_relative_xyz='neighbour - centre')])
def test_wrong_encoder_metadata_fails(change):
    arch = dict(architecture('none', point_encoder='point_transformer_local'), **change)
    with pytest.raises(ValueError):
        checkpoint_architecture({'architecture': arch})
    with pytest.raises(ValueError):
        RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), point_encoder='pointnet3')


def test_cross_encoder_state_dicts_never_load():
    torch.manual_seed(0)
    pn2 = RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry')
    pt = RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry', point_encoder='point_transformer_local')
    with pytest.raises(RuntimeError):
        pn2.load_state_dict(pt.state_dict())
    with pytest.raises(RuntimeError):
        pt.load_state_dict(pn2.state_dict())
    # The evaluator-style non-strict load still reports the PT keys as unexpected -> it raises.
    missing, unexpected = pn2.load_state_dict(pt.state_dict(), strict=False)
    assert unexpected and missing


# 2. shapes / finiteness / contracts -----------------------------------------------------------

@pytest.mark.parametrize('batch,count', [(1, 768), (4, 768), (2, 10), (3, 5)])
def test_shapes_finite_and_backward(batch, count):
    torch.manual_seed(0)
    encoder = PointTransformerEncoder()
    points = _points(batch, count, scale=.05).requires_grad_(True)
    out = encoder(points)
    assert out.shape == (batch, min(32, count), 512) and torch.isfinite(out).all()
    out.square().mean().backward()
    assert torch.isfinite(points.grad).all()
    for name, p in encoder.named_parameters():
        assert p.grad is not None and torch.isfinite(p.grad).all(), name
    assert encoder.sa1.count == 128 and encoder.sa2.count == 32
    assert encoder.sa1.neighbors == encoder.sa2.neighbors == 16


def test_input_contract_errors():
    encoder = PointTransformerEncoder()
    with pytest.raises(ValueError):
        encoder(torch.zeros(1, 0, 11))
    with pytest.raises(ValueError):
        encoder(torch.zeros(1, 4, 10))
    bad = torch.zeros(1, 4, 11); bad[0, 0, 0] = float('nan')
    with pytest.raises(ValueError):
        encoder(bad)


def test_all_invalid_neighbourhood_is_a_contract_error():
    layer = LocalVectorAttentionAbstraction(8, 16, 2, .1)
    xyz, h = torch.randn(1, 6, 3), torch.randn(1, 6, 16)
    centers_idx = torch.tensor([[0, 1]]); idx = torch.tensor([[[0, 2, 3], [1, 4, 5]]])
    valid = torch.tensor([[[True, False, False], [False, False, False]]])
    with pytest.raises(ValueError, match='no valid neighbour'):
        layer.attend(xyz, h, centers_idx, gather(xyz, centers_idx), idx, valid)


# 3. attention weights and an explicit reference computation -----------------------------------

def _reference(layer, xyz, h, centers_idx, idx, valid):
    """Loop-based reference of the design formula for one batch element set."""
    B, S, K = idx.shape
    out = torch.empty(B, S, h.shape[-1], dtype=h.dtype)
    weights = torch.zeros(B, S, K, h.shape[-1], dtype=h.dtype)
    for b in range(B):
        for s in range(S):
            c = centers_idx[b, s]
            hc = h[b, c]
            logits, values = [], []
            for k in range(K):
                j = idx[b, s, k]
                delta = layer.delta(xyz[b, c] - xyz[b, j])
                logits.append(layer.weight(layer.query(hc) - layer.key(h[b, j]) + delta))
                values.append(layer.value(h[b, j]) + delta)
            logits = torch.stack(logits); values = torch.stack(values)
            keep = valid[b, s]
            w = torch.zeros_like(logits)
            w[keep] = torch.softmax(logits[keep], 0)
            weights[b, s] = w
            aggregate = (w * values).sum(0)
            out[b, s] = nn.functional.gelu(layer.norm(layer.output(aggregate) + hc))
    return out, weights


def test_attention_sums_to_one_per_channel_masked_zero_and_matches_reference():
    torch.manual_seed(5)
    layer = LocalVectorAttentionAbstraction(8, 16, 3, .5).double()
    layer.record_attention = True
    xyz, h = torch.randn(2, 7, 3, dtype=torch.float64), torch.randn(2, 7, 16, dtype=torch.float64)
    centers_idx = torch.tensor([[0, 3, 5], [1, 2, 6]])
    idx = torch.tensor([[[0, 1, 2, 4], [3, 0, 6, 1], [5, 4, 2, 2]],
                        [[1, 0, 3, 5], [2, 4, 4, 6], [6, 0, 1, 3]]])
    valid = torch.tensor([[[True, True, False, True], [True, False, False, False], [True, True, True, False]],
                          [[True, True, True, True], [True, False, True, True], [True, True, False, False]]])
    out = layer.attend(xyz, h, centers_idx, gather(xyz, centers_idx), idx, valid)
    w = layer.last_attention
    assert w.shape == (2, 3, 4, 16)
    torch.testing.assert_close(w.sum(2), torch.ones(2, 3, 16, dtype=torch.float64))  # neighbour axis, per channel
    assert torch.all(w[~valid] == 0)
    assert not torch.allclose(w[0, 0, 0], w[0, 0, 0, :1].expand(16))  # channel-wise, not one scalar per neighbour
    ref_out, ref_w = _reference(layer, xyz, h, centers_idx, idx, valid)
    torch.testing.assert_close(w, ref_w)
    torch.testing.assert_close(out, ref_out)


# 4. ties / duplicates / permutation equivariance ---------------------------------------------

def test_duplicate_points_and_distance_ties_are_finite():
    torch.manual_seed(0)
    encoder = PointTransformerEncoder()
    points = _points(2, 768, scale=.05)
    points[:, 100:300] = points[:, 100:101]   # 200 duplicates of one point
    points[1] = 0; points[1, :, 9] = 1         # every point identical: all distances tie
    out = encoder(points)
    assert torch.isfinite(out).all()
    out.sum().backward()
    assert all(torch.isfinite(p.grad).all() for p in encoder.parameters())


def test_permutation_equivariance_with_fixed_indices():
    """Relabelling points (and the indices pointing at them) leaves outputs unchanged;
    permuting the neighbour order within a group also leaves them unchanged."""
    torch.manual_seed(2)
    layer = LocalVectorAttentionAbstraction(8, 16, 3, .5).double()
    xyz, f = torch.randn(1, 9, 3, dtype=torch.float64), torch.randn(1, 9, 8, dtype=torch.float64)
    centers_idx = torch.tensor([[0, 4, 7]])
    idx = torch.tensor([[[0, 1, 2, 3], [4, 5, 6, 0], [7, 8, 1, 2]]])
    valid = torch.ones(1, 3, 4, dtype=torch.bool); valid[0, 1, 3] = False
    base = layer.attend(xyz, layer.input(f), centers_idx, gather(xyz, centers_idx), idx, valid)
    perm = torch.randperm(9); inverse = torch.argsort(perm)          # new position of old point i = inverse[i]
    xyz_p, f_p = xyz[:, perm], f[:, perm]
    out = layer.attend(xyz_p, layer.input(f_p), inverse[centers_idx], gather(xyz, centers_idx), inverse[idx], valid)
    torch.testing.assert_close(out, base)
    order = torch.tensor([2, 0, 3, 1])
    out = layer.attend(xyz, layer.input(f), centers_idx, gather(xyz, centers_idx), idx[..., order], valid[..., order])
    torch.testing.assert_close(out, base)


# 5. centres / neighbours match the baseline; per-sample independence; radius units -----------

def test_centres_and_neighbour_masks_match_pointnet2():
    torch.manual_seed(0)
    points = _points(3, 768, scale=.2)
    pn2, pt = RobotEncoder(), PointTransformerEncoder()
    for a, b in ((pn2.sa1, pt.sa1), (pn2.sa2, pt.sa2)):
        assert (a.count, a.radius, a.neighbors) == (b.count, b.radius, b.neighbors)
    xyz = points[..., :3]
    c_pn2, _ = pn2.sa1(xyz, points[..., 3:]); c_pt, f_pt = pt.sa1(xyz, points[..., 3:])
    assert torch.equal(c_pn2, c_pt)
    c2_pn2, _ = pn2.sa2(c_pn2, torch.zeros(3, 128, 64)); c2_pt, _ = pt.sa2(c_pt, f_pt)
    assert torch.equal(c2_pn2, c2_pt)
    # The grouping helper is exactly the one SetAbstraction uses.
    _, centers, idx, valid = group(xyz, 128, .15, 16)
    assert torch.equal(centers, c_pn2) and idx.shape == valid.shape == (3, 128, 16)


def test_samples_are_independent_in_a_batch():
    torch.manual_seed(0)
    encoder = PointTransformerEncoder().eval()
    points = _points(4, 768, scale=.1)
    with torch.no_grad():
        batched = encoder(points)
        for i in range(4):
            torch.testing.assert_close(encoder(points[i:i + 1])[0], batched[i], rtol=1e-5, atol=1e-5)
        changed = points.clone(); changed[2] += 1.
        torch.testing.assert_close(encoder(changed)[[0, 1, 3]], batched[[0, 1, 3]], rtol=1e-5, atol=1e-5)


def test_radius_is_in_normalised_coordinates():
    """Point at .14 from a centre is a neighbour of sa1 (radius .15); one at .16 is masked."""
    layer = LocalVectorAttentionAbstraction(8, 16, 1, .15)
    layer.record_attention = True
    xyz = torch.tensor([[[0., 0, 0], [.14, 0, 0], [0, .16, 0]]])
    # FPS starts at the point farthest from the mean; fix the centre explicitly via group-equivalent tensors.
    centers_idx = torch.tensor([[0]])
    distances = torch.cdist(xyz[:, :1], xyz)
    d, idx = distances.topk(3, largest=False)
    valid = d <= .15
    assert valid.tolist() == [[[True, True, False]]]
    layer.attend(xyz, layer.input(torch.randn(1, 3, 8)), centers_idx, xyz[:, :1], idx, valid)
    assert layer.last_attention[0, 0, 2].abs().sum() == 0


# 6. gradients, updates, frozen CNN, head policy, paired init ----------------------------------

def test_gradient_update_frozen_cnn_and_heads_policy():
    torch.manual_seed(3)
    model = RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry',
                                    point_encoder='point_transformer_local')
    a, b, points = torch.randn(2, 3, 4, 4), torch.randn(2, 3, 4, 4), _points(2, 40, scale=.1)
    frozen = {k: v.clone() for k, v in model.upstream.encodeA.state_dict().items()}
    before = {k: v.clone() for k, v in model.robot_encoder.state_dict().items()}
    model.train(); model.set_head_training(False)
    assert not model.upstream.encodeA.training and not model.upstream.encodeAB.training
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-2)
    model(a, b, points)['trans'].square().sum().backward()
    for name, p in model.robot_encoder.named_parameters():
        assert p.grad is not None and p.grad.abs().sum() > 0, name
    assert all(p.grad is None for p in model.upstream.encodeA.parameters())
    assert all(p.grad is None for p in model.upstream.trans_head.parameters())
    opt.step()
    after = model.robot_encoder.state_dict()
    assert all(not torch.equal(before[k], after[k]) for k in before if k.startswith(('sa1.', 'sa2.')))
    for k, v in model.upstream.encodeA.state_dict().items():
        assert torch.equal(v, frozen[k]), k


def test_paired_initialisation_and_rng_stream():
    torch.manual_seed(11); pn2 = RobotConditionedRefiner(SmallRefiner(), mode='geometry')
    rng_pn2, seed_pn2 = torch.get_rng_state(), torch.initial_seed()
    torch.manual_seed(11); pt = RobotConditionedRefiner(SmallRefiner(), mode='geometry', point_encoder='point_transformer_local')
    assert torch.equal(rng_pn2, torch.get_rng_state()) and seed_pn2 == torch.initial_seed()
    s_pn2, s_pt = pn2.state_dict(), pt.state_dict()
    shared = [k for k in s_pn2 if not k.startswith('robot_encoder.sa')]
    assert all(torch.equal(s_pn2[k], s_pt[k]) for k in shared)   # heads, norms, attention, alpha, project, position
    assert any(k.startswith('robot_encoder.project') for k in shared)
    # Encoder-specific layers come from an independent, seed-determined stream.
    torch.manual_seed(11); again = RobotConditionedRefiner(SmallRefiner(), mode='geometry', point_encoder='point_transformer_local')
    assert all(torch.equal(v, again.state_dict()[k]) for k, v in s_pt.items())
    torch.manual_seed(12); other = RobotConditionedRefiner(SmallRefiner(), mode='geometry', point_encoder='point_transformer_local')
    assert not torch.equal(s_pt['robot_encoder.sa1.query.weight'], other.state_dict()['robot_encoder.sa1.query.weight'])


def test_parameter_counts():
    pn2 = sum(p.numel() for p in RobotEncoder().parameters())
    pt = sum(p.numel() for p in PointTransformerEncoder().parameters())
    assert pt > pn2   # recorded, not hidden: the attention arm has more parameters
    meta = encoder_architecture('point_transformer_local')
    assert meta['point_counts'] == [128, 32] and meta['point_widths'] == [64, 128] and meta['point_radii'] == [.15, .35]


# 7. trainer save / resume / determinism / data order -----------------------------------------

def test_trainer_metadata_resume_and_determinism(tmp_path):
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _cache(tmp_path)
    kw = dict(fusion_gate='none', point_encoder='point_transformer_local')
    run(_args(tmp_path, 'full', **kw))
    full = torch.load(tmp_path/'full'/'last.pt', weights_only=True)
    assert full['architecture'] == architecture('none', point_encoder='point_transformer_local')
    assert checkpoint_architecture(full)['point_encoder'] == 'point_transformer_local'
    run_json = json.loads((tmp_path/'full'/'run.json').read_text())
    assert run_json['point_encoder'] == 'point_transformer_local' and run_json['parameters']['point_encoder'] > 0
    assert json.loads((tmp_path/'full'/'metrics.jsonl').read_text().splitlines()[0])['point_encoder'] == 'point_transformer_local'
    run(_args(tmp_path, 'first', epochs=1, **kw))
    run(_args(tmp_path, 'resumed', resume=str(tmp_path/'first'/'last.pt'), **kw))
    resumed = torch.load(tmp_path/'resumed'/'last.pt', weights_only=True)
    for k, v in full['model'].items():
        assert torch.equal(v, resumed['model'][k]), k
    run(_args(tmp_path, 'again', **kw))
    again = torch.load(tmp_path/'again'/'last.pt', weights_only=True)
    assert all(torch.equal(v, again['model'][k]) for k, v in full['model'].items())
    with pytest.raises(ValueError, match='architecture'):
        run(_args(tmp_path, 'wrong', fusion_gate='none', point_encoder='pointnet2', resume=str(tmp_path/'first'/'last.pt')))
    # Restoring into a fresh model by metadata, as the evaluators do.
    from robot_conditioned_pose.trainer import CachedHeads
    arch = checkpoint_architecture(full)
    restored = RobotConditionedRefiner(CachedHeads(), mode=full['mode'], fusion_gate=arch['fusion_gate'],
                                       point_encoder=arch['point_encoder'])
    restored.load_state_dict(full['model'], strict=True)


def test_pointnet2_option_trains_identically_to_legacy_cli(tmp_path):
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _cache(tmp_path)
    run(_args(tmp_path, 'explicit', fusion_gate='none', point_encoder='pointnet2'))
    legacy = _args(tmp_path, 'legacy', fusion_gate='none')   # no point_encoder attribute
    run(legacy)
    a = torch.load(tmp_path/'explicit'/'last.pt', weights_only=True)['model']
    b = torch.load(tmp_path/'legacy'/'last.pt', weights_only=True)['model']
    assert all(torch.equal(a[k], b[k]) for k in a)


def test_same_data_order_across_encoders(tmp_path):
    """The encoder choice must not shift the shuffle: both arms see the same batches."""
    from robot_conditioned_pose import trainer
    torch.set_num_threads(1)
    _cache(tmp_path, count=6)
    seen = {}
    original = trainer.batch_loss
    for enc in ('pointnet2', 'point_transformer_local'):
        order = []
        def spy(model, b, cfg, order=order):
            order.append(b['visual'][:, 0, 0].tolist())
            return original(model, b, cfg)
        trainer.batch_loss = spy
        try:
            trainer.run(_args(tmp_path, enc, fusion_gate='none', point_encoder=enc, epochs=2, batch_size=2))
        finally:
            trainer.batch_loss = original
        seen[enc] = order
    assert seen['pointnet2'] == seen['point_transformer_local']
