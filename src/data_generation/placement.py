"""Shared supported-placement control for opt-in diversity captures."""
import math


def has_table_support(events):
    """Speculative contact points with zero impulse are not load-bearing support."""
    return any(e['point_count']>0 and e['impulse_norm_sum_Ns']>1e-8
               and any(a.startswith('/World/PackingTable/') for a in e['actors'])
               and any(a.startswith('/World/Target') for a in e['actors']) for e in events)


def placement_target(bottom,table,target_z,events,max_step):
    if not all(math.isfinite(v) for v in (bottom,table,target_z,max_step)) or max_step<=0:
        raise ValueError('Invalid placement state')
    if bottom<table-.003:raise ValueError('Placement exceeded 3 mm penetration safety bound')
    supported=abs(bottom-table)<.003 and has_table_support(events)
    # Close the previous controller's 0.5 mm hovering gap. A small bounded
    # preload produces actual support before the gripper starts opening.
    step=min(max(bottom-(table-.00015),0)*.15,max_step)
    if not supported:step=max(step,min(.00005,max_step))
    return target_z-step,supported
