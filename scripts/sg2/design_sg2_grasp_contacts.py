"""Offline contact design for the SG2 grasp clip: where the box must sit in the hand so that only the distal pads hold it.

The simulated finger colliders are convex hulls of the RH-P12-RN link meshes (convert_sg2_asset.py, collision_type
'Convex Hull'). A proximal link's hull fills its curved inner profile, so a box held too deep in the hand is pinched at
its top edge by the proximal hulls while the pads stay clear (grasp attempts 001-003). For a grid of box positions in
the hand's x-z plane (the box stays centred between the fingers), this script closes the gripper in steps, finds the
first angle at which any finger hull touches the box, and keeps placements where

  * both distal pads touch first and no proximal link or the gripper base touches by `--squeeze` rad beyond that,
  * nothing touches the box while the open hand descends along its approach axis from the pre-grasp pose,
  * every finger hull stays `--table-margin` above the table while closing.

It ranks them by the horizontal lever (the horizontal distance, perpendicular to the grip axis, between the pads'
contact centre and the box's centre of mass), which is what turns the box about the grip axis when it leaves the table,
then by contact patch size. The best placement is converted to capture_sg2_head.py's --grasp-height/--grasp-depth.
`--check-frame` instead tests a captured frame (measured joints and box pose) to confirm the hull model reproduces
which links a capture reported in contact.

No simulator: inputs are a grasp capture (base and box pose, grasp orientation, joint inventory) and the exported link
meshes. The box's centre of mass is taken at its geometric centre (uniform density, as simulated).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'src')]
from robot_kinematics import KinematicTree  # noqa: E402
from data_generation import sg2  # noqa: E402

FINGERS = ('l1', 'r1', 'l2', 'r2')
PADS = ('l2', 'r2')
LINK = 'gripper_r_rh_p12_rn_'
CONTROL_OFFSET = np.array([0., 0., .10])


def box_samples(h, step):
    """Points on the box surface (box frame): a grid on every face, edges included."""
    axes = [np.linspace(-v, v, max(2, int(np.ceil(2*v/step))+1)) for v in h]
    out = []
    for k in range(3):
        i, j = [m for m in range(3) if m != k]
        A, B = np.meshgrid(axes[i], axes[j], indexing='ij')
        for s in (-1., 1.):
            P = np.zeros((A.size, 3)); P[:, i] = A.ravel(); P[:, j] = B.ravel(); P[:, k] = s*h[k]
            out.append(P)
    return np.unique(np.round(np.concatenate(out), 6), axis=0)


class Hand:
    def __init__(self, capture, geometry):
        rows = [json.loads(line) for line in (capture/'frames.jsonl').open()]
        self.rows = rows
        self.inventory = json.loads((capture/'joint_inventory.json').read_text())
        self.names = json.loads((capture/'articulation.json').read_text())['dof_names']
        self.tree = KinematicTree(self.inventory, self.names)
        self.grip = [self.names.index(n) for n in sg2.RIGHT_GRIPPER_JOINTS]
        self.q_ref = np.array(rows[0]['measured_joint_positions'])
        diag = json.loads((capture/'diagnostics.json').read_text())
        plan = diag['grasp_plan']
        self.arguments = diag['arguments']
        self.R = np.array(plan['R_world_hand_target'])
        self.T_box = np.array(rows[0]['validation_T_world_object_gt'])
        self.h = np.array(plan['box_extent_object_m'])/2
        manifest = json.loads((geometry/'manifest.json').read_text())
        meshes = {l['name']: np.array([[float(x) for x in s.split()[1:4]] for s in (geometry/l['path']).open() if s.startswith('v ')])
                  for l in manifest['links']}
        self.hulls = {}
        for name in FINGERS+('base',):
            V = meshes[LINK+name]; H = ConvexHull(V)
            self.hulls[name] = V[H.vertices]
        # table height: the resting box's lowest point
        corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])*self.h
        self.table_z = float((corners@self.T_box[:3, :3].T+self.T_box[:3, 3])[:, 2].min())
        self.R_hand_box = self.R.T@self.T_box[:3, :3]

    def finger_vertices(self, q_grip):
        """Hull vertices of each finger link and the gripper base in the hand (gripper base) frame.

        q_grip is one angle for all four gripper joints (the mimic design) or one per joint."""
        q = self.q_ref.copy(); q[self.grip] = q_grip
        L = self.tree.evaluate(q, np.eye(4)); Hi = np.linalg.inv(L[sg2.RIGHT_HAND_LINK])
        out = {}
        for name, V in self.hulls.items():
            T = Hi@L[LINK+name]
            out[name] = V@T[:3, :3].T+T[:3, 3]
        return out


def halfspaces(V):
    H = ConvexHull(V)
    return H.equations


def touching(Vh, S_hand, box_centre_hand, R_hand_box, h, margin, E=None):
    """Whether a hull (vertices in the hand frame) and the box come within `margin`; returns the box points inside."""
    E = halfspaces(Vh) if E is None else E
    d = S_hand@E[:, :3].T+E[:, 3]
    inside = d.max(1) <= margin
    Vb = (Vh-box_centre_hand)@R_hand_box  # hull vertices in the box frame
    poke = (np.abs(Vb) <= h+margin).all(1)
    return bool(inside.any() or poke.any()), inside


def evaluate(hand, b, grips, S, a):
    """Close the gripper on a box centred at b (hand frame); returns the contact record or None if infeasible."""
    Rhb = hand.R_hand_box; h = hand.h
    S_hand = S@Rhb.T+b
    # descend with the hand open: box centre moves from b+0.10 z to b in the hand frame
    open_v = hand.cache[0.]
    for s in np.linspace(0., a.pregrasp_backoff, 11):
        bs = b+np.array([0, 0, s])
        for name, (V, E) in open_v.items():
            hit, _ = touching(V, S@Rhb.T+bs, bs, Rhb, h, a.margin, E)
            if hit:
                return None
    first = None
    for g in grips:
        V = hand.cache[g]
        hits = {name: touching(Vn, S_hand, b, Rhb, h, a.margin, E)[0] for name, (Vn, E) in V.items()}
        if any(hits.values()):
            first = g
            break
    if first is None:
        return None
    gs = first+a.squeeze
    gs = min(grips, key=lambda x: abs(x-gs))
    V = hand.cache[gs]
    record = {'first_contact_rad': float(first), 'checked_to_rad': float(gs)}
    contact = {}
    for name, (Vn, E) in V.items():
        hit, inside = touching(Vn, S_hand, b, Rhb, h, a.margin, E)
        contact[name] = (hit, inside)
    if any(contact[n][0] for n in ('l1', 'r1', 'base')) or not all(contact[n][0] for n in PADS):
        return None
    # table clearance over the closing range: world z of every hull vertex
    for g in [x for x in grips if x <= gs]:
        for Vn, _ in hand.cache[g].values():
            z = ((Vn-b)@hand.R.T)[:, 2]+hand.T_box[2, 3]
            if z.min() < hand.table_z+a.table_margin:
                return None
    # contact centre on each pad (box frame), from box surface points inside the squeezed pad hull
    centres = []; sizes = []
    for n in PADS:
        P = S[contact[n][1]]
        if not len(P):
            return None
        centres.append(P.mean(0)); sizes.append(int(len(P)))
    c = np.mean(centres, axis=0)  # box frame, metres
    # grip axis direction in the box frame and the world horizontal perpendicular to it
    grip_box = Rhb.T@np.array([0, 1., 0])
    up_box = hand.T_box[:3, :3].T@np.array([0, 0, 1.])
    horiz = np.cross(grip_box, up_box); horiz /= np.linalg.norm(horiz)
    # the simulated mimic joints spread under load (attempt 003 hold: joint2 +0.05 rad, joints 3-4 -0.03 rad from joint1)
    spread_ok = []
    for d in a.spread:
        for sgn in (1., -1.):
            qg = first+sgn*np.array(d)
            for extra in (0., a.squeeze):
                for name, Vn in hand.finger_vertices(qg+extra).items():
                    hit, _ = touching(Vn, S_hand, b, Rhb, h, a.margin)
                    if hit and name in ('l1', 'r1', 'base'):
                        return None
            spread_ok.append(qg.tolist())
    record['spread_checked_rad'] = spread_ok
    record.update({'box_centre_in_hand_m': b.tolist(), 'pad_contact_centre_box_m': c.tolist(),
                   'pad_contact_centres_box_m': [x.tolist() for x in centres], 'pad_contact_points': sizes,
                   'horizontal_lever_mm': float(abs(c@horiz)*1000), 'vertical_offset_mm': float((c@up_box)*1000)})
    return record


def to_capture_args(hand, b):
    """Convert a box centre in the hand frame to capture_sg2_head.py's grasp point = centre + h*up - d*z_hand."""
    v = hand.R@(CONTROL_OFFSET-b)
    up = np.array([0, 0, 1.]); z = hand.R[:, 2]
    M = np.stack([up, -z], axis=1)
    (height, depth), res, *_ = np.linalg.lstsq(M, v, rcond=None)
    return float(height), float(depth), float(np.linalg.norm(M@[height, depth]-v))


