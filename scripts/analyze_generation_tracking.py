"""Audit completed frozen tracker runs and report parent-paired lighting effects."""
import argparse,collections,importlib,json,re,subprocess,sys
from pathlib import Path
import numpy as np
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'src'))
from data_generation.evaluation import sha


def source_equivalence(checkout, observed, expected):
    """An added postprocessing script cannot change already-generated tracker runs."""
    if not all(isinstance(c,str) and re.fullmatch('[0-9a-f]{40}',c) for c in (observed,expected)):
        raise ValueError('Invalid source commit')
    changed=subprocess.check_output(['git','diff','--name-only',observed,expected],cwd=checkout,text=True).splitlines()
    if any(name!='scripts/analyze_newdata.py' for name in changed):
        raise ValueError('Tracker runtime changed between evaluation commits')
    return dict(observed=observed,frozen=expected,changed_files=changed,
                reason='Exact commit' if observed==expected else 'Only offline analysis script changed; tracker runtime identical')


def validate_records(frames, metrics, poses):
    """Join by source identity, not just a plausible number of output rows."""
    if len(frames)<2 or len(metrics)!=len(frames) or len(poses)!=len(frames):
        raise ValueError('Incomplete evaluation')
    for i,frame in enumerate(frames):
        for record in (metrics[i],poses[i]):
            if record.get('frame_index')!=i or record.get('frame_id')!=frame['frame_id']:
                raise ValueError('Misordered or mismatched evaluation frame')
        error=metrics[i].get('symmetry_surface_error_m')
        if type(error) not in (int,float) or not np.isfinite(error) or error<0:
            raise ValueError('Invalid metric values')
        pose=np.asarray(poses[i].get('T_camera_mesh'),dtype=float)
        if pose.shape!=(4,4) or not np.isfinite(pose).all():
            raise ValueError('Invalid tracked pose')


