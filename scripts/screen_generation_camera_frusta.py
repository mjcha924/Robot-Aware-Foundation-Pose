"""CPU-only target framing screen over recorded poses; not occlusion acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'src'))
from data_generation.cameras import VIEWPOINTS,view_spec,resolve_camera,camera_world_matrix
from data_generation.adapters import get_adapter


def framing(vertices,world_poses,K,world_camera,width,height):
    vertices=np.asarray(vertices,dtype=float);poses=np.asarray(world_poses,dtype=float)
    K=np.asarray(K,dtype=float);camera=np.asarray(world_camera,dtype=float)
    if vertices.ndim!=2 or vertices.shape[1]!=3 or len(vertices)==0 or poses.ndim!=3 or poses.shape[1:]!=(4,4) or len(poses)==0:
        raise ValueError('Expected nonempty mesh vertices and pose sequence')
    if any(not np.isfinite(v).all() for v in (vertices,poses,K,camera)) or K.shape!=(3,3) or camera.shape!=(4,4):
        raise ValueError('Invalid calibration or geometry')
    if width<2 or height<2 or K[0,0]<=0 or K[1,1]<=0 or not np.allclose(K[2],[0,0,1]):
        raise ValueError('Expected pinhole image calibration')
    target_camera=np.linalg.inv(camera)@poses
    outside=[];minimum_depth=float('inf');minimum_margin=float('inf')
    for begin in range(0,len(poses),32):
        t=target_camera[begin:begin+32]
        points=np.einsum('fij,vj->fvi',t[:,:3,:3],vertices)+t[:,None,:3,3]
        depth=points[:,:,2];minimum_depth=min(minimum_depth,float(depth.min()))
        positive=(depth>1e-6).all(axis=1)
        projected=points@K.T
        uv=projected[:,:,:2]/np.where(depth[:,:,None]>1e-6,depth[:,:,None],1.)
        margin=np.stack((uv[:,:,0],width-1-uv[:,:,0],uv[:,:,1],height-1-uv[:,:,1])).min(axis=(0,2))
        minimum_margin=min(minimum_margin,float(margin.min()))
        outside.extend((begin+np.flatnonzero(~positive|(margin<0))).tolist())
    return {'frames':len(poses),'all_target_vertices_inside':not outside,
            'outside_frame_indices':outside,'minimum_optical_depth_m':minimum_depth,
            'minimum_projected_edge_margin_px':minimum_margin,
            'note':'Mesh projection only. Does not measure robot/scene occlusion, image agreement or physical behavior.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cohort',type=Path,required=True,help='Accepted cohort with original capture configs still available at its recorded source paths')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--viewpoints',nargs='+',choices=list(VIEWPOINTS),default=list(VIEWPOINTS))
    a=p.parse_args();cohort=json.loads((a.cohort/'cohort.json').read_text())
    if len(set(a.viewpoints))!=len(a.viewpoints):p.error('Duplicate viewpoints')
    if cohort.get('passed') is not True:raise ValueError('Expected accepted unique-ID cohort')
    report={'protocol':'recorded_target_mesh_frustum_screen','accepted_for_training':False,
            'independent_episode_increment':0,'source_cohort':str(a.cohort),'samples':[]}
    for entry in cohort['samples']:
        sample=a.cohort/entry['path'];source=Path(entry['source']).parent
        episode=json.loads((source/'episode.json').read_text());config=json.loads((source.parent/'capture_config.json').read_text())
        base=get_adapter(episode['robot'],config).camera_parameters(episode)
        manifest=json.loads((sample/'manifest.json').read_text())
        mesh=sample/manifest['mesh']['path']
        vertices=np.unique([list(map(float,line.split()[1:4])) for line in mesh.read_text().splitlines() if line.startswith('v ')],axis=0)
        rows=[json.loads(line) for line in (sample/'frames.jsonl').read_text().splitlines()]
        if len(rows)!=manifest['frame_count']:raise ValueError('Incomplete source poses')
        poses=np.asarray([r['T_world_object_gt'] for r in rows])@manifest['mesh']['T_object_mesh']
        result={'sequence_id':entry['sequence_id'],'frames':len(rows),'mesh_sha256':hashlib.sha256(mesh.read_bytes()).hexdigest(),
                'frames_sha256':hashlib.sha256((sample/'frames.jsonl').read_bytes()).hexdigest(),'views':{}}
        for name in a.viewpoints:
            camera=resolve_camera(base,view_spec(name));t=camera_world_matrix(camera['eye'],camera['look'])
            result['views'][name]=dict(framing(vertices,poses,manifest['camera']['K'],t,manifest['image']['width'],manifest['image']['height']),
                                       T_world_camera=t.tolist())
        report['samples'].append(result)
    report['source_frames']=sum(s['frames'] for s in report['samples'])
    report['frame_view_checks']=sum(v['frames'] for s in report['samples'] for v in s['views'].values())
    report['all_target_vertices_inside']=all(v['all_target_vertices_inside'] for s in report['samples'] for v in s['views'].values())
    with a.output.open('x') as stream:json.dump(report,stream,indent=2);stream.write('\n')
    print(json.dumps({k:v for k,v in report.items() if k!='samples'},indent=2))


if __name__=='__main__':main()
