"""Inference-time propagation policies for occlusion/contact (stage-1 diagnostics, no training).

All decisions use runtime inputs only: the current RGB-D, camera pose, CAD, measured joints
and the tracker's own previous pose. No GT pose, visibility, contact or phase is read.

  static        legacy: previous pose, camera motion removed (what learned/visual already do)
  attach-closed if the gripper reads closed, move the previous pose rigidly with the effector
  dual          propagate both static and attached candidates, refine both; when the object
                is judged visible pick the higher FoundationPose score, otherwise follow the
                gripper hint (closed -> attached, open -> static)
  dual-hold     dual, and while the object is judged hidden skip the visual refinement and
                keep the hinted propagated pose
  hide-hold     (stage 2) visible -> exactly the static refinement; hidden -> static propagation,
                no refinement
  hide-carry    (stage 2) visible -> exactly the static refinement; hidden -> attached propagation
                if the gripper reads closed AND the tracker's own recent visible poses moved with
                the effector (CarryEvidence), otherwise static propagation; no refinement
Thresholds come from a calibration file made on TRAIN data (scripts/calibrate_tracking_policy.py).
"""
import numpy as np

POLICIES = ('static', 'attach-closed', 'dual', 'dual-hold', 'hide-hold', 'hide-carry', 'gate-hold', 'gate-carry')


def finger_closure(joint_names, joint_positions, fingers):
    idx = [joint_names.index(f) for f in fingers]
    return float(np.mean([joint_positions[i] for i in idx]))


def gripper_closed(joint_names, joint_positions, calibration):
    """OMY: closure measure above the threshold. Calibration with closed_below (e.g. Franka prismatic fingers, opening in m):
    closed when the mean finger position is below the threshold."""
    c = finger_closure(joint_names, joint_positions, calibration['fingers'])
    return c < calibration['gripper_closed_threshold'] if calibration.get('closed_below') else c > calibration['gripper_closed_threshold']


class SurfaceProbe:
    """Front-facing CAD surface points of a pose projected into the observed depth."""
    def __init__(self, mesh, count=512, seed=0):
        import trimesh
        pts, faces = trimesh.sample.sample_surface(mesh, count, seed=seed)
        self.points = np.c_[pts, np.ones(len(pts))]
        self.normals = np.asarray(mesh.face_normals[faces], dtype=np.float64)

    def hidden_fraction(self, pose, depth, K, tau):
        """Fraction of camera-facing surface points whose observed depth is nearer than predicted - tau.

        Points outside the image or without depth are ignored; returns (fraction, counted points).
        """
        pose = np.asarray(pose, dtype=np.float64)
        cam = (pose @ self.points.T).T[:, :3]
        n = self.normals @ pose[:3, :3].T
        front = (n * cam).sum(1) < 0
        z = cam[:, 2]
        H, W = depth.shape
        with np.errstate(divide='ignore', invalid='ignore'):
            u = np.round(K[0, 0]*cam[:, 0]/z + K[0, 2]).astype(int)
            v = np.round(K[1, 1]*cam[:, 1]/z + K[1, 2]).astype(int)
        inside = front & (z > 0) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
        obs = np.zeros(len(z)); obs[inside] = depth[v[inside], u[inside]]
        valid = inside & (obs > 0)
        if valid.sum() == 0:
            return 1.0, 0
        return float(((obs < z - tau) & valid).sum() / valid.sum()), int(valid.sum())

    def displacement(self, pose_a, pose_b):
        """Mean distance (m) between the probe's CAD surface points placed at two poses (no symmetry handling)."""
        a = (np.asarray(pose_a, dtype=np.float64) @ self.points.T)[:3]
        b = (np.asarray(pose_b, dtype=np.float64) @ self.points.T)[:3]
        return float(np.linalg.norm(a - b, axis=0).mean())


class CarryEvidence:
    """Did the object move with the effector over the last visible frames? Runtime inputs only.

    Feed (world effector pose, world object pose from the tracker's own output) for frames judged
    visible. Over the last `window` entries: if the effector moved less than `min_move_m` (net),
    the evidence is undetermined and the previous decision is kept (initially False). Otherwise
    carried = the object's displacement in the effector frame is smaller than its displacement in
    the world frame, i.e. it followed the hand more than it stayed put. Fixed rule (window 10
    frames, 5 mm), not tuned on validation.
    """
    def __init__(self, window=10, min_move_m=.005):
        self.window, self.min_move = window, min_move_m
        self.history, self.carried = [], False

    def update(self, effector_world, object_world):
        self.history.append((np.asarray(effector_world, dtype=np.float64), np.asarray(object_world, dtype=np.float64)))
        self.history = self.history[-self.window:]
        (e0, o0), (e1, o1) = self.history[0], self.history[-1]
        if len(self.history) < 2 or np.linalg.norm(e1[:3, 3]-e0[:3, 3]) < self.min_move:
            return self.carried
        world = np.linalg.norm(o1[:3, 3]-o0[:3, 3])
        relative = np.linalg.norm((np.linalg.inv(e1) @ o1)[:3, 3]-(np.linalg.inv(e0) @ o0)[:3, 3])
        self.carried = bool(relative < world)
        return self.carried


def grasp_handover_radius(diameter):
    """Stage 4a (docs/OMY_STAGE4_PLAN.md): object centre within this distance (m) of the effector at a close event = held."""
    return 0.5*float(diameter) + 0.03
