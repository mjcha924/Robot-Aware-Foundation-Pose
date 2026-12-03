# Stage 3b results, part 1: learned R on held-out TRAIN sequences (no filter run yet)

Plan: docs/OMY_LEARNED_R_PLAN.md. Code: scripts/collect_measurements_train.py, scripts/train_learned_r.py.
Outputs: outputs/omy_learned_r_001 (measurements/, rnet/<refiner>-seed<k>/). Tables: docs/results/omy_learned_r_001/.

## Data

- 86 train sequences, every frame k >= 1, 27,484 measurements per refiner (FoundationPose, geometry-none-s42).
- Start pose = GT ⊞ eps from the fixed mixture: 70% 1°/2 mm, 30% 4°/8 mm.
- 1,955 frames with h ≥ 0.85 per refiner. The stage-3 rollouts had 227 usable frames there.
- Translation error p50: FoundationPose 1.11 mm visible (h < 0.2) vs 5.47 mm hidden (h ≥ 0.85); geometry 0.32 vs 3.86 mm.
- Validation and test files were not read.

## Training

- MLP 10 → 64 → 64 → 6, Gaussian NLL, seeds 0/1/2.
- Held out: 13 train sequences (4,862 frames), split seed 0, the same for all seeds.
- Early stopping (patience 25): FoundationPose stopped at 110 / 160 / 145 epochs.
- Geometry stopped at 27 epochs for all three seeds. Its best held-out loss came within the first 2 epochs, so the geometry
  model barely trains past the initial fit and starts to overfit to the train sequences early. Recorded as is.

## Held-out comparison

Mean over 3 seeds. NLL is per frame (6-D diagonal Gaussian, deg/mm), lower is better. Ideal coverage is
0.68 / 0.95 / 0.997.

Comparison baselines:
- **table-refit:** h-bin table refitted on the train part of the same new data. This is the fair test of "do features
  beyond h help".
- **table-stage3 / -corr:** the R actually used by imm / imm-corr.

| refiner | frames | learned NLL | table-refit | table-stage3 | table-stage3-corr | learned coverage trans | table-refit coverage trans |
|---|---|---:|---:|---:|---:|---|---|
| FoundationPose | all | **7.60** ± 0.04 | 10.23 | 14.93 | 13.93 | 0.66/0.97/1.00 | 0.75/0.97/0.99 |
| FoundationPose | h ≥ 0.85 (272) | **15.73** | 18.66 | 25.90 | 19.96 | 0.67/0.97/1.00 | 0.82/0.97/0.98 |
| geometry-none-s42 | all | **5.98** ± 0.08 | 7.23 | 7.15 | 13.56 | 0.72/0.95/0.99 | 0.72/0.94/0.99 |
| geometry-none-s42 | h ≥ 0.85 (272) | **14.39** | 15.82 | 16.07 | 18.95 | 0.69/0.92/0.98 | 0.83/0.96/0.99 |

Full table by h group, including rotation: docs/results/omy_learned_r_001/heldout_summary.md.

## What this shows and what it does not

- The learned R predicts per-frame measurement error better than any h table, for both refiners, on train sequences it
  did not see. Its sigmas are close to calibrated (about 68% / 95% within 1σ / 2σ).
- The gain over table-refit is larger for FoundationPose (NLL 7.60 vs 10.23) than for geometry (5.98 vs 7.23).
- The stage-3 table was badly miscalibrated for FoundationPose (translation 1σ coverage 0.41). It had been fitted on
  geometry rollouts.
- The imm-corr variance is far too wide on visible frames: geometry NLL 12.34 vs 5.16 for the uncorrected table. This
  matches the partial-occlusion lag seen in stage 3.
- Not shown yet:
  - Whether this improves tracking. Each sample here is an independent single refinement from a perturbed GT start; in
    the filter, errors are correlated over time. The pre-registered filter variants (imm-lr, imm-lr-corr on
    validation16) had not been run at this point; see part 2.
  - Only 13 held-out sequences, 3 objects, and 272 hidden frames in the held-out part.

# Part 2: learned R inside the IMM filter (validation16) — not adopted

