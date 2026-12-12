import json, sys, numpy as np
from pathlib import Path
R=Path('/home/a09/mj-projects/omy-tracking-dataset')
G=R/'docs/generation/request-20261208'
P=lambda p: Path(p) if Path(p).is_absolute() else R/p
def load(p):
    E=[];O=[];C=None
    with open(P(p)/'frames.jsonl') as f:
        for l in f:
            d=json.loads(l)
            E.append(np.array(d['T_world_effector'])[:3,3]); O.append(np.array(d['T_world_object_gt'])[:3,3])
            if C is None: C=np.array(d['T_world_camera'])[:3,3]
    return np.array(E),np.array(O),C
srcs={}
for x in json.load(open(G/'collection_index_train.json'))['samples']: srcs[('req-train',x['sequence_id'])]=x['path']
for r in json.load(open('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_scaleup_001/pool_v2/pool.json'))['sequences']: srcs[('C-pool-'+r['split'],r['name'])]=r['path']
for k,v in json.load(open('/home/a09/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/train_sequences.json')).items(): srcs[('A-old86',k)]=v
robot=lambda n: 'franka' if 'franka' in n else 'omy'
cache={}
for k,p in srcs.items():
    try: cache[k]=load(p)
    except Exception as e: print('skip',k,e,file=sys.stderr)
out=[]
for x in json.load(open(G/'collection_index_test2.json'))['samples']:
    t=x['sequence_id']; A=load(x['path']); res=[]
    for k,B in cache.items():
        if robot(k[1])!=robot(t): continue
        m=min(len(A[0]),len(B[0]))
        if abs(len(A[0])-len(B[0]))>0.1*m: continue
        de=np.linalg.norm(A[0][:m]-B[0][:m],axis=1).max()*1000; do=np.linalg.norm(A[1][:m]-B[1][:m],axis=1).max()*1000
        if de<20: res.append(dict(src=k[0],name=k[1],eff_max_mm=round(de,1),obj_max_mm=round(do,1),cam_mm=round(float(np.linalg.norm(A[2]-B[2]))*1000)))
    out.append(dict(test2=t,scenario=x['factors']['scenario'],twins=sorted(res,key=lambda r:r['eff_max_mm'])))
json.dump(out,open(sys.argv[1],'w'),indent=1)
for o in out:
    tw=o['twins']; srcset=sorted({r['src'] for r in tw})
    best=tw[0] if tw else None
    print(f"{o['test2'][:62]:62s} {o['scenario'][:22]:22s} n={len(tw):2d} {srcset} " + (f"best eff {best['eff_max_mm']} obj {best['obj_max_mm']} cam {best['cam_mm']} {best['src']}:{best['name'][:40]}" if best else ''))
