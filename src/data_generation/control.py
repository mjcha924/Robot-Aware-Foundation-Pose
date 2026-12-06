"""World-frame Jacobian conversion between points on a rigid link."""
import numpy as np


def staged_grasp_target(grasp, offset_xy, clearance, progress):
    """Align above the target before lowering; never descend diagonally through it."""
    grasp=np.asarray(grasp,dtype=float);offset=np.asarray(offset_xy,dtype=float)
    if grasp.shape!=(3,) or offset.shape!=(2,) or not np.isfinite(grasp).all() or not np.isfinite(offset).all() or not np.isfinite(clearance) or clearance<=0 or not np.isfinite(progress):
        raise ValueError('Invalid staged grasp approach')
    smooth=lambda t:t*t*(3-2*t)
    horizontal=smooth(float(np.clip(2*progress,0,1)))
    vertical=smooth(float(np.clip(2*progress-1,0,1)))
    target=grasp.copy();target[:2]+=(1-horizontal)*offset
    target[2]+=clearance*(1-vertical)
    return target


def preposition_target(start, goal, limits, frame, duration, max_increment=.025):
    """Smooth drive targets; reject unreachable poses and excessive target slew."""
    start=np.asarray(start,dtype=float);goal=np.asarray(goal,dtype=float)
    limits=np.asarray(limits,dtype=float)
    if start.shape!=(6,) or goal.shape!=(6,) or limits.shape!=(6,2):
        raise ValueError('Expected six preposition joints and their limits')
    if not all(np.isfinite(x).all() for x in (start,goal,limits)) or duration<1:
        raise ValueError('Invalid preposition inputs')
    if np.any(limits[:,0]>limits[:,1]) or np.any(goal<limits[:,0]) or np.any(goal>limits[:,1]):
        raise ValueError('Preposition goal exceeds articulation limits')
    if 1.5*np.max(np.abs(goal-start))/duration>max_increment:
        raise ValueError('Preposition duration exceeds joint-target slew bound')
    t=np.clip(frame/duration,0,1)
    return start+(goal-start)*(t*t*(3-2*t))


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
