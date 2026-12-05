#!/usr/bin/env python3
"""Stage 4b data pool and split (docs/OMY_SCALEUP_PLAN.md). Reads the data-generation outputs read-only.

Pool: split=train sequences whose validation/expansion_acceptance.json passed, plus accepted lighting derivatives of a
pooled parent. Excluded: frames identical to a sequence of the old 86-sequence train cache (already in model A's data),
names with 'diagnostic' or 'compatibility_sample', the data branch's reserved Franka pause_reverse family. One copy per
(parent_group, sequence name): a copy under a '*_dataset_*' directory if any, else the lexicographically last path.
Split by parent group, per robot: sha256(group) mod 3 == 0 -> heldout; if that gives fewer than ceil(n/3) groups, more
groups are added in increasing sha256 order until it does. Sequences and their lighting derivatives stay together.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=Path('/home/a09/mj-projects/omy-tracking-dataset/outputs'))
    p.add_argument('--old-train-cache', type=Path,
                   default=Path('/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001/motion-train'))
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise SystemExit('output exists')
    old = json.loads((a.old_train_cache/'manifest.json').read_text())
    old_ids, old_groups = set(old['sequence_ids']), set(old['parent_groups'])
    found, other_split_groups = [], set()
    for root, dirs, files in os.walk(a.data):
        if 'manifest.json' not in files or 'frames.jsonl' not in files:
            continue
        path = Path(root)
        try:
            m = json.loads((path/'manifest.json').read_text())
        except ValueError:
            continue
        t = m.get('omy_tracking', m.get('robot_tracking'))
        if t is None:
            continue
        dirs[:] = []
        if t.get('split') != 'train':                    # only the split field is read for non-train sequences
            other_split_groups.add(t.get('parent_group')); continue
        acc = path/'validation/expansion_acceptance.json'
        passed = acc.is_file() and bool(json.loads(acc.read_text()).get('passed'))
        derivative = t.get('status') == 'accepted_lighting_derivative'
        if not passed and not derivative:
            continue
        name = path.name if path.name != 'sample' else path.parent.name
        if 'diagnostic' in str(path) or 'compatibility_sample' in str(path):
            continue
        robot = 'franka' if 'robot_tracking' in m else 'omy'
        if robot == 'franka' and 'pause_reverse' in name:
            continue
        fid = hashlib.sha256((path/m['frames_file']).read_bytes()).hexdigest()
        if fid in old_ids and not derivative:
            continue
        found.append(dict(name=name, path=str(path), robot=robot, group=t.get('parent_group'), derivative=derivative,
                          frames=m.get('frame_count'), frames_sha256=fid))
    pick = {}
    for r in sorted(found, key=lambda r: r['path']):
        key = (r['group'], r['name'])
        cur = pick.get(key)
        if cur is None or ('_dataset' in r['path']) >= ('_dataset' in cur['path']):
            pick[key] = r
    pool = list(pick.values())
    parents = {r['name'] for r in pool if not r['derivative']}
    pool = [r for r in pool if not r['derivative'] or r['name'].split('__lighting_')[0] in parents]
    groups = {r['group'] for r in pool}
    if groups & old_groups:
        raise SystemExit(f'pool groups overlap the old train cache: {sorted(groups & old_groups)}')
    if groups & other_split_groups:
        raise SystemExit(f'pool groups overlap validation/test groups: {sorted(groups & other_split_groups)}')
    split = {}
    for robot in ('omy', 'franka'):
        gs = sorted({r['group'] for r in pool if r['robot'] == robot})
        hv = lambda g: int(hashlib.sha256(g.encode()).hexdigest(), 16)
        held = [g for g in gs if hv(g) % 3 == 0]
        for g in sorted(gs, key=hv):                      # at least ceil(n/3) groups, filled in sha256 order
            if len(held) >= -(-len(gs)//3):
                break
            if g not in held:
                held.append(g)
        for g in gs:
            split[g] = 'heldout' if g in held else 'train'
    for r in pool:
        r['split'] = split[r['group']]
    a.output.mkdir(parents=True)
    (a.output/'pool.json').write_text(json.dumps(dict(rule=__doc__, sequences=sorted(pool, key=lambda r: r['name'])), indent=1))
    summary = {}
    for r in pool:
        k = f"{r['robot']}/{r['split']}"
        s = summary.setdefault(k, dict(groups=set(), parents=0, derivatives=0, frames=0))
        s['groups'].add(r['group']); s['derivatives' if r['derivative'] else 'parents'] += 1; s['frames'] += r['frames']
    for k, s in sorted(summary.items()):
        print(k, len(s['groups']), 'groups', s['parents'], 'parents', s['derivatives'], 'lighting derivatives', s['frames'], 'frames')


if __name__ == '__main__':
    main()
