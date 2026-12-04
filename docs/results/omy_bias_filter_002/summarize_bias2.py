"""Stage-3d family summary. usage: summarize_bias2.py <stage3 results.json> <stage3c results.json> <stage3d results.json>
Family mean mm (clip-macro, mean over seeds) (rotation deg) / failure clips (mean > 10 mm or lost in final 50, summed over
seeds) / c1 c2. imm-bias (3c) oracle frame had one crashed clip: shown as 'see 3c' (docs/OMY_BIAS_FILTER_RESULTS.md).
"""
import json, sys
import numpy as np
src = dict(zip(('s3', 's3c', 's3d'), (json.load(open(f)) for f in sys.argv[1:4])))
FAM = dict(none='geometry-none', P='geometry-P', M='geometry-M', frame='geometry-frame', constant='geometry-constant', FoundationPose='foundationpose')
POL = [('static', 's3'), ('hide-hold', 's3'), ('hide-carry', 's3'), ('imm-corr', 's3'), ('imm-bias', 's3c'), ('imm-bias-s', 's3d'), ('imm-bias-sf', 's3d')]
for init in ('oracle', 'registered'):
    print(f'\n### {init}\n')
    print('| family | ' + ' | '.join(p for p, _ in POL) + ' |'); print('|---|' + '---|'*len(POL))
    for fam, pre in FAM.items():
        cells = []
        for pol, s in POL:
            d = src[s]
            ks = [k for k in d['runs'] if k.startswith(f'{init}/{pol}/{pre}')]
            n_exp = 1 if fam == 'FoundationPose' else 3
            if len(ks) < n_exp:
                cells.append('see 3c'); continue
            ms = [np.mean([r['mean_mm'] for r in d['runs'][k].values()]) for k in ks]
            rots = [np.mean([r['rot_deg'] for r in d['runs'][k].values()]) for k in ks]
            fails = sum(r['mean_mm'] > 10 or r['lost_final50'] for k in ks for r in d['runs'][k].values())
            cr = d['criteria'].get(f'{init}/{fam}/{pol}')
            c = '' if pol == 'static' else ' ' + ''.join('Y' if cr[x] else 'n' for x in ('c1', 'c2'))
            cells.append(f'{np.mean(ms):.2f} ({np.mean(rots):.1f}°) / {fails}{c}')
        print(f'| {fam} | ' + ' | '.join(cells) + ' |')
