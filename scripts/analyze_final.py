#!/usr/bin/env python3
"""Final evaluation tables (docs/OMY_FINAL_EVAL_PLAN.md): test2 (FIRST and only use) + validation16 sanity.

Follows the plan's section 4 exactly: per clip, mean over the 3 seeds; paired differences over the 30 test2 clips;
paired bootstrap (10,000 resamples, seed 0), 95% CI; seed-pair signs. Verdict strings are the preregistered ones.
Rows come from analyze_frame_gate.run_row (same metrics as all earlier stages).
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'scripts'))
from analyze_frame_gate import Truth, run_row  # noqa: E402

O = ROOT/'outputs/omy_final_001'
VAL_DATASET = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001')
SEEDS = (42, 43, 44)
FAM = {'FP': ['foundationpose'], 'Cp': [f'Cp-s{s}' for s in SEEDS], 'E': [f'E-s{s}' for s in SEEDS],
       'Ecad': [f'Ecad-s{s}' for s in SEEDS]}
LABEL = {'FP': 'FoundationPose', 'Cp': "C′", 'E': 'E', 'Ecad': 'E-cad'}
OWN, SHARED, STATIC = 'imm-bias-sf-own', 'imm-bias-sf-shared', 'static'
METRICS = (('mean_mm', 'mm'), ('rot_deg', 'deg'))
# (name, init, (fam_a, pol_a), (fam_b, pol_b)): difference = a - b, negative = a better
COMPARISONS = [
    ('Q1 FP+filter − FP static', ('FP', OWN), ('FP', STATIC)),
    ('Q2 E+filter − FP+filter', ('E', OWN), ('FP', OWN)),
    ('Q3 E − E-cad (static)', ('E', STATIC), ('Ecad', STATIC)),
    ('Q3 E − E-cad (filter)', ('E', OWN), ('Ecad', OWN)),
    ('Q4 E − C′ (filter)', ('E', OWN), ('Cp', OWN)),
    ('Q4 E − C′ (static)', ('E', STATIC), ('Cp', STATIC)),
]


def coarse(scen):
    for c in ('grasp_transport', 'partial_occlusion', 'release_retreat', 'full_occlusion', 'relative_motion'):
        if scen.startswith(c):
            return c
    return scen


def failed(r):
    return r['mean_mm'] > 10 or r['final_mm'] > 50


def bootstrap(d, n=10000, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n, len(d)))
    m = d[idx].mean(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    test2 = [l.split() for l in (O/'test2.txt').read_text().splitlines() if l.strip()]
    seqs = {'test2': [t[0] for t in test2]}
    path = {t[0]: Path(t[1]) for t in test2}
    robot = {t[0]: t[2] for t in test2}
    scen = {t[0]: t[3] for t in test2}
    man = json.loads((VAL_DATASET/'dataset_manifest.json').read_text())['sequences']
    seqs['val16'] = sorted(s for s, m in man.items() if m['split'] == 'validation')
    for s in seqs['val16']:
        path[s] = VAL_DATASET/s; scen[s] = man[s]['scenario']; robot[s] = 'omy'
    truths = {s: Truth(path[s].parent, s) for v in seqs.values() for s in v}

    rows, missing = {}, []
    for f in sorted((O/'eval').glob('*/*/*/*/*/summary.json')):
        setname, init, pol, model, s = f.parent.relative_to(O/'eval').parts
        rows[(setname, init, pol, model, s)] = run_row(f.parent, truths[s])
    for j in (O/'jobs.txt').read_text().split():
        setname, pol, init, model = j.split(':')
        for s in seqs[setname]:
            if (setname, init, pol, model, s) not in rows:
                missing.append(f'{setname}/{init}/{pol}/{model}/{s}')
    (a.output/'rows.json').write_text(json.dumps({'/'.join(k): v for k, v in rows.items()}, indent=1))

    def have(setname, init, pol, fam):
        return all((setname, init, pol, m, seqs[setname][0]) in rows for m in FAM[fam])

    def clipmat(setname, init, pol, fam, key, sel=None):
        """array [n_seed, n_clip]"""
        sel = sel or seqs[setname]
        return np.array([[rows[(setname, init, pol, m, s)][key] for s in sel] for m in FAM[fam]])

    f2 = lambda v: f'{v:.2f}'
    out = ['# 최종 평가 결과: test2 (첫 사용, 유일한 사용) + validation16 확인', '',
           '계획: `docs/OMY_FINAL_EVAL_PLAN.md` (adfff88, 결과를 보기 전에 커밋). 분석: `scripts/analyze_final.py`.', '',
           f'누락된 평가: {len(missing)}.', '']
    summary = {'missing': missing, 'tables': {}, 'comparisons': {}}

    for setname in ('test2', 'val16'):
        inits = ('oracle', 'registered') if setname == 'test2' else ('oracle',)
        sc = sorted({coarse(scen[s]) for s in seqs[setname]})
        for init in inits:
            out += [f'## {setname} ({init}) — 전체 표', '',
                    '| 리파이너 | 정책 | 표면 mm (seed 평균) | seed별 | 회전 deg | ADD-S mm | 실패 clip (seed별) | ' + ' | '.join(sc) + ' |',
                    '|---|---|---:|---|---:|---:|---|' + '---:|'*len(sc)]
            for fam in FAM:
                for pol in (STATIC, OWN, SHARED):
                    if not have(setname, init, pol, fam):
                        continue
                    mm = clipmat(setname, init, pol, fam, 'mean_mm')
                    per_seed = mm.mean(1)
                    rot = clipmat(setname, init, pol, fam, 'rot_deg').mean()
                    adds = clipmat(setname, init, pol, fam, 'adds_mm').mean()
                    fails = [sum(failed(rows[(setname, init, pol, m, s)]) for s in seqs[setname]) for m in FAM[fam]]
                    per_sc = []
                    for c in sc:
                        sel = [s for s in seqs[setname] if coarse(scen[s]) == c]
                        per_sc.append(clipmat(setname, init, pol, fam, 'mean_mm', sel).mean())
                    out.append(f'| {LABEL[fam]} | {pol} | **{f2(mm.mean())}** | {"/".join(f2(x) for x in per_seed)} | {f2(rot)} | '
                               f'{f2(adds)} | {"/".join(map(str, fails))} | ' + ' | '.join(f2(x) for x in per_sc) + ' |')
                    summary['tables'][f'{setname}/{init}/{pol}/{fam}'] = dict(
                        mean_mm=float(mm.mean()), per_seed_mm=per_seed.tolist(), rot_deg=float(rot), adds_mm=float(adds),
                        fail_clips=fails, per_scenario_mm=dict(zip(sc, map(float, per_sc))))
            out.append('')

    # preregistered comparisons on test2
    for init in ('oracle', 'registered'):
        out += [f'## test2 ({init}) — 미리 정한 비교 (차이 = 앞 − 뒤, 음수면 앞이 더 좋음)', '',
                '| 비교 | 지표 | 평균 차이 | 95% CI | seed 쌍 부호 (−/전체) | 판정 |', '|---|---|---:|---|---|---|']
        for name, (fa, pa), (fb, pb) in COMPARISONS:
            for key, unit in METRICS:
                A = clipmat('test2', init, pa, fa, key); B = clipmat('test2', init, pb, fb, key)
                d = A.mean(0) - B.mean(0)
                lo, hi = bootstrap(d)
                # seed pairs: s42-s42 etc.; against FoundationPose (one run) each seed vs FP; FP vs FP = one pair
                pairs = A.mean(1)[:, None] - B.mean(1)[None, :] if len(A) != len(B) else A.mean(1) - B.mean(1)
                pairs = np.ravel(pairs)
                neg = int((pairs < 0).sum()); pos = int((pairs > 0).sum())
                if hi < 0 and neg == len(pairs):
                    verdict = '개선 확인'
                elif lo > 0 and pos == len(pairs):
                    verdict = '악화 확인'
                elif lo <= 0 <= hi:
                    verdict = '차이를 확인하지 못함'
                else:
                    verdict = 'CI는 0 밖, seed 부호 불일치 → 판정 보류'
                out.append(f'| {name} | {unit} | {d.mean():+.2f} | [{lo:+.2f}, {hi:+.2f}] | {neg}/{len(pairs)} | {verdict} |')
                summary['comparisons'][f'{init}/{name}/{key}'] = dict(mean=float(d.mean()), ci=[lo, hi], seed_pairs=pairs.tolist(),
                                                                       verdict=verdict, per_clip=d.tolist())
        out.append('')

    # per scenario / per robot / relative_motion subtypes (descriptive only)
    init = 'oracle'
    groups = {}
    for s in seqs['test2']:
        groups.setdefault(coarse(scen[s]), []).append(s)
    for s in seqs['test2']:
        if coarse(scen[s]) == 'relative_motion':
            groups.setdefault('  ' + scen[s], []).append(s)
    for r in ('omy', 'franka'):
        groups[f'robot={r}'] = [s for s in seqs['test2'] if robot[s] == r]
    cols = [('FP', STATIC), ('FP', OWN), ('Cp', STATIC), ('Cp', OWN), ('Ecad', STATIC), ('Ecad', OWN), ('E', STATIC), ('E', OWN)]
    out += ['## test2 (oracle) — 장면별·로봇별 (서술만, 판정 없음; 표면 mm / 회전 deg)', '',
            '| 묶음 | n | ' + ' | '.join(f'{LABEL[f]} {"filter" if p == OWN else "static"}' for f, p in cols) + ' |',
            '|---|---:|' + '---:|'*len(cols)]
    for g, sel in groups.items():
        cells = []
        for f, p_ in cols:
            cells.append(f'{clipmat("test2", init, p_, f, "mean_mm", sel).mean():.1f} / {clipmat("test2", init, p_, f, "rot_deg", sel).mean():.1f}')
        out.append(f'| {g} | {len(sel)} | ' + ' | '.join(cells) + ' |')
    out.append('')

    # per clip, oracle
    out += ['## test2 (oracle) — clip별 표면 mm (seed 평균)', '',
            '| clip | 장면 | ' + ' | '.join(f'{LABEL[f]} {"F" if p == OWN else "S"}' for f, p in cols) + ' |',
            '|---|---|' + '---:|'*len(cols)]
    for s in seqs['test2']:
        out.append(f'| {s} | {scen[s]} | ' + ' | '.join(f'{clipmat("test2", init, p_, f, "mean_mm", [s]).mean():.1f}' for f, p_ in cols) + ' |')
    out.append('')
    (a.output/'final_tables.md').write_text('\n'.join(out))
    (a.output/'summary.json').write_text(json.dumps(summary, indent=1))
    print('\n'.join(out))


if __name__ == '__main__':
    main()
