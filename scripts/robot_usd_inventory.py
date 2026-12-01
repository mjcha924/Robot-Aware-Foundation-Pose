"""Export typed USD joints for the shared measured-state FK implementation."""

def inventory_from_stage(stage, robot_path, base_link):
    from pxr import Usd, UsdPhysics
    joints=[]
    for prim in Usd.PrimRange(stage.GetPrimAtPath(robot_path)):
        if not prim.IsA(UsdPhysics.Joint):continue
        joint=UsdPhysics.Joint(prim)
        parent=list(map(str,joint.GetBody0Rel().GetTargets()))
        child=list(map(str,joint.GetBody1Rel().GetTargets()))
        if not parent:
            if child!=[base_link]:raise ValueError('Unexpected world attachment')
            continue
        kind=('revolute' if prim.IsA(UsdPhysics.RevoluteJoint) else
              'prismatic' if prim.IsA(UsdPhysics.PrismaticJoint) else
              'fixed' if prim.IsA(UsdPhysics.FixedJoint) else None)
        if kind is None:raise ValueError('Unsupported joint: '+str(prim.GetPath()))
        attributes={}
        for side in (0,1):
            attributes['physics:localPos'+str(side)]=list(prim.GetAttribute('physics:localPos'+str(side)).Get())
            q=prim.GetAttribute('physics:localRot'+str(side)).Get()
            attributes['physics:localRot'+str(side)]=[float(q.GetReal()),*map(float,q.GetImaginary())]
        row={'path':str(prim.GetPath()),'type':kind,'attributes':attributes,
             'relationships':{'physics:body0':parent,'physics:body1':child}}
        if kind!='fixed':
            attributes['physics:axis']=str(prim.GetAttribute('physics:axis').Get())
            row['authored_limits']={key:float(prim.GetAttribute('physics:'+key).Get()) for key in ('lowerLimit','upperLimit')}
            row['authored_limit_units']='degrees' if kind=='revolute' else 'meters'
        joints.append(row)
    return {'base_link':base_link,'joints':joints,'position_units':'revolute radians; prismatic metres'}
