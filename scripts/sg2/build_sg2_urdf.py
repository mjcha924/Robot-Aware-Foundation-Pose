"""Expand the pinned ROBOTIS SG2 Rev.1 follower Xacro to URDF without a ROS install.

`$(find pkg)` is resolved through a stand-in ament index that knows only the pinned
checkouts given on the command line. Mesh URIs are rewritten to absolute paths so
the Isaac Sim importer does not need ROS package lookup. The record lists the
source commits, Xacro arguments, and output hash.

Install xacro outside the Isaac environment, e.g.
  python -m pip install --target <dir> xacro==2.1.2
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types
import xml.etree.ElementTree as ET

XACRO = 'ffw_description/urdf/ffw_sg2_rev1_follower/ffw_sg2_follower.urdf.xacro'
CHECKED_IN = 'ffw_description/urdf/ffw_sg2_rev1_follower/ffw_sg2_follower.urdf'


def commit(path):
    return subprocess.run(['git', '-C', str(path), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def kinematic_elements(path):
    root = ET.parse(path).getroot()
    out = {}
    for e in root:
        if e.tag not in ('link', 'joint'):
            continue
        for mesh in e.iter('mesh'):  # mesh location is not kinematics
            mesh.attrib.pop('filename', None)
        out[(e.tag, e.get('name'))] = ' '.join(ET.tostring(e, encoding='unicode').split())
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ai-worker', type=Path, required=True, help='ROBOTIS-GIT/ai_worker checkout')
    p.add_argument('--realsense', type=Path, required=True, help='IntelRealSense/realsense-ros checkout')
    p.add_argument('--xacro-path', type=Path, required=True, help='Directory holding the xacro package')
    p.add_argument('--expected-commit', default='05ccdf91b75beb63721a43eca0659f5ec512d2a2')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    ai, rs = a.ai_worker.resolve(), a.realsense.resolve()
    if commit(ai) != a.expected_commit:
        p.error(f'ai_worker is at {commit(ai)}, plan pins {a.expected_commit}')
    packages = {'ffw_description': ai/'ffw_description', 'ffw_bringup': ai/'ffw_bringup',
                'realsense2_description': rs/'realsense2_description'}
    index = types.ModuleType('ament_index_python')
    index.packages = types.ModuleType('ament_index_python.packages')
    index.packages.get_package_share_directory = lambda name: str(packages[name])
    sys.modules.update({'ament_index_python': index, 'ament_index_python.packages': index.packages})
    sys.path.insert(0, str(a.xacro_path.resolve()))
    import xacro
    from importlib.metadata import version
    a.output.mkdir(parents=True, exist_ok=False)
    expanded = a.output/'ffw_sg2_follower_xacro.urdf'
    sys.argv = ['xacro', str(ai/XACRO), '-o', str(expanded)]  # default arguments (use_sim:=false, prefix:='')
    xacro.main()
    text = expanded.read_text()
    for name, path in packages.items():
        text = text.replace(f'package://{name}/', f'{path}/')
    if 'package://' in text:
        raise ValueError('Unresolved package URI remains')
    resolved = a.output/'ffw_sg2_follower.urdf'
    resolved.write_text(text)
    missing = sorted({m.get('filename') for m in ET.parse(resolved).getroot().iter('mesh') if not Path(m.get('filename').removeprefix('file://')).is_file()})
    ours, theirs = kinematic_elements(resolved), kinematic_elements(ai/CHECKED_IN)
    record = {
        'robot': 'ROBOTIS AI Worker SG2 Rev.1 follower',
        'sources': {'ai_worker': {'url': 'https://github.com/ROBOTIS-GIT/ai_worker', 'commit': commit(ai)},
                    'realsense2_description': {'url': 'https://github.com/IntelRealSense/realsense-ros', 'commit': commit(rs),
                                               'note': 'Only wrist D405 camera meshes/frames; not the head camera'}},
        'xacro': {'file': XACRO, 'version': version('xacro'), 'arguments': 'defaults: use_sim=false, use_mock_hardware=false, '
                  'mock_sensor_commands=false, prefix="", model=ffw_sg2_rev1_follower, ros2_control_type=ffw_sg2_follower'},
        'mesh_uris': 'package:// and file:// rewritten to absolute paths of the pinned checkouts',
        'missing_meshes': missing,
        'checked_in_urdf_comparison': {
            'elements': len(ours), 'only_expanded': sorted(map(list, set(ours)-set(theirs))),
            'only_checked_in': sorted(map(list, set(theirs)-set(ours))),
            'differ_excluding_mesh_paths': sorted(list(k) for k in ours if k in theirs and ours[k] != theirs[k])},
        'outputs': {expanded.name: sha(expanded), resolved.name: sha(resolved)},
    }
    record['passed'] = not missing and not any(record['checked_in_urdf_comparison'][k] for k in ('only_expanded', 'only_checked_in', 'differ_excluding_mesh_paths'))
    (a.output/'urdf_record.json').write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps({k: record[k] for k in ('passed', 'missing_meshes', 'checked_in_urdf_comparison')}, indent=1))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
