#!/usr/bin/env python3
"""Frame-gate experiment runner (docs/OMY_FRAME_GATE_HANDOFF.md, docs/OMY_GATE_OVERNIGHT_PLAN.md).

  plan      resolve paths/hashes/settings from a plan file into <output_root>/resolved_plan.json
  train     smoke (--smoke) or the main training queue
  evaluate  rollout evaluations, in queue order
  analyze   tables from completed evaluations
  queue     train + evaluate + analyze in the plan's priority order (overnight)

Dry-run is the default; --execute runs. Jobs run one at a time. Every job has a state in
<output_root>/status.json (pending/running/completed/failed) with its command, log, exit code
and an output check. A job is skipped only when it is completed under the same resolved plan
hash and its outputs verify. Failed jobs are not retried automatically; their logs are kept.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%S%z')


# ---------------------------------------------------------------- plan
def resolve(plan_file):
    p = json.loads(Path(plan_file).read_text())
    out = Path(p['output_root'])
    dataset = Path(p['dataset']); manifest = json.loads((dataset/'dataset_manifest.json').read_text())['sequences']
    val = sorted(s for s, m in manifest.items() if m['split'] == 'validation')
    if len(val) != 16:
        raise ValueError(f'expected 16 validation sequences, got {len(val)}')
    if any(manifest[s]['split'] == 'test' for s in val):
        raise ValueError('test sequence in evaluation list')
    for k in ('train_cache', 'val_cache'):
        m = json.loads((Path(p[k])/'manifest.json').read_text())
        if k == 'val_cache' and set(m['splits']) != {'validation'}:
            raise ValueError('validation cache is not validation-only')
    train_m = json.loads((Path(p['train_cache'])/'manifest.json').read_text())
    val_m = json.loads((Path(p['val_cache'])/'manifest.json').read_text())
    if set(train_m['parent_groups']) & set(val_m['parent_groups']):
        raise ValueError('train/validation parent overlap')
    inits = {}
    for name, folder in p['initial_poses'].items():
        inits[name] = dict(path=folder, sha256={s: sha(Path(folder)/f'{s}.npy') for s in val})
    # reference: the existing retrained geometry runs (baseline-reuse audit only)
    reference = {}
    for seed in p['seeds']:
        run = Path(p['reference_geometry'].format(seed=seed))
        rj = json.loads((run/'run.json').read_text())
        reference[str(seed)] = dict(path=str(run), best_sha256=sha(run/'best.pt'),
                                    settings={k: rj.get(k) for k in ('train', 'val', 'mode', 'epochs', 'warmup_epochs', 'batch_size', 'lr', 'head_lr', 'seed')},
                                    source_commit=rj.get('source_commit'))
    commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no'], text=True).strip()
    resolved = dict(plan_source=str(plan_file), resolved_at=now(), code_commit=commit, code_dirty=bool(dirty),
                    validation_sequences=val, test='expansion test 16 withheld; never listed or opened',
                    train_cache_manifest_sha256=sha(Path(p['train_cache'])/'manifest.json'),
                    val_cache_manifest_sha256=sha(Path(p['val_cache'])/'manifest.json'),
                    heads_sha256=sha(Path(p['train_cache'])/'heads.pt'), train_samples=len(train_m['samples']),
                    val_samples=len(val_m['samples']), dataset_manifest_sha256=sha(dataset/'dataset_manifest.json'),
                    pretrained_weight_sha256=train_m['weight_sha256'],
                    reference_geometry_runs=reference, **dict(p, initial_poses=inits))
    if dirty:
        raise ValueError('tracked files are modified; commit the implementation before resolving the plan')
    resolved['plan_hash'] = hashlib.sha256(json.dumps({k: v for k, v in resolved.items() if k not in ('resolved_at',)}, sort_keys=True).encode()).hexdigest()[:16]
    return resolved, out


def load_resolved(plan_file):
    p = json.loads(Path(plan_file).read_text())
    path = Path(p['output_root'])/'resolved_plan.json'
    if not path.is_file():
        raise SystemExit(f'run "plan --execute" first: {path} missing')
    return json.loads(path.read_text())


# ---------------------------------------------------------------- jobs
def ckpt_dir(r, arm, seed):
    return Path(r['output_root'])/'training'/f'geometry-{arm}-s{seed}'


def train_job(r, arm, seed, smoke=False):
    t = r['training']
    out = Path(r['output_root'])/('smoke/training' if smoke else 'training')/f'geometry-{arm}-s{seed}'
    train, val = (Path(r['output_root'])/'smoke/cache/train', Path(r['output_root'])/'smoke/cache/val') if smoke else (r['train_cache'], r['val_cache'])
    cmd = [PY, ROOT/'scripts/train_robot_refiner.py', '--train', train, '--val', val, '--mode', 'geometry', '--fusion-gate', arm,
           '--seed', seed, '--epochs', 2 if smoke else t['epochs'], '--batch-size', t['batch_size'], '--warmup-epochs', t['warmup_epochs'],
           '--lr', t['lr'], '--head-lr', t['head_lr'], '--output', out]
    return dict(id=f'{"smoke-" if smoke else ""}train-{arm}-s{seed}', kind='train', cmd=[str(c) for c in cmd], output=str(out),
                check=dict(files=['best.pt', 'last.pt', 'metrics.jsonl', 'run.json'], epochs=2 if smoke else t['epochs']))


def eval_job(r, arm, seed, init, override=None, perturbation=None, sequences=None, smoke=False, tag=None):
    ckpt = (Path(r['output_root'])/'smoke'/'training'/f'geometry-{arm}-s{seed}' if smoke else ckpt_dir(r, arm, seed))/'best.pt'
    name = tag or (f'g{override}' if override is not None else (perturbation or 'learned'))
    out = Path(r['output_root'])/('smoke/eval' if smoke else 'eval')/init/name/f'geometry-{arm}-s{seed}'
    seqs = sequences or r['validation_sequences']
    cmds = []
    for s in seqs:
        c = [PY, ROOT/'scripts/evaluate_robot_tracker.py', Path(r['dataset'])/s, '--initial-pose', Path(r['initial_poses'][init]['path'])/f'{s}.npy',
             '--initialization', 'oracle-first-frame' if init == 'oracle' else 'external', '--method', 'learned', '--checkpoint', ckpt,
             '--output', out/s, '--iterations', r['evaluation']['iterations'], '--effector-link', 'link6']
        if override is not None:
            c += ['--gate-override', override]
        if perturbation:
            c += ['--robot-perturbation', perturbation]
            if perturbation == 'swap-sequence':
                vs = r['validation_sequences']
                c += ['--robot-donor', Path(r['dataset'])/vs[(vs.index(s)+1) % len(vs)]]
        cmds.append([str(x) for x in c])
    return dict(id=f'{"smoke-" if smoke else ""}eval-{init}-{name}-{arm}-s{seed}', kind='eval', cmds=cmds, output=str(out),
                check=dict(sequences=seqs), needs=str(ckpt))


def gate_mean_job(r, seed):
    out = Path(r['output_root'])/'gate_train_mean'/f'geometry-frame-s{seed}.json'
    cmd = [PY, ROOT/'scripts/measure_gate_mean.py', '--checkpoint', ckpt_dir(r, 'frame', seed)/'best.pt', '--cache', r['train_cache'], '--output', out]
    return dict(id=f'gate-train-mean-s{seed}', kind='measure', cmd=[str(c) for c in cmd], output=str(out), check=dict(file=str(out)))


def queue(r):
    seeds, jobs = r['seeds'], []
    # priority order from OMY_GATE_OVERNIGHT_PLAN.md section 3
    jobs += [train_job(r, 'none', s) for s in seeds]
    jobs += [train_job(r, 'frame', s) for s in seeds]
    jobs += [eval_job(r, a, s, 'oracle') for a in ('none', 'frame') for s in seeds]
    jobs += [train_job(r, 'constant', s) for s in seeds]
    jobs += [eval_job(r, 'constant', s, 'oracle') for s in seeds]
    jobs += [gate_mean_job(r, s) for s in seeds]
    for s in seeds:
        jobs += [eval_job(r, 'frame', s, 'oracle', override=0.5), eval_job(r, 'frame', s, 'oracle', tag='gtrainmean', override='TRAIN_MEAN'),
                 eval_job(r, 'frame', s, 'oracle', override=0.0)]
    jobs += [eval_job(r, a, s, 'registered') for a in ('none', 'frame', 'constant') for s in seeds]
    for spec in r['evaluation']['robustness']:
        jobs += [eval_job(r, a, s, 'oracle', perturbation=spec) for a in ('none', 'frame') for s in seeds]
    return jobs


def smoke_jobs(r):
    seqs = r['smoke']['sequences']
    return [train_job(r, a, 42, smoke=True) for a in ('none', 'frame', 'constant')] + \
           [eval_job(r, a, 42, 'oracle', sequences=seqs, smoke=True) for a in ('none', 'frame', 'constant')] + \
           [eval_job(r, 'frame', 42, 'oracle', override=0.0, sequences=seqs, smoke=True)]


# ---------------------------------------------------------------- execution
class Status:
    def __init__(self, r):
        self.path = Path(r['output_root'])/'status.json'
        self.plan_hash = r['plan_hash']
        self.data = json.loads(self.path.read_text()) if self.path.exists() else dict(plan_hash=self.plan_hash, jobs={})
        if self.data['plan_hash'] != self.plan_hash:
            raise SystemExit('status.json belongs to another resolved plan; use a new output_root')

    def set(self, job, state, **kw):
        row = self.data['jobs'].setdefault(job['id'], {})
        row.update(state=state, updated=now(), output=job['output'], **kw)
        self.data['updated'] = now()
        tmp = self.path.with_suffix('.tmp'); tmp.write_text(json.dumps(self.data, indent=1)); tmp.replace(self.path)

    def state(self, job):
        return self.data['jobs'].get(job['id'], {}).get('state', 'pending')


def verify(job):
    out = Path(job['output'])
    if job['kind'] == 'train':
        if not all((out/f).is_file() for f in job['check']['files']):
            return 'missing checkpoint/metrics files'
        n = len((out/'metrics.jsonl').read_text().splitlines())
        return None if n == job['check']['epochs'] else f'metrics has {n} epochs, expected {job["check"]["epochs"]}'
    if job['kind'] == 'eval':
        missing = [s for s in job['check']['sequences'] if not (out/s/'summary.json').is_file()]
        return f'{len(missing)} sequences without summary.json' if missing else None
    return None if Path(job['check']['file']).is_file() else 'missing output file'


def resolve_override(job, r):
    """TRAIN_MEAN placeholders are filled from the measured train-cache mean g of that checkpoint."""
    for c in job.get('cmds', []):
        if 'TRAIN_MEAN' in c:
            seed = job['id'].rsplit('-s', 1)[1]
            g = json.loads((Path(r['output_root'])/'gate_train_mean'/f'geometry-frame-s{seed}.json').read_text())['g_mean']
            c[c.index('TRAIN_MEAN')] = repr(g)
    return job


def run_jobs(jobs, r, execute, status, retry=False):
    logs = Path(r['output_root'])/'logs'; logs.mkdir(parents=True, exist_ok=True)
    for job in jobs:
        st = status.state(job)
        if st == 'completed' and verify(job) is None:
            print(f'SKIP completed {job["id"]}', flush=True); continue
        if st == 'failed':
            if not retry:
                print(f'STOP {job["id"]} failed earlier; see its log. Not retried automatically (use --retry-failed after fixing the cause).', flush=True)
                return False
            if execute:
                old = status.data['jobs'][job['id']]
                status.data.setdefault('history', []).append(dict(old, id=job['id']))
                out = Path(job['output'])
                if out.exists() and job['kind'] != 'eval':
                    out.rename(out.with_name(out.name + f'.failed-{int(time.time())}'))  # kept, never deleted
                elif job['kind'] == 'eval':
                    for c in job['cmds']:
                        d = Path(c[c.index('--output')+1])
                        if d.exists() and not (d/'summary.json').is_file():
                            d.rename(d.with_name(d.name + f'.failed-{int(time.time())}'))
        if not execute:
            print(f'PLAN {job["id"]}:', ' '.join(job['cmd']) if 'cmd' in job else f'{len(job["cmds"])} sequences, e.g. ' + ' '.join(job['cmds'][0]), flush=True)
            continue
        if Path(job['output']).exists() and job['kind'] != 'eval':
            status.set(job, 'failed', error='output exists but job not completed; refusing to overwrite')
            print(f'FAIL {job["id"]}: output exists, not overwriting', flush=True); return False
        resolve_override(job, r)
        log = logs/f'{job["id"]}.log'
        if log.exists():
            log.rename(log.with_suffix(f'.log.prev-{int(time.time())}'))
        status.set(job, 'running', started=now(), log=str(log))
        start = time.monotonic(); code = 0
        with log.open('x') as f:
            for c in ([job['cmd']] if 'cmd' in job else job['cmds']):
                if job['kind'] == 'eval' and (Path(c[c.index('--output')+1])/'summary.json').is_file():
                    continue  # this sequence finished earlier (eval jobs resume per sequence)
                if job['kind'] == 'eval' and Path(c[c.index('--output')+1]).exists():
                    code = 3; f.write(f'partial output without summary: {c[c.index("--output")+1]}\n'); break
                f.write('$ ' + ' '.join(c) + '\n'); f.flush()
                code = subprocess.run(c, stdout=f, stderr=subprocess.STDOUT, cwd=ROOT).returncode
                if code:
                    break
        problem = verify(job) if code == 0 else f'exit code {code}'
        if problem:
            status.set(job, 'failed', exit_code=code, error=problem, seconds=round(time.monotonic()-start, 1))
            print(f'FAIL {job["id"]}: {problem} (log {log})', flush=True); return False
        status.set(job, 'completed', exit_code=0, seconds=round(time.monotonic()-start, 1), finished=now())
        print(f'DONE {job["id"]} {time.monotonic()-start:.0f}s', flush=True)
    return True


def make_smoke_cache(r):
    root = Path(r['output_root'])/'smoke/cache'
    if root.exists():
        return
    for split, src, n in (('train', r['train_cache'], r['smoke']['train_samples']), ('val', r['val_cache'], r['smoke']['val_samples'])):
        m = json.loads((Path(src)/'manifest.json').read_text())
        step = max(1, len(m['samples'])//n)
        keep = list(range(0, len(m['samples']), step))[:n]
        (root/split).mkdir(parents=True)
        for i in keep:
            shutil.copy2(Path(src)/m['samples'][i], root/split/m['samples'][i])
        shutil.copy2(Path(src)/'heads.pt', root/split/'heads.pt')
        sub = dict(m, samples=[m['samples'][i] for i in keep], sample_records=[m['sample_records'][i] for i in keep],
                   smoke_subset_of=str(src), smoke_indices=keep)
        (root/split/'manifest.json').write_text(json.dumps(sub))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('stage', choices=['plan', 'train', 'evaluate', 'analyze', 'queue'])
    p.add_argument('--plan', required=True)
    p.add_argument('--smoke', action='store_true')
    p.add_argument('--execute', action='store_true')
    p.add_argument('--retry-failed', action='store_true', help='after fixing a cause: move failed partial outputs aside (renamed, kept) and rerun')
    a = p.parse_args()
    if a.stage == 'plan':
        r, out = resolve(a.plan)
        print(json.dumps({k: r[k] for k in ('plan_hash', 'code_commit', 'train_samples', 'val_samples', 'validation_sequences')}, indent=1))
        if a.execute:
            out.mkdir(parents=True, exist_ok=True)
            target = out/'resolved_plan.json'
            if target.exists():
                old = json.loads(target.read_text())
                if old['plan_hash'] != r['plan_hash']:
                    raise SystemExit('a different resolved plan exists here; use a new output_root (no overwrite)')
                print('resolved plan unchanged'); return
            with target.open('x') as f:
                json.dump(r, f, indent=1)
            print('wrote', target)
        return
    r = load_resolved(a.plan)
    status = Status(r)
    if a.stage == 'analyze':
        cmd = [PY, str(ROOT/'scripts/analyze_frame_gate.py'), '--resolved-plan', str(Path(r['output_root'])/'resolved_plan.json')]
        print(' '.join(cmd));
        if a.execute:
            sys.exit(subprocess.run(cmd, cwd=ROOT).returncode)
        return
    if a.smoke:
        if a.execute:
            make_smoke_cache(r)
        jobs = smoke_jobs(r) if a.stage in ('train', 'queue') else []
    else:
        allj = queue(r)
        jobs = [j for j in allj if a.stage == 'queue' or (a.stage == 'train') == (j['kind'] == 'train')]
    ok = run_jobs(jobs, r, a.execute, status, a.retry_failed)
    if ok and a.stage == 'queue' and a.execute and not a.smoke:
        cmd = [PY, str(ROOT/'scripts/analyze_frame_gate.py'), '--resolved-plan', str(Path(r['output_root'])/'resolved_plan.json')]
        subprocess.run(cmd, cwd=ROOT)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
