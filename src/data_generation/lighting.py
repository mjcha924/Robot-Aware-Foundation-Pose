"""Explicit, episode-constant lighting. USD imports are deferred until application."""
import hashlib
import json
import math


def validate_lighting(config):
    if set(config) != {'name', 'lights'} or not isinstance(config['name'], str):
        raise ValueError('Lighting requires exactly name and lights')
    if not isinstance(config['lights'], list):
        raise ValueError('lights must be a list; an empty list preserves authored lighting')
    paths = set()
    for light in config['lights']:
        allowed = {'path', 'intensity', 'exposure', 'temperature_k', 'rotate_xyz_deg'}
        if set(light)-allowed or not {'path','intensity'} <= set(light):
            raise ValueError('Unsupported or incomplete light specification')
        path = light['path']
        if not isinstance(path,str) or not path.startswith('/') or path in paths:
            raise ValueError('Light paths must be absolute and unique')
        paths.add(path)
        for key in ('intensity', 'exposure', 'temperature_k'):
            if key in light:
                value = light[key]
                if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                    raise ValueError('Light parameters must be finite numbers')
                if key in ('intensity','temperature_k') and value < 0:
                    raise ValueError('Intensity/temperature cannot be negative')
        if 'temperature_k' in light and not 1000 <= light['temperature_k'] <= 10000:
            raise ValueError('Temperature outside the qualification range')
        if 'rotate_xyz_deg' in light:
            rotation = light['rotate_xyz_deg']
            if not isinstance(rotation,list) or len(rotation)!=3 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in rotation):
                raise ValueError('Rotation requires three finite degrees')
    return config


def apply_lighting(stage, config):
    """Override existing lights only. Missing paths fail before any edits."""
    from pxr import Gf, UsdGeom, UsdLux
    validate_lighting(config)
    for spec in config['lights']:
        prim = stage.GetPrimAtPath(spec['path'])
        if not prim or not prim.HasAPI(UsdLux.LightAPI):
            raise ValueError('Configured light is absent: '+spec['path'])
    for spec in config['lights']:
        prim = stage.GetPrimAtPath(spec['path'])
        api = UsdLux.LightAPI(prim)
        api.CreateIntensityAttr(float(spec['intensity']))
        api.CreateExposureAttr(float(spec.get('exposure',0)))
        if 'temperature_k' in spec:
            api.CreateEnableColorTemperatureAttr(True)
            api.CreateColorTemperatureAttr(float(spec['temperature_k']))
        if 'rotate_xyz_deg' in spec:
            # A named op avoids changing the authored translation or scale.
            xf = UsdGeom.Xformable(prim)
            name = 'xformOp:rotateXYZ:generationLighting'
            ops = {op.GetOpName():op for op in xf.GetOrderedXformOps()}
            op = ops.get(name) or xf.AddRotateXYZOp(opSuffix='generationLighting')
            op.Set(Gf.Vec3f(*spec['rotate_xyz_deg']))
    return {'name': config['name'], 'config_sha256': hashlib.sha256(
        json.dumps(config,sort_keys=True).encode()).hexdigest(), 'constant_within_episode': True}
