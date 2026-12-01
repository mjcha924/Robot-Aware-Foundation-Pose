#!/usr/bin/env python3
"""Stage-2 tables (docs/OMY_HIDDEN_POLICY_PLAN.md): hide-hold / hide-carry vs static, same checkpoint and init.

Static = the existing evaluation of the same checkpoint and initial poses. Metrics and definitions are those of
analyze_frame_gate.py (clip-macro surface mm; rotation primary; ADD-S supplementary; lost_final50 and the
failure-analysis outcome kept separate). Also checks that every clip with no frame judged hidden is bit-identical to
static (otherwise exits non-zero), and reports how the runtime hidden flag compares with the GT visibility label.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row  # noqa: E402

DATASET = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001')
GATE = ROOT/'outputs/omy_frame_gate_002/eval'
ROLL = Path('/home/a09/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/eval')
FP = Path('/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_expansion_eval_5080_001')
FAMILIES = {'none': [f'geometry-none-s{s}' for s in (42, 43, 44)], 'P': [f'geometry-P-s{s}' for s in (42, 43, 44)],
            'M': [f'geometry-M-s{s}' for s in (42, 43, 44)], 'FoundationPose': ['foundationpose']}
POLICIES = ('hide-hold', 'hide-carry')
VISIBLE_SCEN = ('grasp_transport', 'partial_occlusion', 'relative_motion', 'release_retreat')


def static_dir(init, model):
    if model == 'foundationpose':
        return FP/('oracle' if init == 'oracle' else 'registered-r2')/'baselines/visual'
    if model.startswith('geometry-none'):
        return GATE/init/'learned'/model
    return ROLL/init/'learned'/model


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT/'outputs/omy_hidden_policy_001')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    man = json.loads((DATASET/'dataset_manifest.json').read_text())['sequences']
    val = sorted(s for s, m in man.items() if m['split'] == 'validation')
    scen = {s: man[s]['scenario'] for s in val}
    truths = {s: Truth(DATASET, s) for s in val}
    rows, missing, identity_fail, flag = {}, [], [], defaultdict(lambda: np.zeros(4, int))
    for init in ('oracle', 'registered'):
        for fam, models in FAMILIES.items():
            for model in models:
                for pol in ('static',) + POLICIES:
                    base = static_dir(init, model) if pol == 'static' else a.root/'eval'/init/pol/model
                    for s in val:
                        f = base/s
                        if not (f/'summary.json').is_file():
                            missing.append(str(f)); continue
                        r = run_row(f, truths[s])
                        if pol != 'static':
                            pr = [json.loads(l) for l in (f/'policy.jsonl').read_text().splitlines()]
                            hidden = [x['hidden'] for x in pr]
                            r.update(hidden_frames=int(sum(hidden)), attached_hold=int(sum(x['choice'] == 'attached-hold' for x in pr)))
                            vis = truths[s].visible
                            for x in pr:  # runtime flag vs GT label (visible/amodal < 0.1): tp fp fn tn
                                y = vis[x['frame_index']] < .1
                                flag[(init, pol)][[0, 1, 2, 3][(not x['hidden'])*2 + (not y)]] += 1
                            if not any(hidden):
                                sp = static_dir(init, model)/s/'poses.jsonl'
                                load = lambda q: np.array([json.loads(l)['T_camera_mesh'] for l in q.read_text().splitlines()])
                                if sp.is_file() and not np.array_equal(load(sp), load(f/'poses.jsonl')):  # exact values; text may differ in -0.0
                                    identity_fail.append(str(f))
                        rows[(init, model, pol, s)] = r
    out = ['# Stage 2: hidden policies, validation 16', '',
           f'Missing evaluations: {len(missing)}. Clips with no hidden frame that differ from static: {len(identity_fail)}.', '']

    def mean(init, model, pol, key='mean_mm', subset=None):
        v = [rows[(init, model, pol, s)][key] for s in val if (init, model, pol, s) in rows and (subset is None or scen[s] in subset)]
        return float(np.mean(v)) if v else float('nan')
    scen_names = sorted(set(scen.values()))
    result = dict(missing=missing, identity_fail=identity_fail, runs={}, criteria={}, hidden_flag={})
    for init in ('oracle', 'registered'):
        out += [f'## {init} init: clip-macro surface error mm', '',
                '| model | policy | all | ' + ' | '.join(scen_names) + ' | rot deg | trans mm | ADD-S mm | lost_final50 | clean/rec/spin/lost | hidden frames | attached-hold frames |',
                '|---|---|' + '---:|'*(len(scen_names)+5) + '---|---:|---:|']
        for fam, models in FAMILIES.items():
            for model in models:
                for pol in ('static',) + POLICIES:
                    rs = [rows.get((init, model, pol, s)) for s in val]
                    if any(r is None for r in rs):
                        out.append(f'| {model} | {pol} | incomplete |'); continue
                    oc = [sum(r['outcome'] == k for r in rs) for k in ('clean', 'recovered', 'spin', 'lost')]
                    cells = [f'{mean(init, model, pol, subset=(c,)):.2f}' for c in scen_names]
                    hf = sum(r.get('hidden_frames', 0) for r in rs); ah = sum(r.get('attached_hold', 0) for r in rs)
                    out.append(f'| {model} | {pol} | {mean(init, model, pol):.2f} | ' + ' | '.join(cells) +
                               f" | {mean(init, model, pol, 'rot_deg'):.2f} | {mean(init, model, pol, 'trans_mm'):.2f} | {mean(init, model, pol, 'adds_mm'):.2f}"
                               f" | {sum(r['lost_final50'] for r in rs)}/16 | {'/'.join(map(str, oc))} | {hf if pol != 'static' else ''} | {ah if pol != 'static' else ''} |")
                    result['runs'][f'{init}/{pol}/{model}'] = {s: rows[(init, model, pol, s)] for s in val}
        out += ['', f'### {init}: paired policy − static (mm; negative = better) and success criteria', '',
                '| family | policy | all [per seed] | full_occlusion [per seed] | worst visible-scenario change | rot deg [per seed] | criterion 1 (full_occl better, all seeds) | criterion 2 (no visible scenario worse > 0.5 mm) |',
                '|---|---|---|---|---:|---|---|---|']
        for fam, models in FAMILIES.items():
            for pol in POLICIES:
                if any((init, m, q, s) not in rows for m in models for q in ('static', pol) for s in val):
                    out.append(f'| {fam} | {pol} | incomplete |'); continue
                d_all = [mean(init, m, pol)-mean(init, m, 'static') for m in models]
                d_full = [mean(init, m, pol, subset=('full_occlusion',))-mean(init, m, 'static', subset=('full_occlusion',)) for m in models]
                d_rot = [mean(init, m, pol, 'rot_deg')-mean(init, m, 'static', 'rot_deg') for m in models]
                worst = max(mean(init, m, pol, subset=(c,))-mean(init, m, 'static', subset=(c,)) for m in models for c in VISIBLE_SCEN)
                c1, c2 = all(x < 0 for x in d_full), worst <= .5
                fmt = lambda v: f"{np.mean(v):+.2f} [{'/'.join(f'{x:+.2f}' for x in v)}]"
                out.append(f'| {fam} | {pol} | {fmt(d_all)} | {fmt(d_full)} | {worst:+.2f} | {fmt(d_rot)} | {"yes" if c1 else "no"} | {"yes" if c2 else "no"} |')
                result['criteria'][f'{init}/{fam}/{pol}'] = dict(all=d_all, full_occlusion=d_full, rot=d_rot, worst_visible=worst, c1=c1, c2=c2)
        out.append('')
    out += ['## Runtime hidden flag vs GT label (visible/amodal < 0.1), all frames of all runs', '',
            '| init | policy | flagged & hidden | flagged & visible | missed hidden | visible & not flagged |', '|---|---|---:|---:|---:|---:|']
    for (init, pol), c in sorted(flag.items()):
        out.append(f'| {init} | {pol} | {c[0]} | {c[1]} | {c[2]} | {c[3]} |')
        result['hidden_flag'][f'{init}/{pol}'] = c.tolist()
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output/'tables.md').write_text('\n'.join(out)+'\n')
    (a.output/'results.json').write_text(json.dumps(result, indent=1, default=float))
    print('\n'.join(out))
    if identity_fail:
        raise SystemExit('clips without hidden frames differ from static: ' + ', '.join(identity_fail))


if __name__ == '__main__':
    main()
