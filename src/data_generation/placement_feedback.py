"""Bound placement-command accumulation using measured tool and object state."""
import math

from .placement import placement_target


def feedback_placement_target(bottom,table,previous_target_z,measured_tcp_z,events,max_step):
    if not math.isfinite(measured_tcp_z):raise ValueError('Invalid measured control-point height')
    target,supported=placement_target(bottom,table,previous_target_z,events,max_step)
    # A slow or constrained arm must not accumulate a target far below its
    # measured tool. Reduce the permitted lead as the object approaches support;
    # if the visual bottom undershoots the preload, command a bounded correction
    # upwards. This changes only drive targets, never a simulated body state.
    clearance=bottom-(table-.00015)
    lead=max(-.01,min(.01,.5*clearance))
    return max(target,measured_tcp_z-lead),supported
