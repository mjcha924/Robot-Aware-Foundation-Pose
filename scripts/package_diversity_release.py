"""Prepare verified release archives from completed diversity runs (no upload)."""
import argparse
from collections import defaultdict
import concurrent.futures
import json
from pathlib import Path

from audit_generation_diversity import audit,read
from package_generation_release import REPO,archive_one,sha,write


def prepare(runs,output,tag,include,cohort=None):
    groups=defaultdict(list);metadata=[]
    for run in runs:
        run=run.resolve()
        if not (run/'summary.json').is_file():raise ValueError('Run is incomplete: '+str(run))
        metadata.extend(p.relative_to(REPO) for p in run.iterdir() if p.is_file())
        for status in sorted(run.glob('*/status.json')):
            root=status.parent;result=read(status);episode=read(root/'episode.json')
            if result.get('accepted') is True:
                key='-'.join([episode['robot'],episode['object'],episode['scenario']])
                groups[key].append(root.relative_to(REPO))
            else:
                # Keep diagnostics/commands/checks without silently publishing
                # rejected imagery as accepted training observations.
                for path in root.rglob('*'):
                    if path.is_file() and path.suffix in ('.json','.jsonl','.log','.py','.txt'):
                        metadata.append(path.relative_to(REPO))
    groups['run-evidence']=metadata
    for i,path in enumerate(include):
        if not path.exists():raise FileNotFoundError(path)
        groups[f'supplement-{i+1:02d}']=[path.resolve().relative_to(REPO)]
    report=audit(runs)
    delivery=None
    if cohort is not None:
        cohort=cohort.resolve();delivery=read(cohort/'cohort.json')
        if delivery.get('passed') is not True:raise ValueError('Cohort delivery did not pass')
        expected={a['episode_id'] for a in report['attempt_details'] if a['selected_for_coverage']}
        actual={e['sequence_id'] for e in delivery['samples']}
        if actual!=expected or len(actual)!=len(delivery['samples']):
            raise ValueError('Cohort must contain exactly the deduplicated accepted captures')
        for entry in delivery['samples']:
            identifier=entry['sequence_id']
            if Path(identifier).name!=identifier or entry['path']!=identifier:
                raise ValueError('Invalid cohort sample path')
            sample=cohort/identifier
            if read(sample/'manifest.json')['sequence_id']!=identifier:
                raise ValueError('Delivered sequence identity mismatch')
            if read(sample/'validation/cohort_delivery.json').get('passed') is not True:
                raise ValueError('Sample delivery did not pass')
            factors=entry['factors'];key='dataset-'+'-'.join(factors[k] for k in ('robot','object','scenario'))
            groups[key].append(sample.relative_to(REPO))
        groups['dataset-index']=[p.relative_to(REPO) for p in cohort.iterdir() if p.is_file()]
    output.mkdir(parents=True,exist_ok=False)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(archive_one,output,name,paths) for name,paths in groups.items()]
        archives=[f.result() for f in futures]
    for entry in archives:
        entry['url']=f'https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/{tag}/{entry["name"]}'
    summary={k:report[k] for k in ('planned_captures','attempts','accepted_unique_captures','accepted_physical_recipe_groups','selected_frames','selected_seconds')}
    catalog=dict(release_tag=tag,role='development qualification',summary=summary,archives=archives,
        extraction='Extract archives at repository root; outputs/... paths are retained. See the gallery README for dependencies and scope.',
        omitted='Installed/downloaded simulator dependencies, earlier releases, private feedback, weights, and unrelated work. Rejected attempts include diagnostic evidence but not their complete RGB-D imagery.',
        interpretation='Physical recipe groups are accounting units. Supplement archives are explicitly separate evidence/replays; they do not add to the accepted sample counts.')
    if delivery is not None:
        catalog['dataset_delivery']={k:delivery[k] for k in ('sequence_count','frame_count','passed','manifest_changes')}
        catalog['dataset_delivery']['root']=str(cohort.relative_to(REPO))
        catalog['dataset_delivery']['instructions']='Use dataset-* archives for uniquely identified training samples and their index. Other capture archives preserve the original qualification staging/provenance, not additional sequences.'
    write(output/'release_catalog.json',catalog)
    write(output/'coverage.json',report)
    files=sorted(p for p in output.iterdir() if p.is_file())
    (output/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files))
    return catalog


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('runs',type=Path,nargs='+')
    p.add_argument('--output',type=Path,required=True);p.add_argument('--release-tag',required=True)
    p.add_argument('--include',type=Path,action='append',default=[])
    p.add_argument('--cohort',type=Path,help='Verified unique-ID delivery produced by deliver_generation_cohort.py')
    a=p.parse_args();print(json.dumps(prepare(a.runs,a.output,a.release_tag,a.include,a.cohort),indent=2))
