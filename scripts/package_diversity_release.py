"""Prepare verified release archives from completed diversity runs (no upload)."""
import argparse
from collections import defaultdict
import concurrent.futures
import json
from pathlib import Path

from audit_generation_diversity import audit,read
from package_generation_release import REPO,archive_one,sha,write


def prepare(runs,output,tag,include):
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
    write(output/'release_catalog.json',catalog)
    write(output/'coverage.json',report)
    files=sorted(p for p in output.iterdir() if p.is_file())
    (output/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files))
    return catalog


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('runs',type=Path,nargs='+')
    p.add_argument('--output',type=Path,required=True);p.add_argument('--release-tag',required=True)
    p.add_argument('--include',type=Path,action='append',default=[])
    a=p.parse_args();print(json.dumps(prepare(a.runs,a.output,a.release_tag,a.include),indent=2))
