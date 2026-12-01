#!/usr/bin/env python3
"""Tables for the frame-gate experiment (metrics fixed in docs/OMY_FRAME_GATE_HANDOFF.md section 5).

Primary: expansion validation-16 macro surface error (clip mean over frames 1.., then mean over clips),
frame - none paired by seed. Reported alongside: per scenario/object, translation mm / rotation deg
(no symmetry), final>50 mm lost, bad-frame fraction (>0.1 diameter), failure-analysis outcome
(clean/recovered/spin/lost, scripts/analyze_tracking_failures.py definitions), and the auxiliary
re-appearance recovery metric. Only completed evaluations are read; missing ones are listed.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
LOST_M, VISIBLE_OK, RECOVER_RUN, HZ = .05, .5, 5, 30


def rot_deg(R):
    return float(np.degrees(np.arccos(np.clip((np.trace(R)-1)/2, -1, 1))))


class Truth:
    def __init__(self, dataset, seq):
        from robot_conditioned_pose.omy_sequence import open_sequence
        from robot_conditioned_pose.contracts import mesh_diameter
        import trimesh
        from scipy.spatial import cKDTree
        reader = open_sequence(Path(dataset)/seq)
        self.gt = np.array([np.asarray(reader.target(i), dtype=np.float64) for i in range(len(reader.frames))])
        self.diameter = float(mesh_diameter(reader.mesh))
        pts, _ = trimesh.sample.sample_surface(reader.mesh, 512, seed=0)
        self.pts = np.c_[pts, np.ones(len(pts))]; self.tree = cKDTree(pts)
        replay = json.loads((Path(dataset)/seq/'validation/geometry_replay.json').read_text())['frames']
        self.visible = np.array([f['visible_fraction'] for f in replay])

    def errors(self, poses):
        t = np.linalg.norm(poses[:, :3, 3]-self.gt[:, :3, 3], axis=1)*1000
        r = np.array([rot_deg(g[:3, :3].T @ p[:3, :3]) for g, p in zip(self.gt, poses)])
        adds = np.array([self.tree.query((np.linalg.inv(g) @ (p @ self.pts.T)).T[:, :3])[0].mean()*1000 for g, p in zip(self.gt, poses)])
        return t, r, adds


def recovery(err_mm, visible, diameter_mm):
    """Re-appearance events: first frame with visible>=0.5 after a frame with visible<0.5."""
    events = []
    for i in range(1, len(visible)):
        if visible[i] >= VISIBLE_OK > visible[i-1]:
            ok = err_mm <= .1*diameter_mm
            found = None
            for j in range(i, len(ok)-RECOVER_RUN+1):
                if ok[j:j+RECOVER_RUN].all():
                    found = j; break
            if found is not None:
                events.append(dict(frame=i, outcome='recovered', seconds=(found-i)/HZ))
            elif len(ok)-i < RECOVER_RUN:
                events.append(dict(frame=i, outcome='insufficient_observation'))
            else:
                events.append(dict(frame=i, outcome='not_recovered'))
    return events


def run_row(folder, truth):
    from analyze_tracking_failures import events
    s = json.loads((folder/'summary.json').read_text())
    poses = np.array([json.loads(l)['T_camera_mesh'] for l in (folder/'poses.jsonl').read_text().splitlines()])
    fm = [json.loads(l) for l in (folder/'frame_metrics.jsonl').read_text().splitlines()]
    err = np.array([m['symmetry_surface_error_m'] for m in fm])*1000
    bad = [bool(m['exceeds_10pct_diameter']) for m in fm]
    t, r, adds = truth.errors(poses)
    ev = events(bad)
    d = truth.diameter*1000
    outcome = 'clean' if ev is None else ('recovered' if ev['recovered'] else ('spin' if adds[-1] < .1*d else 'lost'))
    row = dict(mean_mm=float(err[1:].mean()), final_mm=float(err[-1]), trans_mm=float(t[1:].mean()), rot_deg=float(r[1:].mean()),
               adds_mm=float(adds[1:].mean()), lost_final50=bool(err[-1] > LOST_M*1000), bad_fraction=float(np.mean(bad[1:])),
               outcome=outcome, onset=None if ev is None else ev['onset'], recovery=recovery(err, truth.visible, d),
               source_commit=s.get('source_commit'), checkpoint_sha256=s.get('checkpoint_sha256'))
    g = folder/'gate.jsonl'
    if g.is_file():
        rows = [json.loads(l) for l in g.read_text().splitlines()]
        row['g_mean'] = float(np.mean([x['g'] for x in rows])); row['ratio_mean'] = float(np.mean([x['residual_ratio'] for x in rows]))
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resolved-plan', type=Path, required=True)
    p.add_argument('--output', type=Path)
    p.add_argument('--baseline-arm', default='none', help='arm that the paired differences are taken against')
    a = p.parse_args()
    r = json.loads(a.resolved_plan.read_text())
    out = a.output or Path(r['output_root'])/'analysis'
    if out.exists():
        out = out.with_name(out.name + '-' + __import__('time').strftime('%Y%m%d-%H%M%S'))
    out.mkdir(parents=True)
    manifest = json.loads((Path(r['dataset'])/'dataset_manifest.json').read_text())['sequences']
    seqs = r['validation_sequences']
    truths = {s: Truth(r['dataset'], s) for s in seqs}
    # experiment runs: eval/<init>/<condition>/geometry-<arm>-s<seed>/<seq>; references from the plan
    runs, missing = {}, []
    roots = [(f'{init}/{cond.name}/{arm.name}', arm) for init_dir in (Path(r['output_root'])/'eval').glob('*') for init in [init_dir.name]
             for cond in init_dir.glob('*') for arm in cond.glob('geometry-*')]
    for ref_name, pattern in r.get('references', {}).items():
        for seed in r['seeds']:
            roots.append((f'reference/{ref_name}-s{seed}' if '{seed}' in pattern else f'reference/{ref_name}', Path(pattern.format(seed=seed))))
    for key, folder in dict(roots).items():
        if not all((folder/s/'summary.json').is_file() for s in seqs):
            missing.append(key); continue
        runs[key] = {s: run_row(folder/s, truths[s]) for s in seqs}
    groups = {'all': seqs}
    for k in ('scenario', 'object'):
        for v in sorted({manifest[s][k] for s in seqs}):
            groups[f'{k}={v}'] = [s for s in seqs if manifest[s][k] == v]
    def agg(rows, names, field):
        return float(np.mean([rows[s][field] for s in names]))
    table = {}
    for key, rows in runs.items():
        table[key] = {g: dict(mean_mm=agg(rows, n, 'mean_mm'), trans_mm=agg(rows, n, 'trans_mm'), rot_deg=agg(rows, n, 'rot_deg'),
                              adds_mm=agg(rows, n, 'adds_mm'), bad_fraction=agg(rows, n, 'bad_fraction'),
                              lost_final50=int(sum(rows[s]['lost_final50'] for s in n)), clips=len(n)) for g, n in groups.items()}
        table[key]['outcomes'] = {o: sum(rows[s]['outcome'] == o for s in seqs) for o in ('clean', 'recovered', 'spin', 'lost')}
        rec = [e for s in seqs for e in rows[s]['recovery']]
        table[key]['reappearance'] = {o: sum(e['outcome'] == o for e in rec) for o in ('recovered', 'not_recovered', 'insufficient_observation')}
        secs = [e['seconds'] for e in rec if e['outcome'] == 'recovered']
        table[key]['reappearance']['median_recovery_s'] = float(np.median(secs)) if secs else None
        if 'g_mean' in rows[seqs[0]]:
            table[key]['g_mean'] = {g: agg(rows, n, 'g_mean') for g, n in groups.items()}
    # paired frame-none / constant-none by seed and condition
    paired = defaultdict(dict)
    for key in runs:
        if key.startswith('reference'):
            continue
        init, cond, arm = key.split('/')
        if arm.startswith(f'geometry-{a.baseline_arm}-s'):
            continue
        seed = arm.rsplit('-s', 1)[1]
        base = f'{init}/{cond}/geometry-{a.baseline_arm}-s{seed}'
        if base not in runs:
            base = f'{init}/learned/geometry-{a.baseline_arm}-s{seed}'   # interventions compare to the clean baseline
        if base not in runs:
            continue
        d = {g: agg(runs[key], n, 'mean_mm')-agg(runs[base], n, 'mean_mm') for g, n in groups.items()}
        d['per_clip'] = {s: runs[key][s]['mean_mm']-runs[base][s]['mean_mm'] for s in seqs}
        d['baseline'] = base
        paired[f'{init}/{cond}/{arm.rsplit("-s", 1)[0]}'][seed] = d
    summary = {}
    for k, by_seed in paired.items():
        vals = {g: [by_seed[s][g] for s in sorted(by_seed)] for g in groups}
        summary[k] = {g: dict(mean=float(np.mean(v)), std=float(np.std(v, ddof=1)) if len(v) > 1 else None, per_seed=v) for g, v in vals.items()}
        summary[k]['seeds'] = sorted(by_seed)
    repeat = {}
    for key in runs:
        if '/repeat/' in key and key.replace('/repeat/', '/learned/') in runs:
            other = runs[key.replace('/repeat/', '/learned/')]
            diffs = [abs(runs[key][s]['mean_mm'] - other[s]['mean_mm']) for s in seqs]
            repeat[key] = dict(max_clip_abs_diff_mm=float(max(diffs)), identical_clips=int(sum(d == 0 for d in diffs)),
                               all_mean_diff_mm=float(np.mean([runs[key][s]['mean_mm'] for s in seqs]) - np.mean([other[s]['mean_mm'] for s in seqs])))
    (out/'results.json').write_text(json.dumps(dict(repeatability=repeat, groups={g: n for g, n in groups.items()}, runs=runs, table=table, paired=paired,
                                                    paired_summary=summary, missing=missing), indent=1))
    lines = ['# Frame gate: validation 16 tables', '', f'Evaluations read: {len(runs)}; incomplete or missing: {missing or "none"}', '']
    gnames = ['all'] + [g for g in groups if g.startswith('scenario=')]
    lines += ['## Surface error mm (clip macro)', '', '| run | ' + ' | '.join(gnames) + ' | lost>50mm | clean/rec/spin/lost | g mean |', '|---|' + '---:|'*(len(gnames)+3)]
    for key in sorted(table):
        t = table[key]; o = t['outcomes']
        lines.append(f'| {key} | ' + ' | '.join(f'{t[g]["mean_mm"]:.2f}' for g in gnames) + f' | {t["all"]["lost_final50"]}/16 | '
                     f'{o["clean"]}/{o["recovered"]}/{o["spin"]}/{o["lost"]} | ' + (f'{t["g_mean"]["all"]:.3f}' if 'g_mean' in t else '') + ' |')
    lines += ['', '## Paired difference vs none, same seed (mm; negative = better)', '', '| comparison | ' + ' | '.join(gnames) + ' | seeds |', '|---|' + '---:|'*(len(gnames)+1)]
    for k in sorted(summary):
        sm = summary[k]
        lines.append(f'| {k} | ' + ' | '.join(f'{sm[g]["mean"]:+.2f}' + (f' ±{sm[g]["std"]:.2f}' if sm[g]['std'] is not None else '') +
                                            ' [' + '/'.join(f'{v:+.1f}' for v in sm[g]['per_seed']) + ']' for g in gnames) + f' | {",".join(sm["seeds"])} |')
    lines += ['', '## Translation mm / rotation deg (no symmetry) / ADD-S mm (supplementary), all 16', '', '| run | trans | rot | ADD-S | bad-frame fraction | re-appearance rec/not/insufficient | median recovery s |', '|---|---:|---:|---:|---:|---|---:|']
    for key in sorted(table):
        t = table[key]['all']; ra = table[key]['reappearance']
        lines.append(f'| {key} | {t["trans_mm"]:.2f} | {t["rot_deg"]:.2f} | {t["adds_mm"]:.2f} | {t["bad_fraction"]:.3f} | '
                     f'{ra["recovered"]}/{ra["not_recovered"]}/{ra["insufficient_observation"]} | {ra["median_recovery_s"] if ra["median_recovery_s"] is not None else "-"} |')
    if repeat:
        lines += ['', '## Re-evaluation of the same checkpoint (repeat vs learned)', '', '| run | max clip diff mm | identical clips | all-mean diff mm |', '|---|---:|---:|---:|']
        lines += [f'| {k} | {v["max_clip_abs_diff_mm"]:.4f} | {v["identical_clips"]}/16 | {v["all_mean_diff_mm"]:+.4f} |' for k, v in sorted(repeat.items())]
    lines += ['', 'Clip counts: ' + ', '.join(f'{g} {len(n)}' for g, n in groups.items()), '']
    (out/'tables.md').write_text('\n'.join(lines))
    print('\n'.join(lines)); print('wrote', out)


if __name__ == '__main__':
    main()
