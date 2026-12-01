"""Offline Panda URDF qualification: pin assets, inspect joints, test FK aperture.

This does not establish USD equivalence, collision quality, dynamics, or tracking.
No simulator startup or GPU required. The source package is never modified.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from robot_kinematics import KinematicTree

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'src'))
from data_generation.adapters import FrankaPandaAdapter


def inspect(urdf, package_root):
    urdf=Path(urdf).resolve();package_root=Path(package_root).resolve()
    root=ET.parse(urdf).getroot()
    if root.tag!='robot':raise ValueError('Expected a URDF robot')
    prefix='/Robot/'
    joints=[];names=[];limits={};mimic={}
    for node in root.findall('joint'):
        name=node.attrib['name'];kind=node.attrib['type']
        if kind not in ('revolute','prismatic','fixed'):raise ValueError('Unsupported URDF joint '+kind)
        origin=node.find('origin')
        attrs={} if origin is None else origin.attrib
        xyz=list(map(float,attrs.get('xyz','0 0 0').split()))
        rpy=list(map(float,attrs.get('rpy','0 0 0').split()))
        q=Rotation.from_euler('xyz',rpy).as_quat()
        joint={'path':prefix+'joints/'+name,'type':kind,
            'relationships':{'physics:body0':[prefix+node.find('parent').attrib['link']],
                             'physics:body1':[prefix+node.find('child').attrib['link']]},
            'attributes':{'physics:localPos0':xyz,'physics:localRot0':q[[3,0,1,2]].tolist(),
                          'physics:localPos1':[0,0,0],'physics:localRot1':[1,0,0,0]}}
        if kind!='fixed':
            names.append(name)
            joint['axis_vector']=list(map(float,node.find('axis').attrib['xyz'].split()))
            bound=node.find('limit')
            limits[name]={k:float(bound.attrib[k]) for k in ('lower','upper','velocity','effort')}
            joint['limits_si']=limits[name]
            if not all(np.isfinite(list(limits[name].values()))) or limits[name]['lower']>limits[name]['upper']:
                raise ValueError('Invalid joint limits')
            coupled=node.find('mimic')
            if coupled is not None:mimic[name]=dict(coupled.attrib)
        joints.append(joint)
    expected=set(FrankaPandaAdapter.arm_joints+FrankaPandaAdapter.finger_joints)
    if set(names)!=expected:raise ValueError('Asset does not match the Panda joint contract')
    for j in joints:
        name=j['path'].rsplit('/',1)[-1]
        expected_type='prismatic' if name in FrankaPandaAdapter.finger_joints else 'revolute' if name in FrankaPandaAdapter.arm_joints else 'fixed'
        if j['type']!=expected_type:raise ValueError('Unexpected Panda joint type')
    inventory={'base_link':prefix+FrankaPandaAdapter.base_link,'joints':joints,
               'joint_names':names,'joint_units':{n:'meters' if n in FrankaPandaAdapter.finger_joints else 'radians' for n in names},
               'mimic':mimic,'mimic_policy':'Require measured positions for both fingers; no label-derived state'}
    tree=KinematicTree(inventory,names)
    declared_links={prefix+node.attrib['name'] for node in root.findall('link')}
    if set(tree.links)!=declared_links:raise ValueError('Disconnected/unrepresented links')
    dependencies={}
    for mesh in root.findall('.//mesh'):
        source=mesh.attrib['filename']
        if not source.startswith('package://franka_description/'):
            raise ValueError('Unexpected mesh URI '+source)
        path=(package_root/source.removeprefix('package://franka_description/')).resolve()
        if not path.is_relative_to(package_root) or not path.is_file():raise ValueError('Missing/outside-package mesh '+source)
        dependencies[source]={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    # Numeric check of two independent prismatic measurements, at a valid arm pose.
    q=np.array([(limits[n]['lower']+limits[n]['upper'])/2 for n in names])
    for n in FrankaPandaAdapter.finger_joints:q[names.index(n)]=.04
    opened=tree.evaluate(q,np.eye(4))
    distance=np.linalg.norm(opened['panda_leftfinger'][:3,3]-opened['panda_rightfinger'][:3,3])
    if not np.isclose(distance,.08,atol=1e-8):raise ValueError('Open finger origins do not separate by 80 mm')
    for n in FrankaPandaAdapter.finger_joints:q[names.index(n)]=0
    closed=tree.evaluate(q,np.eye(4))
    if not np.allclose(closed['panda_leftfinger'],closed['panda_rightfinger'],atol=1e-8):raise ValueError('Closed finger joint frames differ')
    report={'static_checks_passed':True,'dynamic_qualified':False,'tracking_tested':False,
        'asset_kind':'URDF','asset_path':str(urdf),'asset_sha256':hashlib.sha256(urdf.read_bytes()).hexdigest(),
        'mesh_dependencies':dependencies,'joint_count':len(joints),'measured_dofs':len(names),
        'joint_types':{kind:sum(j['type']==kind for j in joints) for kind in ('revolute','prismatic','fixed')},
        'open_finger_origin_distance_m':float(distance),
        'scope':'URDF tree, declared meshes and numeric FK only; texture dependencies and asset terms require separate review',
        'remaining':['USD import and dependency pinning','measured-joint FK versus simulator poses',
                     'camera projection','noncontact sweep','physical grasp/transport','supported release','reader/tracker execution']}
    return inventory,report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--urdf',type=Path,required=True);p.add_argument('--package-root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    inventory,report=inspect(a.urdf,a.package_root)
    a.output.mkdir(parents=True,exist_ok=False)
    for name,data in [('joint_inventory.json',inventory),('report.json',report)]:
        (a.output/name).write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
