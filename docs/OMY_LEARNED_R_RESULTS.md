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
    validation16) have not been run.
  - Only 13 held-out sequences, 3 objects, and 272 hidden frames in the held-out part.
