"""CPU-only approximate camera proposals from captured geometry; not acceptance.

Uses dense projected robot vertices with dilation for screening only. Every
proposal must be recaptured and checked with simulator masks and geometry replay.
"""
import argparse,json
from pathlib import Path
import numpy as np
import cv2


def vertices(path):
    return np.array([[float(x) for x in line.split()[1:4]] for line in path.read_text().splitlines() if line.startswith('v ')])

p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--model',type=Path,required=True);p.add_argument('--fine',action='store_true');p.add_argument('--frame',type=int,default=360);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
d=json.loads((a.source/'diagnostics.json').read_text());row=d['frames'][a.frame]
robot_root=Path('outputs/omy_robot_geometry_001');robot=json.loads((robot_root/'manifest.json').read_text())
cloud=[]
for link in robot['links']:
    if link['name'] in ['world','link1','link2']:continue
    v=vertices(robot_root/link['path']);t=np.array(row['T_world_robot_links'][link['name']]);cloud.append(v@t[:3,:3].T+t[:3,3])
robot_points=np.concatenate(cloud)[::3]
v=vertices(a.model/'object.obj');t=np.array(row['target_usd_world']);target=v@t[:3,:3].T+t[:3,3];center=(target.min(0)+target.max(0))/2
k=np.array(json.loads((a.source/'camera.json').read_text())['K'])*.25;k[2,2]=1
results=[]
for elevation in (range(60,86,2) if a.fine else [35,45,55,65,75]):
 for azimuth in (range(-90,91,3) if a.fine else range(-150,91,15)):
    e,z=np.deg2rad([elevation,azimuth]);eye=center+1.5*np.array([np.cos(e)*np.cos(z),np.cos(e)*np.sin(z),np.sin(e)])
    forward=(center-eye);forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);down=np.cross(forward,right);rotation=np.stack([right,down,forward])
    tc=(target-eye)@rotation.T;rc=(robot_points-eye)@rotation.T
    def project(points):return np.rint((points[:,:2]/points[:,2:])*[k[0,0],k[1,1]]+[k[0,2],k[1,2]]).astype(np.int32)
    uv=project(tc);mask=np.zeros((120,160),np.uint8);cv2.fillConvexPoly(mask,cv2.convexHull(uv),1)
    rc=rc[(rc[:,2]>.01)&(rc[:,2]<tc[:,2].min())];ruv=project(rc);ruv=ruv[(ruv[:,0]>=0)&(ruv[:,0]<160)&(ruv[:,1]>=0)&(ruv[:,1]<120)]
    rm=np.zeros_like(mask);rm[ruv[:,1],ruv[:,0]]=1;rm=cv2.dilate(rm,np.ones((3,3),np.uint8))
    area=mask.sum();uncovered=int(((rm==0)&(mask>0)).sum());results.append({'eye':eye.tolist(),'look':center.tolist(),'azimuth_deg':azimuth,'elevation_deg':elevation,'approximate_uncovered_fraction':float(uncovered/area) if area else 1})
results.sort(key=lambda x:x['approximate_uncovered_fraction'])
with a.output.open('x') as f:json.dump({'warning':'Approximate CPU screening only; no full-occlusion claim. Keep robot trajectory fixed while testing changed camera.','source':str(a.source),'frame':a.frame,'proposals':results[:15]},f,indent=2)
print(json.dumps(results[:5],indent=2))
