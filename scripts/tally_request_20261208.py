"""Count accepted 2026-12-08 request episodes against the request targets.

Reads every outputs/request_20261208_*/<episode>/status.json; an episode counts when the runner accepted it
(all stages passed, scenario report passed). A parent group is counted once even if captured in several
batches (the first accepted capture is listed). Writes a Markdown table to stdout or --output.
"""
import argparse
import collections
import json
from pathlib import Path

TARGETS = {('omy', 'relative_motion'): 24, ('omy', 'full_occlusion'): 16, ('omy', 'hidden_grasp'): 8,
           ('franka_panda', 'relative_motion'): 12, ('franka_panda', 'full_occlusion'): 8, ('franka_panda', 'hidden_grasp'): 4}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path('outputs'))
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    accepted = {}
    for status in sorted(a.root.glob('request_20261208_*/*/status.json')):
        text = status.read_text().strip()
        if not text:  # clip still running or interrupted
            continue
        s = json.loads(text)
        if not s.get('accepted'):
            continue
        episode = json.loads((status.parent/'episode.json').read_text())
        accepted.setdefault(episode['episode_id'], (episode, status.parent))
    counts = collections.Counter(); rows = []
    for eid, (e, path) in sorted(accepted.items()):
        scenario = e['scenario']
        group = 'relative_motion' if scenario.startswith('relative_motion') else 'full_occlusion' if scenario.startswith('full_occlusion') else scenario
        counts[(e['robot'], group)] += 1
        counts[(e['robot'], scenario, e['object'])] += 1
        rows.append(f"| {eid} | {scenario} | {e['object']} | {path.parent.name} |")
    lines = ['| robot | group | accepted | target |', '|---|---|---:|---:|']
    lines += [f'| {r} | {g} | {counts[(r, g)]} | {t} |' for (r, g), t in TARGETS.items()]
    lines += ['', '| episode | scenario | object | batch |', '|---|---|---|---|'] + rows
    text = '\n'.join(lines)+'\n'
    if a.output:
        a.output.write_text(text)
    print(text)


if __name__ == '__main__':
    main()
