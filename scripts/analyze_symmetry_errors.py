#!/usr/bin/env python3
"""Symmetry-aware re-scoring of existing val16 rollouts (no training, no new rollouts).

Question: how much of the remaining tracking error (concentrated on the cylinder clips) is rotation
about a geometric symmetry of the object mesh, and do the fusion / robot-representation ablation
verdicts change when the error is scored symmetry-aware?

Mesh geometry (checked on the val meshes before this analysis, chamfer of the rotated surface sample):
- cylinder (EXPO marker, 19 x 121 mm): continuous symmetry about mesh +y, plus an approximate end flip
  (180 deg about x or z, chamfer ~1.1 mm). The printed label breaks the symmetry visually.
- box (Jell-O box, 89 x 73 x 30 mm): 180 deg about x, y, z (chamfer 1.3-1.6 mm). Faces are printed.
- asymmetric: no symmetry (best 180 deg chamfer 3.3 mm); scored as is.
No mesh declares `symmetries_mesh`, so training loss and existing metrics use identity only.

Per clip (frames 1.., clip mean), metrics fixed before computing:
- surf_mm: existing metric (frame_metrics symmetry_surface_error_m, identity symmetry), for reference
- adds_mm: ADD-S, mean closest-point distance of 512 posed surface samples to the true surface
- rot_deg: existing geodesic rotation error
- rot_sym_deg: minimum over the geometric symmetries (cylinder: angle between the true and predicted
  symmetry axes, end flip allowed, i.e. min(theta, 180 - theta); box: min over identity and the three
  180 deg flips; asymmetric: rot_deg)
- cylinder only: tilt_deg (axis angle, no flip) and twist_deg (|rotation about the axis| from the
  swing-twist decomposition of R_gt^T R_pred)
Screening re-run with the unchanged rule (PROMISING / HARMFUL: all 4 seeds, >= 0.1 mm or 0.3 deg) on
adds_mm and rot_sym_deg; stage-2 arms also get the 8-seed sign-flip p. Analysis only; does not replace
the pre-registered verdicts.
"""
import argparse
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from analyze_fusion_ablation import scenario, signflip_p  # noqa: E402

AXIS = np.array([0., 1., 0.])
FLIPS = [np.eye(3)] + [Rotation.from_rotvec(np.pi*np.eye(3)[i]).as_matrix() for i in range(3)]
_TRUTH = {}


def obj(seq):
    return seq.split('_')[0]


def angle(R):
    return np.degrees(np.arccos(np.clip((np.trace(R, axis1=-2, axis2=-1)-1)/2, -1, 1)))


def truth(dataset, seq):
    if seq not in _TRUTH:
        from analyze_frame_gate import Truth
        _TRUTH[seq] = Truth(dataset, seq)
    return _TRUTH[seq]


