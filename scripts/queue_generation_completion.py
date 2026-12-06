"""Run a frozen capture selection when resources permit; stop on the first failure.

This queue only qualifies physical captures. Lighting, tracking evaluation, and
publication remain separate stages and are never implied by queue completion.
"""
import argparse
import datetime
import fcntl
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'src'))
from data_generation.evaluation import reserve_families, sha
from data_generation.plan import load_plan


def verify_selection(jobs, protocol):
    history = REPO / protocol['historical_index']
    if sha(history) != protocol['historical_index_sha256']:
        raise ValueError('Historical allocation changed')
    episodes = []
    for job in jobs:
        matches = [e for e in load_plan(REPO / job['plan'])['episodes'] if e['episode_id'] == job['episode']]
        if len(matches) != 1:
            raise ValueError('Selection is not unique in its plan')
        config = json.loads((REPO / job['capture_config']).read_text())
        if config.get('enable_self_collisions') is not True or config.get('maximum_clip_frames') != protocol['physical_policy']['maximum_clip_frames']:
            raise ValueError('Capture policy differs from frozen protocol')
        episodes.extend(matches)
    if episodes != protocol['episodes']:
        raise ValueError('Selection differs from prospective protocol')
    reserve_families(json.loads(history.read_text()), episodes)


def verify_pending_revision(root, old_jobs, jobs, old_inputs, inputs, protocol_path):
    """Controller retries may change pending cases, never the allocation or accepted recipes."""
    if [(j['episode'],j['plan']) for j in old_jobs]!=[(j['episode'],j['plan']) for j in jobs]:
        raise ValueError('Revision cannot change selection or ordering')
    for path in [protocol_path,*(REPO/j['plan'] for j in old_jobs)]:
        if old_inputs.get(str(path))!=inputs.get(str(path)):
            raise ValueError('Revision cannot change the frozen protocol or plans')
    for i,job in enumerate(jobs,1):
        for run in root.glob(f'case_{i:02d}_attempt_*'):
            if run.is_dir() and (run/'summary.json').exists() and json.loads((run/'summary.json').read_text()).get('accepted')==1:
                if json.loads((run/'capture_config.json').read_text())!=json.loads((REPO/job['capture_config']).read_text()):
                    raise ValueError('Revision changes an already accepted capture recipe')


def execute(jobs_path, protocol_path, root, minimum_gpu_mib=7000, limit=None, revision_reason=None):
    jobs = json.loads(jobs_path.read_text())
    protocol = json.loads(protocol_path.read_text())
    verify_selection(jobs, protocol)
    root.mkdir(parents=True, exist_ok=True)
    # Hold the lock for the entire process, including the resource wait.
    lock = (root / 'queue.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    inputs = {str(p): sha(p) for p in {jobs_path, protocol_path, *(REPO / j[k] for j in jobs for k in ('plan', 'capture_config'))}}
    seal = root / 'queue_inputs.json'
    if seal.exists() and json.loads(seal.read_text()) != inputs:
        if not revision_reason:raise ValueError('Queue inputs changed; use a fresh output or a documented pending-only revision')
        snapshot=root/'queue_jobs.json'
        if not snapshot.exists():snapshot=root/'jobs.json'  # Original queue's frozen job snapshot.
        old_jobs=json.loads(snapshot.read_text());old_inputs=json.loads(seal.read_text())
        verify_pending_revision(root,old_jobs,jobs,old_inputs,inputs,protocol_path)
        revision=root/f'queue_revision_{len(list(root.glob("queue_revision_*.json")))+1:02d}.json'
        with revision.open('x') as stream:
            json.dump(dict(reason=revision_reason,created_at=datetime.datetime.now().astimezone().isoformat(),
                           previous_inputs=old_inputs,new_inputs=inputs,previous_jobs=old_jobs,new_jobs=jobs),stream,indent=2)
            stream.write('\n')
    seal.write_text(json.dumps(inputs, indent=2) + '\n')
    (root/'queue_jobs.json').write_text(json.dumps(jobs,indent=2)+'\n')
    accepted = []

    def status(state, **extra):
        data = dict(state=state, updated_at=datetime.datetime.now().astimezone().isoformat(),
                    accepted=len(accepted), target=len(jobs), results=accepted,
                    scope='Physical captures only; lighting/evaluation/publication pending', **extra)
        temp = root / 'progress.tmp'
        temp.write_text(json.dumps(data, indent=2) + '\n')
        temp.replace(root / 'progress.json')

    try:
        for i, job in enumerate(jobs, 1):
            attempts = sorted(p for p in root.glob(f'case_{i:02d}_attempt_*') if p.is_dir())
            successes = [p for p in attempts if (p / 'summary.json').exists() and json.loads((p / 'summary.json').read_text()).get('accepted') == 1]
            if successes:
                if len(successes) != 1:
                    raise ValueError('Multiple accepted attempts for one selection')
                run = successes[0]
                episode = run / job['episode']
                if not json.loads((episode / 'status.json').read_text())['accepted'] or json.loads((run / 'capture_config.json').read_text()) != json.loads((REPO / job['capture_config']).read_text()):
                    raise ValueError('Invalid prior capture completion')
                accepted.append(dict(job=job, run=str(run)))
                continue
            if limit is not None and len(accepted) >= limit:
                break
            while True:
                if shutil.disk_usage(root).free < 5 * 1024**3:
                    raise RuntimeError('Less than 5 GiB free; stopped before next capture')
                free = int(subprocess.check_output(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], text=True).strip().splitlines()[0])
                if free >= minimum_gpu_mib:
                    break
                status('waiting_for_gpu_memory', next_episode=job['episode'], free_GPU_MiB=free, required_GPU_MiB=minimum_gpu_mib)
                print('WAIT GPU', free, 'MiB free; next', job['episode'], flush=True)
                time.sleep(30)
            attempt = 1 + max([int(p.name.rsplit('_', 1)[1]) for p in attempts] or [0])
            run = root / f'case_{i:02d}_attempt_{attempt:02d}'
            status('capturing', next_episode=job['episode'], current_output=str(run))
            command = [sys.executable, 'scripts/run_generation.py', '--mode', 'capture', '--plan', job['plan'],
                       '--capture-config', job['capture_config'], '--episode', job['episode'], '--output', str(run)]
            with run.with_suffix('.log').open('x') as log:
                subprocess.run(command, cwd=REPO, stdout=log, stderr=subprocess.STDOUT, check=True)
            if json.loads((run / 'summary.json').read_text())['accepted'] != 1:
                raise RuntimeError('Capture returned without an accepted sample')
            accepted.append(dict(job=job, run=str(run)))
            status('running')
        status('physical_captures_complete' if len(accepted) == len(jobs) else 'limited_run')
    except BaseException as error:
        status('stopped_with_error', error=str(error))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=Path, required=True)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--minimum-gpu-mib', type=int, default=7000)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--revision-reason',help='Document a controller/config retry for pending cases; frozen allocation and accepted recipes cannot change')
    args = parser.parse_args()
    if args.minimum_gpu_mib <= 0 or (args.limit is not None and args.limit <= 0):
        parser.error('Resource threshold and optional limit must be positive')
    execute(args.jobs.resolve(), args.protocol.resolve(), args.output.resolve(), args.minimum_gpu_mib, args.limit, args.revision_reason)
