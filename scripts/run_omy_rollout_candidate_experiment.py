#!/usr/bin/env python3
"""Rollout-candidate training experiment runner (docs/OMY_ROLLOUT_CANDIDATE_TRAINING_PLAN.md).

  plan     resolve paths/hashes into <output_root>/resolved_plan.json
  bank     train-86 rollouts per producer (first-refinement inputs recorded) -> v2 caches -> checks -> stats -> freeze
  train    P (base candidates, anchor sampler) and M (50% target rollout mix) x seeds
  evaluate oracle val16 (two repeats), registered val16
  analyze  tables (baseline arm P)
  queue    everything above in order

Dry-run by default; --execute runs. One job at a time; status in <output_root>/status.json; a failed
job stops the queue with its log kept; completed jobs are skipped only under the same resolved plan.
Training refuses to start until the bank freeze file exists.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from run_omy_frame_gate_experiment import Status, run_jobs, sha, now  # noqa: E402
PY = sys.executable


def resolve(plan_file):
    p = json.loads(Path(plan_file).read_text())
    E = Path(p['dataset']); em = json.loads((E/'dataset_manifest.json').read_text())['sequences']
    pm = json.loads(Path(p['pilot_manifest']).read_text())['sequences']
    train = {s: str(E/m['path']) for s, m in em.items() if m['split'] == 'train'}
    train.update({s: str(Path(p['pilot_dataset'])/m['path']) for s, m in pm.items() if m['split'] == 'train'})
    val = sorted(s for s, m in em.items() if m['split'] == 'validation')
    if len(train) != 86 or len(val) != 16:
        raise ValueError((len(train), len(val)))
    commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no'], text=True).strip()
    if dirty:
        raise ValueError('commit the code before resolving the plan')
    r = dict(p, resolved_at=now(), code_commit=commit, train_sequences=train, validation_sequences=val,
             test='expansion test 16 withheld; never listed or opened',
             producer_sha256={k: sha(v) for k, v in p['producers'].items()},
             train_cache_manifest_sha256=sha(Path(p['train_cache'])/'manifest.json'),
             val_cache_manifest_sha256=sha(Path(p['val_cache'])/'manifest.json'),
             heads_sha256=sha(Path(p['train_cache'])/'heads.pt'),
             initial_pose_sha256={k: {s: sha(Path(v)/f'{s}.npy') for s in val} for k, v in p['initial_poses'].items()})
    r['plan_hash'] = hashlib.sha256(json.dumps({k: v for k, v in r.items() if k != 'resolved_at'}, sort_keys=True).encode()).hexdigest()[:16]
    return r


def out(r, *parts):
    return Path(r['output_root']).joinpath(*parts)


def jobs_bank(r):
    jobs = []
    init = out(r, 'bank', 'initial-oracle')
    code = ("import json,sys,numpy as np; sys.path.insert(0,'src'); from pathlib import Path; "
            "from robot_conditioned_pose.omy_sequence import open_sequence; t=json.load(open(sys.argv[1])); o=Path(sys.argv[2]); o.mkdir(parents=True); "
            "[np.save(o/f'{s}.npy', np.asarray(open_sequence(Path(p)).target(0), dtype=np.float64), allow_pickle=False) for s,p in t.items()]")
    tfile = out(r, 'train_sequences.json')
    jobs.append(dict(id='bank-initial-poses', kind='measure', cmd=[PY, '-c', code, str(tfile), str(init)], output=str(init), check=dict(file=str(init/'asymmetric_A_00.npy'))))
    for prod, ck in r['producers'].items():
        o = out(r, 'bank', 'rollouts', prod)
        cmds = [[PY, str(ROOT/'scripts/evaluate_robot_tracker.py'), path, '--initial-pose', str(init/f'{s}.npy'), '--initialization', 'oracle-first-frame',
                 '--method', 'learned', '--checkpoint', ck, '--output', str(o/s), '--iterations', str(r['evaluation']['iterations']), '--record-hypotheses']
                for s, path in sorted(r['train_sequences'].items())]
        jobs.append(dict(id=f'bank-rollout-{prod}', kind='eval', cmds=cmds, output=str(o), check=dict(sequences=sorted(r['train_sequences']))))
        cache = out(r, 'bank', 'cache', f'{prod}-rollout-train')
        jobs.append(dict(id=f'bank-cache-{prod}', kind='measure', output=str(cache), check=dict(file=str(cache/'manifest.json')),
                         cmd=[PY, str(ROOT/'scripts/prepare_robot_refiner.py'), *[r['train_sequences'][s] for s in sorted(r['train_sequences'])],
                              '--output', str(cache), '--stride', '5', '--seed', '0', '--hypothesis', 'rollout', '--rollout-dir', str(o), '--producer', prod]))
        chk = out(r, 'bank', f'check-{prod}.json')
        sample = r['bank_check_sequences']
        jobs.append(dict(id=f'bank-check-{prod}', kind='measure', output=str(chk), check=dict(file=str(chk)),
                         cmd=[PY, str(ROOT/'scripts/check_rollout_candidates.py'), '--sequences', *[r['train_sequences'][s] for s in sample],
                              '--rollout-dir', str(o), '--initial-poses', str(init), '--cache', str(cache), '--base-cache', r['train_cache'],
                              '--rerender', '4', '--output', str(chk)]))
    freeze = out(r, 'bank', 'bank_freeze.json')
    jobs.append(dict(id='bank-stats-freeze', kind='measure', output=str(freeze), check=dict(file=str(freeze)),
                     cmd=[PY, str(ROOT/'scripts/summarize_rollout_bank.py'), '--resolved-plan', str(out(r, 'resolved_plan.json')), '--output', str(freeze)]))
    return jobs


def banks(r):
    return [str(out(r, 'bank', 'cache', f'{p}-rollout-train')) for p in r['producers']]


def jobs_train(r):
    t, jobs = r['training'], []
    for arm in ('P', 'M'):
        for seed in r['seeds']:
            o = out(r, 'training', f'geometry-{arm}-s{seed}')
            cmd = [PY, str(ROOT/'scripts/train_robot_refiner.py'), '--train', r['train_cache'], '--val', r['val_cache'], '--mode', 'geometry',
                   '--fusion-gate', 'none', '--seed', str(seed), '--epochs', str(t['epochs']), '--batch-size', str(t['batch_size']),
                   '--warmup-epochs', str(t['warmup_epochs']), '--lr', str(t['lr']), '--head-lr', str(t['head_lr']), '--output', str(o)]
            if arm == 'P':
                cmd += ['--anchor-log']
            else:
                for b in banks(r):
                    cmd += ['--mix-bank', b]
                cmd += ['--mix-fraction', str(r['mix']['fraction']), '--mix-seed', str(r['mix']['seed_offset'] + seed)]
            jobs.append(dict(id=f'train-{arm}-s{seed}', kind='train', cmd=cmd, output=str(o),
                             check=dict(files=['best.pt', 'last.pt', 'metrics.jsonl', 'run.json'], epochs=t['epochs']), needs_freeze=True))
    return jobs


def jobs_eval(r):
    jobs = []
    for init, cond in (('oracle', 'learned'), ('oracle', 'repeat'), ('registered', 'learned')):
        for arm in ('P', 'M'):
            for seed in r['seeds']:
                ck = out(r, 'training', f'geometry-{arm}-s{seed}', 'best.pt')
                o = out(r, 'eval', init, cond, f'geometry-{arm}-s{seed}')
                cmds = [[PY, str(ROOT/'scripts/evaluate_robot_tracker.py'), str(Path(r['dataset'])/s), '--initial-pose',
                         str(Path(r['initial_poses'][init])/f'{s}.npy'), '--initialization', 'oracle-first-frame' if init == 'oracle' else 'external',
                         '--method', 'learned', '--checkpoint', str(ck), '--output', str(o/s), '--iterations', str(r['evaluation']['iterations']),
                         '--effector-link', 'link6'] for s in r['validation_sequences']]
                jobs.append(dict(id=f'eval-{init}-{cond}-{arm}-s{seed}', kind='eval', cmds=cmds, output=str(o), check=dict(sequences=r['validation_sequences'])))
    return jobs


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('stage', choices=['plan', 'bank', 'train', 'evaluate', 'analyze', 'queue'])
    p.add_argument('--plan', required=True)
    p.add_argument('--execute', action='store_true')
    p.add_argument('--retry-failed', action='store_true')
    a = p.parse_args()
    root = Path(json.loads(Path(a.plan).read_text())['output_root'])
    if a.stage == 'plan':
        r = resolve(a.plan)
        print(json.dumps({k: r[k] for k in ('plan_hash', 'code_commit', 'producer_sha256')}, indent=1))
        if a.execute:
            root.mkdir(parents=True, exist_ok=True)
            target = root/'resolved_plan.json'
            if target.exists():
                if json.loads(target.read_text())['plan_hash'] != r['plan_hash']:
                    raise SystemExit('a different resolved plan exists here; use a new output_root')
                print('resolved plan unchanged'); return
            with target.open('x') as f:
                json.dump(r, f, indent=1)
            (root/'train_sequences.json').write_text(json.dumps(r['train_sequences'], indent=1))
            print('wrote', target)
        return
    r = json.loads((root/'resolved_plan.json').read_text())
    status = Status(r)
    analyze = dict(id='analyze', kind='measure', output=str(out(r, 'analysis', 'results.json')), check=dict(file=str(out(r, 'analysis', 'results.json'))),
                   cmd=[PY, str(ROOT/'scripts/analyze_frame_gate.py'), '--resolved-plan', str(root/'resolved_plan.json'), '--baseline-arm', 'P',
                        '--output', str(out(r, 'analysis'))])
    groups = dict(bank=jobs_bank(r), train=jobs_train(r), evaluate=jobs_eval(r), analyze=[analyze])
    jobs = sum((groups[k] for k in ('bank', 'train', 'evaluate', 'analyze')), []) if a.stage == 'queue' else groups[a.stage]
    if any(j.get('needs_freeze') for j in jobs) and a.execute and not out(r, 'bank', 'bank_freeze.json').is_file() and a.stage == 'train':
        raise SystemExit('bank is not frozen yet (run the bank stage first)')
    ok = run_jobs(jobs, r, a.execute, status, a.retry_failed)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
