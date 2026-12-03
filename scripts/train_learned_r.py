#!/usr/bin/env python3
"""Learned measurement-noise model (docs/OMY_LEARNED_R_PLAN.md). CPU. TRAIN measurements only.

Input: outputs/omy_learned_r_001/measurements/<refiner>/*.jsonl (scripts/collect_measurements_train.py).
Model: MLP 10 -> 64 -> 64 -> 6 = per-axis log-variance of [rotation body (deg), translation camera (mm)], with a floor
(0.05 deg, 0.1 mm). Loss: Gaussian NLL. Sequences split once (split seed 0, 15% held out) for early stopping and the
held-out comparison; the model seed only changes initialisation and batch order.

Held-out comparison (per frame, 6-D diagonal Gaussian NLL in deg/mm units, and per-axis coverage within 1/2/3 sigma):
  learned            this model
  table-stage3       stage-3 R(h) table (docs/results/omy_filter_001/params/imm.json), h = h_s
  table-stage3-corr  the same x imm-corr r_scale (the variance actually used by imm-corr)
  table-refit        per-h-bin std refit on the TRAIN part of the new data (tells whether features beyond h help)
"""
import argparse
import json
import glob
from pathlib import Path
import numpy as np
import torch
ROOT = Path(__file__).resolve().parents[1]
FEATS = ['h_s', 'h_z', 'counted_s', 'counted_z', 'res_med_z', 'res_p90_z', 'innov_rot_deg', 'innov_trans_rel', 'closed', 'eff_dist_rel']
FLOOR = np.array([.05]*3+[.1]*3)
PARAMS = ROOT/'docs/results/omy_filter_001/params'
HBINS = [0, .2, .4, .6, .7, .8, .85, .9, .95]


class RNet(torch.nn.Module):
    def __init__(self, mean, std):
        super().__init__()
        self.register_buffer('mean', torch.as_tensor(mean, dtype=torch.float32)); self.register_buffer('std', torch.as_tensor(std, dtype=torch.float32))
        self.register_buffer('floor2', torch.as_tensor(FLOOR**2, dtype=torch.float32))
        self.net = torch.nn.Sequential(torch.nn.Linear(len(FEATS), 64), torch.nn.ReLU(), torch.nn.Linear(64, 64), torch.nn.ReLU(), torch.nn.Linear(64, 6))

    def forward(self, x):
        """variance per axis (deg^2 x3, mm^2 x3)."""
        return self.floor2+torch.exp(self.net((x-self.mean)/self.std))


def load(refiner):
    rows = [json.loads(l) for f in sorted(glob.glob(str(ROOT/f'outputs/omy_learned_r_001/measurements/{refiner}/*.jsonl'))) for l in open(f)]
    X = np.array([[r['feat'][k] for k in FEATS] for r in rows])
    Y = np.c_[np.degrees(np.array([r['err_rot_body'] for r in rows])), np.array([r['err_trans_cam'] for r in rows])*1000]
    return rows, X, Y


def nll(var, y):
    return .5*(np.log(2*np.pi*var)+y**2/var).sum(1)


def coverage(var, y):
    z = np.abs(y)/np.sqrt(var)
    return [float((z <= k).mean()) for k in (1, 2, 3)]


