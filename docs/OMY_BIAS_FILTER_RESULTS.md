# Stage 3c results: IMM filter with a measurement-bias state (validation16) — not adopted

Plan: docs/OMY_BIAS_FILTER_PLAN.md (written before data). Code: src/robot_conditioned_pose/imm_filter.py (`BiasParams`,
`IMMBiasFilter`), scripts/fit_bias_params.py, `--policy imm-bias` in scripts/evaluate_robot_tracker.py.
Runs: outputs/omy_bias_filter_001/eval (32 runs). Analysis:
`analyze_hidden_policy.py --root outputs/omy_bias_filter_001 --families none,P,M,frame,constant,FoundationPose --policies imm-bias`.
Tables: docs/results/omy_bias_filter_001/ (tables.md, family_summary.md, fitted params *.json / *.md).
No test16 run.

## Parameters (TRAIN only)

- Data:
  - 86 old train sequences plus 31 new OMY train sequences from the data-generation branch (read-only; list in
    extra_train_sequences.json);
  - teacher-forced, every frame;
  - geometry-none-s42 and FoundationPose.
- Geometry translation, all data:

  | h bin | a | s_b mm | s_v mm |
  |---|---:|---:|---:|
  | 0–0.2 | 0.99 | 0.29 | 0.10 |
  | 0.6–0.7 | 0.93 | 1.05 | 0.36 |
  | ≥ 0.95 | 1.00 | 9.76 | 5.17 |

  Most of the error is a persistent bias, not per-frame noise, and the bias grows strongly with occlusion.
- Stability:
  - Geometry: new-only data gives about 2x larger bias than old-only. For example, at h ≥ 0.95 s_b is 3.9 mm with old-only
    data and 14.6 mm with new-only data. The new contexts and cameras are harder for this refiner.
  - FoundationPose: old and new are close.
  - As planned, the combined fit was used. Full table: geometry-none-s42.md, foundationpose.md.

## Run status

- 511 of 512 clips finished.
- Oracle geometry-frame-s42 cylinder_grasp_transport_05 crashed at frame 574 of 771. The filtered pose diverged:
  - surface error was 0.2 mm at frame 500, 61 mm at frame 550 and 5.3 m at frame 570, after which the crop transform
    became singular (`linalg.inv` error in make_crop_data_batch);
  - a separate rerun (outputs/omy_bias_filter_001/crash_repro_001, same inputs) crashed at the same frame, so the crash
    is deterministic and not caused by OOM;
  - it is counted as a failure clip;
  - that run is averaged over its 15 finished clips (marked * below), and c1/c2 for oracle frame are not computed.
- The worker's retry hit the partial output directory and skipped (by design it never overwrites). Original partial output
  kept.
- No OOM retries.

## Summary

Family mean mm, clip-macro, mean over seeds (rotation deg) / failure clips summed over seeds / c1 c2.
The static, hide and imm-corr columns are from the stage-3 complete analysis (same clips, checkpoints and initial poses).

Oracle init:

| family | static | hide-hold | hide-carry | imm-corr | imm-bias |
|---|---|---|---|---|---|
| none | 4.08 (7.4°) / 4 | 1.54 (3.8°) / 0 YY | 1.91 (6.0°) / 1 Yn | 1.40 (4.3°) / 0 Yn | 1.42 (3.8°) / 0 YY |
| P | 4.65 (7.2°) / 3 | 1.57 (3.7°) / 0 Yn | 1.93 (5.8°) / 1 Yn | 1.40 (4.4°) / 0 Yn | 1.43 (4.0°) / 0 Yn |
| M | 6.35 (5.4°) / 2 | 1.47 (3.1°) / 0 Yn | 1.10 (2.9°) / 0 YY | 1.34 (3.4°) / 0 Yn | 2.91 (3.5°) / 1 Yn |
| frame | 7.23 (7.8°) / 4 | 1.57 (4.5°) / 0 YY | 1.98 (5.4°) / 1 Yn | 3.62 (5.0°) / 2 nn | 1.46* (4.1°) / 1 (crash) -- |
| constant | 3.73 (7.2°) / 3 | 1.54 (3.6°) / 0 Yn | 1.28 (3.8°) / 0 YY | 1.47 (4.5°) / 0 Yn | 1.48 (3.8°) / 0 Yn |
| FoundationPose | 11.78 (26.8°) / 3 | 3.66 (17.3°) / 1 YY | 3.44 (17.2°) / 1 YY | 2.76 (6.1°) / 0 YY | 3.68 (12.6°) / 1 Yn |

Registered init:

