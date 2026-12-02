"""Occlusion-aware hold: label-free visibility estimate and rollout decisions."""
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
import torch
import trimesh
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
sys.path.insert(0, str(ROOT/'scripts'))
from robot_conditioned_pose.visibility import surface_points, visible_fraction, occlusion_gate
from robot_conditioned_pose.motion_prior import propagate_pose
from robot_conditioned_pose.omy_sequence import OmySequence
from evaluate_robot_tracker import rollout
from test_omy_training_integration import fixture
from test_motion_baselines import pose

K = np.array([[200., 0, 80], [0, 200., 60], [0, 0, 1]])
H, W = 120, 160


def box_pose(z=1.):
    T = np.eye(4); T[2, 3] = z
    return T


@pytest.fixture
def points():
    return surface_points(trimesh.creation.box(extents=[.2, .2, .2]))


def test_unoccluded_object_on_background_is_fully_visible(points):
    depth = np.full((H, W), 3., np.float32)          # wall far behind
    assert visible_fraction(depth, K, box_pose(), points) == pytest.approx(1.)
    # observed depth equal to the front face counts as unoccluded; only coarse silhouette cells
    # whose front-most sample lies on a grazing side face (deeper than .9 + tolerance) disagree
    depth[:] = .9
    assert visible_fraction(depth, K, box_pose(), points) > .95


def test_occluder_in_front_and_half_occlusion(points):
    depth = np.full((H, W), .5, np.float32)          # plane in front of the whole object
    assert visible_fraction(depth, K, box_pose(), points) == 0.
    depth = np.full((H, W), 3., np.float32); depth[:, :80] = .5   # left half of the image covered
    frac = visible_fraction(depth, K, box_pose(), points)
    assert .35 < frac < .65


def test_back_faces_ignored_and_missing_depth_or_outside_is_zero(points):
    # Without the z-buffer the back face (z=1.1) would count as occluded by the front face depth.
    depth = np.full((H, W), .9, np.float32)
    frac, vis, occ = visible_fraction(depth, K, box_pose(), points, return_counts=True)
    assert vis > 0 and occ < .05 * (vis + occ) and frac > .95
    assert visible_fraction(np.zeros((H, W), np.float32), K, box_pose(), points) == 0.
    assert visible_fraction(np.full((H, W), 3., np.float32), K, box_pose(z=-1.), points) == 0.


def scripted(decisions):
    seen = []
    def gate(i, estimate):
        seen.append(i); return dict(decision=decisions[i], visibility=0.)
    return gate, seen


@pytest.mark.parametrize('decision', ['refine', 'hold', 'attach'])
def test_rollout_decisions(tmp_path, decision):
    fixture(tmp_path)
    reader = OmySequence(tmp_path)
    initial = pose(x=.4, z=1.)
    refined = []
    def refine(i, estimate):
        refined.append(i); return estimate @ pose(x=.01)
    gate, seen = scripted({1: decision})
    rows = list(rollout(reader, initial, 'learned', refine, 'link', occlusion=gate))
    assert seen == [1]
    static = propagate_pose(initial, torch.tensor(reader.frames[0]['T_world_camera']).float(), torch.tensor(reader.frames[1]['T_world_camera']).float())
    got = torch.tensor(rows[1]['T_camera_mesh'])
    if decision == 'refine':
        assert refined == [1]; torch.testing.assert_close(got, static @ pose(x=.01))
    elif decision == 'hold':
        assert refined == []; torch.testing.assert_close(got, static)
    else:
        assert refined == []
        expected = reader.effector_pose(1, 'link') @ torch.linalg.inv(reader.effector_pose(0, 'link')) @ initial
        torch.testing.assert_close(got, expected)
    assert rows[1]['occlusion']['decision'] == decision and 'occlusion' in rows[0]


def test_default_rollout_unchanged_without_gate(tmp_path):
    fixture(tmp_path)
    reader = OmySequence(tmp_path)
    rows = list(rollout(reader, pose(x=.4, z=1.), 'learned', lambda i, e: e @ pose(x=.01), 'link'))
    assert all('occlusion' not in r for r in rows)


def fake_reader(grip, effector_world):
    return SimpleNamespace(mesh=trimesh.creation.box(extents=[.1, .1, .1]), K=K, joint_names=('j', 'rh_l1'),
                           frames=[dict(T_world_camera=np.eye(4).tolist())] * 2,
                           observation=lambda i: (None, np.full((H, W), .5, np.float32)),   # fully occluded
                           robot_state=lambda i: dict(joint_positions=[0., grip]),
                           effector_pose=lambda i, link: torch.tensor(effector_world, dtype=torch.float64))


@pytest.mark.parametrize('grip,distance,policy,expected', [
    (1.0, .25, 'hold-attach', 'attach'), (0.0, .25, 'hold-attach', 'hold'),
    (1.0, .50, 'hold-attach', 'hold'), (1.0, .25, 'hold', 'hold')])
def test_gate_attach_needs_closed_gripper_and_nearby_estimate(grip, distance, policy, expected):
    effector = np.eye(4); effector[:3, 3] = [0, 0, 1. - distance]
    gate = occlusion_gate(fake_reader(grip, effector), policy, .2)
    out = gate(1, torch.tensor(box_pose(), dtype=torch.float32))
    assert out['decision'] == expected and out['visibility'] == 0.


def test_gate_refines_when_visible_and_oracle_source():
    reader = fake_reader(1., np.eye(4))
    reader.observation = lambda i: (None, np.full((H, W), 3., np.float32))
    assert occlusion_gate(reader, 'hold', .2)(1, torch.tensor(box_pose()))['decision'] == 'refine'
    gate = occlusion_gate(reader, 'hold', .2, oracle=[1., .1])
    assert gate(1, torch.tensor(box_pose()))['decision'] == 'hold'
    with pytest.raises(ValueError): occlusion_gate(reader, 'bogus', .2)
