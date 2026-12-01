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
Thresholds come from a calibration file made on TRAIN data (scripts/calibrate_tracking_policy.py).
"""
import numpy as np

POLICIES = ('static', 'attach-closed', 'dual', 'dual-hold')


def finger_closure(joint_names, joint_positions, fingers):
    idx = [joint_names.index(f) for f in fingers]
    return float(np.mean([joint_positions[i] for i in idx]))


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
