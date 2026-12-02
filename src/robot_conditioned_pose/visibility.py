"""Label-free object visibility estimate for occlusion-aware tracking.

Uses only the observed depth image, camera intrinsics, the *predicted* pose and the CAD
model. No masks, segmentation, phase labels or object ground truth.

The CAD surface samples are projected with the predicted pose. Only the front-most
samples per image cell are kept (a coarse point z-buffer, so back faces do not count).
A kept sample is *occluded* when the observed depth at its pixel is nearer than the
model surface by more than ``tolerance`` (something is in front of the object), and
*unoccluded* otherwise (including observed depth behind the model: that is pose
mismatch, not occlusion). Pixels without valid depth are ignored.

visible_fraction = unoccluded / (unoccluded + occluded), or 0 if nothing projects into
the image with valid depth.
"""
import numpy as np

DEFAULTS = dict(cell=4, tolerance=0.02, surface_band=0.005)


def surface_points(mesh, count=2048, seed=0):
    import trimesh
    pts, _ = trimesh.sample.sample_surface(mesh, count, seed=seed)
    return np.asarray(pts, dtype=np.float64)


def visible_fraction(depth, K, T_camera_mesh, points, cell=DEFAULTS['cell'], tolerance=DEFAULTS['tolerance'],
                     surface_band=DEFAULTS['surface_band'], return_counts=False):
    T = np.asarray(T_camera_mesh, dtype=np.float64)
    K = np.asarray(K, dtype=np.float64)
    X = points @ T[:3, :3].T + T[:3, 3]
    z = X[:, 2]
    keep = z > 1e-3
    X, z = X[keep], z[keep]
    h, w = depth.shape
    u = K[0, 0] * X[:, 0] / z + K[0, 2]
    v = K[1, 1] * X[:, 1] / z + K[1, 2]
    inside = (u >= 0) & (u < w) & (v >= 0) & (v < h)
    u, v, z = u[inside].astype(np.int64), v[inside].astype(np.int64), z[inside]
    empty = (0, 0) if return_counts else 0.
    if not len(z):
        return (0., *empty) if return_counts else 0.
    cid = (v // cell) * ((w + cell - 1) // cell) + (u // cell)
    zbuf = np.full(cid.max() + 1, np.inf)
    np.minimum.at(zbuf, cid, z)
    front = z <= zbuf[cid] + surface_band
    d = depth[v[front], u[front]]
    zf = z[front]
    valid = d > 0
    occluded = int((d[valid] < zf[valid] - tolerance).sum())
    unoccluded = int(valid.sum()) - occluded
    total = occluded + unoccluded
    frac = unoccluded / total if total else 0.
    return (frac, unoccluded, occluded) if return_counts else frac


def occlusion_gate(reader, policy, threshold, oracle=None, attach_grip=0.5, attach_distance=0.35,
                   gripper_joint='rh_l1', effector_link='link6', points=None):
    """Per-frame decision for evaluate_robot_tracker.rollout(occlusion=...).

    visibility >= threshold -> 'refine' (unchanged legacy step).
    visibility <  threshold -> 'hold' (keep the static-world propagated pose), or for
    policy 'hold-attach' -> 'attach' when the measured gripper joint is closed
    (>= attach_grip) and the estimated object origin is within attach_distance of the
    effector link (measured state + current estimate only; no contact labels).
    oracle: optional per-frame simulator visible fraction (diagnostic only).
    """
    if policy not in ('hold', 'hold-attach'):
        raise ValueError(f'unknown occlusion policy {policy!r}')
    if oracle is None and points is None:
        points = surface_points(reader.mesh)
    grip_index = list(reader.joint_names).index(gripper_joint) if policy == 'hold-attach' else None

    def gate(i, pose):
        T = pose.detach().double().cpu().numpy()
        if oracle is not None:
            vis = float(oracle[i])
        else:
            _, depth = reader.observation(i)
            vis = visible_fraction(depth, reader.K, T, points)
        out = dict(decision='refine', visibility=vis)
        if vis >= threshold:
            return out
        out['decision'] = 'hold'
        if policy == 'hold-attach':
            grip = float(reader.robot_state(i)['joint_positions'][grip_index])
            camera = np.asarray(reader.frames[i]['T_world_camera'], dtype=np.float64)
            effector = reader.effector_pose(i, effector_link).double().cpu().numpy()
            distance = float(np.linalg.norm((camera @ T)[:3, 3] - effector[:3, 3]))
            out.update(grip=grip, effector_distance=distance)
            if grip >= attach_grip and distance <= attach_distance:
                out['decision'] = 'attach'
        return out
    return gate
