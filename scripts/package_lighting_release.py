"""Package a complete, verified lighting grid and its portable collection index."""
import argparse,concurrent.futures,json
from collections import defaultdict
from pathlib import Path
from package_generation_release import REPO,archive_one,sha,write
from package_diversity_release import partition_roots


def collection_index(root,baseline,tag):
    root=Path(root).resolve();plan=json.loads((root/'plan.json').read_text());cohort=json.loads((root/'dataset/cohort.json').read_text())
    if not cohort.get('passed') or sha(baseline)!=plan['collection_sha256']:raise ValueError('Unverified or mismatched collection')
    entries=json.loads(Path(baseline).read_text())['samples'];parents={e['sequence_id']:e for e in entries}
    if len(parents)!=len(entries) or len(parents)!=plan['parent_sequences']:raise ValueError('Duplicate or missing parent')
    expected={t['sequence_id']:t for t in plan['targets']};actual={e['sequence_id']:e for e in cohort['samples']}
    if len(actual)!=len(cohort['samples']) or set(actual)!=set(expected) or len(actual)!=len(parents)*len(plan['lighting']):raise ValueError('Lighting grid incomplete')
    samples=[];coverage=[]
    for entry in entries:samples.append(dict(entry,lighting='baseline',kind='physical_capture',physical_parent_sequence_id=entry['sequence_id']))
    for identifier,entry in actual.items():
        target=expected[identifier];parent=parents[target['parent_sequence_id']];sample=root/'dataset'/identifier
        if not entry['passed'] or entry['frames']!=parent['frames'] or entry['parent_sequence_id']!=parent['sequence_id'] or entry['parent_group_id']!=parent['parent_group_id'] or entry['split']!=parent['split'] or entry['role']!=parent['role'] or entry['lighting']!=target['lighting']:raise ValueError('Derivative lineage mismatch')
        seal=json.loads((sample/'delivery_checksums.json').read_text())
        payload={str(p.relative_to(sample)) for p in sample.rglob('*') if p.is_file() and p!=sample/'delivery_checksums.json'}
        if set(seal)!=payload:raise ValueError('Derivative payload inventory changed')
        for name,h in seal.items():
            if sha(sample/name)!=h:raise ValueError('Derivative payload hash mismatch: '+identifier+'/'+name)
        manifest=json.loads((sample/'manifest.json').read_text());meta=manifest.get('robot_tracking',manifest.get('omy_tracking'))
        if manifest['sequence_id']!=identifier or meta.get('accepted') is not True or not json.loads((sample/'validation/lighting_delivery.json').read_text())['passed']:raise ValueError('Delivery evidence is not accepted')
        samples.append(dict(sequence_id=identifier,path=str(sample.relative_to(REPO)),frames=entry['frames'],
            factors=parent['factors'],parent_group_id=parent['parent_group_id'],conservative_motion_family=parent['conservative_motion_family'],
            split=entry['split'],role=entry['role'],release_tag=tag,release_url=f'https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/{tag}',
            lighting=entry['lighting'],kind='lighting_derivative',physical_parent_sequence_id=parent['sequence_id'],independent_episode_increment=0))
    for parent in parents:
        variants=[e for e in samples if e['physical_parent_sequence_id']==parent]
        expected_lights={'baseline',*plan['lighting']}
        if {e['lighting'] for e in variants}!=expected_lights or len(variants)!=len(expected_lights) or len({e['split'] for e in variants})!=1:raise ValueError('Lighting coverage or split mismatch')
        coverage.append(dict(parent_sequence_id=parent,lighting=sorted(expected_lights),complete=True,frames_per_variant=parents[parent]['frames']))
    return dict(schema_version=2,scope=f'Complete declared lighting grid for the {len(parents)}-sequence physical collection; not all planned motion/camera cells or arbitrary robots.',
        sequence_variants=len(samples),physical_sequences=len(parents),lighting_derivatives=len(actual),
        physical_frame_count=sum(e['frames'] for e in entries),rendered_lighting_frames=sum(e['frames'] for e in actual.values()),
        observation_frame_views=sum(e['frames'] for e in samples),independent_physical_increment=0,complete=True,
        lighting=['baseline',*plan['lighting']],samples=samples,coverage=coverage)


def prepare(root,baseline,output,tag,includes):
    root=Path(root).resolve();output=Path(output);index=collection_index(root,baseline,tag)
    output.mkdir(parents=True,exist_ok=False);write(output/'collection_index.json',index)
    groups=defaultdict(list)
    for entry in index['samples']:
        if entry['kind']!='lighting_derivative':continue
        f=entry['factors'];name='lighting-'+'-'.join([f['robot'],f['object'],f['scenario'],entry['lighting']]);groups[name].append(Path(entry['path']))
    groups['lighting-index']=[p.relative_to(REPO) for p in root.iterdir() if p.is_file()]+[root.relative_to(REPO)/'dataset/cohort.json']
    # Raw rendered RGB/depth/masks remain local diagnostics. The verified canonical
    # samples contain every observation/label/model required by existing readers.
    groups['replay-evidence']=[p.relative_to(REPO) for p in root.rglob('*') if p.is_file() and ('replays' in p.parts or 'logs' in p.parts) and p.suffix in ('.json','.log','.py')]
    for i,path in enumerate(includes):groups[f'supplement-{i+1:02d}']=[Path(path).resolve().relative_to(REPO)]
    partitions={}
    for name,paths in groups.items():
        pieces=partition_roots(paths)
        for i,piece in enumerate(pieces):partitions[name if len(pieces)==1 else f'{name}-part-{i+1:02d}']=piece
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(archive_one,output,name,paths) for name,paths in partitions.items()];archives=[f.result() for f in futures]
    for a in archives:a['url']=f'https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/{tag}/{a["name"]}'
    catalog=dict(release_tag=tag,scope=index['scope'],complete=True,physical_sequences=index['physical_sequences'],lighting_derivatives=index['lighting_derivatives'],
        rendered_lighting_frames=index['rendered_lighting_frames'],observation_frame_views=index['observation_frame_views'],independent_physical_increment=0,
        archives=archives,extraction='Extract every part at the common repository/extraction root. Use collection_index.json paths. Download baseline data from its three original releases.',
        omitted='Installed simulator dependencies, earlier physical datasets, incomplete attempts, raw replay imagery duplicated by canonical samples, and private control files.')
    write(output/'release_catalog.json',catalog)
    files=sorted(p for p in output.iterdir() if p.is_file())
    (output/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files))
    return catalog


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cohort',type=Path,required=True);p.add_argument('--baseline-index',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--release-tag',required=True);p.add_argument('--include',type=Path,action='append',default=[])
    a=p.parse_args();print(json.dumps(prepare(a.cohort,a.baseline_index,a.output,a.release_tag,a.include),indent=2))
