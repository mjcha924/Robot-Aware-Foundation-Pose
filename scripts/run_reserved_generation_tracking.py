"""Evaluate the prospectively reserved family using frozen code and checkpoints."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'src'))
from data_generation.evaluation import family, sha


def reserved_index(index, protocol):
    entries = [e for e in index['samples'] if e['split'] == 'validation']
    expected = {e['episode_id'] for e in protocol['episodes'] if e['split'] == 'validation'}
    parents = {e['sequence_id'] for e in entries if e['lighting'] == 'baseline'}
    if parents != expected or len(entries) != 3 * len(expected):
        raise ValueError('Reserved physical parents or three-light grid incomplete')
    ids = {e['sequence_id'] for e in entries}
    if len(ids) != len(entries):
        raise ValueError('Duplicate reserved sequence IDs')
    for parent in parents:
        views = [e for e in entries if e['physical_parent_sequence_id'] == parent]
        if len(views) != 3 or {e['lighting'] for e in views} != {'baseline', 'weak_diffuse', 'side'}:
            raise ValueError('Reserved parent lighting coverage mismatch')
        if len({e['parent_group_id'] for e in views}) != 1:
            raise ValueError('Reserved parent group mismatch')
    for e in entries:
        if e['role'] != 'evaluation' or protocol['reservation']['families'].get(family(e)) != 'validation':
            raise ValueError('Non-reserved family in evaluation')
    return dict(schema_version=2, scope='Prospectively reserved family; oracle-first-frame evaluation',
                lighting=['baseline', 'weak_diffuse', 'side'], samples=entries,
                physical_sequences=len(parents), sequence_variants=len(entries))


def execute(collection, protocol_path, checkout, output, extra_inputs):
    protocol = json.loads(protocol_path.read_text())
    index = reserved_index(json.loads(collection.read_text()), protocol)
    tracking = protocol['tracking']
    for name, digest in tracking['files_sha256'].items():
        if sha(checkout / name) != digest:
            raise ValueError('Frozen evaluator input changed: ' + name)
    extra=json.loads(extra_inputs.read_text())
    for name,digest in extra.items():
        if sha(checkout/name)!=digest:raise ValueError('Supplementary evaluator input changed: '+name)
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=checkout, text=True).strip() != tracking['git_commit']:
        raise ValueError('Use the frozen evaluator checkout')
    if subprocess.check_output(['git', 'diff', 'HEAD'], cwd=checkout):
        raise ValueError('Frozen evaluator has tracked changes')
    output.mkdir(parents=True, exist_ok=True)
    plan = dict(collection_sha256=sha(collection), protocol_sha256=sha(protocol_path),
                extra_inputs_sha256=sha(extra_inputs),extra_inputs=extra,models=tracking['models'], index=index)
    seal = output / 'plan.json'
    if seal.exists() and json.loads(seal.read_text()) != plan:
        raise ValueError('Evaluation resume requires identical inputs')
    seal.write_text(json.dumps(plan, indent=2) + '\n')
    (output / 'collection_index.json').write_text(json.dumps(index, indent=2) + '\n')
    for name in ('initial-oracle', 'logs'):
        (output / name).mkdir(exist_ok=True)
    sys.path[:0] = [str(checkout / 'scripts'), str(checkout / 'src')]
    from robot_conditioned_pose.omy_sequence import open_sequence
    accepted = []

    def checkpoint(state, **extra):
        data = dict(state=state, completed=len(accepted), expected=len(index['samples']) * len(tracking['models']),
                    results=accepted, **extra)
        temp = output / 'progress.tmp'
        temp.write_text(json.dumps(data, indent=2) + '\n')
        temp.replace(output / 'progress.json')

    try:
        for entry in index['samples']:
            identifier = entry['sequence_id']
            sample = REPO / entry['path']
            # Privileged truth supplies initialization only; tracker inference has
            # the same frozen observation boundary as the original protocol.
            reader = open_sequence(sample)
            initial = reader.target(0).cpu().numpy()
            initial_path = output / 'initial-oracle' / (identifier + '.npy')
            if initial_path.exists() and not np.array_equal(np.load(initial_path), initial):
                raise ValueError('Oracle initialization changed')
            np.save(initial_path, initial)
            del reader
            for model in tracking['models']:
                destination = output / 'eval/oracle/static' / model / identifier
                if not (destination / 'summary.json').exists():
                    if destination.exists():
                        raise ValueError('Partial evaluator output retained; diagnose before retry: ' + str(destination))
                    checkpoint('running', current_sequence=identifier, current_model=model)
                    command = [sys.executable, 'scripts/evaluate_robot_tracker.py', str(sample),
                               '--initial-pose', str(initial_path), '--initialization', 'oracle-first-frame',
                               '--output', str(destination), '--iterations', '2', '--policy', 'static',
                               '--effector-link', 'panda_hand', '--policy-calibration', 'outputs/omy_newdata_001/calibration_franka.json']
                    command += ['--method', 'visual'] if model == 'foundationpose' else [
                        '--method', 'learned', '--checkpoint', f'outputs/omy_frame_gate_002/training/{model}/best.pt']
                    with (output / 'logs' / (identifier + '_' + model + '.log')).open('x') as log:
                        env = dict(os.environ, OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2')
                        subprocess.run(command, cwd=checkout, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
                summary = json.loads((destination / 'summary.json').read_text())
                expected_checkpoint = None if model == 'foundationpose' else tracking['files_sha256'][f'outputs/omy_frame_gate_002/training/{model}/best.pt']
                if (summary['source_commit'] != tracking['git_commit'] or summary['source_dirty_diff_sha256'] is not None or
                    summary['initial_pose_sha256'] != sha(initial_path) or summary['checkpoint_sha256'] != expected_checkpoint or
                    summary['inputs']['manifest.json'] != sha(sample / 'manifest.json') or summary['inputs']['frames.jsonl'] != sha(sample / 'frames.jsonl')):
                    raise ValueError('Completed evaluation provenance mismatch')
                accepted.append(dict(sequence_id=identifier, model=model, summary_sha256=sha(destination / 'summary.json')))
                checkpoint('running')
                print('EVALUATED', len(accepted), '/', len(index['samples']) * len(tracking['models']), flush=True)
        checkpoint('complete')
    except BaseException as error:
        checkpoint('stopped_with_error', error=str(error))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('collection', 'protocol', 'checkout', 'output', 'extra-inputs'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    execute(args.collection.resolve(), args.protocol.resolve(), args.checkout.resolve(), args.output.resolve(), args.extra_inputs.resolve())
