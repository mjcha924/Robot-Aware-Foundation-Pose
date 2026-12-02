import sys
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from robot_conditioned_pose.tracking_policy import SurfaceProbe, finger_closure


def test_finger_closure_mean():
    assert finger_closure(['a', 'f1', 'f2'], [9., 1., 3.], ['f1', 'f2']) == 2.


def test_hidden_fraction_detects_occluder_in_front():
    box = trimesh.creation.box((.04, .04, .04))
    probe = SurfaceProbe(box, count=400)
    K = np.array([[500., 0, 64], [0, 500., 64], [0, 0, 1]])
    pose = np.eye(4); pose[2, 3] = .5
    free = np.full((128, 128), .52, dtype=np.float32)          # surface visible: depth ~ object front
    free[:] = .48 + .0                                           # object front face at z=.48
    frac, n = probe.hidden_fraction(pose, free, K, tau=.004)
    assert n > 0 and frac < .05
    occluded = np.full((128, 128), .30, dtype=np.float32)       # something much nearer covers the object
    frac, n = probe.hidden_fraction(pose, occluded, K, tau=.004)
    assert frac > .95
    empty = np.zeros((128, 128), dtype=np.float32)              # no depth: nothing counted
    assert probe.hidden_fraction(pose, empty, K, tau=.004) == (1.0, 0)


def _pose(x):
    t = np.eye(4); t[0, 3] = x; return t


def test_carry_evidence_follows_hand_only_when_object_moves_with_it():
    from robot_conditioned_pose.tracking_policy import CarryEvidence
    held, still = CarryEvidence(window=5), CarryEvidence(window=5)
    for k in range(6):
        e = _pose(.01*k)
        held.update(e, _pose(.01*k + .05))       # object keeps a fixed offset to the hand
        still.update(e, _pose(.30))              # hand sweeps past, object stays
    assert held.carried and not still.carried


def test_carry_evidence_keeps_decision_when_hand_is_still():
    from robot_conditioned_pose.tracking_policy import CarryEvidence
    ev = CarryEvidence(window=3)
    for k in range(4):
        ev.update(_pose(.01*k), _pose(.01*k))
    assert ev.carried
    for k in range(5):
        ev.update(_pose(.03), _pose(.03 + .002*k))   # hand still (< 5 mm): undetermined -> keep
    assert ev.carried


def test_probe_displacement_is_mean_point_distance():
    from robot_conditioned_pose.tracking_policy import SurfaceProbe
    probe = SurfaceProbe(trimesh.creation.box((.1, .1, .1)), count=64)
    a = np.eye(4); b = np.eye(4); b[:3, 3] = [.003, .004, 0]
    assert abs(probe.displacement(a, b) - .005) < 1e-12
    assert probe.displacement(a, a) == 0
    r = np.eye(4); r[:3, :3] = [[-1, 0, 0], [0, -1, 0], [0, 0, 1]]   # 180 deg flip moves points even with no translation
    assert probe.displacement(a, r) > .02
