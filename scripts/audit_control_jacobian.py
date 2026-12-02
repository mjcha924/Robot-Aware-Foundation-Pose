"""Independently check recorded control-point Jacobians with finite-difference FK."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from omy_kinematics import typed_inventory
from robot_kinematics import KinematicTree


def audit(raw,inventory,samples=9):
    data=json.loads((raw/'diagnostics.json').read_text());names=data['joint_names']
    model=json.loads(inventory.read_text());model=model if 'base_link' in model else typed_inventory(model,names)
    tree=KinematicTree(model,names)
    rows=[r for r in data['frames'] if r.get('controller_diagnostic')]
    if len(rows)<2:raise ValueError('Insufficient recorded controller diagnostics')
    checked=[];epsilon=1e-6
    for index in np.unique(np.linspace(0,len(rows)-1,min(samples,len(rows)),dtype=int)):
        row=rows[index];d=row['controller_diagnostic'];q=np.array(d['joint_positions_before_step'],dtype=float)
        base=row['T_world_robot_base'];link=d['controlled_link_path'];offset=np.array(d['control_offset_local'])
        pose=tree.evaluate(q,base,full_paths=True)[link];point=pose[:3,3]+pose[:3,:3]@offset
        indices=[names.index(n) for n in d['active_joint_names']];expected=np.empty((6,len(indices)))
        for column,j in enumerate(indices):
            perturbed=q.copy();perturbed[j]+=epsilon
            moved=tree.evaluate(perturbed,base,full_paths=True)[link]
            expected[:3,column]=(moved[:3,3]+moved[:3,:3]@offset-point)/epsilon
            expected[3:,column]=Rotation.from_matrix(moved[:3,:3]@pose[:3,:3].T).as_rotvec()/epsilon
        actual=np.array(d['jacobian_world'],dtype=float)
        if actual.shape!=expected.shape or not np.isfinite(actual).all():raise ValueError('Invalid recorded Jacobian')
        linear=float(abs(actual[:3]-expected[:3]).max());angular=float(abs(actual[3:]-expected[3:]).max())
        point_error=float(np.linalg.norm(point-np.array(d['measured_control_point_before_step_m'])))
        checked.append(dict(frame=row['frame'],linear_max_absolute_error=linear,angular_max_absolute_error=angular,
            measured_control_point_fk_error_m=point_error,passed=linear<1e-4 and angular<1e-4 and point_error<1e-4))
    return dict(passed=all(r['passed'] for r in checked),checked_frames=len(checked),available_controller_frames=len(rows),
        finite_difference_step=epsilon,tolerance=1e-4,frames=checked,
        scope='Sampled controller linearization and measured point consistency. Existing all-frame FK and geometry gates remain separate; this is not proof of trajectory tracking accuracy.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path)
    p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    try:r=audit(a.raw,a.inventory)
    except Exception as e:r={'passed':False,'error':str(e)}
    with a.output.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
