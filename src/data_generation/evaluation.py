"""Prospective family reservation without rewriting historical dataset splits."""
import hashlib,json
from pathlib import Path


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def family(entry):
    f=entry.get('factors',entry)
    return '/'.join((f['robot'],f['object'],f.get('motion',entry.get('design',{}).get('motion','baseline'))))


def reserve_families(historical, planned):
    historical_families={family(e) for e in historical['samples'] if e['split']=='train'}
    historical_reserved={family(e) for e in historical['samples'] if e['split'] in ('validation','test')}
    allocations={};ids=set();groups={}
    for e in planned:
        if e['episode_id'] in ids:raise ValueError('Duplicate prospective episode ID')
        ids.add(e['episode_id']);f=family(e);split=e['split']
        if (e['role'],split) not in (('development','train'),('evaluation','validation')):raise ValueError('Invalid role/split')
        allocations.setdefault(f,set()).add(split);groups.setdefault(e['parent_group_id'],set()).add(split)
        if split=='validation' and f in historical_families:raise ValueError('Reserved family overlaps historical training collection: '+f)
        if split=='train' and f in historical_reserved:raise ValueError('Training family overlaps historical reserved collection: '+f)
        if any(v['split']!=split or v['parent_group_id']!=e['parent_group_id'] for v in e['variants']):raise ValueError('Variant leakage')
    if any(len(s)!=1 for s in (*allocations.values(),*groups.values())):raise ValueError('Physical family/group crosses splits')
    return dict(passed=True,planned_sequences=len(planned),families={k:next(iter(v)) for k,v in sorted(allocations.items())},
                historical_training_families=sorted(historical_families),
                historical_reserved_families=sorted(historical_reserved),
                scope='Family disjointness from the supplied generation collection; does not certify disjointness from unknown pretraining data.')
