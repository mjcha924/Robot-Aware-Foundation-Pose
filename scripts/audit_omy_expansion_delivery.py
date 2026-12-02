"""Independent per-sample delivery audit: decode media, FK and reader isolation."""
import argparse,json
from pathlib import Path
import numpy as np
import imageio_ffmpeg
from scipy.spatial.transform import Rotation
from omy_kinematics import forward_kinematics
from read_omy_tracking_sample import read_tracking_input
from check_omy_joint_limits import audit_sample


def audit_fixed_camera(observations,truth):
    observed=np.asarray([row['T_world_camera'] for row in observations])
    labelled=np.asarray([row['T_world_camera'] for row in truth])
    if observed.shape!=(len(observations),4,4) or labelled.shape!=observed.shape or not len(observations):
        raise ValueError('Invalid camera transform inventory')
    if not np.allclose(observed,observed[0],atol=1e-9,rtol=0):
        raise ValueError('Camera moves within the sequence')
    if not np.allclose(observed,labelled,atol=1e-9,rtol=0):
        raise ValueError('Observation/label camera calibration mismatch')


def audit(root):
    root=Path(root);m=json.loads((root/'manifest.json').read_text());n=m['frame_count'];meta=m.get('robot_tracking',m.get('omy_tracking'))
    rows=[json.loads(s) for s in (root/'frames.jsonl').read_text().splitlines()]
    obs=[json.loads(s) for s in (root/'robot_observations.jsonl').read_text().splitlines()]
    prev=json.loads((root/'previous_robot_state.json').read_text())
    if len(rows)!=n or len(obs)!=n:raise ValueError('Frame count mismatch')
    audit_fixed_camera(obs,rows)
    expected=[f'{i:06d}' for i in range(n)]
    if [r['frame_id'] for r in rows]!=expected or [r['frame_id'] for r in obs]!=expected:raise ValueError('Frame identity mismatch')
    for folder in ['rgb','depth','masks']:
        if sorted(p.stem for p in (root/folder).glob('*.png'))!=expected:raise ValueError('Modality frames differ: '+folder)
    times=np.array([prev['timestamp_s']]+[r['timestamp_s'] for r in obs])
    if not np.allclose(np.diff(times),1/30,atol=1e-6,rtol=0):raise ValueError('Timestamp discontinuity')
    inventory=json.loads((root/meta['joint_inventory']).read_text());max_t=max_r=0.
    for observed,truth in zip(obs,rows):
        if abs(observed['timestamp_s']-truth['timestamp_s'])>1e-9:raise ValueError('Observation/label time mismatch')
        transforms=forward_kinematics(inventory,meta['joint_names'],observed['joint_positions'],observed['T_world_robot_base'])
        if set(transforms)!=set(truth['T_world_robot_links']):raise ValueError('Link inventory mismatch')
        for name,t in transforms.items():
            gt=np.array(truth['T_world_robot_links'][name]);max_t=max(max_t,float(np.linalg.norm(t[:3,3]-gt[:3,3])));max_r=max(max_r,float(np.rad2deg(Rotation.from_matrix(t[:3,:3]@gt[:3,:3].T).magnitude())))
    if max_t>.001 or max_r>.1:raise ValueError('FK disagrees with simulator links')
    limits=audit_sample(root)
    if not limits['passed']:raise ValueError('Joint limit failure')
    videos={}
    for name in ['review.mp4','validation/geometry_overlay.mp4']:
        reader=imageio_ffmpeg.read_frames(str(root/name),pix_fmt='rgb24');header=next(reader)
        count=sum(1 for _ in reader)
        if count!=n or abs(header['fps']-30)>.01:raise ValueError('Video frame count or rate mismatch: '+name)
        videos[name]={'frames':count,'fps':header['fps']}
    original=Path.open
    def guarded(path,*args,**kwargs):
        if path.name=='frames.jsonl' or 'validation' in path.parts or 'masks' in path.parts:raise AssertionError('Privileged file access: '+str(path))
        return original(path,*args,**kwargs)
    try:
        Path.open=guarded
        for i in [0,n//2,n-1]:
            s=read_tracking_input(root,i,np.eye(4))
            if s['rgb'].shape!=(480,640,3) or s['depth_m'].shape!=(480,640):raise ValueError('Reader image dimensions')
    finally:Path.open=original
    return {'passed':True,'frames':n,'fk_max_translation_m':max_t,'fk_max_rotation_deg':max_r,'reader_privileged_access_blocked':True,'reader_indices':[0,n//2,n-1],'all_frame_observation_fk_audited':True,'fixed_camera_all_frames':True,'videos':videos}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sample',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    try:report=audit(a.sample)
    except Exception as error:report={'passed':False,'error':str(error)}
    with a.output.open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)
