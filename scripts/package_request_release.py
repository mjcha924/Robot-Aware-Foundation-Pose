"""Package the 2026-12-08 request release (physical train/test2 clips, lighting variants, evidence) and stream it to a draft release.

The release is larger than the free disk, so each archive is built, streamed back against its per-file manifest,
uploaded to a draft GitHub release, checked against the SHA-256 digest GitHub reports, and only then deleted
locally. ledger.json records finished archives, so an interrupted run resumes where it stopped. Publishing the
draft (and the publication receipt) is a separate, explicit step: `--finalize` uploads the index, catalog and
checksums and verifies every asset; it does not publish.

  python scripts/package_request_release.py --output DIR --release-tag TAG [--upload] [--finalize]
"""
import argparse
import concurrent.futures
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import shutil
import threading
import time

from package_diversity_release import partition_roots
from package_generation_release import REPO, archive_one, sha, write
from package_lighting_release import collection_index

SLUG = 'mjcha924/Robot-Aware-Foundation-Pose'
SPLITS = ('train', 'test2')
TEXT = ('.json', '.jsonl', '.log', '.txt', '.usda', '.csv', '.py')
DOCS = REPO/'docs/generation/request-20261208'
MIN_FREE = 4*1024**3


def release_url(tag):
    return f'https://github.com/{SLUG}/releases/tag/{tag}'


def build_index(tag):
    """Combined index: every physical clip (baseline lighting) and its two lighting variants, both splits."""
    samples = []; coverage = []; splits = {}
    for split in SPLITS:
        part = collection_index(REPO/f'outputs/request_20261208_lighting_{split}', DOCS/f'collection_index_{split}.json', tag)
        for entry in part['samples']:
            if entry['split'] != split:
                raise ValueError('Split changed in lineage: '+entry['sequence_id'])
            samples.append(dict(entry, release_key=f'{split}/{entry["sequence_id"]}', release_tag=tag, release_url=release_url(tag)))
        coverage += [dict(c, split=split) for c in part['coverage']]
        splits[split] = dict(physical_sequences=part['physical_sequences'], physical_frames=part['physical_frame_count'],
                             lighting_derivatives=part['lighting_derivatives'], rendered_lighting_frames=part['rendered_lighting_frames'],
                             sequence_variants=part['sequence_variants'], observation_frame_views=part['observation_frame_views'])
    # test2 reuses a few training episode names for different clips (own seed and parent group), so a sequence ID is
    # unique only within its split; release_key (split/sequence_id) and the path are unique across the release.
    if len({s['release_key'] for s in samples}) != len(samples) or len({s['path'] for s in samples}) != len(samples):
        raise ValueError('Sequence IDs repeat within a split')
    by_split = {split: {s['sequence_id'] for s in samples if s['split'] == split} for split in SPLITS}
    shared = sorted(set.intersection(*by_split.values()))
    train_groups = {s['parent_group_id'] for s in samples if s['split'] == 'train'}
    if train_groups & {s['parent_group_id'] for s in samples if s['split'] == 'test2'}:
        raise ValueError('test2 shares a parent group with training')
    return dict(schema_version=2, request='docs/requests/TRACKING_DATA_REQUEST_20261208.md', release_tag=tag,
                scope='2026-12-08 tracking data request: training clips and the held-out test2 set, each with weak_diffuse and side lighting.',
                lighting=['baseline', 'weak_diffuse', 'side'], splits=splits,
                physical_sequences=sum(v['physical_sequences'] for v in splits.values()),
                sequence_variants=len(samples), observation_frame_views=sum(s['frames'] for s in samples),
                note='Lighting variants replay their parent clip: same motion, split and parent group, no new physical episode. '
                     'Group by parent_group_id (or conservative_motion_family) when splitting further.',
                key='release_key (split/sequence_id). A sequence_id is unique only within its split: the IDs in '
                    'names_shared_across_splits name different clips in train and test2. Key caches and lookups by release_key or path.',
                names_shared_across_splits=shared, samples=samples, coverage=coverage)


