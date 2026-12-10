"""Deliver accepted samples with unique IDs and byte-verified observation payloads.

Per-attempt samples remain immutable. Preserve the prospective role and split;
deliver training and reserved validation as separate cohorts.
"""
import argparse
import json
import os
from pathlib import Path
import shutil

from audit_generation_diversity import audit,read
from audit_omy_expansion_delivery import audit as audit_sample
from package_generation_release import sha,write


def copy_sample(source,destination,identifier):
    if not identifier or Path(identifier).name!=identifier or identifier in ('.','..'):
        raise ValueError('Invalid sequence identity')
    if (source/'validation/cohort_delivery.json').exists():raise ValueError('Expected an original per-attempt sample')
    destination.mkdir(parents=True,exist_ok=False)
    original=read(source/'manifest.json');hashes={}
    for path in sorted(source.rglob('*')):
        if path.is_symlink():raise ValueError('Unexpected source symlink')
        if not path.is_file():continue
        relative=path.relative_to(source);target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True)
        # Mutable metadata/reports get their own inode. Observations, models and
        # encoded videos are immutable and can share storage safely.
        immutable=relative.parts[0] in ('rgb','depth','masks','mesh','robot') or path.suffix=='.mp4'
        if immutable:
            try:os.link(path,target)
            except OSError:shutil.copy2(path,target)
        else:shutil.copy2(path,target)
        if sha(path)!=sha(target):raise ValueError('Copy mismatch: '+str(relative))
        hashes[str(relative)]=sha(path)
    delivered=dict(original,sequence_id=identifier)
    write(destination/'manifest.json',delivered)
    if sha(source/'manifest.json')!=hashes['manifest.json']:
        raise ValueError('Source manifest changed during delivery')
    return dict(source_manifest_sha256=hashes.pop('manifest.json'),
        delivered_manifest_sha256=sha(destination/'manifest.json'),
        unchanged_files=hashes,manifest_changed_fields=['sequence_id'])


def deliver(runs,output,episodes=None):
    coverage=audit(runs);chosen=[a for a in coverage['attempt_details'] if a['selected_for_coverage']]
    if episodes is not None:
        # Explicit selection (e.g. the 2026-12-08 test2 set): spares and superseded retries stay undelivered.
        found={a['episode_id'] for a in chosen}
        if len(set(episodes))!=len(episodes) or set(episodes)-found:raise ValueError('Selected episodes missing or repeated: '+', '.join(sorted(set(episodes)-found)))
        chosen=[a for a in chosen if a['episode_id'] in set(episodes)]
    if not chosen:raise ValueError('No accepted samples')
    if len({a['episode_id'] for a in chosen})!=len(chosen):
        raise ValueError('Distinct physical parents reuse episode IDs; deliver them as separate named cohorts')
    roles=set();group_splits={}
    for a in chosen:
        e=read(Path(a['source'])/'episode.json')
        if (e['role'],e['split']) not in (('development','train'),('evaluation','validation'),('evaluation','test2')):raise ValueError('Unsupported dataset role/split')
        roles.add(e['role']);group_splits.setdefault(e['parent_group_id'],set()).add(e['split'])
    if len(roles)!=1 or any(len(s)!=1 for s in group_splits.values()):raise ValueError('Deliver training and reserved evaluation as separate cohorts')
    output.mkdir(parents=True,exist_ok=False);entries=[];payload={}
    for a in chosen:
        identifier=a['episode_id'];source=Path(a['source'])/'sample';target=output/identifier
        proof=copy_sample(source,target,identifier)
        stages=[s['name'] for s in read(Path(a['source'])/'status.json')['stages']]
        extra=['control_jacobian_audit.json'] if 'control_jacobian' in stages else []
        if 'camera_view' in read(Path(a['source'])/'episode.json'):extra.append('camera_view_audit.json')
        if 'self_collision' in stages:extra.append('self_collision_audit.json')
        if (Path(a['source'])/'raw/interval_selection.json').exists():extra.append('interval_selection.json')
        for filename in extra:
            original=Path(a['source'])/'raw'/filename
            if read(original).get('passed') is not True:raise ValueError('Additional capture audit did not pass: '+filename)
            destination=target/'validation'/filename
            if destination.exists():raise ValueError('Capture audit destination already exists')
            shutil.copy2(original,destination)
            proof.setdefault('additional_evidence',[]).append(dict(source=str(original),path=str(destination.relative_to(target)),sha256=sha(destination)))
        report=audit_sample(target)
        if report.get('passed') is not True:raise ValueError('Delivered sample failed: '+identifier)
        # The original acceptance reports are preserved byte-for-byte. Only the
        # sequence identity changes; all camera, physics, truth and sensor data
        # remain covered by their original reports plus this delivery audit.
        write(target/'validation/cohort_delivery.json',report)
        payload[identifier]=proof
        episode=read(Path(a['source'])/'episode.json')
        entry=dict(sequence_id=identifier,path=identifier,source=str(source),
            parent_group_id=a['parent_group_id'],factors=a['factors'],
            capture_config_sha256=a['capture_config_sha256'],
            acceptance_stages=stages,
            frames=a['measured']['selected_frames'],split=episode['split'],role=episode['role'],
            payload_identical=True,delivery_passed=True)
        entries.append(entry);print(identifier,entry['frames'],'frames; unique ID and delivery verified',flush=True)
    report=dict(passed=True,role=next(iter(roles)),samples=entries,sequence_count=len(entries),
        frame_count=sum(e['frames'] for e in entries),
        original_acceptance_reports_preserved=True,manifest_changes=['sequence_id'],
        note='New unique sequence identities for collection use. All observations/labels/models are byte-identical to accepted sources; no resimulation or relabeling. Training accuracy and held-out generalization remain unevaluated.')
    write(output/'cohort.json',report);write(output/'payload_checksums.json',payload)
    write(output/'splits.json',{split:[e['sequence_id'] for e in entries if e['split']==split] for split in ('train','validation','test',*sorted({e['split'] for e in entries}-{'train','validation','test'}))})
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('runs',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True)
    p.add_argument('--episodes',type=Path,help='JSON array of episode IDs to deliver; every one must be an accepted attempt in the runs')
    a=p.parse_args();r=deliver(a.runs,a.output,json.loads(a.episodes.read_text()) if a.episodes else None)
    print(json.dumps({k:r[k] for k in ('passed','sequence_count','frame_count')},indent=2))
