"""Verify the portable delivery itself, including every image and checksum.

Write the report outside the immutable checksummed delivery directory.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from audit_omy_expansion_delivery import audit as audit_sample
from validate_omy_expansion import evaluate


def audit(root, config_path):
    root = Path(root).resolve()
    config = json.loads(Path(config_path).read_text())
    slots = {row['run_id']: row for row in config['runs']}
    dataset = json.loads((root/'dataset_manifest.json').read_text())
    open_slots = set(dataset.get('open_slots', []))
    if len(slots) != 90 or not open_slots <= set(slots) or set(dataset['sequences']) != set(slots) - open_slots:
        raise ValueError('Delivery must contain exactly the configured source slots minus its declared open slots')
    if dataset['sequence_count'] != len(slots) - len(open_slots):
        raise ValueError('sequence_count disagrees with declared open slots')
    near_full = {'strict': None, 'near_full_005': .05, 'near_full_010': .10}
    sums = {}
    for line in (root/'checksums.sha256').read_text().splitlines():
        digest, name = line.split('  ', 1)
        path = (root/name).resolve()
        if not path.is_relative_to(root) or name in sums:
            raise ValueError('Unsafe or duplicate checksum entry')
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('Checksum mismatch: '+name)
        sums[name] = digest
    actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p != root/'checksums.sha256'}
    if actual != set(sums):
        raise ValueError('Checksum inventory does not cover precisely all delivery files')
    reports = {}
    splits = Counter()
    sources = set()
    for sid, slot in sorted(slots.items()):
        if sid in open_slots:
            continue
        sample = root/sid
        manifest = json.loads((sample/'manifest.json').read_text())
        mesh_manifest=json.loads((sample/'mesh/manifest.json').read_text())
        for name,expected_hash in mesh_manifest['files'].items():
            with (sample/'mesh'/name).open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=expected_hash:
                    raise ValueError(sid+' object model no longer matches its exported version: '+name)
        meta = manifest['omy_tracking']
        for key in ['split', 'seed', 'object', 'scenario']:
            if meta[key] != slot[key]:
                raise ValueError(sid+' metadata mismatch: '+key)
        if not meta['accepted'] or meta['parent_group'] != sid:
            raise ValueError(sid+' unaccepted or incorrect source group')
        source = manifest['source']['parent_diagnostics_sha256']
        if source in sources:
            raise ValueError('Source reused across sequence slots')
        sources.add(source)
        splits[meta['split']] += 1
        if not evaluate(sample, slot['scenario'], slot['occlusion_duration_stratum_s'], near_full[dataset['sequences'][sid].get('occlusion_tier', 'strict')])['passed']:
            raise ValueError(sid+' scenario revalidation failed')
        report = audit_sample(sample)
        geometry = json.loads((sample/'validation/geometry_replay.json').read_text())['frames']
        count = manifest['frame_count']
        if len(geometry) != count:
            raise ValueError(sid+' geometry frame count mismatch')
        expected = [f'{i:06d}.png' for i in range(count)]
        if sorted(p.name for p in (sample/'validation/amodal_masks').glob('*.png')) != expected:
            raise ValueError(sid+' missing amodal masks')
        for i, frame in enumerate(geometry):
            arrays = {}
            for folder in ['rgb', 'depth', 'masks', 'validation/amodal_masks']:
                with Image.open(sample/folder/f'{i:06d}.png') as image:
                    arrays[folder] = np.asarray(image)
            if arrays['rgb'].shape != (480,640,3) or arrays['rgb'].dtype != np.uint8:
                raise ValueError(sid+' invalid RGB encoding')
            depth = arrays['depth']
            with (sample/'depth'/f'{i:06d}.png').open('rb') as stream:
                header = stream.read(26)
            if header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR' or header[24:26] != bytes([16, 0]):
                raise ValueError(sid+' depth must be a 16-bit grayscale PNG')
            if depth.shape != (480,640) or depth.dtype.kind not in 'ui' or depth.min() < 0 or depth.max() > 65535:
                raise ValueError(sid+' invalid depth encoding')
            for folder, field in [('masks','target_pixels'),('validation/amodal_masks','amodal_pixels')]:
                mask = arrays[folder]
                if mask.shape != (480,640) or not np.isin(mask,[0,1,255]).all():
                    raise ValueError(sid+' invalid mask encoding')
                if int(np.count_nonzero(mask)) != frame[field]:
                    raise ValueError(sid+' mask disagrees with visibility audit at '+str(i))
        report['all_images_decoded'] = True
        report['amodal_and_visible_pixel_counts_verified'] = True
        reports[sid] = report
        print(sid+' delivery verified', flush=True)
    planned = Counter(slots[sid]['split'] for sid in set(slots) - open_slots)
    if dict(splits) != dict(planned) or dict(splits) != dataset['split_counts']:
        raise ValueError('Split counts disagree with the plan minus open slots')
    return {'passed':True,'sequence_count':len(reports),'split_counts':dict(splits),'open_slots':sorted(open_slots),
            'checksummed_files':len(sums),'sequences':reports}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset',type=Path)
    p.add_argument('--config',type=Path,default=Path('configs/omy_tracking/expansion_90_20261129.json'))
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    if args.output.resolve().is_relative_to(args.dataset.resolve()):
        p.error('Audit report must be outside the checksummed dataset')
    try:
        report = audit(args.dataset,args.config)
    except Exception as error:
        report = {'passed':False,'error':str(error)}
    with args.output.open('x') as stream:
        json.dump(report,stream,indent=2)
    print(json.dumps({key:value for key,value in report.items() if key != 'sequences'}))
    raise SystemExit(0 if report['passed'] else 1)
