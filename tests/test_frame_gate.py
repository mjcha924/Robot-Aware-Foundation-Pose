"""Frame scalar gate (docs/OMY_FRAME_GATE_HANDOFF.md section 7)."""
import json
import sys
from argparse import Namespace
from pathlib import Path
import pytest
import torch
from torch import nn
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from robot_conditioned_pose.model import RobotConditionedRefiner, architecture, checkpoint_architecture


class SmallRefiner(nn.Module):
    def __init__(self):
        super().__init__()
        self.encodeA = nn.Sequential(nn.Conv2d(3, 8, 1), nn.BatchNorm2d(8))
        self.encodeAB = nn.Conv2d(16, 32, 1)
        self.pos_embed = nn.Identity()
        self.trans_head = nn.Linear(32, 3)
        self.rot_head = nn.Linear(32, 3)


def build(gate, seed=7):
    torch.manual_seed(seed)
    model = RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry', fusion_gate=gate).eval()
    return model, torch.get_rng_state()


def inputs(batch=4, tokens=6, seed=0):
    g = torch.Generator().manual_seed(seed)
    points = torch.randn(batch, 24, 11, generator=g) * .1
    points[..., 9] = (torch.arange(24) < 16).float()
    points[..., 6:9] = 0; points[..., 10] = 0  # geometry convention (model zeroes them anyway)
    return torch.randn(batch, tokens, 32, generator=g), points


def heads(model, fused):
    return {'trans': model.upstream.trans_head(fused).mean(1), 'rot': model.upstream.rot_head(fused).mean(1)}


def randomize_gate(model, seed=11):
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in model.gate.parameters():
            p.copy_(torch.randn(p.shape, generator=g) * .05)


@pytest.mark.parametrize('gate', ['frame', 'constant'])
def test_initial_output_and_shared_tensors_match_none(gate):
    none, rng_none = build('none')
    gated, rng_gated = build(gate)
    # gate creation consumes no global RNG: DataLoader shuffle/dropout downstream are unchanged
    assert torch.equal(rng_none, rng_gated)
    shared = none.state_dict()
    for k, v in gated.state_dict().items():
        if k.startswith('gate.'):
            continue
        assert torch.equal(v, shared[k]), k
    assert set(gated.state_dict()) - set(shared) == {k for k in gated.state_dict() if k.startswith('gate.')}
    visual, points = inputs()
    a, b = none.forward_tokens(visual, points), gated.forward_tokens(visual, points)
    for k in a:
        torch.testing.assert_close(a[k], b[k], atol=1e-6, rtol=1e-5)
    gated.gate_log = []
    gated.forward_tokens(visual, points)
    assert gated.gate_log[0]['g'] == [.5] * 4 and gated.gate_log[0]['m'] == [1.] * 4


def test_broadcast_and_per_sample_independence():
    model, _ = build('frame')
    randomize_gate(model)
    for batch, tokens in ((1, 3), (4, 6), (4, 9)):
        visual, points = inputs(batch, tokens)
        model.gate_log = []
        out = model.forward_tokens(visual, points)
        assert out['trans'].shape == (batch, 3)
        g = model.gate_log[0]['g']
        assert len(g) == batch and len(set(round(x, 6) for x in g)) == batch or batch == 1
    visual, points = inputs(4, 6)
    model.gate_log = []
    model.forward_tokens(visual, points)
    changed_visual, changed_points = visual.clone(), points.clone()
    changed_visual[0] += 1.; changed_points[0, :, :3] += .3
    model.forward_tokens(changed_visual, changed_points)
    before, after = model.gate_log
    assert before['g'][0] != after['g'][0]
    assert before['g'][1:] == pytest.approx(after['g'][1:], abs=1e-7)


