#!/usr/bin/env python3
"""Point-encoder comparison runner (docs/OMY_POINT_TRANSFORMER_DESIGN.md, _RUNBOOK.md).

Arms: pointnet2 (legacy) vs point_transformer_local, geometry mode, fusion_gate=none,
same cache / seeds / budget / evaluation. Stages:

  inventory  write <relative path, bytes, sha256> for every file under --root (stdlib only;
             also usable on the source machine: python3 run_omy_encoder_experiment.py inventory ...)
  verify     check a destination root against an inventory or a `sha256sum` file
  env-check  CUDA forward/backward, imports, pip check, versions -> <output_root>/environment/
  plan       resolve paths/hashes/settings into <output_root>/resolved_plan.json (clean tree only)
  repeat     evaluate the reference baseline checkpoint twice on the same clips (repeatability)
  smoke      tiny-cache 2-epoch training + overfit diagnostic + real rollout for both arms
  train      main training (6 runs)
  evaluate   oracle (primary) and registered (auxiliary) val16 rollouts
  analyze    tables (scripts/analyze_encoder_experiment.py)
  queue      repeat + smoke + train + evaluate + analyze, in order

Dry-run is the default; --execute runs. Jobs run one at a time. Each job has a state in
<output_root>/status.json (pending/running/completed/failed) with command, log, exit code,
seconds and plan hash. A job is skipped only when completed under the same plan hash and
its outputs verify. Failed jobs stop the queue and are not retried automatically.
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
ARMS = ('pointnet2', 'point_transformer_local')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%S%z')


# ---------------------------------------------------------------- inventory / verify
def iter_files(root, exclude=()):
    root = Path(root)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        for name in sorted(filenames) + sorted(d for d in dirnames if (Path(dirpath)/d).is_symlink()):
            path = Path(dirpath)/name
            rel = path.relative_to(root).as_posix()
            if any(part in exclude for part in Path(rel).parts):
                continue
            yield rel, path


def inventory(root, output, exclude=()):
    """TSV: relative_path, bytes, sha256. Symlinks are resolved and must stay inside root."""
    root = Path(root).resolve()
    rows, n, total = [], 0, 0
    for rel, path in iter_files(root, exclude):
        if path.is_symlink():
            target = path.resolve()
            if root not in target.parents and target != root:
                raise SystemExit(f'symlink leaves the root, resolve it explicitly: {rel} -> {target}')
            if target.is_dir():
                continue  # its files are inventoried under their real path
        size = path.stat().st_size
        rows.append(f'{rel}\t{size}\t{sha(path)}')
        n += 1; total += size
    Path(output).write_text('# relative_path\tbytes\tsha256\troot=' + str(root) + '\n' + '\n'.join(rows) + '\n')
    print(f'{n} files, {total/2**30:.2f} GiB -> {output}')


def read_manifest(path):
    """Inventory TSV or `sha256sum` output -> {relative path: (size or None, sha256)}."""
    out = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        if '\t' in line:
            rel, size, digest = line.split('\t')
            out[rel] = (int(size), digest)
        else:
            digest, rel = line.split(maxsplit=1)
            out[rel.lstrip('*').removeprefix('./')] = (None, digest)
    return out


def verify(root, manifest, prefix='', exclude_prefixes=()):
    root = Path(root)
    expected = read_manifest(manifest)
    problems, checked = [], 0
    for rel, (size, digest) in expected.items():
        if any(rel.startswith(p) for p in exclude_prefixes):
            continue
        local = root/(rel[len(prefix):] if prefix and rel.startswith(prefix) else rel)
        if not local.is_file():
            problems.append(f'missing {rel}'); continue
        if size is not None and local.stat().st_size != size:
            problems.append(f'size {rel}: {local.stat().st_size} != {size}'); continue
        if sha(local) != digest:
            problems.append(f'sha256 {rel}')
        checked += 1
    print(f'verified {checked}/{len(expected)} entries of {manifest}; problems: {len(problems)}')
    for p in problems[:50]:
        print('  ', p)
    return not problems


# ---------------------------------------------------------------- environment
ENV_CHECK = r'''
import importlib, json, platform, sys, torch
r = dict(python=sys.version, platform=platform.platform(), torch=torch.__version__, torch_cuda=torch.version.cuda,
         cudnn=torch.backends.cudnn.version(), cuda_available=torch.cuda.is_available())
assert torch.cuda.is_available()
r['gpu'] = torch.cuda.get_device_name(0); r['capability'] = torch.cuda.get_device_capability(0)
x = torch.randn(32, 32, device='cuda', requires_grad=True); x.square().mean().backward()
r['cuda_backward'] = bool(torch.isfinite(x.grad).all())
for m in ('numpy', 'scipy', 'trimesh', 'cv2', 'kornia', 'nvdiffrast.torch', 'pytorch3d', 'warp', 'open3d', 'omegaconf', 'tensorboard'):
    mod = importlib.import_module(m)
    r['import_' + m] = getattr(mod, '__version__', 'ok')
sys.path.insert(0, 'third_party/FoundationPose/mycpp/build')
import mycpp
r['import_mycpp'] = mycpp.__file__
import nvdiffrast.torch as dr
ctx = dr.RasterizeCudaContext()
pos = torch.tensor([[[-.5, -.5, 0, 1], [.5, -.5, 0, 1], [0, .5, 0, 1]]], device='cuda')
rast, _ = dr.rasterize(ctx, pos, torch.tensor([[0, 1, 2]], dtype=torch.int32, device='cuda'), (64, 64))
r['nvdiffrast_rasterize_covered_pixels'] = int((rast[..., 3] > 0).sum())
assert r['nvdiffrast_rasterize_covered_pixels'] > 0
print(json.dumps(r, indent=1))
'''


def env_check(out_root):
    out = Path(out_root)/'environment'; out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    ok = True
    for name, cmd in (('check', [PY, '-c', ENV_CHECK]), ('pip_check', [PY, '-m', 'pip', 'check']),
                      ('pip_freeze', [PY, '-m', 'pip', 'freeze', '--all']),
                      ('conda_list', [str(Path(PY).parents[1].parent.parent/'miniforge3/bin/conda'), 'list', '-p', str(Path(PY).parents[1])]),
                      ('nvidia_smi', ['nvidia-smi', '--query-gpu=name,driver_version,memory.total', '--format=csv']),
                      ('nvcc', [str(Path(PY).parent/'nvcc'), '--version']),
                      ('submodule', ['git', '-C', str(ROOT), 'submodule', 'status', '--recursive'])):
        try:
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            text, code = p.stdout + p.stderr, p.returncode
        except FileNotFoundError as e:
            text, code = str(e), 127
        (out/f'{name}-{stamp}.txt').write_text(text)
        print(f'{name}: exit {code}')
        if name in ('check', 'pip_check') and code:
            ok = False; print(text[-3000:])
    print('environment records in', out)
    return ok


# ---------------------------------------------------------------- plan
def resolve(plan_file):
    p = json.loads(Path(plan_file).read_text())
    if p.get('fusion_gate', 'none') != 'none' or p.get('mode', 'geometry') != 'geometry':
        raise ValueError('this experiment is fixed to geometry mode with fusion_gate=none')
    if tuple(p['arms']) != ARMS:
        raise ValueError(f'arms must be {ARMS}')
    dataset = Path(p['dataset']); manifest = json.loads((dataset/'dataset_manifest.json').read_text())['sequences']
    val = sorted(s for s, m in manifest.items() if m['split'] == 'validation')
    if len(val) != 16:
        raise ValueError(f'expected 16 validation sequences, got {len(val)}')
    for s in val:
        if not (dataset/s).is_dir():
            raise ValueError(f'validation clip missing on disk: {s}')
    train_m = json.loads((Path(p['train_cache'])/'manifest.json').read_text())
    val_m = json.loads((Path(p['val_cache'])/'manifest.json').read_text())
    if set(val_m['splits']) != {'validation'} or 'validation' in train_m.get('splits', []) or 'test' in train_m.get('splits', []) + val_m['splits']:
        raise ValueError('cache splits are not train / validation only')
    if set(train_m['parent_groups']) & set(val_m['parent_groups']):
        raise ValueError('train/validation parent overlap')
    if set(train_m['sequence_ids']) & set(val_m['sequence_ids']):
        raise ValueError('train/validation sequence overlap')
    for k, m in (('train_cache', train_m), ('val_cache', val_m)):
        missing = [s for s in m['samples'] if not (Path(p[k])/s).is_file()]
        if missing:
            raise ValueError(f'{k}: {len(missing)} samples missing, e.g. {missing[:3]}')
    expect = p.get('expected', {})
    for key, value in (('train_samples', len(train_m['samples'])), ('val_samples', len(val_m['samples'])),
                       ('train_cache_manifest_sha256', sha(Path(p['train_cache'])/'manifest.json')),
                       ('val_cache_manifest_sha256', sha(Path(p['val_cache'])/'manifest.json')),
                       ('heads_sha256', sha(Path(p['train_cache'])/'heads.pt')),
                       ('dataset_manifest_sha256', sha(dataset/'dataset_manifest.json'))):
        if key in expect and expect[key] != value:
            raise ValueError(f'{key}: {value} != expected {expect[key]}')
    inits = {}
    for name, folder in p['initial_poses'].items():
        inits[name] = dict(path=folder, sha256={s: sha(Path(folder)/f'{s}.npy') for s in val})
        for s, d in expect.get('initial_pose_sha256', {}).get(name, {}).items():
            if inits[name]['sha256'].get(s) != d:
                raise ValueError(f'initial pose {name}/{s} hash differs from the reference record')
    ref = p.get('repeatability', {}).get('checkpoint')
    ref_sha = sha(ref) if ref else None
    if ref and p['repeatability'].get('sha256') and ref_sha != p['repeatability']['sha256']:
        raise ValueError('repeatability checkpoint hash differs from the recorded one')
    batches = -(-len(train_m['samples'])//p['training']['batch_size'])  # drop_last=False
    commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no'], text=True).strip()
    resolved = dict(plan_source=str(plan_file), resolved_at=now(), code_commit=commit, code_dirty=bool(dirty),
                    python=PY, validation_sequences=val, test='expansion test 16 withheld; never listed or opened',
                    train_cache_manifest_sha256=sha(Path(p['train_cache'])/'manifest.json'),
                    val_cache_manifest_sha256=sha(Path(p['val_cache'])/'manifest.json'),
                    heads_sha256=sha(Path(p['train_cache'])/'heads.pt'), train_samples=len(train_m['samples']),
                    val_samples=len(val_m['samples']), dataset_manifest_sha256=sha(dataset/'dataset_manifest.json'),
                    pretrained_weight_sha256=train_m['weight_sha256'], geometry_version=train_m.get('geometry_version'),
                    optimizer_steps_per_run=batches*p['training']['epochs'], batches_per_epoch=batches,
                    repeatability_checkpoint_sha256=ref_sha, **dict(p, initial_poses=inits))
    if dirty:
        raise ValueError('tracked files are modified; commit the implementation before resolving the plan')
    resolved['plan_hash'] = hashlib.sha256(json.dumps({k: v for k, v in resolved.items() if k != 'resolved_at'}, sort_keys=True).encode()).hexdigest()[:16]
    return resolved, Path(p['output_root'])


def load_resolved(plan_file):
    p = json.loads(Path(plan_file).read_text())
    path = Path(p['output_root'])/'resolved_plan.json'
    if not path.is_file():
        raise SystemExit(f'run "plan --execute" first: {path} missing')
    return json.loads(path.read_text())


# ---------------------------------------------------------------- jobs
def run_name(arm, seed):
    return f'geometry-{arm}-s{seed}'


def train_job(r, arm, seed, kind='main'):
    t = r['training']
    base = Path(r['output_root'])
    if kind == 'main':
        out, train, val, epochs = base/'training'/run_name(arm, seed), r['train_cache'], r['val_cache'], t['epochs']
    elif kind == 'smoke':
        out, train, val, epochs = base/'smoke/training'/run_name(arm, seed), base/'smoke/cache/train', base/'smoke/cache/val', r['smoke']['epochs']
    else:  # overfit diagnostic: train on the tiny train subset, validate on the same subset
        out, train, val, epochs = base/'smoke/overfit'/run_name(arm, seed), base/'smoke/cache/train', base/'smoke/cache/train-as-val', r['smoke']['overfit_epochs']
    cmd = [PY, ROOT/'scripts/train_robot_refiner.py', '--train', train, '--val', val, '--mode', 'geometry', '--fusion-gate', 'none',
           '--point-encoder', arm, '--seed', seed, '--epochs', epochs, '--batch-size', t['batch_size'],
           '--warmup-epochs', t['warmup_epochs'], '--lr', t['lr'], '--head-lr', t['head_lr'], '--output', out]
    prefix = '' if kind == 'main' else kind + '-'
    return dict(id=f'{prefix}train-{arm}-s{seed}', kind='train', cmd=[str(c) for c in cmd], output=str(out),
                check=dict(files=['best.pt', 'last.pt', 'metrics.jsonl', 'run.json'], epochs=epochs))


def eval_cmds(r, ckpt, init, out, seqs):
    cmds = []
    for s in seqs:
        c = [PY, ROOT/'scripts/evaluate_robot_tracker.py', Path(r['dataset'])/s, '--initial-pose', Path(r['initial_poses'][init]['path'])/f'{s}.npy',
             '--initialization', 'oracle-first-frame' if init == 'oracle' else 'external', '--method', 'learned', '--checkpoint', ckpt,
             '--output', out/s, '--iterations', r['evaluation']['iterations'], '--evaluation-points', r['evaluation']['evaluation_points'],
             '--effector-link', 'link6']
        cmds.append([str(x) for x in c])
    return cmds


def eval_job(r, arm, seed, init, smoke=False):
    base = Path(r['output_root'])
    ckpt = base/('smoke/training' if smoke else 'training')/run_name(arm, seed)/'best.pt'
    out = base/('smoke/eval' if smoke else 'eval')/init/'learned'/run_name(arm, seed)
    seqs = r['smoke']['sequences'] if smoke else r['validation_sequences']
    return dict(id=f'{"smoke-" if smoke else ""}eval-{init}-{arm}-s{seed}', kind='eval', cmds=eval_cmds(r, ckpt, init, out, seqs),
                output=str(out), check=dict(sequences=seqs), needs=str(ckpt))


def repeat_jobs(r):
    rep = r.get('repeatability')
    if not rep:
        return []
    jobs = []
    for k in range(1, rep['runs'] + 1):
        out = Path(r['output_root'])/'repeatability'/f'run{k}'
        jobs.append(dict(id=f'repeat-{k}', kind='eval', cmds=eval_cmds(r, Path(rep['checkpoint']), rep['initialization'], out, rep['sequences']),
                         output=str(out), check=dict(sequences=rep['sequences']), needs=rep['checkpoint']))
    return jobs


def benchmark_job(r):
    out = Path(r['output_root'])/'benchmark'/'encoder_cost.json'
    cmd = [PY, ROOT/'scripts/benchmark_point_encoder.py', '--cache', r['train_cache'], '--output', out]
    return dict(id='benchmark-encoders', kind='measure', cmd=[str(c) for c in cmd], output=str(out), check=dict(file=str(out)))


def smoke_jobs(r):
    seed = r['smoke']['seed']
    return ([train_job(r, a, seed, 'smoke') for a in ARMS] + [train_job(r, a, seed, 'overfit') for a in ARMS] +
            [eval_job(r, a, seed, 'oracle', smoke=True) for a in ARMS] + [benchmark_job(r)])


def main_jobs(r):
    jobs = [train_job(r, a, s) for s in r['seeds'] for a in ARMS]
    jobs += [eval_job(r, a, s, 'oracle') for s in r['seeds'] for a in ARMS]
    jobs += [eval_job(r, a, s, 'registered') for s in r['seeds'] for a in ARMS]
    return jobs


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
        row.update(state=state, updated=now(), output=job['output'], plan_hash=self.plan_hash, **kw)
        self.data['updated'] = now()
        tmp = self.path.with_suffix('.tmp'); tmp.write_text(json.dumps(self.data, indent=1)); tmp.replace(self.path)

    def state(self, job):
        return self.data['jobs'].get(job['id'], {}).get('state', 'pending')


def verify_job(job):
    out = Path(job['output'])
    if job['kind'] == 'train':
        if not all((out/f).is_file() for f in job['check']['files']):
            return 'missing checkpoint/metrics files'
        n = len((out/'metrics.jsonl').read_text().splitlines())
        return None if n == job['check']['epochs'] else f'metrics has {n} epochs, expected {job["check"]["epochs"]}'
    if job['kind'] == 'measure':
        return None if Path(job['check']['file']).is_file() else 'missing output file'
    missing = [s for s in job['check']['sequences'] if not (out/s/'summary.json').is_file()]
    return f'{len(missing)} sequences without summary.json' if missing else None


def gpu_snapshot():
    try:
        return subprocess.run(['nvidia-smi', '--query-gpu=memory.used,utilization.gpu', '--format=csv,noheader'],
                              capture_output=True, text=True).stdout.strip()
    except FileNotFoundError:
        return None


def run_jobs(jobs, r, execute, status, retry=False):
    logs = Path(r['output_root'])/'logs'; logs.mkdir(parents=True, exist_ok=True)
    for job in jobs:
        st = status.state(job)
        if st == 'completed' and verify_job(job) is None:
            print(f'SKIP completed {job["id"]}', flush=True); continue
        if st == 'failed':
            if not retry:
                print(f'STOP {job["id"]} failed earlier; see its log. Not retried automatically (use --retry-failed after fixing the cause).', flush=True)
                return False
            if execute:
                status.data.setdefault('history', []).append(dict(status.data['jobs'][job['id']], id=job['id']))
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
        if 'needs' in job and not Path(job['needs']).is_file():
            status.set(job, 'failed', error='missing input ' + job['needs'])
            print(f'FAIL {job["id"]}: missing {job["needs"]}', flush=True); return False
        if Path(job['output']).exists() and job['kind'] == 'train':
            status.set(job, 'failed', error='output exists but job not completed; refusing to overwrite')
            print(f'FAIL {job["id"]}: output exists, not overwriting', flush=True); return False
        log = logs/f'{job["id"]}.log'
        if log.exists():
            log.rename(log.with_suffix(f'.log.prev-{int(time.time())}'))
        status.set(job, 'running', started=now(), log=str(log), gpu_before=gpu_snapshot())
        start = time.monotonic(); code = 0; per_cmd = []
        with log.open('x') as f:
            for c in ([job['cmd']] if 'cmd' in job else job['cmds']):
                if job['kind'] == 'eval' and (Path(c[c.index('--output')+1])/'summary.json').is_file():
                    continue  # this sequence finished earlier (eval jobs resume per sequence)
                if job['kind'] == 'eval' and Path(c[c.index('--output')+1]).exists():
                    code = 3; f.write(f'partial output without summary: {c[c.index("--output")+1]}\n'); break
                f.write('$ ' + ' '.join(c) + '\n'); f.flush()
                t0 = time.monotonic()
                code = subprocess.run(c, stdout=f, stderr=subprocess.STDOUT, cwd=ROOT).returncode
                per_cmd.append(round(time.monotonic() - t0, 2))
                if code:
                    break
        problem = verify_job(job) if code == 0 else f'exit code {code}'
        if problem:
            status.set(job, 'failed', exit_code=code, error=problem, seconds=round(time.monotonic()-start, 1))
            print(f'FAIL {job["id"]}: {problem} (log {log})', flush=True); return False
        status.set(job, 'completed', exit_code=0, seconds=round(time.monotonic()-start, 1), command_seconds=per_cmd, finished=now())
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
            (root/split/m['samples'][i]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(src)/m['samples'][i], root/split/m['samples'][i])
        shutil.copy2(Path(src)/'heads.pt', root/split/'heads.pt')
        sub = dict(m, samples=[m['samples'][i] for i in keep], smoke_subset_of=str(src), smoke_indices=keep)
        if 'sample_records' in m:
            sub['sample_records'] = [m['sample_records'][i] for i in keep]
        (root/split/'manifest.json').write_text(json.dumps(sub))
    # Overfit diagnostic validates on the same tiny train subset. check_splits() refuses identical
    # sequence ids, so this view is a validation-labelled copy; its numbers are never reported as validation.
    shutil.copytree(root/'train', root/'train-as-val')
    m = json.loads((root/'train-as-val/manifest.json').read_text())
    m.update(sequence_ids=['overfit-diagnostic-' + s for s in m['sequence_ids']],
             parent_groups=['overfit-diagnostic-' + s for s in m.get('parent_groups', [])], splits=['validation'],
             overfit_diagnostic='copy of smoke train subset; not a validation set')
    (root/'train-as-val/manifest.json').write_text(json.dumps(m))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('stage', choices=['inventory', 'verify', 'env-check', 'plan', 'repeat', 'smoke', 'train', 'evaluate', 'analyze', 'queue'])
    p.add_argument('--plan')
    p.add_argument('--root', help='inventory/verify: data root')
    p.add_argument('--manifest', help='inventory output / verify input (TSV inventory or sha256sum file)')
    p.add_argument('--prefix', default='', help='verify: path prefix in the manifest that maps to --root (e.g. dataset/)')
    p.add_argument('--exclude', action='append', default=[], help='inventory: path component to skip; verify: manifest path prefix to skip')
    p.add_argument('--execute', action='store_true')
    p.add_argument('--retry-failed', action='store_true', help='after fixing a cause: move failed partial outputs aside (renamed, kept) and rerun')
    a = p.parse_args()
    if a.stage == 'inventory':
        inventory(a.root, a.manifest, tuple(a.exclude)); return
    if a.stage == 'verify':
        sys.exit(0 if verify(a.root, a.manifest, a.prefix, tuple(a.exclude)) else 1)
    if not a.plan:
        p.error('--plan is required for this stage')
    if a.stage == 'env-check':
        out = json.loads(Path(a.plan).read_text())['output_root']
        sys.exit(0 if env_check(out) else 1)
    if a.stage == 'plan':
        r, out = resolve(a.plan)
        print(json.dumps({k: r[k] for k in ('plan_hash', 'code_commit', 'train_samples', 'val_samples', 'optimizer_steps_per_run', 'validation_sequences')}, indent=1))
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
    analyze = [PY, str(ROOT/'scripts/analyze_encoder_experiment.py'), '--resolved-plan', str(Path(r['output_root'])/'resolved_plan.json')]
    if a.stage == 'analyze':
        print(' '.join(analyze))
        if a.execute:
            sys.exit(subprocess.run(analyze, cwd=ROOT).returncode)
        return
    if a.stage in ('smoke', 'queue') and a.execute:
        make_smoke_cache(r)
    jobs = dict(repeat=repeat_jobs(r), smoke=smoke_jobs(r),
                train=[j for j in main_jobs(r) if j['kind'] == 'train'],
                evaluate=[j for j in main_jobs(r) if j['kind'] == 'eval'],
                queue=repeat_jobs(r) + smoke_jobs(r) + main_jobs(r))[a.stage]
    ok = run_jobs(jobs, r, a.execute, status, a.retry_failed)
    if ok and a.stage == 'queue' and a.execute:
        ok = subprocess.run(analyze, cwd=ROOT).returncode == 0
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
