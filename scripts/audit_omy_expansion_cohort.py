"""Inventory qualified expansion slots; fail final audit unless all 90 are present.

Diagnostic folders outside the configured output root cannot fill cohort slots.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


def audit(config, root):
    slots={r['run_id']:r for r in config['runs']}
    if len(slots)!=90:raise ValueError('Expected 90 distinct source slots')
    accepted={};issues=[];parents=defaultdict(set);source_hashes=defaultdict(list);generation_hashes=defaultdict(list)
    for path in sorted(root.rglob('manifest.json')):
        manifest=json.loads(path.read_text());sid=manifest.get('sequence_id')
        if sid not in slots:continue
        report=path.parent/'validation/expansion_acceptance.json'
        if not report.exists():continue
        result=json.loads(report.read_text())
        if not result.get('passed'):continue
        slot=slots[sid];meta=manifest['omy_tracking'];errors=[]
        for name in ('seed','split','object'):
            if meta[name]!=slot[name]:errors.append(name+' mismatch')
        if result.get('scenario')!=slot['scenario']:errors.append('scenario mismatch')
        if meta['parent_group']!=sid:errors.append('source parent must match independent slot')
        if not result.get('checks') or not all(result['checks'].values()):errors.append('failed/empty checks')
        if sid in accepted:errors.append('multiple accepted attempts for slot; select explicitly')
        if errors:issues.append({'sample':str(path.parent),'errors':errors});continue
        accepted[sid]={'path':str(path.parent),'split':meta['split'],'scenario':slot['scenario'],'object':meta['object'],'seed':meta['seed'],
                      'manifest_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        parents[meta['parent_group']].add(meta['split'])
        source_hashes[manifest['source']['parent_diagnostics_sha256']].append(sid)
        arguments={key:value for key,value in meta['generation_arguments'].items() if key not in ('seed','output','no_gif')}
        generation_hashes[hashlib.sha256(json.dumps(arguments,sort_keys=True).encode()).hexdigest()].append(sid)
    for parent,splits in parents.items():
        if len(splits)>1:issues.append({'parent_split_leakage':parent})
    for digest,ids in source_hashes.items():
        if len(ids)>1:issues.append({'reused_source_capture':ids,'sha256':digest})
    for digest,ids in generation_hashes.items():
        if len(ids)>1:issues.append({'identical_generation_arguments_except_seed_and_output':ids,'sha256':digest})
    counts=dict(Counter(r['split'] for r in accepted.values()))
    return {'complete':len(accepted)==90 and not issues and counts=={'train':54,'validation':18,'test':18},
            'accepted_count':len(accepted),'required_count':90,'split_counts':counts,
            'scenario_counts':dict(Counter(r['scenario'] for r in accepted.values())),
            'accepted':accepted,'missing_slots':sorted(set(slots)-set(accepted)),'issues':issues,
            'scope':'Selection inventory only; final delivery additionally needs file checksums, media decoding and independent geometry/input audits.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,default=Path('configs/omy_tracking/expansion_90_20261129.json'))
    p.add_argument('--output',type=Path,required=True);p.add_argument('--require-complete',action='store_true');a=p.parse_args()
    config=json.loads(a.config.read_text());report=audit(config,Path(config['output_root']))
    with a.output.open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k not in ('accepted','missing_slots')},indent=2))
    raise SystemExit(1 if a.require_complete and not report['complete'] else 0)
