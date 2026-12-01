"""Bake recorded world transforms into a physics-disabled USD stage."""
import numpy as np


def place_recorded_world_poses(stage, poses):
    from pxr import Gf, UsdGeom
    prepared={}
    for path, matrix in poses.items():
        prim=stage.GetPrimAtPath(path)
        value=np.asarray(matrix,dtype=float)
        if not prim or not UsdGeom.Xformable(prim):raise ValueError('Missing transformable replay prim: '+path)
        if (value.shape!=(4,4) or not np.isfinite(value).all()
                or not np.allclose(value[3],[0,0,0,1],atol=1e-8,rtol=0)
                or not np.allclose(value[:3,:3].T@value[:3,:3],np.eye(3),atol=1e-5,rtol=0)
                or not np.isclose(np.linalg.det(value[:3,:3]),1,atol=1e-5,rtol=0)):
            raise ValueError('Nonrigid/nonfinite replay pose: '+path)
        prepared[path]=value
    # Parent transforms must be placed first. Recreate the cache after each edit.
    for path in sorted(prepared,key=lambda p:len(p.split('/'))):
        prim=stage.GetPrimAtPath(path)
        xf=UsdGeom.Xformable(prim)
        if xf.GetResetXformStack():
            parent=np.eye(4)
        else:
            parent=np.asarray(UsdGeom.XformCache().GetLocalToWorldTransform(prim.GetParent())).T
        xf.MakeMatrixXform().Set(Gf.Matrix4d((np.linalg.inv(parent)@prepared[path]).T.tolist()))
    cache=UsdGeom.XformCache()
    error=max((float(np.abs(np.asarray(cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))).T-value).max())
               for path,value in prepared.items()),default=0.)
    if error>1e-7:raise ValueError('Replay world-transform mismatch')
    return error