def table_var(h, which):
    p = json.loads((PARAMS/f'{which}.json').read_text())
    k = np.clip(np.searchsorted(p['r_bins'], h, side='right')-1, 0, len(p['r_bins'])-1)
    sc = np.asarray(p.get('r_scale') or np.ones(len(p['r_bins'])))[k]
    return np.c_[np.repeat((np.asarray(p['r_rot_deg'])[k]**2*sc)[:, None], 3, 1), np.repeat((np.asarray(p['r_trans_mm'])[k]**2*sc)[:, None], 3, 1)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--refiner', required=True)
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--epochs', type=int, default=300)
    ap.add_argument('--patience', type=int, default=25)
    a = ap.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    rows, X, Y = load(a.refiner)
    seqs = sorted({r['seq'] for r in rows})
    held = set(np.random.default_rng(0).permutation(seqs)[:round(.15*len(seqs))])
    te = np.array([r['seq'] in held for r in rows]); tr = ~te
    torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    model = RNet(X[tr].mean(0), X[tr].std(0)+1e-6)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    Xt, Yt = torch.as_tensor(X, dtype=torch.float32), torch.as_tensor(Y, dtype=torch.float32)
    loss_fn = lambda v, y: (.5*(torch.log(v)+y**2/v)).sum(1).mean()
    best, best_state, wait, log = np.inf, None, 0, []
    tri = np.flatnonzero(tr); tei = np.flatnonzero(te)
    for ep in range(a.epochs):
        model.train()
        for b in np.array_split(rng.permutation(tri), max(1, len(tri)//512)):
            opt.zero_grad(); loss = loss_fn(model(Xt[b]), Yt[b]); loss.backward(); opt.step()
        model.eval()
        with torch.no_grad():
            v = loss_fn(model(Xt[tei]), Yt[tei]).item()
        log.append(dict(epoch=ep, heldout_loss=v))
        if v < best - 1e-4:
            best, best_state, wait = v, {k: t.clone() for k, t in model.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= a.patience:
                break
    model.load_state_dict(best_state)
    torch.save(dict(state=best_state, feats=FEATS, floor=FLOOR.tolist(), refiner=a.refiner, seed=a.seed, held_out=sorted(held)), a.output/'rnet.pt')
    with torch.no_grad():
        var_l = model(Xt).double().numpy()
    h = X[:, 0]
    # table refit on the train part of the new data, same bins
    kb = np.clip(np.searchsorted(HBINS, h, side='right')-1, 0, len(HBINS)-1)
    refit = np.zeros((len(HBINS), 6))
    for k in range(len(HBINS)):
        s = tr & (kb == k)
        refit[k] = np.maximum(np.r_[[Y[s, :3].std()]*3, [Y[s, 3:].std()]*3], FLOOR)**2 if s.any() else np.nan
    var = dict(learned=var_l, **{'table-stage3': table_var(h, 'imm'), 'table-stage3-corr': table_var(h, 'imm-corr'), 'table-refit': refit[kb]})
    res = dict(refiner=a.refiner, seed=a.seed, epochs_run=len(log), best_heldout_loss=best, n_train=int(tr.sum()), n_heldout=int(te.sum()),
               held_out_sequences=sorted(held), groups={})
    groups = dict(all=te, visible_h_lt_0_5=te & (h < .5), mid_0_5_to_0_85=te & (h >= .5) & (h < .85), hidden_h_ge_0_85=te & (h >= .85))
    for g, sel in groups.items():
        res['groups'][g] = dict(n=int(sel.sum()), **{m: dict(nll=float(nll(v[sel], Y[sel]).mean()), cov_rot=coverage(v[sel, :3], Y[sel, :3]),
                                                         cov_trans=coverage(v[sel, 3:], Y[sel, 3:]),
                                                         sigma_rot_deg_p50=float(np.median(np.sqrt(v[sel, :3]))),
                                                         sigma_trans_mm_p50=float(np.median(np.sqrt(v[sel, 3:]))))
                                                     for m, v in var.items()},
                                     actual_abs_rot_deg_p50=float(np.median(np.abs(Y[sel, :3]))), actual_abs_trans_mm_p50=float(np.median(np.abs(Y[sel, 3:]))))
    (a.output/'train_log.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in log))
    (a.output/'heldout.json').write_text(json.dumps(res, indent=1))
    for g, d in res['groups'].items():
        print(g, d['n'], ' '.join(f"{m}: nll {d[m]['nll']:.2f} cov1/2/3 rot {d[m]['cov_rot'][0]:.2f}/{d[m]['cov_rot'][1]:.2f}/{d[m]['cov_rot'][2]:.2f} trans {d[m]['cov_trans'][0]:.2f}/{d[m]['cov_trans'][1]:.2f}/{d[m]['cov_trans'][2]:.2f}" for m in var))


if __name__ == '__main__':
    main()