def test_override_semantics_and_formula():
    model, _ = build('frame')
    randomize_gate(model)
    with torch.no_grad():
        model.residual_scale.fill_(-.03)  # formula must hold for negative alpha too
    visual, points = inputs()
    robot = model.robot_norm(model.robot_encoder(points))
    extra, _ = model.attention(model.visual_norm(visual), robot, robot, need_weights=False)
    model.gate_override = 0.
    torch.testing.assert_close(model.forward_tokens(visual, points)['trans'], heads(model, visual)['trans'])
    model.gate_override = .5
    torch.testing.assert_close(model.forward_tokens(visual, points)['trans'],
                               heads(model, visual + model.residual_scale * extra)['trans'])
    model.gate_override = None
    g = model.gate(visual, extra)
    torch.testing.assert_close(model.forward_tokens(visual, points)['rot'],
                               heads(model, visual + model.residual_scale * (2*g)[:, :, None] * extra)['rot'])
    none, _ = build('none')
    none.gate_override = .5
    with pytest.raises(ValueError):
        none.forward_tokens(visual, points)


def test_constant_gate_ignores_input():
    model, _ = build('constant')
    randomize_gate(model)
    model.gate_log = []
    model.forward_tokens(*inputs(4, 6, seed=1))
    model.forward_tokens(*inputs(4, 6, seed=2))
    values = model.gate_log[0]['g'] + model.gate_log[1]['g']
    assert max(values) - min(values) < 1e-7


def test_logging_is_side_effect_free():
    model, _ = build('frame')
    randomize_gate(model)
    visual, points = inputs()
    state = torch.get_rng_state()
    plain = model.forward_tokens(visual, points)
    model.gate_log = []
    logged = model.forward_tokens(visual, points)
    assert torch.equal(state, torch.get_rng_state())
    torch.testing.assert_close(plain['trans'], logged['trans'], rtol=0, atol=0)


def test_two_updates_train_gate_branch_and_keep_cnn_frozen():
    model, _ = build('frame')
    model.train(); model.set_head_training(True)
    frozen = {k: v.clone() for k, v in model.upstream.encodeA.state_dict().items()}
    first_layer = model.gate.mlp[0].weight.clone()
    attention = model.attention.in_proj_weight.clone()
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=1e-2)
    a, b = torch.randn(2, 3, 4, 4), torch.randn(2, 3, 4, 4)
    points = inputs(2)[1]
    grads = []
    for _ in range(2):
        opt.zero_grad()
        model(a, b, points)['trans'].square().sum().backward()
        grads.append(model.gate.mlp[0].weight.grad.abs().sum().item())
        assert model.gate.mlp[2].weight.grad.abs().sum() > 0
        assert all(p.grad is None for p in model.upstream.encodeA.parameters())
        opt.step()
    assert grads[0] == 0 and grads[1] > 0  # zero last layer: first-layer gradient appears from step 2
    assert not torch.equal(first_layer, model.gate.mlp[0].weight)
    assert not torch.equal(attention, model.attention.in_proj_weight)
    for k, v in model.upstream.encodeA.state_dict().items():
        if 'running' not in k and 'num_batches' not in k:
            assert torch.equal(v, frozen[k]), k


def test_architecture_metadata_and_legacy():
    # Legacy (no metadata) is exactly the production pointnet2 encoder without a gate.
    assert checkpoint_architecture({}) == architecture('none')
    assert checkpoint_architecture({})['fusion_gate'] == 'none' and checkpoint_architecture({})['point_encoder'] == 'pointnet2'
    assert checkpoint_architecture({'architecture': architecture('frame')})['fusion_gate'] == 'frame'
    bad = dict(architecture('frame')); bad['gate_hidden'] = 64
    with pytest.raises(ValueError):
        checkpoint_architecture({'architecture': bad})
    with pytest.raises(ValueError):
        RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='cad-only', fusion_gate='frame')
    frame, _ = build('frame')
    none, _ = build('none')
    with pytest.raises(RuntimeError):
        none.load_state_dict(frame.state_dict())  # strict: gate weights never load silently into none
    with pytest.raises(RuntimeError):
        frame.load_state_dict(none.state_dict())


