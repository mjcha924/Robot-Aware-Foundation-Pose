#!/usr/bin/env python3
"""Inference-only occlusion policy evaluation on existing point-encoder checkpoints.

Re-evaluates every trained checkpoint of omy_point_transformer_001 / _002_seeds on val16 with
--occlusion-policy variants. Training, checkpoints, initial poses and evaluation settings are
unchanged; baselines (policy none) are the existing rollouts. One job = one checkpoint x init x
variant over 16 clips. Jobs run in parallel workers (--workers); each job is skipped only when
all 16 summaries exist with the same policy metadata. Failed jobs are recorded and not retried.

Thresholds were fixed before the full run (hold threshold 0.2; attach: gripper >= 0.5 and
estimated object origin <= 0.35 m from link6, from the grasp geometry of the validation clips).
"""
import argparse
import json
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
ARMS = ('pointnet2', 'point_transformer_local')
VARIANTS = {
    'hold-attach-depth': ['--occlusion-policy', 'hold-attach', '--visibility-source', 'depth'],
    'hold-depth': ['--occlusion-policy', 'hold', '--visibility-source', 'depth'],
    'hold-attach-oracle': ['--occlusion-policy', 'hold-attach', '--visibility-source', 'oracle'],
}


def jobs(a):
    sources = [json.loads((Path(p)/'resolved_plan.json').read_text()) for p in a.source]
    out = []
    for variant in a.variants:
        for init in a.inits:
            for r in sources:
                for seed in r['seeds']:
                    for arm in ARMS:
                        run = f'geometry-{arm}-s{seed}'
                        ckpt = Path(r['output_root'])/'training'/run/'best.pt'
                        dest = Path(a.output)/'eval'/variant/init/'learned'/run
                        cmds = []
                        for s in r['validation_sequences']:
                            cmds.append([PY, str(ROOT/'scripts/evaluate_robot_tracker.py'), str(Path(r['dataset'])/s),
                                         '--initial-pose', str(Path(r['initial_poses'][init]['path'])/f'{s}.npy'),
                                         '--initialization', 'oracle-first-frame' if init == 'oracle' else 'external',
                                         '--method', 'learned', '--checkpoint', str(ckpt), '--output', str(dest/s),
                                         '--iterations', str(r['evaluation']['iterations']),
                                         '--evaluation-points', str(r['evaluation']['evaluation_points']),
                                         '--effector-link', 'link6', *VARIANTS[variant]])
                        out.append(dict(id=f'{variant}/{init}/{run}', dest=dest, cmds=cmds, seqs=r['validation_sequences']))
    return out


def done(job, variant):
    for s in job['seqs']:
        f = job['dest']/s/'summary.json'
        if not f.is_file():
            return False
        pol = json.loads(f.read_text()).get('occlusion_policy') or {}
        flags = VARIANTS[variant]
        if pol.get('policy') != flags[1] or pol.get('visibility_source') != flags[3]:
            raise SystemExit(f'{f}: existing output has different policy metadata')
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--source', action='append', required=True, help='output_root with resolved_plan.json and training/')
    p.add_argument('--output', required=True)
    p.add_argument('--variants', nargs='+', default=list(VARIANTS), choices=list(VARIANTS))
    p.add_argument('--inits', nargs='+', default=['oracle', 'registered'])
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--execute', action='store_true')
    a = p.parse_args()
    out = Path(a.output); (out/'logs').mkdir(parents=True, exist_ok=True)
    js = jobs(a)
    status_file = out/'status.json'
    status = json.loads(status_file.read_text()) if status_file.is_file() else dict(jobs={})
    commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no'], text=True).strip()
    if a.execute and dirty:
        raise SystemExit('tracked files are modified; commit before running')
    status.update(code_commit=commit, variants={k: VARIANTS[k] for k in a.variants}, sources=a.source)
    todo = [j for j in js if not done(j, j['id'].split('/')[0])]
    print(f'{len(js)} jobs, {len(js)-len(todo)} complete, {len(todo)} to run, workers {a.workers}')
    if not a.execute:
        for j in todo[:3]:
            print(j['id'], ' '.join(j['cmds'][0]))
        return

    lock = threading.Lock()

    def save():
        with lock:  # workers share one status file
            tmp = status_file.with_suffix('.tmp'); tmp.write_text(json.dumps(status, indent=1)); tmp.replace(status_file)

    def run(job):
        log = out/'logs'/(job['id'].replace('/', '__')+'.log')
        start = time.time()
        status['jobs'][job['id']] = dict(state='running', started=time.strftime('%Y-%m-%dT%H:%M:%S'), log=str(log)); save()
        code = 0
        with log.open('a') as f:
            for c in job['cmds']:
                dest = Path(c[c.index('--output')+1])
                if (dest/'summary.json').is_file():
                    continue
                if dest.exists():  # partial output of an interrupted clip: keep it aside, never overwrite
                    dest.rename(dest.with_name(dest.name+'.partial-'+time.strftime('%Y%m%d-%H%M%S')))
                code = subprocess.run(c, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
                if code:
                    break
        status['jobs'][job['id']] = dict(state='completed' if code == 0 else 'failed', exit_code=code,
                                         seconds=round(time.time()-start, 1), log=str(log)); save()
        print(job['id'], 'completed' if code == 0 else f'FAILED exit {code}', f'{time.time()-start:.0f}s', flush=True)
        return code

    with ThreadPoolExecutor(a.workers) as ex:
        codes = list(ex.map(run, todo))
    failed = sum(1 for c in codes if c)
    print(f'finished: {len(codes)-failed} completed, {failed} failed')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
