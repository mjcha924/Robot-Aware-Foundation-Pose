import json,sys,numpy as np
from pathlib import Path
R=Path('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_newdata_001')
s,pols,m=sys.argv[1],sys.argv[2].split(','),sys.argv[3]
seq=json.loads((R/'sequences.json').read_text())[s]; p=Path(seq['path'])
pp=Path(json.loads((R/'sequences.json').read_text())[seq['parent']]['path']); vis=np.array([f['visible_fraction'] for f in json.loads((pp/'validation/geometry_replay.json').read_text())['frames']])
fr=[json.loads(l) for l in (p/'frames.jsonl').read_text().splitlines()]
obj=np.array([np.array(f['T_world_object_gt'])[:3,3] for f in fr]); eff=np.array([np.array(f['T_world_effector'])[:3,3] for f in fr])
rel=np.linalg.norm(obj-eff,axis=1); spd=np.r_[0,np.linalg.norm(np.diff(obj,axis=0),axis=1)*30*1000]
E={};P={}
for pol in pols:
    d=R/'eval/oracle'/pol/m/s
    E[pol]=np.array([json.loads(l)['symmetry_surface_error_m'] or 0 for l in (d/'frame_metrics.jsonl').read_text().splitlines()])*1000
    pf=d/'policy.jsonl'
    P[pol]={j['frame_index']:j for j in map(json.loads,pf.read_text().splitlines())} if pf.exists() else {}
step=int(sys.argv[4]) if len(sys.argv)>4 else 25
print('frame vis  objspd(mm/s) |obj-eff|mm '+' '.join(f'{p[:11]:>11s}' for p in pols)+'   h  closed mu_held(last pol)')
for i in range(0,len(fr),step):
    q=P[pols[-1]].get(i,{})
    print(f"{i:5d} {vis[i]:.2f} {spd[i]:8.0f} {rel[i]*1000:8.0f} "+' '.join(f'{E[p][i]:11.1f}' for p in pols)+f"  {q.get('hidden_fraction',float('nan')):.2f} {str(q.get('closed','')):5s} {q.get('mu_held',float('nan')):.2f}")