def _cache(root, count=6):
    from robot_conditioned_pose.trainer import CachedHeads
    cfg = dict(trans_rep='tracknet', rot_rep='axis_angle', trans_normalizer=.1, rot_normalizer=.2)
    base = CachedHeads()
    for split in ('train', 'val'):
        folder = root / split; folder.mkdir()
        g = torch.Generator().manual_seed(len(split))
        names = []
        for i in range(count):
            pose = torch.eye(4); pose[:3, 3] = torch.randn(3, generator=g) * .01
            points = torch.randn(24, 11, generator=g) * .1
            points[:, 9] = (torch.arange(24) < 16).float()
            torch.save(dict(visual=torch.randn(4, 512, generator=g), points=points, hypothesis=pose, target=torch.eye(4),
                            cad=torch.randn(8, 3, generator=g) * .1, diameter=torch.tensor(.2), symmetries=torch.eye(4)[None]),
                       folder / f'{i}.pt')
            names.append(f'{i}.pt')
        torch.save(base.state_dict(), folder / 'heads.pt')
        (folder / 'manifest.json').write_text(json.dumps(dict(samples=names, cfg=cfg, upstream_commit='test',
            weight_sha256='test', sequence_ids=[split], geometry_version='exact-vertex-diameter-v1')))


def _args(root, name, **kw):
    base = dict(train=str(root/'train'), val=str(root/'val'), output=str(root/name), epochs=2, batch_size=2,
                warmup_epochs=0, seed=3, device='cpu', mode='geometry', lr=1e-3, head_lr=1e-4, resume=None,
                tensorboard=False, fusion_gate='frame')
    base.update(kw)
    return Namespace(**base)


def test_training_metadata_resume_and_determinism(tmp_path):
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _cache(tmp_path)
    run(_args(tmp_path, 'full'))
    full = torch.load(tmp_path/'full'/'last.pt', weights_only=True)
    assert full['architecture'] == architecture('frame') and full['epoch'] == 1
    record = [json.loads(l) for l in (tmp_path/'full'/'metrics.jsonl').read_text().splitlines()]
    assert record[0]['fusion_gate'] == 'frame' and 0 < record[0]['val_gate']['g_mean'] < 1
    assert 'gate_grad_norm_mean' in record[0]
    run(_args(tmp_path, 'first', epochs=1))
    run(_args(tmp_path, 'resumed', resume=str(tmp_path/'first'/'last.pt')))
    resumed = torch.load(tmp_path/'resumed'/'last.pt', weights_only=True)
    for k, v in full['model'].items():
        torch.testing.assert_close(v, resumed['model'][k], rtol=0, atol=0, msg=k)
    run(_args(tmp_path, 'again'))
    again = torch.load(tmp_path/'again'/'last.pt', weights_only=True)
    for k, v in full['model'].items():
        assert torch.equal(v, again['model'][k]), k
    with pytest.raises(ValueError, match='architecture'):
        run(_args(tmp_path, 'wrong', fusion_gate='none', resume=str(tmp_path/'first'/'last.pt')))


def test_none_arm_matches_legacy_training(tmp_path):
    """fusion_gate=none (new code) and an args object without the field (legacy CLI) train identically."""
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _cache(tmp_path)
    run(_args(tmp_path, 'none', fusion_gate='none'))
    legacy = _args(tmp_path, 'legacy'); del legacy.fusion_gate
    run(legacy)
    a = torch.load(tmp_path/'none'/'last.pt', weights_only=True)['model']
    b = torch.load(tmp_path/'legacy'/'last.pt', weights_only=True)['model']
    assert all(torch.equal(a[k], b[k]) for k in a)


def test_same_seed_same_data_order_across_arms(tmp_path):
    """Gate creation must not shift the shuffle: first-epoch first-batch loss is identical (outputs equal at init)."""
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _cache(tmp_path)
    losses = {}
    for gate in ('none', 'frame', 'constant'):
        run(_args(tmp_path, gate, fusion_gate=gate, epochs=1, batch_size=6))  # one batch = one update
        losses[gate] = json.loads((tmp_path/gate/'metrics.jsonl').read_text().splitlines()[0])['train_surface_error_m']
    assert losses['none'] == losses['frame'] == losses['constant']