def clip_metrics(task):
    dataset, folder, seq = task
    t = truth(dataset, seq)
    folder = Path(folder)
    poses = np.array([json.loads(l)['T_camera_mesh'] for l in (folder/'poses.jsonl').read_text().splitlines()])
    fm = [json.loads(l) for l in (folder/'frame_metrics.jsonl').read_text().splitlines()]
    surf = np.array([m['symmetry_surface_error_m'] for m in fm])*1000
    _, rot, adds = t.errors(poses)
    rel = np.einsum('nji,njk->nik', t.gt[:, :3, :3], poses[:, :3, :3])      # R_gt^T R_pred
    out = dict(surf_mm=surf[1:], adds_mm=adds[1:], rot_deg=rot[1:])
    o = obj(seq)
    if o == 'cylinder':
        tilt = np.degrees(np.arccos(np.clip(rel @ AXIS @ AXIS, -1, 1)))
        q = Rotation.from_matrix(rel).as_quat()                                 # x y z w
        twist = np.abs(np.degrees(2*np.arctan2(q[:, 1], q[:, 3])))
        twist = np.minimum(twist, 360-twist)
        out.update(rot_sym_deg=np.minimum(tilt, 180-tilt)[1:], tilt_deg=tilt[1:], twist_deg=twist[1:])
    elif o == 'box':
        out.update(rot_sym_deg=np.min([angle(rel @ F) for F in FLIPS], axis=0)[1:])
    else:
        out.update(rot_sym_deg=rot[1:])
    return str(folder), {k: float(np.mean(v)) for k, v in out.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--stage1-roots', type=Path, nargs='+', required=True, help='4-seed screening roots')
    p.add_argument('--confirm-root', type=Path, help='stage-2 root (seeds 46-49) paired with the first stage-1 root')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--workers', type=int, default=8)
    a = p.parse_args()
    roots = list(a.stage1_roots) + ([a.confirm_root] if a.confirm_root else [])
    plans = {r: json.loads((r/'resolved_plan.json').read_text()) for r in roots}
    base = plans[roots[0]]['base']; dataset, seqs = base['dataset'], base['validation_sequences']
    tasks = []
    for r in roots:
        for d in sorted((r/'eval').glob('*/*/*/s*')):
            tasks += [(dataset, str(d/s), s) for s in seqs]
    tasks = sorted(set(tasks), key=lambda x: x[2])
    print(len(tasks), 'clip rollouts', flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        res = dict(ex.map(clip_metrics, tasks, chunksize=16))

    def clips(r, policy, init, arm, seed):
        return {s: res[str(r/'eval'/policy/init/arm/f's{seed}'/s)] for s in seqs}

    def macro(c, f, keep=None):
        v = [m[f] for s, m in c.items() if f in m and (keep is None or keep(s))]
        return float(np.mean(v)) if v else float('nan')

    F = [('surf_mm', 'surface (existing)'), ('adds_mm', 'ADD-S'), ('rot_deg', 'rot (existing)'), ('rot_sym_deg', 'rot sym')]
    md = ['# Symmetry-aware re-scoring of val16 rollouts', '', 'Definitions: see `scripts/analyze_symmetry_errors.py` docstring. '
          'Clip mean over frames 1.., macro over clips, mean over seeds. Test16 not opened.', '']
    out = dict(per_clip={}, decomposition={}, screening={}, confirm={})

    # 1. Reference error by clip and the cylinder decomposition (robot-repr root has every policy/init linked)
    ref_root = a.stage1_roots[-1]
    seeds = plans[ref_root]['plan']['seeds']
    for policy, init in itertools.product(('hide-hold', 'static'), ('oracle', 'registered')):
        cs = [clips(ref_root, policy, init, 'reference', k) for k in seeds]
        md += [f'## Reference by clip: {policy}, {init}', '', '| clip | surface mm | ADD-S mm | rot ° | rot sym ° | cyl tilt ° | cyl twist ° |',
               '|---|---:|---:|---:|---:|---:|---:|']
        tab = {}
        for s in seqs:
            m = {f: float(np.mean([c[s][f] for c in cs])) for f in cs[0][s]}
            tab[s] = m
            md.append(f'| {s} | {m["surf_mm"]:.2f} | {m["adds_mm"]:.2f} | {m["rot_deg"]:.1f} | {m["rot_sym_deg"]:.1f} | '
                      + (f'{m["tilt_deg"]:.1f} | {m["twist_deg"]:.1f} |' if 'tilt_deg' in m else ' | |'))
        out['per_clip'][f'{policy}/{init}'] = tab
        md += ['', '| subset | surface mm | ADD-S mm | rot ° | rot sym ° |', '|---|---:|---:|---:|---:|']
        for name, keep in [('all 16', None), ('cylinder 6', lambda s: obj(s) == 'cylinder'), ('box 6', lambda s: obj(s) == 'box'),
                           ('asymmetric 4', lambda s: obj(s) == 'asymmetric'), ('non-cylinder 10', lambda s: obj(s) != 'cylinder')]:
            m = {f: float(np.mean([macro(c, f, keep) for c in cs])) for f, _ in F}
            out['decomposition'][f'{policy}/{init}/{name}'] = m
            md.append(f'| {name} | {m["surf_mm"]:.2f} | {m["adds_mm"]:.2f} | {m["rot_deg"]:.2f} | {m["rot_sym_deg"]:.2f} |')
        md.append('')

    # 2. Screening re-run (4 seeds per stage-1 root), primary condition and registered
    for policy, init in (('hide-hold', 'oracle'), ('hide-hold', 'registered')):
        md += [f'## Screening re-scored: {policy}, {init}' + (' (PRIMARY)' if init == 'oracle' else ''), '',
               'Δ = arm − reference per seed. Rule unchanged: all seeds same sign and |mean| ≥ 0.1 mm / 0.3°.', '',
               '| root | arm | Δ surface (existing) | Δ ADD-S [per seed] | Δ rot (existing) | Δ rot sym [per seed] | verdict existing (surf/rot) | verdict sym (ADD-S/rot sym) |',
               '|---|---|---:|---|---:|---|---|---|']
        for r in a.stage1_roots:
            seeds = plans[r]['plan']['seeds']
            for arm in plans[r]['plan']['arms']:
                row = {}
                for f, _ in F:
                    d = np.array([macro(clips(r, policy, init, arm, k), f) - macro(clips(r, policy, init, 'reference', k), f) for k in seeds])
                    thr = .1 if f.endswith('mm') else .3
                    v = 'PROMISING' if (d < 0).all() and -d.mean() >= thr else 'HARMFUL' if (d > 0).all() and d.mean() >= thr else '-'
                    row[f] = dict(mean=float(d.mean()), per_seed=d.tolist(), verdict=v)
                out['screening'][f'{r.name}/{policy}/{init}/{arm}'] = row
                ps = lambda f: ' '.join(f'{x:+.2f}' for x in row[f]['per_seed'])
                md.append(f'| {r.name} | {arm} | {row["surf_mm"]["mean"]:+.2f} | {row["adds_mm"]["mean"]:+.2f} [{ps("adds_mm")}] | '
                          f'{row["rot_deg"]["mean"]:+.2f} | {row["rot_sym_deg"]["mean"]:+.2f} [{ps("rot_sym_deg")}] | '
                          f'{row["surf_mm"]["verdict"]} / {row["rot_deg"]["verdict"]} | {row["adds_mm"]["verdict"]} / {row["rot_sym_deg"]["verdict"]} |')
        md.append('')

    # 3. Stage-2 arms, 8 seeds
    if a.confirm_root:
        r1, r2 = a.stage1_roots[0], a.confirm_root
        where = {k: r1 for k in plans[r1]['plan']['seeds']} | {k: r2 for k in plans[r2]['plan']['seeds']}
        seeds = sorted(where)
        md += ['## Stage-2 arms, 8 seeds (hide-hold, oracle)', '', '| arm | metric | Δ mean | improved | sign-flip p |', '|---|---|---:|---:|---:|']
        for arm, (f, label) in itertools.product(plans[r2]['plan']['arms'], F):
            d = np.array([macro(clips(where[k], 'hide-hold', 'oracle', arm, k), f) - macro(clips(where[k], 'hide-hold', 'oracle', 'reference', k), f) for k in seeds])
            e = dict(mean=float(d.mean()), improved=int((d < 0).sum()), p=signflip_p(d), per_seed=d.tolist())
            out['confirm'][f'{arm}/{f}'] = e
            md.append(f'| {arm} | {label} | {e["mean"]:+.3f} | {e["improved"]}/8 | {e["p"]:.4f} |')
        md.append('')

    a.output.mkdir(parents=True, exist_ok=False)
    (a.output/'tables.md').write_text('\n'.join(md) + '\n')
    (a.output/'results.json').write_text(json.dumps(dict(roots=[str(r) for r in roots], results=out), indent=1))
    print('wrote', a.output)


if __name__ == '__main__':
    main()
