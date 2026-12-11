"""Convert the expanded SG2 Rev.1 follower URDF to USD with Isaac Sim's URDF importer and inventory it.

The record keeps the importer version and every non-default setting, the output
hash, and what the imported stage actually contains for the base, head, ZED
left optical frame, right arm, and right gripper (paths, joint types, axes,
limits, mimic schema, mesh counts and stage units). Nothing is tuned here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO/'scripts'), str(REPO/'src')]

REQUIRED = ['base_link', 'head_link1', 'head_link2', 'zed_camera_link', 'zed_camera_center', 'zed_left_camera_frame',
            'zed_left_camera_optical_frame', *[f'arm_r_link{i}' for i in range(1, 8)], 'gripper_r_rh_p12_rn_base',
            'gripper_r_rh_p12_rn_r1', 'gripper_r_rh_p12_rn_r2', 'gripper_r_rh_p12_rn_l1', 'gripper_r_rh_p12_rn_l2']
SETTINGS = dict(fix_base=True, merge_fixed_joints=False, merge_mesh=False, collision_from_visuals=False,
                collision_type='Convex Hull', allow_self_collision=False)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--urdf', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--inspect', type=Path, help='Inventory an existing import (its top .usda) instead of importing')
    a = p.parse_args()
    if not a.inspect:
        a.output.mkdir(parents=True, exist_ok=False)
    from isaacsim import SimulationApp
    app = SimulationApp({'headless': True})
    try:
        import omni.kit.app
        manager = omni.kit.app.get_app().get_extension_manager()
        manager.set_extension_enabled_immediate('isaacsim.asset.importer.urdf', True)
        ext_id = manager.get_enabled_extension_id('isaacsim.asset.importer.urdf')
        from isaacsim.asset.importer.urdf import URDFImporter, URDFImporterConfig
        from pxr import Usd, UsdGeom, UsdPhysics
        if a.inspect:
            usd = a.inspect.resolve()
        else:
            config = URDFImporterConfig(urdf_path=str(a.urdf.resolve()), usd_path=str((a.output/'usd').resolve()), **SETTINGS)
            usd = Path(URDFImporter(config).import_urdf())
        stage = Usd.Stage.Open(str(usd))
        # The importer leaves the Physics variant unselected ("none"); captures select "physx".
        stage.SetEditTarget(stage.GetSessionLayer())
        stage.GetDefaultPrim().GetVariantSet('Physics').SetVariantSelection('physx')
        prims = list(Usd.PrimRange(stage.GetPseudoRoot(), Usd.TraverseInstanceProxies()))
        links = {}
        for prim in prims:
            if prim.HasAPI(UsdPhysics.RigidBodyAPI):
                links.setdefault(prim.GetName(), []).append(str(prim.GetPath()))
        # Frames without inertia (e.g. optical frames) are not rigid bodies; find them as joint children.
        for prim in prims:
            if prim.IsA(UsdPhysics.Joint):
                for target in UsdPhysics.Joint(prim).GetBody1Rel().GetTargets():
                    links.setdefault(target.name, [])
                    if str(target) not in links[target.name]:
                        links[target.name].append(str(target))
        joints = []
        for prim in prims:
            if not prim.IsA(UsdPhysics.Joint):
                continue
            j = UsdPhysics.Joint(prim)
            kind = ('revolute' if prim.IsA(UsdPhysics.RevoluteJoint) else 'prismatic' if prim.IsA(UsdPhysics.PrismaticJoint)
                    else 'fixed' if prim.IsA(UsdPhysics.FixedJoint) else prim.GetTypeName())
            row = {'name': prim.GetName(), 'path': str(prim.GetPath()), 'type': kind,
                   'body0': list(map(str, j.GetBody0Rel().GetTargets())), 'body1': list(map(str, j.GetBody1Rel().GetTargets())),
                   'applied_schemas': list(prim.GetAppliedSchemas())}
            if kind in ('revolute', 'prismatic'):
                row.update(axis=str(prim.GetAttribute('physics:axis').Get()),
                           limits=[prim.GetAttribute('physics:lowerLimit').Get(), prim.GetAttribute('physics:upperLimit').Get()])
            mimic = {x.GetName(): (str(x.Get()) if x.Get() is not None else None) for x in prim.GetAttributes() if 'mimic' in x.GetName().lower()}
            mimic.update({r.GetName(): list(map(str, r.GetTargets())) for r in prim.GetRelationships() if 'mimic' in r.GetName().lower()})
            if mimic:
                row['mimic'] = mimic
            joints.append(row)
        roots = [str(x.GetPath()) for x in prims if x.HasAPI(UsdPhysics.ArticulationRootAPI)]
        meshes = {}
        for name in REQUIRED:
            for path in links.get(name, []):
                prim = stage.GetPrimAtPath(path)
                meshes[name] = sum(1 for x in Usd.PrimRange(prim, Usd.TraverseInstanceProxies()) if x.IsA(UsdGeom.Mesh))
        missing = [n for n in REQUIRED if n not in links]
        ambiguous = {n: v for n, v in links.items() if len(v) > 1}
        record = {
            'importer': {'extension': ext_id, 'settings': SETTINGS,
                         'converter': 'urdf-usd-converter (bundled)'},
            'input': {'urdf': str(a.urdf.resolve()), 'sha256': sha(a.urdf)},
            'output': {'usd': str(usd), 'sha256': sha(usd),
                       'layers': {str(x.relative_to(usd.parent)): sha(x) for x in sorted(usd.parent.rglob('*.usd*')) if x.is_file()}},
            'physics_variant': 'physx',
            'stage': {'meters_per_unit': UsdGeom.GetStageMetersPerUnit(stage), 'up_axis': str(UsdGeom.GetStageUpAxis(stage)),
                      'default_prim': str(stage.GetDefaultPrim().GetPath()), 'articulation_roots': roots},
            'required_links': {n: links.get(n) for n in REQUIRED}, 'mesh_counts': meshes,
            'missing_required': missing, 'ambiguous_names': ambiguous,
            'joints': joints,
            'moving_joints': sorted(j['name'] for j in joints if j['type'] in ('revolute', 'prismatic')),
        }
        record['passed'] = not missing and not ambiguous and len(roots) == 1 and record['stage']['meters_per_unit'] == 1
        (a.output/'asset_record.json').write_text(json.dumps(record, indent=2)+'\n')
        print(json.dumps({k: record[k] for k in ('passed', 'missing_required', 'ambiguous_names', 'stage')}, indent=1), flush=True)
        print('MOVING', record['moving_joints'], flush=True)
    finally:
        app.close()


if __name__ == '__main__':
    main()
