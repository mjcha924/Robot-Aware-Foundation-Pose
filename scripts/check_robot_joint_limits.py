"""Measured joint limits with explicit revolute radians and prismatic metres."""
import math


def evaluate(names, rows, inventory):
    limits = {}
    for joint in inventory['joints']:
        kind = joint['type']
        if kind == 'fixed':
            continue
        if kind not in ('revolute', 'prismatic'):
            raise ValueError('Unsupported joint type')
        expected = 'degrees' if kind == 'revolute' else 'meters'
        if joint.get('authored_limit_units') != expected:
            raise ValueError('Joint limit units do not match joint type')
        bounds = joint.get('authored_limits', {})
        if not {'lowerLimit', 'upperLimit'} <= bounds.keys():
            continue
        lower, upper = (float(bounds[k]) for k in ('lowerLimit', 'upperLimit'))
        if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
            raise ValueError('Invalid authored joint limits')
        if kind == 'revolute':
            lower, upper = math.radians(lower), math.radians(upper)
        name = joint['path'].rsplit('/', 1)[-1]
        if name in limits:
            raise ValueError('Ambiguous joint names')
        limits[name] = (lower, upper, 'radians' if kind == 'revolute' else 'metres',
                        .001 if kind == 'revolute' else .0001)
    missing = sorted(set(names) - limits.keys())
    finite = len(names) == len(set(names)) and bool(rows)
    violations = []
    ranges = {}
    for row in rows:
        q, dq = row['joint_positions'], row['joint_velocities']
        if len(q) != len(names) or len(dq) != len(names) or not all(
                math.isfinite(float(v)) for v in [*q, *dq, row['timestamp_s']]):
            finite = False
            continue
        for name, value in zip(names, q):
            if name not in limits:
                continue
            lower, upper, units, tolerance = limits[name]
            excess = max(lower-value, value-upper, 0.)
            record = ranges.setdefault(name, dict(units=units, minimum=value, maximum=value,
                lower_limit=lower, upper_limit=upper, tolerance=tolerance, maximum_excess=0.))
            record['minimum'] = min(record['minimum'], value)
            record['maximum'] = max(record['maximum'], value)
            record['maximum_excess'] = max(record['maximum_excess'], excess)
            if excess > tolerance:
                violations.append(dict(frame=row.get('frame_id'), joint=name, excess=excess, units=units))
    return dict(passed=finite and not missing and not violations, finite_states=finite,
                missing_limits=missing, violation_count=len(violations), first_violations=violations[:20],
                per_joint=ranges, row_count=len(rows))
