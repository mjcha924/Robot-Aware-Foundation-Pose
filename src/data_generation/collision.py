"""Explicit articulation self-contact policy; no retroactive clearance claims."""
import math


def configure_self_collisions(stage, robot_root, enabled):
    from pxr import Usd, UsdPhysics, PhysxSchema
    root=stage.GetPrimAtPath(robot_root)
    if not root:raise ValueError('Missing robot root')
    articulations=[];bodies=[];shapes=[];filters=[];joint_exclusions=[]
    for prim in Usd.PrimRange(root,Usd.TraverseInstanceProxies()):
        path=str(prim.GetPath())
        if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
            api=PhysxSchema.PhysxArticulationAPI.Apply(prim)
            if enabled:api.CreateEnabledSelfCollisionsAttr(True)
            articulations.append(dict(path=path,enabled=bool(api.GetEnabledSelfCollisionsAttr().Get())))
        if prim.HasAPI(UsdPhysics.RigidBodyAPI):bodies.append(path)
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            shapes.append(dict(path=path,enabled=bool(UsdPhysics.CollisionAPI(prim).GetCollisionEnabledAttr().Get())))
        relation=prim.GetRelationship('physics:filteredPairs')
        if relation and relation.GetTargets():filters.append(dict(path=path,targets=list(map(str,relation.GetTargets()))))
        if prim.IsA(UsdPhysics.Joint) and not UsdPhysics.Joint(prim).GetCollisionEnabledAttr().Get():
            joint=UsdPhysics.Joint(prim)
            joint_exclusions.append(dict(joint=path,body0=list(map(str,joint.GetBody0Rel().GetTargets())),body1=list(map(str,joint.GetBody1Rel().GetTargets()))))
    if enabled and (not articulations or not all(a['enabled'] for a in articulations) or not shapes or not all(s['enabled'] for s in shapes)):
        raise ValueError('Self-collision capture requires enabled articulation and collision shapes')
    if enabled and filters:raise ValueError('Explicit filtered pairs require a separately reviewed collision contract')
    return dict(requested=bool(enabled),articulations=articulations,bodies=bodies,shapes=shapes,
                explicit_filtered_pairs=filters,joint_pair_exclusions=joint_exclusions,
                scope='Authored simulator collision shapes; joint-disabled pairs excluded by the asset. Not a proof of visual-mesh clearance or hardware safety.')


def audit_self_contacts(diagnostics, max_penetration_m=.001, max_impulse_Ns=1e-6):
    if not all(math.isfinite(x) and x>=0 for x in (max_penetration_m,max_impulse_Ns)):
        raise ValueError('Invalid self-contact thresholds')
    contract=diagnostics.get('physics_metadata',{}).get('self_collision_contract',{})
    valid=bool(contract.get('requested') is True and contract.get('articulations') and
               all(a.get('enabled') is True for a in contract['articulations']) and contract.get('shapes') and
               all(s.get('enabled') is True for s in contract['shapes']) and
               contract.get('explicit_filtered_pairs')==[])
    rows=diagnostics.get('frames',[]);failures=[];event_count=0;worst_penetration=0.;largest_impulse=0.
    if not valid:failures.append(dict(reason='Missing or disabled self-collision contract'))
    if not rows:failures.append(dict(reason='No recorded frames'))
    for i,row in enumerate(rows):
        events=row.get('validation_self_contact_events')
        if not isinstance(events,list):
            failures.append(dict(frame=i,reason='Missing self-contact observation'));continue
        for event in events:
            actors=event.get('actors',[]);n=event.get('point_count');sep=event.get('minimum_separation_m');impulse=event.get('impulse_norm_sum_Ns')
            if (len(actors)!=2 or not all(isinstance(a,str) and a.startswith('/World/Robot/') for a in actors) or
                type(n) is not int or n<0 or any(type(v) not in (int,float) or not math.isfinite(v) for v in (sep,impulse)) or impulse<0):
                failures.append(dict(frame=i,reason='Invalid self-contact record'));continue
            if n==0:continue
            event_count+=1;penetration=max(0.,-sep);worst_penetration=max(worst_penetration,penetration);largest_impulse=max(largest_impulse,impulse)
            if penetration>max_penetration_m or impulse>max_impulse_Ns:
                failures.append(dict(frame=i,actors=actors,penetration_m=penetration,impulse_Ns=impulse,reason='Non-excluded robot self-contact'))
    return dict(passed=not failures,frames=len(rows),contact_events=event_count,maximum_penetration_m=worst_penetration,
                maximum_impulse_Ns=largest_impulse,policy=dict(max_penetration_m=max_penetration_m,max_impulse_Ns=max_impulse_Ns),
                contract=contract,failures=failures,scope='Physics-substep contact events during recorded frames, including recorded settle/preposition. Pre-recording startup updates excluded; authored collision geometry and joint exclusions only.')
