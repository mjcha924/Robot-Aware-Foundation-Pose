import json,sys,numpy as np
from pathlib import Path
from PIL import Image
R=Path('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_newdata_001')
seqs=json.loads((R/'sequences.json').read_text())
res=json.loads((R/'analysis/results.json').read_text())['rows']
out={}
for s,v in seqs.items():
    if v['lighting']!='original': continue
    p=Path(v['path']); fr=[json.loads(l) for l in (p/'frames.jsonl').read_text().splitlines()]
    n=len(fr); idx=range(0,n,max(1,n//40))
    dist=[];area=[]
    for i in idx:
        Tc=np.array(fr[i]['T_world_camera']);To=np.array(fr[i]['T_world_object_gt'])
        dist.append(np.linalg.norm(To[:3,3]-Tc[:3,3]))
        area.append((np.array(Image.open(p/'masks'/f'{i:06d}.png'))>0).sum())
    vis=np.array([f['visible_fraction'] for f in json.loads((p/'validation/geometry_replay.json').read_text())['frames']])
    e={k:res[f'{k}/{s}']['mean_mm'] for k in ['static/geometry-none-s42','imm-bias-sf/geometry-none-s42','imm-corr/foundationpose','static/foundationpose']}
    out[s]=dict(robot=v['robot'],dist=float(np.median(dist)),area_med=float(np.median(area)),area_min=float(np.min(area)),vis_mean=float(vis.mean()),hid85=float((vis<0.15).mean()),**e)
for s,o in sorted(out.items(),key=lambda x:-x[1]['static/geometry-none-s42']):
    print(f"{s[:62]:62s} {o['robot']:6s} d={o['dist']:.2f} A={o['area_med']:6.0f} Amin={o['area_min']:5.0f} vis={o['vis_mean']:.2f} hid={o['hid85']:.2f} | gS={o['static/geometry-none-s42']:6.1f} gF={o['imm-bias-sf/geometry-none-s42']:6.1f} fpS={o['static/foundationpose']:6.1f} fpC={o['imm-corr/foundationpose']:6.1f}")
json.dump(out,open(sys.argv[1],'w'),indent=1)