| family | static | hide-hold | hide-carry | imm-corr | imm-bias |
|---|---|---|---|---|---|
| none | 5.03 (9.2°) / 5 | 1.60 (3.9°) / 0 YY | 1.23 (3.9°) / 0 YY | 1.41 (4.4°) / 0 Yn | 1.58 (4.1°) / 0 Yn |
| P | 4.93 (8.8°) / 4 | 1.69 (3.7°) / 0 Yn | 1.96 (5.8°) / 1 Yn | 1.42 (4.4°) / 0 Yn | 1.58 (4.3°) / 0 Yn |
| M | 79.33 (5.7°) / 1 | 1.51 (3.2°) / 0 Yn | 1.07 (2.9°) / 0 YY | 1.35 (3.5°) / 0 Yn | 1.63 (3.7°) / 0 nn |
| frame | 7.15 (11.7°) / 8 | 1.88 (8.4°) / 2 YY | 1.64 (8.4°) / 2 YY | 3.58 (5.0°) / 2 Yn | 3.88 (5.2°) / 2 nn |
| constant | 6.99 (8.5°) / 3 | 1.67 (3.7°) / 0 Yn | 1.27 (3.8°) / 0 YY | 1.49 (4.5°) / 0 Yn | 1.64 (4.2°) / 0 Yn |
| FoundationPose | 5.04 (24.5°) / 3 | 3.57 (16.6°) / 1 YY | 3.36 (16.5°) / 1 YY | 2.78 (6.1°) / 0 YY | 3.80 (12.9°) / 1 Yn |

The geometry-P-s44 and geometry-none-s44 checkpoints differ by sha256, but they give identical static and imm-bias
numbers. Recorded as is.

## Adoption rule (pre-registered)

The rule is c1 and c2 in both inits for geometry-none and for FoundationPose, plus a mean within 0.5 mm of the current
best.

- **geometry-none:**
  - Oracle passes c1 and c2. This is the first filter to pass both for a geometry family in oracle.
  - Registered fails c2. relative_motion is worse than static by +0.81 mm (s42) and +0.62 mm (s44); the limit is 0.5 mm.
  - Not adopted.
- **FoundationPose:**
  - c2 fails in both inits: relative_motion +1.91 mm (oracle) and +2.09 mm (registered).
  - The mean is also worse than imm-corr (3.68 vs 2.76 mm, rotation 12.6° vs 6.1°).
  - Not adopted.

Best so far stays: hide rules for geometry, imm-corr for FoundationPose.

## Findings

- **The creep problem is fixed.** On box_full_occlusion_03, geometry-none-s44 (mm):

  | init | static | hide-hold | imm | imm-corr | imm-bias |
  |---|---:|---:|---:|---:|---:|
  | oracle | 44.7 | 0.62 | 109.2 | 0.78 | 1.52 |
  | registered | 44.8 | 0.71 | 109.3 | 0.79 | 1.41 |

  The persistent pull during occlusion now goes into the bias state, as intended. full_occlusion is better than static
  for every seed in every family except registered M and frame (c1 n there; oracle frame not computed).
- **Visible frames are no longer lagging the way imm-corr did.**
  - partial_occlusion vs static for geometry-none: −0.14 to −0.22 mm (oracle) and +0.00 to +0.06 mm (registered).
    imm-corr was +0.8 to +1.1 mm here.
  - Rotation for geometry-none: 3.8° (oracle), as good as hide-hold and better than imm-corr (4.3°).
- **Remaining weak spot: relative_motion.** The object moves relative to the gripper. Likely cause (not verified): the HELD mode, together with a
  slowly changing bias, follows the gripper instead of the object for a while.
  - geometry: +0.2 to +0.8 mm vs static;
  - FoundationPose: about +2 mm. FoundationPose cylinder_relative_motion_03 is a failure clip in both inits: 13.7 mm,
    static 13.3, imm-corr 6.1.
- **Instability in some geometry checkpoints.**
  - Oracle geometry-frame-s42 cylinder_grasp_transport_05 diverged to metres and crashed (above).
  - Registered geometry-frame-s43 box_full_occlusion_03: 67.3 mm (static 2.4, imm-corr 0.5).
  - Oracle geometry-M-s44 box_full_occlusion_03: 68.0 mm (static 162.3, imm-corr 0.6).
  - The filter has no guard against a runaway state. imm-corr's very weak R hides this; imm-bias trusts visible
    measurements more, so a bad lock-on can now pull the state away.
- **FoundationPose:** imm-bias helps rotation over the hide rules (12.6° vs 17°) but less than imm-corr (6.1°). A bias
  that is allowed to change slowly also absorbs real visible motion that imm-corr's heavy averaging does not chase.

## Limits

- validation16 only (16 clips, 3 objects).
- Parameters were fitted on geometry-none-s42 and used for all geometry checkpoints.
- The isotropic bias treats all axes the same.
- The new train data shifted the geometry bias fit a lot (old vs new about 2x), so the parameters are not yet stable
  with respect to the data.