def capture_evidence():
    """Per-attempt reports, logs and rejected previews from every request batch; samples are in the deliveries."""
    paths = []
    for batch in sorted((REPO/'outputs').glob('request_20261208_*')):
        if not batch.is_dir() or any(k in batch.name for k in ('_delivery_', '_lighting_', '_release')):  # capture batches only
            continue
        for p in sorted(batch.rglob('*')):
            rel = p.relative_to(batch).parts
            if p.is_file() and 'sample' not in rel and (p.suffix in TEXT or p.name == 'rejected_preview.mp4'):
                paths.append(p.relative_to(REPO))
    return paths


def groups(index):
    g = defaultdict(list)
    for e in index['samples']:
        f = e['factors']; key = [e['split'], f['robot'], f['object'], f['scenario']]
        if e['kind'] == 'physical_capture':
            g['physical-'+'-'.join(key)].append(Path(e['path']))
        else:
            g['lighting-'+'-'.join(key+[e['lighting']])].append(Path(e['path']))
    meta = []
    for split in SPLITS:
        delivery = REPO/f'outputs/request_20261208_delivery_{split}'; lighting = REPO/f'outputs/request_20261208_lighting_{split}'
        meta += [p.relative_to(REPO) for p in delivery.iterdir() if p.is_file()]
        meta += [p.relative_to(REPO) for p in lighting.iterdir() if p.is_file()] + [(lighting/'dataset/cohort.json').relative_to(REPO)]
        meta.append((DOCS/f'collection_index_{split}.json').relative_to(REPO))
        g['replay-evidence'] += [p.relative_to(REPO) for p in sorted(lighting.rglob('*'))
                                 if p.is_file() and ('replays' in p.parts or 'logs' in p.parts) and p.suffix in TEXT]
    g['cohort-index'] = meta
    g['capture-evidence'] = capture_evidence()
    return g


def partitions(index):
    out = {}
    for name, roots in sorted(groups(index).items()):
        pieces = partition_roots(roots)
        for i, piece in enumerate(pieces, 1):
            out[name if len(pieces) == 1 else f'{name}-part-{i:02d}'] = piece
    return out


def gh(*args):
    return subprocess.run(['gh', *args], check=True, capture_output=True, text=True).stdout


def draft_id(tag):
    found = [r for r in json.loads(gh('api', f'repos/{SLUG}/releases?per_page=100'))
             if r['tag_name'] == tag]
    if len(found) != 1 or not found[0]['draft']:
        raise ValueError('Expected exactly one draft release for '+tag)
    return found[0]['id']


def remote_assets(release):
    pages = gh('api', '--paginate', f'repos/{SLUG}/releases/{release}/assets?per_page=100', '--jq', '.[]|{name,size,digest,state}')
    assets = [json.loads(line) for line in pages.splitlines() if line.strip()]
    return {a['name']: a for a in assets}


def upload(tag, release, files):
    gh('release', 'upload', tag, *map(str, files), '--repo', SLUG, '--clobber')
    expected = {p.name: (p.stat().st_size, 'sha256:'+sha(p)) for p in files}
    for attempt in range(12):  # GitHub can report the digest a little after the upload finishes
        remote = remote_assets(release)
        bad = [n for n, (size, digest) in expected.items()
               if n not in remote or remote[n]['state'] != 'uploaded' or remote[n]['size'] != size or remote[n]['digest'] != digest]
        if not bad:
            return
        time.sleep(10)
    raise ValueError('Uploaded asset does not match: '+', '.join(bad))


