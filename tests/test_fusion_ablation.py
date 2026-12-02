"""Fusion and training-procedure ablation arms (docs/OMY_FUSION_ABLATION_PLAN.md)."""
import json
import math
import sys
from pathlib import Path
import pytest
import torch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from robot_conditioned_pose.model import RobotConditionedRefiner, architecture, checkpoint_architecture, FUSIONS
from robot_conditioned_pose.trainer import rotation_angle, robot_object_proximity
from test_frame_gate import SmallRefiner, inputs, _cache, _args

NEW = [f for f in FUSIONS if f != 'cross_attention']


def build(fusion='cross_attention', aux=False, seed=7):
    torch.manual_seed(seed)
    model = RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry', fusion=fusion, aux_head=aux).eval()
    return model, torch.get_rng_state()


def test_legacy_metadata_unchanged():
    assert architecture() == architecture(fusion='cross_attention', aux_head=False)
    assert 'fusion' not in architecture() and 'aux_head' not in architecture()
    for fusion in NEW:
        arch = architecture(fusion=fusion, aux_head=True)
        assert checkpoint_architecture(dict(architecture=arch)) == arch
    with pytest.raises(ValueError):
        checkpoint_architecture(dict(architecture=dict(architecture('none'), fusion='film')))  # missing version fields
    with pytest.raises(ValueError):
        RobotConditionedRefiner(SmallRefiner(), dim=32, counts=(8, 4), mode='geometry', fusion_gate='frame', fusion='film')


@pytest.mark.parametrize('fusion', NEW + ['aux'])
def test_shared_initialisation_and_rng_stream_match_reference(fusion):
    ref, rng_ref = build()
    other, rng_other = build('cross_attention', aux=True) if fusion == 'aux' else build(fusion)
    assert torch.equal(rng_ref, rng_other)
    shared = other.state_dict()
    for k, v in ref.state_dict().items():
        if k in shared:
            assert torch.equal(v, shared[k]), k
        else:
            assert k.startswith('attention.') and fusion in ('film', 'concat', 'joint', 'late'), k


@pytest.mark.parametrize('fusion', NEW)
def test_forward_backward_and_bypass(fusion):
    model, _ = build(fusion)
    visual, points = inputs()
    out = model.forward_tokens(visual, points)
    assert out['trans'].shape == (4, 3) and out['rot'].shape == (4, 3) and torch.isfinite(out['trans']).all()
    (out['trans'].square().sum() + out['rot'].square().sum()).backward()
    new = [n for n, p in model.named_parameters() if n.split('.')[0] in ('film', 'concat', 'joint', 'type_embedding', 'back_attention', 'back_norm', 'late')]
    assert new and all(dict(model.named_parameters())[n].grad is not None for n in new)
    assert all(p.grad is not None for p in model.robot_encoder.parameters())
    with torch.no_grad():
        bypass = model.forward_tokens(visual, points, bypass=True)
        heads = {'trans': model.upstream.trans_head(visual).mean(1), 'rot': model.upstream.rot_head(visual).mean(1)}
    for k in heads:
        torch.testing.assert_close(bypass[k], heads[k])
    # the geometry branch changes the output
    assert not torch.allclose(out['trans'].detach(), heads['trans'])


def test_reference_forward_is_legacy_formula():
    model, _ = build()
    visual, points = inputs()
    with torch.no_grad():
        out = model.forward_tokens(visual, points)
        p = points.clone(); p[..., 6:9] = 0; p[..., 10] = 0
        robot = model.robot_norm(model.robot_encoder(p))
        extra, _ = model.attention(model.visual_norm(visual), robot, robot, need_weights=False)
        fused = visual + model.residual_scale * extra
    torch.testing.assert_close(out['trans'], model.upstream.trans_head(fused).mean(1), rtol=0, atol=0)
    assert 'aux' not in out


