"""Collection index for a delivered cohort: the --collection input of run_lighting_cohort.py.

Reads <cohort>/cohort.json written by deliver_generation_cohort.py and lists every delivered sequence with its repo-relative
path, factors, parent group, conservative motion family (robot/object/motion), split and role. Earlier indexes
(docs/generation/growth-20261204/collection_index.json) were assembled by hand with the same fields.
"""
import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def build(cohort_dir, release_tag=None):
    cohort_dir = Path(cohort_dir).resolve()
    cohort = json.loads((cohort_dir/'cohort.json').read_text())
    if cohort.get('passed') is not True:
        raise ValueError('Cohort delivery did not pass')
    samples = []
    for e in cohort['samples']:
        if not e.get('delivery_passed'):
            raise ValueError('Undelivered sample: '+e['sequence_id'])
        f = e['factors']
        entry = dict(sequence_id=e['sequence_id'], path=str((cohort_dir/e['path']).relative_to(REPO)), frames=e['frames'],
                     factors=f, parent_group_id=e['parent_group_id'],
                     conservative_motion_family=f"{f['robot']}/{f['object']}/{f['motion']}", split=e['split'], role=e['role'])
        if release_tag:
            entry.update(release_tag=release_tag,
                         release_url=f'https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/{release_tag}')
        samples.append(entry)
    if len({s['sequence_id'] for s in samples}) != len(samples):
        raise ValueError('Duplicate sequence IDs')
    splits = sorted({s['split'] for s in samples})
    return dict(schema_version=1, sequence_count=len(samples), frame_count=sum(s['frames'] for s in samples), samples=samples,
                interpretation=f'Delivered cohort {cohort_dir.name} (splits: {", ".join(splits)}). Paths are repository-relative. '
                               'Related parent groups keep one split; this index does not make samples independent.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cohort', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--release-tag')
    a = p.parse_args()
    index = build(a.cohort, a.release_tag)
    a.output.write_text(json.dumps(index, indent=2)+'\n')
    print(index['sequence_count'], 'sequences,', index['frame_count'], 'frames')