def run(output, tag, push, workers=2):
    output.mkdir(parents=True, exist_ok=True)
    index = build_index(tag); parts = partitions(index)
    plan = {name: [str(p) for p in roots] for name, roots in parts.items()}
    if (output/'partitions.json').exists():
        if json.loads((output/'partitions.json').read_text()) != plan:
            raise ValueError('Partition plan changed since the last run; start a new output folder')
    else:
        write(output/'partitions.json', plan); write(output/'collection_index.json', index)
    if json.loads((output/'collection_index.json').read_text()) != json.loads(json.dumps(index)):
        raise ValueError('Collection index changed since the last run')
    ledger_path = output/'ledger.json'
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    release = draft_id(tag) if push else None
    lock = threading.Lock()

    def one(name):
        for leftover in (output/f'{name}.tar.gz', output/f'{name}.files.json'):
            leftover.unlink(missing_ok=True)
        if shutil.disk_usage(output).free < MIN_FREE:
            raise RuntimeError('Under 4 GiB free; stopped before building '+name)
        result = archive_one(output, name, parts[name])
        result['url'] = f'https://github.com/{SLUG}/releases/download/{tag}/{result["name"]}'
        if push:
            try:
                upload(tag, release, [output/result['name'], output/result['file_manifest']])
            finally:  # never leave a built archive behind: the disk cannot hold the release
                (output/result['name']).unlink(missing_ok=True)
            result['uploaded_and_verified'] = True
        with lock:
            ledger[name] = result; write(ledger_path, ledger)
            print(f'DONE {name} ({len(ledger)}/{len(parts)})', flush=True)

    todo = [n for n in parts if n not in ledger]
    print(len(parts), 'archives planned;', len(todo), 'to build', flush=True)
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
    try:
        for future in concurrent.futures.as_completed([pool.submit(one, n) for n in todo]):
            future.result()
    except BaseException:
        pool.shutdown(wait=True, cancel_futures=True)  # stop queued archives; finished ones stay in the ledger
        raise
    pool.shutdown()
    return index, parts, ledger


def finalize(output, tag, index, parts, ledger):
    if set(ledger) != set(parts) or not all(r.get('uploaded_and_verified') for r in ledger.values()):
        raise ValueError('Not every archive is uploaded and verified')
    archives = [ledger[n] for n in sorted(parts)]
    catalog = dict(release_tag=tag, scope=index['scope'], complete=True, splits=index['splits'],
                   physical_sequences=index['physical_sequences'], sequence_variants=index['sequence_variants'],
                   observation_frame_views=index['observation_frame_views'], archives=archives,
                   compressed_bytes=sum(a['bytes'] for a in archives),
                   extraction='Extract every archive (every numbered part) at one common root; collection_index.json paths resolve from it.',
                   omitted='Simulator installation and assets, rejected-attempt RGB-D (deleted to free disk; their reports, logs and previews are in capture-evidence), '
                           'raw replay imagery duplicated by the canonical lighting samples, and earlier datasets.')
    write(output/'release_catalog.json', catalog)
    small = [output/'collection_index.json', output/'release_catalog.json'] + [output/a['file_manifest'] for a in archives]
    sums = {a['name']: a['sha256'] for a in archives} | {p.name: sha(p) for p in small}
    (output/'SHA256SUMS').write_text(''.join(f'{h}  {n}\n' for n, h in sorted(sums.items())))
    release = draft_id(tag)
    upload(tag, release, [output/'collection_index.json', output/'release_catalog.json', output/'SHA256SUMS'])
    remote = remote_assets(release)
    expected = sums | {'SHA256SUMS': sha(output/'SHA256SUMS')}
    if set(remote) != set(expected) or any(remote[n]['digest'] != 'sha256:'+h for n, h in expected.items()):
        raise ValueError('Release assets differ from the catalog')
    print('all', len(remote), 'assets verified', flush=True)
    return catalog


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output', type=Path, required=True); p.add_argument('--release-tag', required=True)
    p.add_argument('--upload', action='store_true', help='upload each archive to the draft release, verify, delete locally')
    p.add_argument('--finalize', action='store_true', help='after all uploads: catalog, checksums, index; verify every asset')
    p.add_argument('--plan-only', action='store_true', help='print the archive plan and stop')
    a = p.parse_args()
    if a.plan_only:
        idx = build_index(a.release_tag); parts = partitions(idx)
        for name, roots in parts.items():
            print(name, len(roots), 'files', round(sum((REPO/r).stat().st_size for r in roots)/1e9, 2), 'GB')
        print(len(parts), 'archives;', idx['sequence_variants'], 'sequence variants;', idx['observation_frame_views'], 'frame views;', json.dumps(idx['splits']))
    else:
        idx, parts, ledger = run(a.output.resolve(), a.release_tag, a.upload)
        if a.finalize:
            print(json.dumps({k: v for k, v in finalize(a.output.resolve(), a.release_tag, idx, parts, ledger).items() if k != 'archives'}, indent=2))
