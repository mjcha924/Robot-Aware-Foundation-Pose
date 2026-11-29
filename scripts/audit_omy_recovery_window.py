"""Measure contiguous visibility intervals from an exported geometry audit.

This is an additional scenario check, not a replacement for technical acceptance.
"""
import argparse
import json
from pathlib import Path


def summarize(frames, hz=30, hidden_max_visible_fraction=None):
    """hidden_max_visible_fraction=None keeps the original zero-target-pixel definition.
    A number t counts a frame hidden when visible/amodal <= t (near-full occlusion amendment)."""
    if not frames or hz <= 0:
        raise ValueError('Nonempty frames and positive frequency required')
    if any(b['frame'] != a['frame'] + 1 for a, b in zip(frames, frames[1:])):
        raise ValueError('Geometry frames must be contiguous')
    for row in frames:
        if row['amodal_pixels'] <= 0 or row['touches_image_boundary']:
            raise ValueError('Reference silhouette missing or truncated')
        v = row['visible_fraction']
        if v is None or not 0 <= v <= 1.02:
            raise ValueError('Invalid visibility fraction')
    intervals = []
    start = None
    for i in range(len(frames) + 1):
        if i < len(frames):
            hidden = frames[i]['target_pixels'] == 0 if hidden_max_visible_fraction is None else frames[i]['visible_fraction'] <= hidden_max_visible_fraction
        else:
            hidden = False
        if hidden and start is None:
            start = i
        if not hidden and start is not None:
            intervals.append({'first_frame': frames[start]['frame'],
                              'last_frame': frames[i-1]['frame'],
                              'frames': i-start, 'duration_s': (i-start)/hz})
            start = None
    tail = 0
    for row in reversed(frames):
        if row['visible_fraction'] < .8:
            break
        tail += 1
    return {'frames': len(frames), 'duration_s': len(frames)/hz,
            'minimum_visible_fraction': min(r['visible_fraction'] for r in frames),
            'full_occlusion_intervals': intervals,
            'longest_full_occlusion_s': max((r['duration_s'] for r in intervals), default=0),
            'final_clear_duration_s': tail/hz,
            'two_second_final_clear_pass': tail >= 2*hz,
            'clear_definition': 'visible/amodal >= 0.8; full occlusion requires zero target pixels' if hidden_max_visible_fraction is None else f'visible/amodal >= 0.8; near-full occlusion: visible/amodal <= {hidden_max_visible_fraction}',
            'hidden_max_visible_fraction': hidden_max_visible_fraction,
            'scope': 'Visibility only; not tracking recovery accuracy or technical acceptance'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('geometry_report', type=Path)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    report = summarize(json.loads(a.geometry_report.read_text())['frames'])
    with a.output.open('x') as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