def from_capture_args(hand, height, depth):
    point = np.array([0, 0, height])-hand.R[:, 2]*depth  # relative to the box centre, world
    return CONTROL_OFFSET-hand.R.T@point


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--capture', type=Path, required=True, help='A grasp capture directory (frames.jsonl, diagnostics.json)')
    p.add_argument('--geometry', type=Path, required=True, help='Right-arm link meshes from export_robot_geometry.py')
    p.add_argument('--check-frame', type=int, help='Instead of designing, test this capture frame with its measured joints and box pose')
    p.add_argument('--margin', type=float, default=.001, help='Contact distance (m); the simulated contact offset is 1 mm')
    p.add_argument('--squeeze', type=float, default=.06, help='Gripper travel past first contact that must still touch only the pads (rad)')
    p.add_argument('--table-margin', type=float, default=.005)
    p.add_argument('--pregrasp-backoff', type=float, default=.10)
    p.add_argument('--step', type=float, default=.002, help='Grid step for the box position in the hand (m)')
    p.add_argument('--sample', type=float, default=.0015, help='Box surface sample spacing (m)')
    p.add_argument('--spread', type=json.loads, default=[[0, .05, -.03, -.03], [0, .06, .06, -.03]],
                   help='Per-joint offsets of the four gripper joints from a single angle to also check (JSON list of lists), each applied with both signs')
    p.add_argument('--x-range', type=float, nargs=2, default=[-.06, .06], help='Box centre range along hand x (m)')
    p.add_argument('--z-range', type=float, nargs=2, default=[.04, .20], help='Box centre range along hand z, the approach axis (m)')
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    hand = Hand(a.capture, a.geometry)
    S = box_samples(hand.h, a.sample)

    if a.check_frame is not None:
        r = next(x for x in hand.rows if x['frame'] == a.check_frame)
        q = np.array(r['measured_joint_positions'])
        L = hand.tree.evaluate(q, np.eye(4)); Hi = np.linalg.inv(L[sg2.RIGHT_HAND_LINK])
        Tw_hand = np.array(r['validation_T_world_robot_links'][sg2.RIGHT_HAND_LINK])
        T_hb = np.linalg.inv(Tw_hand)@np.array(r['validation_T_world_object_gt'])
        b = T_hb[:3, 3]; Rhb = T_hb[:3, :3]
        print('frame', a.check_frame, r['phase'], 'gripper', np.round(q[hand.grip], 3), 'box centre in hand (mm)', np.round(b*1000, 1))
        for name, V in hand.hulls.items():
            T = Hi@L[LINK+name]; Vh = V@T[:3, :3].T+T[:3, 3]
            hit, inside = touching(Vh, S@Rhb.T+b, b, Rhb, hand.h, a.margin)
            P = S[inside]*1000
            print(f'  {name:4s} touches={hit} box points inside={len(P)}', '' if not len(P) else
                  f'box x[{P[:,0].min():.0f},{P[:,0].max():.0f}] y[{P[:,1].min():.0f},{P[:,1].max():.0f}] z[{P[:,2].min():.0f},{P[:,2].max():.0f}] mm')
        reported = sorted({x.split('/')[-1] for e in r['validation_contact_events'] for x in e['actors'] if LINK in x})
        print('  capture reported contact with', reported)
        return

    grips = list(np.round(np.arange(0., 1.1001, .01), 2))
    hand.cache = {g: {n: (V, halfspaces(V)) for n, V in hand.finger_vertices(g).items()} for g in grips}
    a0 = hand.arguments
    b_used = from_capture_args(hand, a0['grasp_height'], a0['grasp_depth'])
    print('capture used box centre in hand (mm)', np.round(b_used*1000, 1), 'table z', round(hand.table_z, 4))
    xs = np.arange(a.x_range[0], a.x_range[1]+1e-9, a.step); zs = np.arange(a.z_range[0], a.z_range[1]+1e-9, a.step)
    results = []
    for x in xs:
        for z in zs:
            rec = evaluate(hand, np.array([x, 0., z]), grips, S, a)
            if rec is not None:
                height, depth, res = to_capture_args(hand, np.array([x, 0., z]))
                rec.update({'grasp_height_m': height, 'grasp_depth_m': depth, 'conversion_residual_m': res})
                results.append(rec)
    print('feasible placements', len(results), 'of', len(xs)*len(zs))
    results.sort(key=lambda r: (round(r['horizontal_lever_mm'], 0), -min(r['pad_contact_points'])))
    for r in results[:12]:
        print(f"b={np.round(np.array(r['box_centre_in_hand_m'])*1000,0)} mm  lever {r['horizontal_lever_mm']:.1f} mm  vertical {r['vertical_offset_mm']:+.1f} mm  "
              f"pad points {r['pad_contact_points']}  first contact {r['first_contact_rad']:.2f} rad  -> --grasp-height {r['grasp_height_m']:.4f} --grasp-depth {r['grasp_depth_m']:.4f}")
    if a.output:
        a.output.write_text(json.dumps({'arguments': {k: str(v) for k, v in vars(a).items()}, 'table_z_m': hand.table_z,
                                        'capture_box_centre_in_hand_m': b_used.tolist(), 'feasible': results}, indent=1)+'\n')


if __name__ == '__main__':
    main()
