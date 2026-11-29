"""Random/shuffled robot training controls touch only the robot rows."""
import sys
from pathlib import Path
import pytest
import torch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from robot_conditioned_pose.robot_controls import (random_robot_rows, replace_robot_rows,
    RandomRobotDataset, ShuffledRobotDataset, RANDOM_MEAN)
from robot_conditioned_pose.model import RobotConditionedRefiner


def points(seed):
    g = torch.Generator().manual_seed(seed)
    p = torch.randn((768, 11), generator=g)
    p[:512, 9], p[512:, 9] = 1, 0
    p[512:, 6:] = 0
    return p


class Base:
    def __init__(self, seqs):
        self.items = [dict(points=points(i), visual=torch.full((2, 512), float(i))) for i in range(len(seqs))]
        self.manifest = dict(sample_records=[dict(sequence=s, frame_index=i) for i, s in enumerate(seqs)])
    def __len__(self): return len(self.items)
    def __getitem__(self, i): return self.items[i]


def test_random_rows_fixed_and_rng_free():
    torch.manual_seed(0); before = torch.rand(1)
    a, b = random_robot_rows('s', 3), random_robot_rows('s', 3)
    torch.manual_seed(0); assert torch.equal(torch.rand(1), before)   # global RNG untouched
    torch.testing.assert_close(a, b)
    assert not torch.allclose(a, random_robot_rows('s', 4)) and not torch.allclose(a, random_robot_rows('t', 3))
    assert a.shape == (512, 11) and (a[:, 9] == 1).all() and (a[:, 6:9] == 0).all() and (a[:, 10] == 0).all()
    torch.testing.assert_close(a[:, 3:6].norm(dim=1), torch.ones(512))
    big = torch.cat([random_robot_rows('s', i) for i in range(40)])
    assert (big[:, :3].mean(0) - torch.tensor(RANDOM_MEAN)).abs().max() < .1


def test_replace_keeps_cad_rows():
    p = points(0); out = replace_robot_rows(p, random_robot_rows('s', 0))
    torch.testing.assert_close(out[512:], p[512:])
    torch.testing.assert_close(out[:512], random_robot_rows('s', 0))
    with pytest.raises(ValueError): replace_robot_rows(p, random_robot_rows('s', 0, 10))


def test_random_dataset_uses_record_key():
    base = Base(['a', 'a', 'b'])
    v = RandomRobotDataset(base)
    torch.testing.assert_close(v[1]['points'][:512], random_robot_rows('a', 1))
    assert v[1]['visual'] is base[1]['visual']
    torch.testing.assert_close(v[1]['points'][512:], base[1]['points'][512:])


def test_shuffled_dataset_takes_other_sequence_robot():
    base = Base(['a', 'a', 'b', 'b'])
    v = ShuffledRobotDataset(base)
    assert v.donor == [2, 3, 0, 1]
    torch.testing.assert_close(v[0]['points'][:512], base[2]['points'][:512])
    torch.testing.assert_close(v[0]['points'][512:], base[0]['points'][512:])
    with pytest.raises(ValueError, match='same sequence'):
        ShuffledRobotDataset(Base(['a', 'a', 'a', 'b']))


class Heads(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.encodeA, self.encodeAB = torch.nn.Identity(), torch.nn.Identity()
        self.trans_head, self.rot_head = torch.nn.Linear(512, 3), torch.nn.Linear(512, 3)


@pytest.mark.parametrize('mode', ['geometry-random-robot', 'geometry-shuffled-robot'])
def test_variant_model_equals_geometry(mode):
    torch.manual_seed(1); ref = RobotConditionedRefiner(Heads(), mode='geometry').eval()
    torch.manual_seed(1); var = RobotConditionedRefiner(Heads(), mode=mode).eval()
    x, p = torch.randn(1, 4, 512), points(5)[None]
    for k in ('trans', 'rot'):
        torch.testing.assert_close(var.forward_tokens(x, p)[k], ref.forward_tokens(x, p)[k])
