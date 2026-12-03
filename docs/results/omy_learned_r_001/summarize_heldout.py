"""Mean over the 3 R-net seeds of the held-out comparison (outputs/omy_learned_r_001/rnet/*/heldout.json)."""
import json, glob, sys
import numpy as np
root = sys.argv[1]
M = ['learned', 'table-refit', 'table-stage3', 'table-stage3-corr']
for ref in ('foundationpose', 'geometry-none-s42'):
    H = [json.load(open(f)) for f in sorted(glob.glob(f'{root}/rnet/{ref}-seed*/heldout.json'))]
    print(f'\n### {ref} (held-out train sequences: {H[0]["n_heldout"]} frames, {len(H[0]["held_out_sequences"])} sequences; {len(H)} seeds)\n')
    print('| frames | n | ' + ' | '.join(f'{m} NLL' for m in M) + ' | learned cover 1/2/3σ rot | learned cover 1/2/3σ trans | table-refit cover trans | actual |err| p50 rot° / trans mm | learned σ p50 rot° / trans mm |')
    print('|---|---:|' + '---:|'*len(M) + '---|---|---|---|---|')
    for g in H[0]['groups']:
        d = [h['groups'][g] for h in H]
        f = lambda m, k: np.mean([x[m][k] for x in d], 0)
        cov = lambda m, k: '/'.join(f'{v:.2f}' for v in f(m, k))
        print(f"| {g} | {d[0]['n']} | " + ' | '.join(f"{f(m, 'nll'):.2f}" + (f" ± {np.std([x[m]['nll'] for x in d]):.2f}" if m == 'learned' else '') for m in M) +
              f" | {cov('learned', 'cov_rot')} | {cov('learned', 'cov_trans')} | {cov('table-refit', 'cov_trans')} | {d[0]['actual_abs_rot_deg_p50']:.2f} / {d[0]['actual_abs_trans_mm_p50']:.2f} | "
              f"{f('learned', 'sigma_rot_deg_p50'):.2f} / {f('learned', 'sigma_trans_mm_p50'):.2f} |")
print('\nIdeal Gaussian coverage: 0.68 / 0.95 / 0.997. NLL: 6-D diagonal Gaussian per frame, deg and mm units, lower is better.')
