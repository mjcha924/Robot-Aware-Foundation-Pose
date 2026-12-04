"""Resume-safe lighting qualification for an explicit accepted collection index."""
import argparse,datetime,json,os,shutil,subprocess,sys
from pathlib import Path
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'src'))
from data_generation.lighting_delivery import read,sha


def local_source(source):
    path=Path(source)
    if path.exists():return path
    if 'outputs' in path.parts:return REPO.joinpath(*path.parts[path.parts.index('outputs'):])
    raise FileNotFoundError(source)


def make_plan(collection,lighting):
    entries=read(collection)['samples'];targets=[];groups={}
    for entry in entries:
        sample=REPO/entry['path'];cohort=read(sample.parent/'cohort.json')
        matches=[e for e in cohort['samples'] if e['sequence_id']==entry['sequence_id']]
        if len(matches)!=1:raise ValueError('Ambiguous parent in cohort')
        parent=local_source(matches[0]['source']).parent;episode=read(parent/'episode.json');status=read(parent/'status.json')
        if not status['accepted'] or episode['episode_id']!=entry['sequence_id'] or episode['parent_group_id']!=entry['parent_group_id'] or episode['split']!=entry['split']:raise ValueError('Collection/parent mismatch')
        groups.setdefault(episode['parent_group_id'],set()).add(episode['split'])
        for name in lighting:
            variants=[(i,v) for i,v in enumerate(episode['variants']) if i>0 and v['lighting']['name']==name]
            if len(variants)!=1:raise ValueError('Requested lighting is not uniquely planned: '+name)
            index,variant=variants[0]
            targets.append(dict(sequence_id=episode['episode_id']+'__lighting_'+name,parent=str(parent.resolve()),
                parent_sequence_id=entry['sequence_id'],parent_group_id=entry['parent_group_id'],split=entry['split'],role=entry['role'],
                factors=entry['factors'],conservative_motion_family=entry['conservative_motion_family'],lighting=name,variant_index=index,
                frames=entry['frames'],parent_manifest_sha256=sha(parent/'sample/manifest.json'),parent_episode_sha256=sha(parent/'episode.json')))
    if any(len(v)!=1 for v in groups.values()) or len({t['sequence_id'] for t in targets})!=len(targets):raise ValueError('Split leakage or duplicate sequence IDs')
    return dict(schema_version=1,collection_sha256=sha(collection),parent_sequences=len(entries),target_derivatives=len(targets),
                target_frames=sum(t['frames'] for t in targets),lighting=lighting,targets=targets)


