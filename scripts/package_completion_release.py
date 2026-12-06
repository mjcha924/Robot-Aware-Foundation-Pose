"""Package qualified physical and lighting cohorts, retaining declared splits."""
import argparse
from collections import defaultdict
import concurrent.futures
import json
from pathlib import Path

from package_diversity_release import partition_roots
from package_generation_release import REPO, archive_one, sha, write
from package_lighting_release import collection_index


def prepare(physical, baseline, lighting, output, tag, includes):
    progress=json.loads((physical/'progress.json').read_text())
    if progress['state']!='physical_captures_complete':raise ValueError('Physical queue is incomplete')
    index=collection_index(lighting,baseline,tag)
    parents={e['sequence_id']:e for e in index['samples'] if e['kind']=='physical_capture'}
    runs={r['job']['episode']:Path(r['run']) for r in progress['results']}
    if set(runs)!=set(parents) or progress['accepted']!=len(parents):raise ValueError('Physical queue and delivered index differ')
    groups=defaultdict(list)
    for identifier,entry in parents.items():
        run=runs[identifier];source=run/identifier
        status=json.loads((source/'status.json').read_text())
        episode=json.loads((source/'episode.json').read_text())
        if not status['accepted'] or episode['split']!=entry['split']:raise ValueError('Unaccepted or reallocated physical parent')
        sample=REPO/entry['path']
        if not json.loads((sample/'validation/cohort_delivery.json').read_text())['passed']:raise ValueError('Physical delivery audit missing')
        groups['physical-'+entry['split']+'-'+identifier]=[run.relative_to(REPO),sample.relative_to(REPO)]
    for entry in index['samples']:
        if entry['kind']!='lighting_derivative':continue
        f=entry['factors'];name='lighting-'+'-'.join([entry['split'],f['robot'],f['object'],f['scenario'],entry['lighting']])
        groups[name].append(Path(entry['path']))
    metadata=[p.relative_to(REPO) for p in physical.iterdir() if p.is_file()]
    for run in physical.glob('case_*_attempt_*'):
        if not run.is_dir() or run in runs.values():continue
        metadata.extend(p.relative_to(REPO) for p in run.rglob('*') if p.is_file() and p.suffix in ('.json','.jsonl','.log','.txt','.py','.usda'))
    metadata.extend(p.relative_to(REPO) for p in lighting.rglob('*') if p.is_file() and 'dataset' not in p.relative_to(lighting).parts and p.suffix in ('.json','.jsonl','.log','.txt','.py','.usda'))
    metadata.extend(p.relative_to(REPO) for p in baseline.parent.iterdir() if p.is_file())
    for split in ('train','validation'):
        metadata.extend(p.relative_to(REPO) for p in (baseline.parent/split).iterdir() if p.is_file())
    groups['qualification-evidence']=metadata
    for i,path in enumerate(includes,1):groups[f'supplement-{i:02d}']=[path.resolve().relative_to(REPO)]
    output.mkdir(parents=True,exist_ok=False)
    write(output/'collection_index.json',index)
    partitions={}
    for name,roots in groups.items():
        chunks=partition_roots(roots)
        for i,chunk in enumerate(chunks,1):partitions[name if len(chunks)==1 else f'{name}-part-{i:02d}']=chunk
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(archive_one,output,name,paths) for name,paths in partitions.items()]
        archives=[future.result() for future in futures]
    for archive in archives:archive['url']=f'https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/{tag}/{archive["name"]}'
    catalog=dict(release_tag=tag,scope='Qualified physical captures and paired lighting, with original train/validation allocation',
                 physical_sequences=len(parents),physical_frames=index['physical_frame_count'],sequence_variants=index['sequence_variants'],
                 frame_views=index['observation_frame_views'],splits={split:sum(e['split']==split for e in index['samples']) for split in ('train','validation')},
                 archives=archives,extraction='Extract every archive at repository root. The collection index identifies canonical usable samples; capture staging is provenance, not additional sequences.',
                 omitted='Simulator installation, pretrained weights, unrelated projects, rejected RGB-D observations, and redundant raw replay images. Rejection diagnostics and qualified canonical RGB-D data are included.')
    write(output/'release_catalog.json',catalog)
    files=sorted(p for p in output.iterdir() if p.is_file())
    (output/'SHA256SUMS').write_text(''.join(f'{sha(path)}  {path.name}\n' for path in files))
    return catalog


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('physical-root','baseline-index','lighting-root','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--release-tag',required=True);p.add_argument('--include',type=Path,action='append',default=[])
    a=p.parse_args();result=prepare(a.physical_root.resolve(),a.baseline_index.resolve(),a.lighting_root.resolve(),a.output.resolve(),a.release_tag,a.include)
    print(json.dumps({k:result[k] for k in ('physical_sequences','physical_frames','sequence_variants','frame_views','splits')},indent=2))
