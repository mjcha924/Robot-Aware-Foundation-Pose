"""Report measured generation cost; includes rejected attempts without double counting."""
import argparse
import json
from pathlib import Path


def report(root):
    root = Path(root)
    captures = []
    for path in sorted(root.rglob('*.resources.json')):
        data = json.loads(path.read_text())
        captures.append({'report':str(path),'wall_seconds':data['wall_seconds'],
                         'capture_completed':data['exit_code']==0 and data['required_artifacts_present'],
                         'peak_sampled_whole_gpu_MiB':data['peak_sampled_whole_gpu_MiB']})
    pipelines = []
    for path in sorted(root.rglob('status.json')):
        data = json.loads(path.read_text())
        if not isinstance(data,list):
            continue
        for row in data:
            if isinstance(row,dict) and 'wall_seconds' in row:
                pipelines.append({'status_file':str(path),'run_id':row.get('run_id'),
                                  'object':row.get('object'),'status':row.get('status'),
                                  'wall_seconds':row['wall_seconds']})
    logical = physical = files = 0
    seen = set()
    for path in root.rglob('*'):
        if path.is_file():
            stat = path.stat()
            logical += stat.st_size
            files += 1
            identity = (stat.st_dev,stat.st_ino)
            if identity not in seen:
                physical += stat.st_blocks*512
                seen.add(identity)
    return {'capture_attempts_measured':len(captures),
            'capture_wall_hours':sum(row['wall_seconds'] for row in captures)/3600,
            'pipeline_attempts_measured':len(pipelines),
            'pipeline_wall_hours':sum(row['wall_seconds'] for row in pipelines)/3600,
            'peak_sampled_whole_gpu_MiB':max((row['peak_sampled_whole_gpu_MiB'] or 0 for row in captures),default=0),
            'files':files,'logical_bytes':logical,'allocated_bytes_unique_inodes':physical,
            'scope':str(root),
            'notes':[
                'Capture time is a subset of pipeline time: do not add these totals.',
                'Pipeline time includes capture, replay, validation and encoding when recorded by the coordinator.',
                'Includes both accepted and rejected attempts with measurement records; active attempts are incomplete.',
                'GPU memory is sampled whole-device usage, including desktop and other processes.',
                'GPU wall time is not GPU utilization time. No monetary rate or electricity price was assumed.',
                'Disk allocation deduplicates hard links within this root; excludes other output roots.'
            ],'captures':captures,'pipelines':pipelines}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();result=report(args.root)
    with args.output.open('x') as stream:json.dump(result,stream,indent=2)
    print(json.dumps({key:value for key,value in result.items() if key not in ('captures','pipelines')},indent=2))
