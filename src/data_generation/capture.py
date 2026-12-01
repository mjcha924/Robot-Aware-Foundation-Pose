"""Explicit image/physics synchronization shared by robot capture backends."""
import math

SYNC_APP_ARGS = ['--/exts/isaacsim.core.throttling/enable_async=false',
                 '--/app/asyncRendering=false', '--/omni/replicator/asyncRendering=false']


def check_capture_times(sensor_time, physics_time, previous_time=None, hz=30):
    if not all(math.isfinite(x) for x in (sensor_time, physics_time, hz)) or hz<=0:
        raise ValueError('Nonfinite capture clocks or invalid frequency')
    if abs(sensor_time-physics_time)>1e-6:
        raise ValueError(f'Render/physics timestamp mismatch: {sensor_time} vs {physics_time}')
    if previous_time is not None and (not math.isfinite(previous_time) or abs(physics_time-previous_time-1/hz)>1e-6):
        raise ValueError('Physics capture cadence differs from requested rate')


def step_and_check(rep, reference_time, simulation_manager, previous_time=None):
    rep.orchestrator.step(delta_time=1/30,rt_subframes=2,pause_timeline=True,wait_for_render=True)
    rep.orchestrator.step(delta_time=0,rt_subframes=2,pause_timeline=True,wait_for_render=True)
    clock=reference_time.get_data()
    sensor_time=clock['referenceTimeNumerator']/clock['referenceTimeDenominator']
    physics_time=simulation_manager.get_simulation_time()
    check_capture_times(sensor_time,physics_time,previous_time)
    return sensor_time,physics_time
