"""Family summary for the complete stage-3 analysis (outputs/omy_filter_001/analysis_complete/results.json)."""
import json, sys
import numpy as np
d = json.load(open(sys.argv[1]))
FAM = dict(none='geometry-none', P='geometry-P', M='geometry-M', frame='geometry-frame', constant='geometry-constant', FoundationPose='foundationpose')
if len(sys.argv) > 2:
    del FAM['FoundationPose']; FAM['FoundationPose-r'] = 'foundationpose-r'; POL_ARG = sys.argv[2].split(',')
POL = ['static', 'hide-hold', 'hide-carry', 'imm', 'imm-corr'] if len(sys.argv) < 3 else ['static'] + POL_ARG
crit = d['criteria']
for init in ('oracle', 'registered'):
    print(f'\n### {init}: family mean (mm, clip-macro, mean over seeds) / failure clips (sum over seeds) / c1,c2\n')
    print('| family | ' + ' | '.join(POL) + ' |'); print('|---|' + '---|'*len(POL))
    for fam, pre in FAM.items():
        cells = []
        for pol in POL:
            ks = [k for k in d['runs'] if k.startswith(f'{init}/{pol}/{pre}')]
            ms, fails, rots = [], 0, []
            for k in ks:
                rs = list(d['runs'][k].values())
                ms.append(np.mean([r['mean_mm'] for r in rs])); rots.append(np.mean([r['rot_deg'] for r in rs]))
                fails += sum(r['mean_mm'] > 10 or r['lost_final50'] for r in rs)
            c = '' if pol == 'static' else ' ' + ''.join('Y' if v else 'n' for v in (crit.get(f'{init}/{fam}/{pol}', {}).get(x) for x in ('c1', 'c2')))
            cells.append(f'{np.mean(ms):.2f} ({np.mean(rots):.1f}°) / {fails}{c}')
        print(f'| {fam} | ' + ' | '.join(cells) + ' |')
