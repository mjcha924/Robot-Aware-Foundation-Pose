"""Check shared FK and inference isolation on delivered train/validation samples.

Does not execute tracking, render new images, or read held-out test samples.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from robot_kinematics import KinematicTree
from omy_kinematics import typed_inventory
from read_omy_tracking_sample import read_tracking_input


def audit(dataset):
    legacy_path=dataset/'reader/omy_kinematics.py'
    spec=importlib.util.spec_from_file_location('delivered_omy_fk',legacy_path)
    legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
    results=[];skipped_test=0
    for path in sorted(dataset.glob('*/manifest.json')):
        manifest=json.loads(path.read_text());meta=manifest.get('omy_tracking')
        if not meta:continue
        if meta['split']=='test':skipped_test+=1;continue
        root=path.parent
        inventory=json.loads((root/meta['joint_inventory']).read_text())
        tree=KinematicTree(typed_inventory(inventory,meta['joint_names']),meta['joint_names'])
        observations=[json.loads(line) for line in (root/meta['robot_observations_file']).read_text().splitlines()]
        truth=[json.loads(line) for line in (root/'frames.jsonl').read_text().splitlines()]
        if not observations or len(observations)!=len(truth):raise ValueError('Missing/mismatched observations')
        max_translation=max_rotation=max_legacy=0.
        for index,(row,gt) in enumerate(zip(observations,truth)):
            if row['frame_id']!=gt['frame_id']:raise ValueError('Misaligned frame IDs')
            poses=tree.evaluate(row['joint_positions'],row['T_world_robot_base'])
            if set(poses)!=set(gt['T_world_robot_links']):raise ValueError('Link sets differ')
            predicted=np.stack([poses[n] for n in sorted(poses)])
            measured=np.stack([gt['T_world_robot_links'][n] for n in sorted(poses)])
            max_translation=max(max_translation,float(np.linalg.norm(predicted[:,:3,3]-measured[:,:3,3],axis=1).max()))
            angles=Rotation.from_matrix(predicted[:,:3,:3]@measured[:,:3,:3].transpose(0,2,1)).magnitude()
            max_rotation=max(max_rotation,float(np.rad2deg(angles).max()))
            if index in (0,len(observations)//2,len(observations)-1):
                original=legacy.forward_kinematics(inventory,meta['joint_names'],row['joint_positions'],row['T_world_robot_base'])
                max_legacy=max(max_legacy,max(float(np.abs(poses[n]-original[n]).max()) for n in poses))
        original_open=Path.open
        def guarded_open(self,*args,**kwargs):
            if self.name=='frames.jsonl' or 'validation' in self.parts or 'masks' in self.parts:
                raise AssertionError('Inference reader accessed privileged data')
            return original_open(self,*args,**kwargs)
        try:
            Path.open=guarded_open
            for index in (0,len(observations)//2,len(observations)-1):
                sample=read_tracking_input(root,index,np.eye(4))
                if sample['joint_positions'].shape!=(len(meta['joint_names']),):raise ValueError('Bad joint shape')
        finally:Path.open=original_open
        results.append({'sequence':root.name,'frames':len(observations),'max_translation_m':max_translation,
                        'max_rotation_deg':max_rotation,'legacy_max_abs_difference':max_legacy,
                        'inference_isolation_passed':True,
                        'passed':max_translation<=.001 and max_rotation<=.1 and max_legacy<=1e-10})
    return {'dataset':str(dataset),'passed':bool(results) and all(r['passed'] for r in results),
            'sequences':len(results),'frames':sum(r['frames'] for r in results),'test_samples_skipped':skipped_test,
            'scope':'All-frame measured-joint FK vs recorded simulator links; legacy numeric parity and reader isolation at three frames per clip',
            'results':results}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Choose a fresh report path')
    reports=[audit(dataset) for dataset in a.dataset]
    result={'passed':all(r['passed'] for r in reports),'datasets':reports}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x') as stream:json.dump(result,stream,indent=2)
    print(json.dumps({'passed':result['passed'],'sequences':sum(r['sequences'] for r in reports),'frames':sum(r['frames'] for r in reports)},indent=2))
    raise SystemExit(0 if result['passed'] else 1)


if __name__=='__main__':main()
