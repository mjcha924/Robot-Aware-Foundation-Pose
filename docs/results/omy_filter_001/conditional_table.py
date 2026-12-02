import json, numpy as np, sys
from scipy import stats
rows=[json.loads(l) for l in open(sys.argv[1])]
B=[0,.2,.4,.6,.7,.8,.85,.9,.95,1.0001]
print('| h | frames (pred<5mm) | meas trans p50/p90/p99 mm | P(meas >10mm) | P(meas worse than pred) | per-axis std mm (all / inliers<10mm) | t dof |')
print('|---|---:|---|---:|---:|---|---:|')
for lo,hi in zip(B[:-1],B[1:]):
    s=[r for r in rows if lo<=r['h']<hi and r['p_t']<5]
    if not s: continue
    z=np.array([r['z_t'] for r in s]); p=np.array([r['p_t'] for r in s]); res=np.concatenate([r['z_res'] for r in s])
    inl=np.concatenate([r['z_res'] for r in s if r['z_t']<10])
    dof=stats.t.fit(res,floc=0)[0]
    print(f'| {lo:.2f}-{min(hi,1):.2f} | {len(s)} | {np.percentile(z,50):.1f} / {np.percentile(z,90):.1f} / {np.percentile(z,99):.1f} | {np.mean(z>10):.3f} | {np.mean(z>p):.2f} | {res.std():.2f} / {inl.std():.2f} | {dof:.1f} |')
