"""Plan, preflight, or capture explicitly selected episodes with their allocated split."""
import argparse
import json
from pathlib import Path
import sys

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'src'))
from data_generation.plan import load_plan
from data_generation.runner import execute, preflight


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--mode',choices=['plan','preflight','capture'],default='plan')
    p.add_argument('--capture-config',type=Path,default=REPO/'configs/omy_tracking/pilot_capture.json')
    p.add_argument('--episode',action='append',default=[])
    p.add_argument('--episode-file',type=Path,help='JSON array of explicit capture episode IDs')
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    plan=load_plan(a.plan)
    if a.mode=='plan':
        print(json.dumps(plan,indent=2));return 0
    config=json.loads(a.capture_config.read_text())
    if a.mode=='preflight':
        report=preflight(REPO,plan,config);print(json.dumps(report,indent=2));return 0 if report['passed'] else 1
    if a.episode_file:
        ids=json.loads(a.episode_file.read_text())
        if not isinstance(ids,list) or not ids or any(not isinstance(x,str) for x in ids) or len(ids)!=len(set(ids)):
            p.error('--episode-file must contain a nonempty array of unique string IDs')
        a.episode.extend(ids)
    if not a.output or not a.episode:p.error('capture requires fresh --output and explicit --episode IDs')
    report=execute(REPO,a.output.resolve(),plan,config,a.episode)
    print(json.dumps(report,indent=2))
    return 0 if report['accepted']==report['attempted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
