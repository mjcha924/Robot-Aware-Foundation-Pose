"""World-frame Jacobian conversion between points on a rigid link."""
import numpy as np


def point_jacobian(jacobian,rotation,source_local,target_local):
    jac=np.asarray(jacobian,dtype=float);rotation=np.asarray(rotation,dtype=float)
    source=np.asarray(source_local,dtype=float);target=np.asarray(target_local,dtype=float)
    if jac.ndim!=2 or jac.shape[0]!=6 or jac.shape[1]<1 or rotation.shape!=(3,3) or source.shape!=(3,) or target.shape!=(3,):
        raise ValueError('Invalid Jacobian point-transform dimensions')
    if not all(np.isfinite(x).all() for x in (jac,rotation,source,target)):
        raise ValueError('Nonfinite Jacobian point transform')
    if not np.allclose(rotation.T@rotation,np.eye(3),atol=1e-5,rtol=0) or not np.isclose(np.linalg.det(rotation),1,atol=1e-5):
        raise ValueError('Expected rigid-body rotation')
    lever=rotation@(target-source)
    skew=np.array([[0,-lever[2],lever[1]],[lever[2],0,-lever[0]],[-lever[1],lever[0],0]])
    result=jac.copy();result[:3]-=skew@jac[3:]
    return result
