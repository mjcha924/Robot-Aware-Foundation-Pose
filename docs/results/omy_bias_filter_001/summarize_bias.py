"""Stage-3c family summary: static / hide-hold / hide-carry / imm-corr (stage-3 complete analysis) vs imm-bias.
usage: summarize_bias.py <stage3 results.json> <imm-bias results.json> <imm-bias missing-clips count note>
Family mean mm (clip-macro, mean over seeds), rotation deg, failure clips (mean > 10 mm or lost in final 50, summed over
seeds; a crashed clip counts as a failure), c1/c2. A run with a crashed clip is averaged over its finished clips (marked *).
"""
import json, sys
import numpy as np
old, new = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
crashed = {}  # 'init/pol/model' -> number of clips without summary.json
for f in new['missing']:
    p = f.split('/eval/')[1].split('/'); crashed['/'.join(p[:3])] = crashed.get('/'.join(p[:3]), 0)+1
FAM = dict(none='geometry-none', P='geometry-P', M='geometry-M', frame='geometry-frame', constant='geometry-constant', FoundationPose='foundationpose')
POL = ['static', 'hide-hold', 'hide-carry', 'imm-corr', 'imm-bias']
for init in ('oracle', 'registered'):
    print(f'\n### {init}\n')
    print('| family | ' + ' | '.join(POL) + ' |'); print('|---|' + '---|'*len(POL))
    for fam, pre in FAM.items():
        cells = []
        for pol in POL:
            d = new if pol == 'imm-bias' else old
            ks = sorted({k for k in d['runs'] if k.startswith(f'{init}/{pol}/{pre}')} |
                        {k for k in crashed if k.startswith(f'{init}/{pol}/{pre}')} if pol == 'imm-bias' else
                        [k for k in d['runs'] if k.startswith(f'{init}/{pol}/{pre}')])
            ms, rots, fails, star = [], [], 0, ''
            for k in ks:
                rs = list(d['runs'][k].values()) if k in d['runs'] else []
                if k in crashed:
                    star = '*'; fails += crashed[k]
                    if k not in d['runs']:  # rebuild from the analysis rows is not possible; use finished clips only
                        rs = [r for r in json.load(open(sys.argv[3]))[k].values()] if len(sys.argv) > 3 else []
                if rs:
                    ms.append(np.mean([r['mean_mm'] for r in rs])); rots.append(np.mean([r['rot_deg'] for r in rs]))
                    fails += sum(r['mean_mm'] > 10 or r['lost_final50'] for r in rs)
            cr = d['criteria'].get(f'{init}/{fam}/{pol}')
            c = '' if pol == 'static' else ' ' + (''.join('Y' if cr[x] else 'n' for x in ('c1', 'c2')) if cr else '--')
            cells.append(f'{np.mean(ms):.2f}{star} ({np.mean(rots):.1f}°) / {fails}{c}')
        print(f'| {fam} | ' + ' | '.join(cells) + ' |')
