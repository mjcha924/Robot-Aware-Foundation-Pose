#!/usr/bin/env python3
"""Fusion / training-procedure ablation runner (docs/OMY_FUSION_ABLATION_PLAN.md).

Plan: configs/omy_fusion_ablation_001.json. Each arm = PointNet++ geometry, fusion_gate none, and
ONE change (train_robot_refiner.py flags). Reference = the existing pointnet2 checkpoints of
omy_point_transformer_001/_002_seeds (same code path; reproduced bit-identically for epoch 0 with
this code before the run). Every checkpoint is evaluated on val16 under each policy (static and the
TRAIN-calibrated hide-hold of feat/omy-hidden-policy) and each init. Reference static evaluations
are reused (symlinked); its hide-hold evaluations are new.

Training runs one at a time (parallel training was slower on this machine); evaluations run in
--workers parallel processes and start as soon as a checkpoint exists. A job is skipped when its
outputs are complete; partial outputs are renamed aside, never overwritten; failures are recorded and
not retried.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def load(plan_path):
    plan = json.loads(Path(plan_path).read_text())
    base = json.loads(Path(plan['base_plan']).read_text())
    return plan, base


def train_cmd(plan, base, arm, seed, out):
    t = base['training']
    return [PY, str(ROOT/'scripts/train_robot_refiner.py'), '--train', base['train_cache'], '--val', base['val_cache'],
            '--mode', 'geometry', '--fusion-gate', 'none', '--point-encoder', 'pointnet2', '--seed', str(seed),
            '--epochs', str(t['epochs']), '--batch-size', str(t['batch_size']), '--warmup-epochs', str(t['warmup_epochs']),
            '--lr', str(t['lr']), '--head-lr', str(t['head_lr']), '--output', str(out), *plan['arms'][arm]]


def eval_cmds(plan, base, ckpt, init, policy, dest):
    cmds = []
    for s in base['validation_sequences']:
        cmds.append([PY, str(ROOT/'scripts/evaluate_robot_tracker.py'), str(Path(base['dataset'])/s),
                     '--initial-pose', str(Path(base['initial_poses'][init]['path'])/f'{s}.npy'),
                     '--initialization', 'oracle-first-frame' if init == 'oracle' else 'external',
                     '--method', 'learned', '--checkpoint', str(ckpt), '--output', str(dest/s),
                     '--iterations', str(base['evaluation']['iterations']),
                     '--evaluation-points', str(base['evaluation']['evaluation_points']), '--effector-link', 'link6',
                     *[str(ROOT/x) if x.endswith('.json') else x for x in plan['policies'][policy]]])
    return cmds


def trained(folder, epochs):
    last = folder/'metrics.jsonl'
    return (folder/'best.pt').is_file() and last.is_file() and \
        json.loads(last.read_text().splitlines()[-1])['epoch'] == epochs - 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--plan', required=True)
    p.add_argument('--workers', type=int, default=3, help='parallel evaluation processes')
    p.add_argument('--threads', type=int, default=4, help='OMP/MKL threads per subprocess')
    p.add_argument('--execute', action='store_true')
    a = p.parse_args()
    plan, base = load(a.plan)
    out = Path(plan['output_root']); seeds, arms, inits, policies = plan['seeds'], list(plan['arms']), plan['inits'], list(plan['policies'])
    epochs = base['training']['epochs']
    commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no'], text=True).strip()
    if a.execute and dirty:
        raise SystemExit('tracked files are modified; commit before running')
    for x in plan['policies'].values():
        for v in x:
            if v.endswith('.json') and not (ROOT/v).is_file():
                raise SystemExit(f'missing policy file {v}')
    ref = {}
    for seed in seeds:
        ck = Path(plan['reference']['checkpoint'].format(seed=seed, root=plan['reference']['roots'][str(seed)]))
        # existing reference rollouts to reuse: {policy: template}; legacy plans give only static_eval
        templates = plan['reference']['evals'] if 'evals' in plan['reference'] else {'static': plan['reference']['static_eval']}
        # a template is one string, or {seed: string} when the reused rollouts live in different roots per seed
        st = {(pol, init): Path((tpl[str(seed)] if isinstance(tpl, dict) else tpl).format(seed=seed, init=init))
              for pol, tpl in templates.items() for init in inits}
        if not ck.is_file() or not all(all((d/s/'summary.json').is_file() for s in base['validation_sequences']) for d in st.values()):
            raise SystemExit(f'reference seed {seed} incomplete: {ck}')
        ref[seed] = (ck, st)
    train_jobs = [(arm, seed) for seed in seeds for arm in arms]  # seed-major: all arms get seed 42 first
    todo_train = [j for j in train_jobs if not trained(out/'training'/f'{j[0]}-s{j[1]}', epochs)]
    n_reused = len(plan['reference'].get('evals', {'static': 0}))
    n_eval = (len(arms)*len(seeds)*len(inits)*len(policies)) + len(seeds)*len(inits)*(len(policies)-n_reused)
    print(f'{len(train_jobs)} training jobs ({len(todo_train)} to run), {n_eval} evaluation jobs, workers {a.workers}, commit {commit[:8]}')
    if not a.execute:
        if arms:
            print(' '.join(train_cmd(plan, base, arms[0], seeds[0], out/'training'/'X')))
        print(' '.join(eval_cmds(plan, base, 'CKPT', inits[0], policies[-1], out/'eval'/'X')[0]))
        return

    out.mkdir(parents=True, exist_ok=True); (out/'logs').mkdir(exist_ok=True)
    (out/'resolved_plan.json').write_text(json.dumps(dict(plan=plan, base=base, code_commit=commit, reference_checkpoints={s: str(v[0]) for s, v in ref.items()}), indent=1))
    # reference static evaluations: link the existing rollouts (same checkpoints, same settings)
    for seed, (_, st) in ref.items():
        for (pol, init), target in st.items():
            link = out/'eval'/pol/init/'reference'/f's{seed}'
            if not link.exists():
                link.parent.mkdir(parents=True, exist_ok=True); link.symlink_to(target.resolve(), target_is_directory=True)
    status_file = out/'status.json'
    status = json.loads(status_file.read_text()) if status_file.is_file() else dict(jobs={})
    status.update(code_commit=commit, started=time.strftime('%Y-%m-%dT%H:%M:%S'))
    lock = threading.Lock()
    env = dict(os.environ, OMP_NUM_THREADS=str(a.threads), MKL_NUM_THREADS=str(a.threads))

    def save(key=None, **row):
        with lock:
            if key:
                status['jobs'][key] = row
            tmp = status_file.with_suffix('.tmp'); tmp.write_text(json.dumps(status, indent=1)); tmp.replace(status_file)

    def aside(path):
        path.rename(path.with_name(path.name + '.partial-' + time.strftime('%Y%m%d-%H%M%S')))

    def run_eval(key, ckpt, init, policy, dest):
        cmds = eval_cmds(plan, base, ckpt, init, policy, dest)
        if all((Path(c[c.index('--output')+1])/'summary.json').is_file() for c in cmds):
            return 0
        log = out/'logs'/(key.replace('/', '__')+'.log'); start = time.time()
        save(key, state='running', started=time.strftime('%Y-%m-%dT%H:%M:%S'), log=str(log))
        code = 0
        with log.open('a') as f:
            for c in cmds:
                d = Path(c[c.index('--output')+1])
                if (d/'summary.json').is_file():
                    continue
                if d.exists():
                    aside(d)
                code = subprocess.run(c, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env=env).returncode
                if code:
                    break
        save(key, state='completed' if code == 0 else 'failed', exit_code=code, seconds=round(time.time()-start, 1), log=str(log))
        print(key, 'completed' if code == 0 else f'FAILED exit {code}', f'{time.time()-start:.0f}s', flush=True)
        return code

    evals, eval_pool = [], ThreadPoolExecutor(a.workers)

    def submit_evals(name, seed, ckpt, skip_static=False):
        for policy in policies:
            if skip_static and policy == 'static':
                continue
            for init in inits:
                key = f'eval/{policy}/{init}/{name}/s{seed}'
                with lock:
                    evals.append(eval_pool.submit(run_eval, key, ckpt, init, policy, out/'eval'/policy/init/name/f's{seed}'))

    def run_train(arm, seed):
        folder = out/'training'/f'{arm}-s{seed}'; key = f'train/{arm}/s{seed}'
        if not trained(folder, epochs):
            if folder.exists():
                aside(folder)
            log = out/'logs'/(key.replace('/', '__')+'.log'); start = time.time()
            save(key, state='running', started=time.strftime('%Y-%m-%dT%H:%M:%S'), log=str(log))
            with log.open('a') as f:
                code = subprocess.run(train_cmd(plan, base, arm, seed, folder), cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env=env).returncode
            save(key, state='completed' if code == 0 else 'failed', exit_code=code, seconds=round(time.time()-start, 1), log=str(log))
            print(key, 'completed' if code == 0 else f'FAILED exit {code}', f'{time.time()-start:.0f}s', flush=True)
            if code:
                return code
        submit_evals(arm, seed, folder/'best.pt')
        return 0

    reused = {pol for (pol, _) in next(iter(ref.values()))[1]}
    for seed, (ck, _) in ref.items():
        for policy in policies:   # reference rollouts not reused are evaluated here
            if policy in reused:
                continue
            for init in inits:
                key = f'eval/{policy}/{init}/reference/s{seed}'
                with lock:
                    evals.append(eval_pool.submit(run_eval, key, ck, init, policy, out/'eval'/policy/init/'reference'/f's{seed}'))
    with ThreadPoolExecutor(1) as train_pool:
        train_codes = list(train_pool.map(lambda j: run_train(*j), train_jobs))
    while True:   # evaluations submitted by the last trainings
        with lock:
            pending = list(evals)
        wait(pending)
        with lock:
            if len(evals) == len(pending):
                break
    eval_pool.shutdown()
    codes = [f.result() for f in evals]
    failed_train, failed_eval = sum(1 for c in train_codes if c), sum(1 for c in codes if c)
    status['finished'] = time.strftime('%Y-%m-%dT%H:%M:%S'); save()
    print(f'finished: training {len(train_codes)-failed_train} ok / {failed_train} failed; evaluation {len(codes)-failed_eval} ok / {failed_eval} failed', flush=True)
    sys.exit(1 if failed_train or failed_eval else 0)


if __name__ == '__main__':
    main()