def execute(collection,output,python,lighting,resume=False,limit=None):
    output=Path(output).resolve();plan=make_plan(collection,lighting)
    sources=['scripts/replay_generation.py','scripts/deliver_lighting_variant.py','scripts/run_lighting_cohort.py','src/data_generation/lighting_delivery.py','src/data_generation/lighting.py','src/data_generation/replay.py','configs/generation/lighting_acceptance.json']
    implementation={name:sha(REPO/name) for name in sources}
    if output.exists():
        if not resume or read(output/'plan.json')!=plan or read(output/'implementation.json')['sha256']!=implementation:raise ValueError('Resume requires the identical collection/plan')
    else:
        output.mkdir(parents=True);(output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        (output/'implementation.json').write_text(json.dumps({'sha256':implementation,'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()},indent=2)+'\n')
    for folder in ('replays','dataset','logs','failed_deliveries'):(output/folder).mkdir(exist_ok=True)
    results=[]
    def checkpoint(state):
        data=dict(status=state,updated_at=datetime.datetime.now().astimezone().isoformat(),planned=plan['target_derivatives'],
                  accepted=len(results),frames=sum(r['frames'] for r in results),physical_parent_sequences=plan['parent_sequences'],independent_episode_increment=0,results=results)
        temporary=output/'progress.tmp';temporary.write_text(json.dumps(data,indent=2)+'\n');temporary.replace(output/'progress.json')
    def run(args,log):
        with log.open('x') as f:subprocess.run(args,cwd=REPO,stdout=f,stderr=subprocess.STDOUT,check=True)
    try:
        for target in plan['targets']:
            identifier=target['sequence_id'];parent=Path(target['parent']);destination=output/'dataset'/identifier
            if sha(parent/'sample/manifest.json')!=target['parent_manifest_sha256'] or sha(parent/'episode.json')!=target['parent_episode_sha256']:raise ValueError('Parent changed')
            seal=destination/'delivery_checksums.json'
            if seal.exists():
                for name,h in read(seal).items():
                    if sha(destination/name)!=h:raise ValueError('Completed derivative changed: '+name)
                result=read(destination/'lighting_status.json')
                if not result['passed'] or result['sequence_id']!=identifier or result['frames']!=target['frames']:raise ValueError('Invalid completion marker')
                results.append(dict(result,factors=target['factors'],conservative_motion_family=target['conservative_motion_family']));checkpoint('running');continue
            if limit is not None and len(results)>=limit:break
            if shutil.disk_usage(output).free<5*1024**3:raise RuntimeError('Less than 5 GiB free; stopped before next variant')
            if destination.exists():
                index=1
                while (output/'failed_deliveries'/f'{identifier}_{index}').exists():index+=1
                destination.rename(output/'failed_deliveries'/f'{identifier}_{index}')
            replay_root=output/'replays'/identifier;replay_root.mkdir(exist_ok=True)
            complete=[p for p in sorted(replay_root.glob('attempt_*')) if (p/'replay_report.json').exists()]
            if complete:replay=complete[-1]
            else:
                attempt=len(list(replay_root.glob('attempt_*')))+1;replay=replay_root/f'attempt_{attempt:02d}'
                print('RENDER',identifier,flush=True)
                run([python,str(REPO/'scripts/replay_generation.py'),'--parent',str(parent),'--variant-index',str(target['variant_index']),'--output',str(replay)],output/'logs'/f'{identifier}_render_{attempt:02d}.log')
            print('QUALIFY',identifier,flush=True)
            attempt=len(list((output/'logs').glob(identifier+'_delivery_*.log')))+1
            run([sys.executable,str(REPO/'scripts/deliver_lighting_variant.py'),'--parent',str(parent),'--replay',str(replay),'--output',str(destination)],output/'logs'/f'{identifier}_delivery_{attempt:02d}.log')
            result=read(destination/'lighting_status.json')
            if not result['passed'] or result['frames']!=target['frames']:raise ValueError('Incomplete lighting delivery')
            hashes={str(p.relative_to(destination)):sha(p) for p in sorted(destination.rglob('*')) if p.is_file()}
            seal.write_text(json.dumps(hashes,indent=2)+'\n')
            results.append(dict(result,factors=target['factors'],conservative_motion_family=target['conservative_motion_family']));checkpoint('running')
            print('ACCEPTED',identifier,result['frames'],'frames;',len(results),'/',len(plan['targets']),flush=True)
        complete=len(results)==len(plan['targets']);checkpoint('complete' if complete else 'limited_run')
        if complete:
            report=dict(passed=True,sequence_count=len(results),frame_count=sum(r['frames'] for r in results),physical_parent_sequences=plan['parent_sequences'],independent_episode_increment=0,samples=results)
            (output/'dataset/cohort.json').write_text(json.dumps(report,indent=2)+'\n')
        return complete
    except BaseException:
        checkpoint('stopped_with_error');raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--collection',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--isaac-python',required=True);p.add_argument('--lighting',nargs='+',default=['weak_diffuse','side']);p.add_argument('--resume',action='store_true');p.add_argument('--limit',type=int)
    a=p.parse_args();execute(a.collection,a.output,a.isaac_python,a.lighting,a.resume,a.limit)
