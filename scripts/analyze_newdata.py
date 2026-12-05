#!/usr/bin/env python3
"""Tables for the new-data stress test (docs/OMY_NEWDATA_EVAL_PLAN.md).

Rows use analyze_frame_gate.run_row (clip-macro surface mm, rotation deg, ADD-S supplementary, lost_final50).
Lighting derivatives have no geometry replay of their own; their visibility labels are the parent's (same GT, camera
and frame count, checked here). Families: geometry-none = mean over seeds 42/43/44; FoundationPose.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row  # noqa: E402

POLICIES = ('static', 'hide-hold', 'hide-carry', 'imm-corr', 'imm-bias-s', 'imm-bias-sf')
FAMILIES = {'geometry-none': ['geometry-none-s42', 'geometry-none-s43', 'geometry-none-s44'], 'FoundationPose': ['foundationpose']}
GROUPS = ('OMY-L', 'OMY-O', 'Franka')


class DerivedTruth(Truth):
    """Truth for a lighting derivative: own GT, parent's visibility labels."""
    def __init__(self, path, parent_path):
        path, parent_path = Path(path), Path(parent_path)
        if (path/'validation/geometry_replay.json').is_file():
            super().__init__(path.parent, path.name); return
        own = [json.loads(l) for l in (path/'frames.jsonl').read_text().splitlines()]
        par = [json.loads(l) for l in (parent_path/'frames.jsonl').read_text().splitlines()]
        if len(own) != len(par) or any(a['T_world_object_gt'] != b['T_world_object_gt'] or a['T_world_camera'] != b['T_world_camera'] for a, b in zip(own, par)):
            raise ValueError(f'{path.name}: derivative does not match its parent')
        from robot_conditioned_pose.omy_sequence import open_sequence
        from robot_conditioned_pose.contracts import mesh_diameter
        import trimesh
        from scipy.spatial import cKDTree
        reader = open_sequence(path)
        self.gt = np.array([np.asarray(reader.target(i), dtype=np.float64) for i in range(len(reader.frames))])
        self.diameter = float(mesh_diameter(reader.mesh))
        pts, _ = trimesh.sample.sample_surface(reader.mesh, 512, seed=0)
        self.pts = np.c_[pts, np.ones(len(pts))]; self.tree = cKDTree(pts)
        self.visible = np.array([f['visible_fraction'] for f in json.loads((parent_path/'validation/geometry_replay.json').read_text())['frames']])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT/'outputs/omy_newdata_001')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    seqs = json.loads((a.root/'sequences.json').read_text())
    truths = {s: DerivedTruth(v['path'], seqs[v['parent']]['path']) for s, v in seqs.items()}
    rows, missing = {}, []
    for pol in POLICIES:
        for models in FAMILIES.values():
            for m in models:
                for s in seqs:
                    f = a.root/'eval/oracle'/pol/m/s
                    if not (f/'summary.json').is_file():
                        missing.append(str(f)); continue
                    rows[(pol, m, s)] = run_row(f, truths[s])

    def fam_mean(pol, fam, sel, key='mean_mm'):
        """mean over the family's models of the clip-macro mean over selected sequences; None if incomplete."""
        vals = []
        for m in FAMILIES[fam]:
            v = [rows.get((pol, m, s)) for s in sel]
            if not sel or any(x is None for x in v):
                return None
            vals.append(np.mean([x[key] for x in v]))
        return float(np.mean(vals))

    fmt = lambda v: '—' if v is None else f'{v:.2f}'
    out = ['# New-data stress test (oracle-first-frame init)', '', f'Missing evaluations: {len(missing)}.', '']
    result = dict(missing=missing, rows={'/'.join(k): v for k, v in rows.items()}, summary={})
    for g in GROUPS:
        sel = [s for s, v in seqs.items() if v['group'] == g]
        scen = sorted({seqs[s]['scenario'] for s in sel})
        out += [f'## {g} ({len(sel)} sequences)', '',
                '| family | policy | all mm | ' + ' | '.join(scen) + ' | worst scenario change vs static | rot deg | ADD-S mm | failure clips |',
                '|---|---|---:|' + '---:|'*len(scen) + '---:|---:|---:|---:|']
        for fam, models in FAMILIES.items():
            for pol in POLICIES:
                allm = fam_mean(pol, fam, sel)
                if allm is None:
                    out.append(f'| {fam} | {pol} | incomplete |'); continue
                sc = {c: fam_mean(pol, fam, [s for s in sel if seqs[s]['scenario'] == c]) for c in scen}
                if pol == 'static':
                    worst = ''
                elif fam_mean('static', fam, sel) is None:
                    worst = '—'
                else:
                    worst = f"{max(sc[c]-fam_mean('static', fam, [s for s in sel if seqs[s]['scenario'] == c]) for c in scen):+.2f}"
                fails = sum(rows[(pol, m, s)]['mean_mm'] > 10 or rows[(pol, m, s)]['lost_final50'] for m in models for s in sel)
                out.append(f"| {fam} | {pol} | {allm:.2f} | " + ' | '.join(fmt(sc[c]) for c in scen) +
                           f" | {worst} | {fam_mean(pol, fam, sel, 'rot_deg'):.2f} | {fam_mean(pol, fam, sel, 'adds_mm'):.2f} | {fails} |")
                result['summary'][f'{g}/{fam}/{pol}'] = dict(all=allm, scenario=sc, rot=fam_mean(pol, fam, sel, 'rot_deg'), fails=int(fails))
        out.append('')
    # lighting effect: derivative minus its parent, OMY and Franka
    out += ['## Lighting effect (derivative − original parent, mm; mean over pairs and family models)', '',
            '| robot | family | policy | side − original | weak_diffuse − original | rot side / weak − original (deg) |', '|---|---|---|---:|---:|---|']
    for robot in ('omy', 'franka'):
        for fam, models in FAMILIES.items():
            for pol in POLICIES:
                cells, rots = [], []
                for light in ('side', 'weak_diffuse'):
                    pairs = [(s, v['parent']) for s, v in seqs.items() if v['robot'] == robot and v['lighting'] == light]
                    if any((pol, m, x) not in rows for m in models for pr in pairs for x in pr):
                        cells.append(None); rots.append(None); continue
                    cells.append(float(np.mean([rows[(pol, m, s)]['mean_mm']-rows[(pol, m, q)]['mean_mm'] for m in models for s, q in pairs])))
                    rots.append(float(np.mean([rows[(pol, m, s)]['rot_deg']-rows[(pol, m, q)]['rot_deg'] for m in models for s, q in pairs])))
                sg = lambda v: '—' if v is None else f'{v:+.2f}'
                out.append(f"| {robot} | {fam} | {pol} | {sg(cells[0])} | {sg(cells[1])} | {sg(rots[0])} / {sg(rots[1])} |")
    out += ['', '## Failure clips (mean > 10 mm or lost in final 50 frames)', '', '| policy | model | sequence | group | mean mm | static mm | rot deg |', '|---|---|---|---|---:|---:|---:|']
    for (pol, m, s), r in sorted(rows.items()):
        if r['mean_mm'] > 10 or r['lost_final50']:
            st = rows.get(('static', m, s))
            st_mm = '—' if st is None else f"{st['mean_mm']:.1f}"
            out.append(f"| {pol} | {m} | {s} | {seqs[s]['group']} | {r['mean_mm']:.1f} | {st_mm} | {r['rot_deg']:.1f} |")
    (a.output/'tables.md').write_text('\n'.join(out)+'\n')
    (a.output/'results.json').write_text(json.dumps(result, indent=1, default=str))
    print('\n'.join(out))


if __name__ == '__main__':
    main()
