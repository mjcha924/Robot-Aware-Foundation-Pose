"""Export body-local visual meshes for each link in a typed robot inventory."""
import argparse
import hashlib
import json
from pathlib import Path


def export(stage,inventory,output,only=None,skip_empty=False):
    """links: optional short names to export (default: every link in the tree)."""
    from pxr import Usd,UsdGeom,UsdPhysics
    from robot_kinematics import KinematicTree
    names=[j['path'].rsplit('/',1)[-1] for j in inventory['joints'] if j['type']!='fixed']
    tree=KinematicTree(inventory,names);output=Path(output);output.mkdir(parents=True,exist_ok=False)
    cache=UsdGeom.XformCache();links=[];empty=[]
    selected=[l for l in tree.links if only is None or l.rsplit('/',1)[-1] in set(only)]
    if only is not None and (not only or len(selected)!=len(set(only))):raise ValueError('Requested links missing from the tree')
    for body_path in selected:
        body=stage.GetPrimAtPath(body_path)
        if not body:raise ValueError('Missing link '+body_path)
        inverse=cache.GetLocalToWorldTransform(body).GetInverse();vertices=[];faces=[]
        for prim in Usd.PrimRange(body,Usd.TraverseInstanceProxies()):
            if not prim.IsA(UsdGeom.Mesh) or 'collisions' in str(prim.GetPath()).split('/'):continue
            owner=prim.GetParent()
            while owner and str(owner.GetPath()) not in tree.links:owner=owner.GetParent()
            if owner!=body or UsdGeom.Imageable(prim).ComputeVisibility()=='invisible':continue
            # Guide geometry is never rendered (e.g. importer collision copies); export what the camera sees.
            if UsdGeom.Imageable(prim).ComputePurpose() in (UsdGeom.Tokens.guide,UsdGeom.Tokens.proxy):continue
            mesh=UsdGeom.Mesh(prim);transform=cache.GetLocalToWorldTransform(prim)*inverse;offset=len(vertices)
            vertices.extend(tuple(transform.Transform(v)) for v in mesh.GetPointsAttr().Get())
            indices=mesh.GetFaceVertexIndicesAttr().Get();cursor=0
            for count in mesh.GetFaceVertexCountsAttr().Get():
                face=[int(v)+offset+1 for v in indices[cursor:cursor+count]];cursor+=count
                faces.extend((face[0],face[j],face[j+1]) for j in range(1,count-1))
        if not vertices:
            if skip_empty:empty.append(body.GetName());continue  # frame-only link (no visual geometry)
            raise ValueError('No visible mesh for '+body_path)
        name=body.GetName();path=output/(name+'.obj')
        if path.exists():raise ValueError('Ambiguous short link names')
        with path.open('x') as stream:
            for vertex in vertices:stream.write('v '+' '.join(map(str,vertex))+'\n')
            for face in faces:stream.write('f '+' '.join(map(str,face))+'\n')
        links.append({'name':name,'prim_path':body_path,'path':path.name,'vertices':len(vertices),'triangles':len(faces),
                      'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    report={'units':'metres','frame':'rigid_body_link_origin','links':links,'status':'exported_verification_pending'}
    if skip_empty:report['links_without_visual_geometry']=empty
    (output/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scene',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--links',nargs='+',help='Export only these links (short names)')
    p.add_argument('--skip-empty',action='store_true',help='Record links without visual meshes instead of failing')
    a=p.parse_args()
    from pxr import Usd
    stage=Usd.Stage.Open(str(a.scene.resolve()))
    r=export(stage,json.loads(a.inventory.read_text()),a.output,a.links,a.skip_empty)
    print('Exported',len(r['links']),'link meshes')