Runs: outputs/omy_learned_r_eval_001. 72 runs, 1152 clips, 0 missing, 0 retries. Pairing as in the plan addendum.
Analysis: `analyze_hidden_policy.py --root outputs/omy_learned_r_eval_001 --families none,P,M,frame,constant,FoundationPose-r --policies imm-lr,imm-lr-corr`.
Tables: docs/results/omy_learned_r_eval_001/ (tables.md, family_summary.md).

Family mean mm (rotation deg) / failure clips summed over seeds / c1 c2. FoundationPose-r static failure count is 9 because
the single static run is counted once per R seed (3 failure clips).

| init | family | static | hide-hold (stage 2) | imm-corr (stage 3) | imm-lr | imm-lr-corr |
|---|---|---|---|---|---|---|
| oracle | none | 4.08 (7.4°) / 4 | 1.54 (3.8°) / 0 YY | 1.40 (4.3°) / 0 Yn | 3.73 (5.1°) / 1 nn | 5.25 (13.0°) / 6 Yn |
| oracle | M | 6.35 (5.4°) / 2 | 1.47 (3.1°) / 0 Yn | 1.34 (3.4°) / 0 Yn | 1.43 (3.9°) / 0 Yn | 3.30 (8.0°) / 5 Yn |
| oracle | constant | 3.73 (7.2°) / 3 | 1.54 (3.6°) / 0 Yn | 1.47 (4.5°) / 0 Yn | 1.51 (4.6°) / 0 Yn | 4.71 (11.7°) / 5 Yn |
| oracle | FoundationPose | 11.78 (26.8°) / 3 | 3.66 (17.3°) / 1 YY | 2.76 (6.1°) / 0 YY | 4.28 (13.8°) / 2 Yn | 7.75 (11.7°) / 5 Yn |
| registered | none | 5.03 (9.2°) / 5 | 1.60 (3.9°) / 0 YY | 1.41 (4.4°) / 0 Yn | 4.15 (5.3°) / 2 nn | 6.87 (14.3°) / 8 Yn |
| registered | FoundationPose | 5.04 (24.5°) / 3 | 3.57 (16.6°) / 1 YY | 2.78 (6.1°) / 0 YY | 7.38 (15.0°) / 2 nn | 8.16 (12.0°) / 6 Yn |

All families: docs/results/omy_learned_r_eval_001/family_summary.md. No family passes the adoption rule with either variant.

## What happened

- **imm-lr**: the learned R says about 2.4-2.7 mm translation sigma on hidden frames. That is roughly right for one
  independent measurement, but hidden-frame errors point the same way over many frames, so the state is pulled step by step.
  Same failure as stage-3 `imm`: geometry-none s44 box_full_occlusion_03 107 mm (full_occlusion +31 mm vs static);
  FoundationPose relative-motion / release clips also fail. The geometry families with lower raw error
  (M 1.43, constant 1.51 mm oracle) come close to hide-hold but still fail c2 (+0.9 to +1.3 mm on a visible scenario).
- **imm-lr-corr**: multiplying the learned R by the stage-3 correlation factor (x28.5 at h < 0.2) makes visible
  measurements far too weak. The filter then lags real motion: worst visible scenario +14 mm (none, constant), +29 mm
  (FoundationPose), rotation 12-14°. The full-occlusion gain stays (c1 passes), but everything else gets worse.
- The held-out per-frame result (part 1) did not carry over. Being well calibrated per frame is not enough when the
  errors are correlated in time and the filter assumes they are independent.

## Conclusion

- Best so far stays as before: hide rules for the geometry refiner, imm-corr (table R) for FoundationPose.
- The missing piece is the temporal correlation of the measurement error, not the per-frame size. Candidates
  (not started):
  1. Model the correlated part explicitly: add a slowly varying measurement bias to the filter state (colored-noise /
     augmented-state Kalman filter), so persistent pull on hidden frames goes into the bias, not the pose.
  2. Train R (and/or the correlation) through the filter on whole train sequences (differentiable filter loss on the
     filtered pose, as in Kloss et al. 2012.14313), instead of on independent single-frame samples.
