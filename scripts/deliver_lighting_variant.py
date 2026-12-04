"""Qualify and deliver a lighting derivative without reusing parent RGB caches."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
REPO=Path(__file__).resolve().parents[1];sys.path[:0]=[str(REPO/'src'),str(REPO/'scripts')]
from data_generation.lighting_delivery import qualify,read,sha
from audit_omy_expansion_delivery import audit


def preserve(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    if source.is_symlink():raise ValueError('Unexpected source symlink')
    try:os.link(source,target)
    except OSError:shutil.copy2(source,target)


def deliver(parent,replay,output,policy):
    parent=Path(parent);replay=Path(replay);output=Path(output)
    if output.exists():raise FileExistsError(output)
    report=qualify(parent,replay,policy)
    if not report['passed']:
        (replay/'qualification_rejection.json').write_text(json.dumps(report,indent=2)+'\n')
        raise ValueError('Lighting appearance qualification failed; see qualification_rejection.json')
    output.mkdir(parents=True);sample=parent/'sample';inherited={}
    # Whitelist: no prior RGB features, inference caches or photometric acceptance
    # are silently copied. Original physical evidence is explicitly namespaced.
    for name in ('depth','masks','mesh','robot'):
        for p in sorted((sample/name).rglob('*')):
            if p.is_file():
                rel=p.relative_to(sample);preserve(p,output/rel);inherited[str(rel)]=sha(p)
    for name in ('cam_K.txt','frames.jsonl','robot_observations.jsonl','previous_robot_state.json'):
        preserve(sample/name,output/name);inherited[name]=sha(sample/name)
    for p in sorted((sample/'validation').rglob('*')):
        if p.is_file():preserve(p,output/'validation/parent'/p.relative_to(sample/'validation'))
    preserve(sample/'validation/geometry_overlay.mp4',output/'validation/geometry_overlay.mp4')
    for p in sorted((replay/'rgb').glob('*.png')):
        if sha(p)!=report['replay_payload_sha256']['rgb/'+p.name]:raise ValueError('Replay RGB changed after qualification')
        preserve(p,output/'rgb'/p.name)
    manifest=read(sample/'manifest.json');identifier=report['episode_id']+'__lighting_'+report['variant']['lighting']['name']
    manifest['sequence_id']=identifier
    meta=manifest.get('robot_tracking',manifest.get('omy_tracking'));meta.update(status='lighting_delivery_pending',accepted=False)
    # These scene fields describe the physical parent, not the lighting override.
    meta['scene_metadata']['path']='validation/parent/capture_scene.usda'
    manifest['lighting_derivative']=dict(schema_version=1,parent_sequence_id=report['episode_id'],parent_group_id=report['parent_group_id'],
        variant=report['variant'],physics_resimulated=False,independent_episode_increment=0,
        rgb_source='recorded-state lighting replay',geometry_modalities='byte-identical parent depth/masks/poses',
        geometry_overlay='Inherited parent geometry audit; not a rendering of the new illumination',
        inherited_evidence='validation/parent',qualification='validation/lighting_qualification.json',
        feature_cache_policy='No RGB-derived caches included. Consumers must regenerate features and key caches by sequence identity and RGB payload digest.',
        rgb_payload_sha256=__import__('hashlib').sha256(json.dumps({k:v for k,v in report['replay_payload_sha256'].items() if k.startswith('rgb/')},sort_keys=True).encode()).hexdigest())
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report['inherited_payload_sha256']=inherited
    for rel,h in inherited.items():
        if sha(output/rel)!=h:raise ValueError('Inherited payload changed')
    (output/'validation/lighting_qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    shutil.copy2(replay/'replay_report.json',output/'validation/replay_report.json')
    shutil.copy2(replay/'replay_snapshot.py',output/'validation/replay_snapshot.py')
    shutil.copy2(replay/'lighting_config.json',output/'validation/lighting_config.json')
    subprocess.run([sys.executable,str(REPO/'scripts/validate_isaac_export.py'),str(output)],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,str(REPO/'scripts/encode_omy_review.py'),str(output)],check=True,stdout=subprocess.DEVNULL)
    delivery=audit(output)
    if not delivery['passed']:raise ValueError('Delivery audit failed')
    (output/'validation/lighting_delivery.json').write_text(json.dumps(delivery,indent=2)+'\n')
    meta.update(status='accepted_lighting_derivative',accepted=True)
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return dict(sequence_id=identifier,frames=report['frames'],parent_sequence_id=report['episode_id'],parent_group_id=report['parent_group_id'],
                split=report['split'],role=report['role'],lighting=report['variant']['lighting']['name'],passed=True,
                appearance_qualified=True,delivery_passed=True,independent_episode_increment=0,
                temporal=report['temporal'],path=str(output))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--parent',type=Path,required=True);p.add_argument('--replay',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--policy',type=Path,default=REPO/'configs/generation/lighting_acceptance.json');a=p.parse_args()
    result=deliver(a.parent,a.replay,a.output,a.policy)
    (a.output/'lighting_status.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