def analyze(collection,eval_root,checkout,protocol,output):
    collection=Path(collection);eval_root=Path(eval_root);checkout=Path(checkout);output=Path(output)
    index=json.loads(collection.read_text());contract=json.loads(Path(protocol).read_text());tracking=contract['tracking']
    for path,digest in tracking['files_sha256'].items():
        if sha(checkout/path)!=digest:raise ValueError('Frozen evaluation implementation/input changed: '+path)
    sys.path[:0]=[str(checkout/'scripts'),str(checkout/'src')]
    source=importlib.import_module('analyze_newdata');run_row=importlib.import_module('analyze_frame_gate').run_row
    entries={e['sequence_id']:e for e in index['samples']}
    if len(entries)!=len(index['samples']):raise ValueError('Duplicate sequence IDs')
    models=tracking['models'];rows=[];missing=[];evidence=[];truths={};provenance={}
    for identifier,entry in entries.items():
        sample=REPO/entry['path'];parent=entry.get('physical_parent_sequence_id',identifier)
        if parent not in entries:raise ValueError('Missing physical parent')
        if entry['split']!=entries[parent]['split'] or entry['parent_group_id']!=entries[parent]['parent_group_id']:
            raise ValueError('Derivative crosses its parent allocation')
        frames=[json.loads(line) for line in (sample/'frames.jsonl').read_text().splitlines()]
        if len(frames)!=entry['frames']:raise ValueError('Collection frame count mismatch')
        truths[identifier]=source.DerivedTruth(sample,REPO/entries[parent]['path'])
        for model in models:
            folder=eval_root/'eval/oracle/static'/model/identifier
            paths=[folder/name for name in ('summary.json','poses.jsonl','frame_metrics.jsonl')]
            if not all(p.is_file() for p in paths):missing.append(dict(sequence_id=identifier,model=model));continue
            summary=json.loads(paths[0].read_text());metrics=[json.loads(l) for l in paths[2].read_text().splitlines()]
            poses=[json.loads(l) for l in paths[1].read_text().splitlines()]
            observed=summary.get('source_commit')
            if observed not in provenance:provenance[observed]=source_equivalence(checkout,observed,tracking['git_commit'])
            expected_checkpoint=None if model=='foundationpose' else tracking['files_sha256'][f'outputs/omy_frame_gate_002/training/{model}/best.pt']
            if (summary['initialization']!='oracle-first-frame' or summary['policy']!='static' or summary['iterations']!=2 or
                summary.get('source_dirty_diff_sha256') is not None or
                summary.get('checkpoint_sha256')!=expected_checkpoint or summary.get('pretrained_sha256')!=tracking['files_sha256']['third_party/FoundationPose/weights/2023-10-28-18-33-37/model_best.pth']):raise ValueError('Evaluation protocol mismatch: '+str(folder))
            validate_records(frames,metrics,poses)
            for name in ('manifest.json','frames.jsonl'):
                if summary['inputs'][name]!=sha(sample/name):raise ValueError('Evaluation used different source data: '+identifier)
            measured=run_row(folder,truths[identifier]);measured.pop('recovery',None)
            rows.append(dict(sequence_id=identifier,model=model,physical_parent=parent,lighting=entry['lighting'],
                             factors=entry['factors'],split=entry['split'],**measured,
                             failed=measured['mean_mm']>10 or measured['final_mm']>50))
            evidence.append(dict(sequence_id=identifier,model=model,files={str(p.relative_to(eval_root)):sha(p) for p in paths}))
        print(identifier,'analyzed',flush=True)
    output.mkdir(parents=True,exist_ok=False)
    keyed={(r['sequence_id'],r['model']):r for r in rows};tables=[];paired=[]
    for robot in sorted({e['factors']['robot'] for e in entries.values()}):
        for light in index['lighting']:
            selected=[e['sequence_id'] for e in entries.values() if e['factors']['robot']==robot and e['lighting']==light]
            for family,models_in_family in [('FoundationPose',['foundationpose']),('geometry-none',models[1:])]:
                records=[keyed.get((s,m)) for m in models_in_family for s in selected]
                if not records or any(r is None for r in records):continue
                tables.append(dict(robot=robot,lighting=light,model=family,sequences=len(selected),model_runs=len(records),
                    mean_mm=float(np.mean([r['mean_mm'] for r in records])),rotation_deg=float(np.mean([r['rot_deg'] for r in records])),
                    adds_mm=float(np.mean([r['adds_mm'] for r in records])),failure_runs=sum(r['failed'] for r in records)))
        for light in [l for l in index['lighting'] if l!='baseline']:
            derivatives=[e for e in entries.values() if e['factors']['robot']==robot and e['lighting']==light]
            for model in models:
                pairs=[(keyed.get((e['sequence_id'],model)),keyed.get((e['physical_parent_sequence_id'],model))) for e in derivatives]
                if not pairs or any(a is None or b is None for a,b in pairs):continue
                paired.append(dict(robot=robot,lighting=light,model=model,physical_pairs=len(pairs),
                    delta_mean_mm=float(np.mean([a['mean_mm']-b['mean_mm'] for a,b in pairs]))))
    result=dict(complete=not missing,scope='Static-policy frozen-checkpoint evaluation; dataset allocation reported as supplied, oracle-first-frame initialization',
                collection_sha256=sha(collection),protocol_sha256=sha(protocol),models=models,
                expected_runs=len(entries)*len(models),completed_runs=len(rows),missing=missing,rows=rows,tables=tables,paired_lighting=paired,
                failure_definition=tracking['failure_definition'],evaluation_source_commit=tracking['git_commit'],source_equivalence=list(provenance.values()))
    (output/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    (output/'input_hashes.json').write_text(json.dumps(evidence,indent=2)+'\n')
    text=['# Frozen tracker results across lighting and robots','',f'Completed **{len(rows)}/{result["expected_runs"]} model-sequence runs**; missing: {len(missing)}. Each sequence is weighted equally within its robot/lighting group; the trained-model row averages three frozen training seeds.','',
          'Initialization supplies the true first-frame pose, which is excluded from tracking means. These results do not test registration or establish unbiased real-world performance. Dataset roles remain those in the supplied index.',
          'Source commits and verified equivalence are recorded in results.json. An earlier commit is accepted only when the entire repository diff changes solely the offline analyze_newdata.py script; weights and source data are independently hashed.','',
          '| Robot | Lighting | Model | Sequences | Surface error mm | Rotation deg | ADD-S mm | Failed model-sequence runs |','| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for r in tables:text.append(f'| {r["robot"]} | {r["lighting"]} | {r["model"]} | {r["sequences"]} | {r["mean_mm"]:.3f} | {r["rotation_deg"]:.2f} | {r["adds_mm"]:.3f} | {r["failure_runs"]}/{r["model_runs"]} |')
    text+=['','Failure means average tracked-frame surface error > 10 mm or final-frame error > 50 mm. The failure denominator includes each model seed separately. Primary surface error uses declared mesh symmetries; raw rotation and ADD-S are supplementary.','',
           '## Paired lighting effect','', 'Positive values mean higher error than the same physical parent under baseline lighting. Views of one parent are correlated observations.','',
           '| Robot | Light | Model | Parent pairs | Change in mean surface error mm |','| --- | --- | --- | ---: | ---: |']
    for r in paired:text.append(f'| {r["robot"]} | {r["lighting"]} | {r["model"]} | {r["physical_pairs"]} | {r["delta_mean_mm"]:+.3f} |')
    text+=['','## Largest mean errors','', '| Sequence | Model | Mean surface error mm | Final error mm |','| --- | --- | ---: | ---: |']
    for r in sorted(rows,key=lambda r:r['mean_mm'],reverse=True)[:20]:text.append(f'| {r["sequence_id"]} | {r["model"]} | {r["mean_mm"]:.3f} | {r["final_mm"]:.3f} |')
    (output/'README.md').write_text('\n'.join(text)+'\n');return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('collection','eval-root','checkout','protocol','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();r=analyze(a.collection,a.eval_root,a.checkout,a.protocol,a.output)
    print(json.dumps({k:r[k] for k in ('complete','expected_runs','completed_runs')},indent=2))
