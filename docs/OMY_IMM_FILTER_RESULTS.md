# Stage 3 results: IMM filter (validation16)

Plan: docs/OMY_IMM_FILTER_PLAN.md. Runs: outputs/omy_filter_001 (64 runs). 3 registered imm-corr runs (geometry-M-s44,
geometry-frame-s43, geometry-constant-s42) failed with CUDA OOM, because another project's job was using the GPU at the
same time. They were re-run unchanged in outputs/omy_filter_001_oomrerun (same code, checkpoints, params, clips). The
partial originals are kept.

Analysis: `analyze_hidden_policy.py --root outputs/omy_filter_001_oomrerun --root outputs/omy_filter_001 ...` →
outputs/omy_filter_001/analysis_complete. Missing evaluations: 0. Tables: docs/results/omy_filter_001/complete/.

The filter also changes visible frames (unlike hide rules), so no bit-identity check against static applies to imm.

## Summary (clip-macro surface error mm, mean over seeds; rotation deg; failure clips summed over seeds; c1 c2)

See docs/results/omy_filter_001/complete/family_summary.md. Oracle init:

| family | static | hide-hold | hide-carry | imm | imm-corr |
|---|---|---|---|---|---|
| none | 4.08 (7.4°) / 4 | 1.54 (3.8°) / 0 YY | 1.91 (6.0°) / 1 Yn | 3.60 (4.3°) / 1 nY | 1.40 (4.3°) / 0 Yn |
| P | 4.65 (7.2°) / 3 | 1.57 (3.7°) / 0 Yn | 1.93 (5.8°) / 1 Yn | 5.95 (5.6°) / 2 nY | 1.40 (4.4°) / 0 Yn |
| M | 6.35 (5.4°) / 2 | 1.47 (3.1°) / 0 Yn | 1.10 (2.9°) / 0 YY | 2.72 (3.8°) / 1 YY | 1.34 (3.4°) / 0 Yn |
| frame | 7.23 (7.8°) / 4 | 1.57 (4.5°) / 0 YY | 1.98 (5.4°) / 1 Yn | 5.68 (8.5°) / 5 nY | 3.62 (5.0°) / 2 nn |
| constant | 3.73 (7.2°) / 3 | 1.54 (3.6°) / 0 Yn | 1.28 (3.8°) / 0 YY | 1.32 (3.8°) / 0 YY | 1.47 (4.5°) / 0 Yn |
| FoundationPose | 11.78 (26.8°) / 3 | 3.66 (17.3°) / 1 YY | 3.44 (17.2°) / 1 YY | 3.77 (15.8°) / 1 YY | **2.76 (6.1°) / 0 YY** |

Registered init gives the same picture (family_summary.md). FoundationPose imm-corr there: 2.78 mm, 6.1°, 0 failure clips,
c1 and c2 pass (hide-hold 3.57 mm / 16.6°, hide-carry 3.36 / 16.5°).

## Findings

- `imm` (table R, no correlation factor) fails c1 for none, P and frame: on full occlusion some checkpoints got much
  worse (none s44 +32 mm, P s42 +58 mm, oracle). Hidden measurements are still trusted enough to pull the state away, which
  is the creep seen in stage 2c. As planned, the per-frame R alone is not enough because the measurement errors are
  correlated over time.
- `imm-corr` is the best mean for none/P (1.40 vs 1.54 mm hide-hold, oracle), with 0 failure clips. But c2 fails for every
  geometry family. The loss is in partial_occlusion: geometry-none 1.74 → 2.71 mm (s42), 2.19 → 2.97 (s43), 1.61 → 2.73
  (s44). The correlation factor (x28.5 at h < 0.2) makes visible measurements weak, so the state lags when the
  object really moves while partly occluded. Not adopted for geometry under the pre-registered rule.
- FoundationPose with `imm-corr` passes both criteria in both inits and is the best FoundationPose result so far:
  2.76 mm and rotation 6.1° vs 17° for the hide rules (oracle). The hide rules leave its rotation error untouched on
  visible frames; the filter averages FoundationPose's noisy visible rotations against the motion model.
- The frame-gate family is worst under both filters (imm-corr 3.62 mm, 2 failure clips, c1 fails in oracle).

## Interpretation

- Turning the 0/1 rule into a filter works for a noisy refiner (FoundationPose), especially for rotation.
- For the accurate geometry refiner, a fixed h table cannot decide when a visible measurement should win. That is the
  reason for stage 3b (learned per-frame R, docs/OMY_LEARNED_R_PLAN.md).
- Limits: validation16 only (16 clips, 3 objects); thresholds and tables are TRAIN-fitted; the stage-3 table was fitted
  on geometry-none-s42 rollouts and used for FoundationPose too. No test16 run.
