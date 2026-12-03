# Stage 3b: learned measurement noise R for the IMM filter (plan, written before any data or training)

## Why

Stage 3 (docs/OMY_IMM_FILTER_PLAN.md) used a fixed, TRAIN-fitted R(h) table indexed only by the probe hidden fraction h.
Validation (outputs/omy_filter_001, 61/64 runs at the time of writing, 3 OOM re-runs pending):

- `imm` (table R): full-occlusion error got worse for some checkpoints (up to +32 mm), i.e. hidden-frame measurements were
  still trusted too much and pulled the state (creep).
- `imm-corr` (table R x (1+rho)/(1-rho)): about the same as the hide rules; FoundationPose rotation better (-20.6 deg vs
  -9.5 deg for hide-hold, oracle), but geometry checkpoints lose 1.1-1.4 mm on a visible scenario (criterion 2 fails).

h alone does not say when a measurement is good. Goal: a small network that predicts, per frame, the covariance of the
refinement error from runtime-only inputs, trained with Gaussian negative log-likelihood (Kloss et al. 2012.14313:
learned heteroscedastic noise is what matters most in differentiable filters).

## Data (TRAIN only; no new recordings)

The stage-3 noise study used the static-tracker train rollouts. They are too thin where R matters: at h >= 0.85 there are
1066 frames (43 sequences), but only 227 with prediction error < 5 mm (64 at h >= 0.95); the rest are frames where the
tracker was already lost, so z - GT there does not describe a measurement from a good prior.

New data, `scripts/collect_measurements_train.py` (GPU, train sequences of omy_rollout_cand_001/train_sequences.json only,
split asserted per sequence):

- every frame k >= 1 of every train sequence (stride 1), start pose s = GT_k boxplus eps, one refinement z = refine(k, s)
  with the same refiner settings as evaluation (`--iterations 2`).
- eps per frame drawn from a fixed mixture (seeded, seed 0): 70% "tracking" (rotation 1 deg, translation 2 mm per-axis
  std), 30% "drifted" (rotation 4 deg, translation 8 mm). These values are chosen now, before looking at any result.
- refiners: FoundationPose visual, and geometry-none-s42 (omy_frame_gate_002). Other checkpoints are not used for data.
- recorded per frame: s, z, GT, and the runtime features below. Output: `outputs/omy_learned_r_001/measurements/<refiner>/`.

## Inputs (runtime only, no GT)

- h at s and at z (SurfaceProbe, tau = 0.1 diameter), probe points counted at s and at z (fraction of 512)
- probe points counted at s and z are fractions of 512; depth residual at z: median and p90 of |observed - rendered probe depth| over visible probe points, divided by diameter
- innovation z boxminus s: rotation angle (deg), translation norm / diameter
- gripper closed flag, effector-to-object distance at s / diameter
Object identity is NOT an input (3 train objects only; we do not want the net to memorise them).

## Model and training

- MLP 10 -> 64 -> 64 -> 6 (inputs: h_s, h_z, counted_s, counted_z, res_med_z, res_p90_z, innov_rot_deg,
  innov_trans_rel, closed, eff_dist_rel), output = log-variance of [rotation (body), translation (camera frame)], R diagonal, translation
  rotated to world inside the filter. Floor 0.1 mm / 0.05 deg.
- loss: Gaussian NLL of the error z boxminus GT. One model per refiner. 3 seeds (0, 1, 2).
- split: train sequences split by sequence (seeded, 15% held out) for early stopping only. Validation16 is not read in
  training. Test16 is not used at all.

## Filter variants evaluated on validation16 (both inits, all families of stage 3, same clips, same calibration)

- `imm-lr`: IMM with the learned R (no extra scale).
- `imm-lr-corr`: learned R x the stage-3 train correlation factor (1+rho)/(1-rho) of the h bin (unchanged from
  docs/results/omy_filter_001/params/imm-corr.json).
Learned R for geometry checkpoints other than s42 and for P/M/frame/constant families comes from the geometry-none-s42 R
model (a transfer test; recorded as such).

## Pre-registered criteria (same as stage 2/3)

- c1: full_occlusion better than static for every seed.
- c2: no visible scenario worse than static by > 0.5 mm.
- Compared against hide-hold, hide-carry, imm-corr on the same clips. Adopted only if c1 and c2 pass in both inits for the
  geometry-none family AND FoundationPose, and the all-scenario mean is not worse than the best hide rule by > 0.5 mm.
- Reported regardless of outcome: calibration of the learned R on held-out train (fraction of errors within 1/2/3 sigma),
  NLL vs the table R, rotation separately, failure clips.

## Not done here

Learning mode probabilities (next step 2), end-to-end differentiable filter training (step 3), any test16 run.

## Addendum (2026-12-03, written after the held-out check, before any validation16 filter run)

- R-model pairing: the geometry checkpoints with seed 42 / 43 / 44 of every family use R-net seed 0 / 1 / 2 of the
  geometry-none-s42 R model. FoundationPose runs once with each of its own R-net seeds 0 / 1 / 2. So seed spread includes
  R-net seed spread.
- Filter parameters: imm-lr uses docs/results/omy_filter_001/params/imm.json and imm-lr-corr uses imm-corr.json (Q,
  switching, the initial covariance P0 = R(0) and, for -corr, r_scale by the h bin at the start pose). Only the per-frame
  measurement covariance is replaced by the learned one.
- Runs: 2 variants x 2 inits x (15 geometry + 3 FoundationPose) = 72, output outputs/omy_learned_r_eval_001. The GPU is
  shared with another project, so 2 workers; a clip that fails before writing output (e.g. CUDA OOM) is retried up to 3
  times after a pause. Job order: geometry-none and FoundationPose first.
- Held-out result (docs/OMY_LEARNED_R_RESULTS.md) is known at this point; criteria above are unchanged.
