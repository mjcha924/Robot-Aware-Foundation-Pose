#!/usr/bin/env python3
"""TRAIN-only check of the stage-2 carry rule. Usage: check_carry_evidence.py <output.json>"""
# TRAIN only. CarryEvidence fed with GT world poses on visible frames (vis >= 0.1); judged on hidden frames
# (vis < 0.1) where the effector moves >= 1 mm: decision (closed AND carried) vs label (object follows hand).
import json,sys
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from robot_conditioned_pose.omy_sequence import open_sequence
from robot_conditioned_pose.tracking_policy import finger_closure, CarryEvidence
cal=json.load(open('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_policy_001/calibration.json'))
seqs=json.load(open('/home/a09/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/train_sequences.json'))
tp=fp=tn=fn=0; cl=dict(tp=0,fp=0,tn=0,fn=0)
for name,s in seqs.items():
    gr=Path(s)/'validation/geometry_replay.json'
    if not gr.exists(): continue
    vis=[f['visible_fraction'] for f in json.load(open(gr))['frames']]
    r=open_sequence(Path(s)); n=len(r.frames)
    cams=[np.array(f['T_world_camera']) for f in r.frames]
    ow=[cams[i]@r.target(i).double().numpy() for i in range(n)]
    ef=[r.effector_pose(i,'link6').double().numpy() for i in range(n)]
    ev=CarryEvidence()
    for i in range(n):
        if i and vis[i]<.1 and np.linalg.norm(ef[i][:3,3]-ef[i-1][:3,3])>=.001:
            mv=np.linalg.norm(ow[i][:3,3]-ow[i-1][:3,3])
            relc=np.linalg.norm((np.linalg.inv(ef[i])@ow[i])[:3,3]-(np.linalg.inv(ef[i-1])@ow[i-1])[:3,3])
            y=relc<mv
            closed=finger_closure(list(r.joint_names),r.robot_state(i)['joint_positions'],cal['fingers'])>cal['gripper_closed_threshold']
            d=closed and ev.carried
            tp+=d and y; fp+=d and not y; tn+=(not d) and not y; fn+=(not d) and y
            cl['tp']+=closed and y; cl['fp']+=closed and not y; cl['tn']+=(not closed) and not y; cl['fn']+=(not closed) and y
        if vis[i]>=.1: ev.update(ef[i],ow[i])
out=dict(rule='closed AND CarryEvidence(window 10, 5 mm), evidence fed with GT world poses on visible frames (best case)', closed_and_carried=dict(tp=int(tp),fp=int(fp),tn=int(tn),fn=int(fn),balanced_accuracy=(tp/max(tp+fn,1)+tn/max(tn+fp,1))/2), closed_only=dict({k:int(v) for k,v in cl.items()}, balanced_accuracy=(cl['tp']/max(cl['tp']+cl['fn'],1)+cl['tn']/max(cl['tn']+cl['fp'],1))/2), frames='train expansion clips with visibility labels; hidden = visible/amodal < 0.1; effector moved >= 1 mm; label = object displacement in effector frame < in world frame', note='train only; validation/test never read')
print(json.dumps(out,indent=1)); open(sys.argv[1],'x').write(json.dumps(out,indent=1))
