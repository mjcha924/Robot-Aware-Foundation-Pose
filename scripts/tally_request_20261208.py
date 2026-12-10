"""Count accepted 2026-12-08 request episodes against the request targets.

Reads every outputs/request_20261208_*/<episode>/status.json; an episode counts when the runner accepted it
(all stages passed, scenario report passed). A parent group is counted once even if captured in several
batches (the first accepted capture is listed). Clips in the held-out test2 split are counted in their own table,
never toward the training targets. Each row says whether the clip is in the delivered cohort
(outputs/request_20261208_delivery_train or _test2); accepted clips left out are spares. Writes a Markdown table
to stdout or --output.
"""
import argparse
import collections
import json
from pathlib import Path

TARGETS = {('omy', 'relative_motion'): 24, ('omy', 'full_occlusion'): 16, ('omy', 'hidden_grasp'): 8,
           ('franka_panda', 'relative_motion'): 12, ('franka_panda', 'full_occlusion'): 8, ('franka_panda', 'hidden_grasp'): 4}
TEST2_TARGETS = {'omy': 20, 'franka_panda': 10}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path('outputs'))
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    accepted = {}
    delivered = {split: {d.name for d in (a.root/f'request_20261208_delivery_{split}').iterdir() if d.is_dir()}
                 if (a.root/f'request_20261208_delivery_{split}').is_dir() else set() for split in ('train', 'test2')}
    for status in sorted(a.root.glob('request_20261208_*/*/status.json')):
        if status.parent.parent.name.startswith('request_20261208_delivery_'):
            continue
        text = status.read_text().strip()
        if not text:  # clip still running or interrupted
            continue
        s = json.loads(text)
        if not s.get('accepted'):
            continue
        episode = json.loads((status.parent/'episode.json').read_text())
        # Keyed by split too: test2 reuses some training episode names (different seeds and parent groups).
        accepted.setdefault((episode.get('split'), episode['episode_id']), (episode, status.parent))
    counts = collections.Counter(); rows = []; test2 = collections.Counter(); test2_rows = []
    for (_, eid), (e, path) in sorted(accepted.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        if e.get('split') == 'test2':
            test2[e['robot']] += 1
            test2_rows.append(f"| {eid} | {e['scenario']} | {e['object']} | {path.parent.name} | {'yes' if eid in delivered['test2'] else 'spare'} |")
            continue
        scenario = e['scenario']
        group = 'relative_motion' if scenario.startswith('relative_motion') else 'full_occlusion' if scenario.startswith('full_occlusion') else scenario
        counts[(e['robot'], group)] += 1
        counts[(e['robot'], scenario, e['object'])] += 1
        rows.append(f"| {eid} | {scenario} | {e['object']} | {path.parent.name} | {'yes' if eid in delivered['train'] else 'spare'} |")
    lines = ['| robot | group | accepted | target |', '|---|---|---:|---:|']
    lines += [f'| {r} | {g} | {counts[(r, g)]} | {t} |' for (r, g), t in TARGETS.items()]
    lines += ['', '| episode | scenario | object | batch | delivered |', '|---|---|---|---|---|'] + rows
    lines += ['', '## test2 (held-out evaluation)', '', '| robot | accepted | target |', '|---|---:|---:|']
    lines += [f'| {r} | {test2[r]} | {t} |' for r, t in TEST2_TARGETS.items()]
    lines += ['', '| episode | scenario | object | batch | delivered |', '|---|---|---|---|---|'] + test2_rows
    text = '\n'.join(lines)+'\n'
    if a.output:
        a.output.write_text(text)
    print(text)


if __name__ == '__main__':
    main()
