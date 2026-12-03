"""Versioned fixed viewpoints relative to a robot's configured reference camera."""
import copy
import math


VIEWPOINTS = {
    'baseline': {'azimuth_offset_deg': 0., 'elevation_deg': None},
    'overhead': {'azimuth_offset_deg': 0., 'elevation_deg': 80.},
    'oblique_left': {'azimuth_offset_deg': -35., 'elevation_deg': 45.},
    'oblique_right': {'azimuth_offset_deg': 35., 'elevation_deg': 45.},
    'oblique_mid': {'azimuth_offset_deg': 20., 'elevation_deg': 60.},
}


def view_spec(name):
    if name not in VIEWPOINTS:
        raise ValueError('Unknown camera viewpoint')
    return dict(version=1, name=name, **copy.deepcopy(VIEWPOINTS[name]))


def validate_view(spec):
    if not isinstance(spec, dict) or spec != view_spec(spec.get('name')):
        raise ValueError('Camera viewpoint must match its versioned recipe')
    return spec


def validate_camera(eye, look):
    for value in (eye, look):
        if not isinstance(value, (list, tuple)) or len(value) != 3 or any(
                type(v) not in (int, float) or not math.isfinite(v) for v in value):
            raise ValueError('Camera eye/look must contain three finite coordinates')
    delta = [a-b for a, b in zip(eye, look)]
    if math.hypot(*delta) < 1e-6 or math.hypot(*delta[:2]) < 1e-6:
        raise ValueError('Camera view direction must be nonzero and not parallel to Z up')


def resolve_camera(base, spec=None):
    """Orbit around the reference look point, preserving range and intrinsics.

    Left/right are signed azimuth offsets about world Z, not image translations.
    Near-overhead avoids the singularity of look-at with a world-Z up vector.
    """
    result = copy.deepcopy(base)
    validate_camera(result['eye'], result['look'])
    if spec is None:
        return result
    validate_view(spec)
    if spec['name'] == 'baseline':
        return result
    delta = [a-b for a, b in zip(result['eye'], result['look'])]
    radius = math.hypot(*delta)
    azimuth = math.atan2(delta[1], delta[0]) + math.radians(spec['azimuth_offset_deg'])
    elevation = math.radians(spec['elevation_deg'])
    offset = [radius*math.cos(elevation)*math.cos(azimuth),
              radius*math.cos(elevation)*math.sin(azimuth), radius*math.sin(elevation)]
    result['eye'] = [a+b for a, b in zip(result['look'], offset)]
    validate_camera(result['eye'], result['look'])
    return result


def camera_world_matrix(eye, look):
    """World-from-optical-camera: X right, Y down, Z forward, column vectors."""
    import numpy as np
    validate_camera(eye, look)
    forward = np.asarray(look,dtype=float)-eye; forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.]); right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    result = np.eye(4)
    result[:3, :3] = np.column_stack((right, down, forward))
    result[:3, 3] = eye
    return result


def audit_camera_recording(camera, rows):
    """Reject ignored camera overrides, optical/USD convention mistakes or drift."""
    import numpy as np
    expected=camera_world_matrix(camera['eye'],camera['look'])
    actual=np.asarray([r['T_world_camera'] for r in rows],dtype=float)
    if actual.shape!=(len(rows),4,4) or not len(rows) or not np.isfinite(actual).all():
        raise ValueError('Incomplete or nonfinite camera recording')
    error=float(np.abs(actual-expected).max())
    return {'passed':error<=1e-6,'frame_count':len(rows),'max_abs_error':error,
            'tolerance':1e-6,'T_world_camera_expected':expected.tolist(),
            'convention':'world-from-optical-camera, X right/Y down/Z forward'}