def test_branch_dropout_uses_own_generator_and_drops_whole_samples():
    model, _ = build()
    model.train()
    visual, points = inputs()
    model.branch_dropout, model.branch_generator = .5, torch.Generator().manual_seed(0)
    state = torch.get_rng_state()
    out = model.forward_tokens(visual, points)
    assert torch.equal(state, torch.get_rng_state())
    keep = torch.rand(4, generator=torch.Generator().manual_seed(0)) >= .5
    with torch.no_grad():
        heads = model.upstream.trans_head(visual).mean(1)
    for i in range(4):
        assert torch.allclose(out['trans'][i], heads[i]) != bool(keep[i])
    model.eval()
    assert torch.equal(model.forward_tokens(visual, points)['trans'], build()[0].forward_tokens(visual, points)['trans'])


def test_rotation_angle_and_symmetry():
    def rz(a):
        c, s = math.cos(a), math.sin(a)
        return torch.tensor([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
    target = torch.eye(4)
    assert rotation_angle(torch.eye(3), target, torch.eye(4)[None]).item() == pytest.approx(0, abs=1e-5)
    assert rotation_angle(rz(.3), target, torch.eye(4)[None]).item() == pytest.approx(.3, abs=1e-5)
    sym = torch.eye(4).repeat(2, 1, 1); sym[1, :3, :3] = rz(math.pi)
    assert rotation_angle(rz(math.pi - .1), target, sym).item() == pytest.approx(.1, abs=1e-5)
    r = rz(.2).requires_grad_(); rotation_angle(r, target, torch.eye(4)[None]).backward()
    assert torch.isfinite(r.grad).all()


def test_proximity_label():
    d = torch.tensor(.2)
    points = torch.zeros(1, 3, 11); points[0, :2, 9] = 1
    points[0, 0, :3] = torch.tensor([1., 0, 0])     # robot point at 0.2 m along x (hypothesis frame)
    points[0, 1, :3] = torch.tensor([10., 0, 0])
    cad = torch.tensor([[0., 0, 0], [.05, 0, 0]])
    target = torch.eye(4); target[0, 3] = .1         # object shifted +0.1 m along x
    label = robot_object_proximity(points, torch.eye(4)[None], target[None], cad[None], d[None])
    assert label.item() == pytest.approx(.05, abs=1e-6)
    far = robot_object_proximity(points, torch.eye(4)[None], torch.eye(4)[None] * 1, cad[None] + 5, d[None])
    assert far.item() == pytest.approx(.2)           # clamped at one diameter


@pytest.mark.parametrize('kw', [dict(fusion='film'), dict(fusion='late'), dict(freeze_heads=True), dict(branch_dropout=.3),
                                dict(aux_weight=.1), dict(rotation_weight=.5)])
def test_training_arms_run_and_reference_is_unchanged(tmp_path, kw):
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _cache(tmp_path)
    run(_args(tmp_path, 'ref', fusion_gate='none'))
    legacy = torch.load(tmp_path/'ref'/'last.pt', weights_only=True)
    run(_args(tmp_path, 'arm', fusion_gate='none', **kw))
    arm = torch.load(tmp_path/'arm'/'last.pt', weights_only=True)
    assert checkpoint_architecture(arm) == arm['architecture']
    rec = [json.loads(l) for l in (tmp_path/'arm'/'metrics.jsonl').read_text().splitlines()]
    assert rec[0]['training_options'] if any(k != 'fusion' for k in kw) else 'training_options' not in rec[0]
    if kw.get('freeze_heads'):
        heads0 = torch.load(tmp_path/'train'/'heads.pt', weights_only=True)
        for k, v in heads0.items():
            if k.startswith(('trans_head', 'rot_head')):
                assert torch.equal(arm['model']['upstream.' + k], v), k
    # reference arm unchanged by the new code: same as an args object without any new field
    old = _args(tmp_path, 'old', fusion_gate='none')
    run(old)
    again = torch.load(tmp_path/'old'/'last.pt', weights_only=True)['model']
    assert all(torch.equal(legacy['model'][k], again[k]) for k in again)
