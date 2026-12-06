# Max-data retrain results: validation16 and test16 (test16 = SECOND USE)

Plan: docs/OMY_MAXDATA_PLAN.md (committed 204e294 before training and before test16 was opened again). Second use of test16
approved by the user on 2026-12-06. Runs: outputs/omy_maxdata_001 (3 trainings, 1664 evaluations, 0 missing, 0 retries).
Analysis: `scripts/analyze_maxdata.py --output outputs/omy_maxdata_001/analysis`; tables in
docs/results/omy_maxdata_001/tables.md. Nothing was selected on test16.

- D training samples: 15,990 (A 5,521; C 12,747). validation16 one-step error at best.pt: 2.98 / 2.90 / 2.89 mm (mean
  2.92; C 2.92, A 3.06). About 25 min per training run.
- Reproducibility: FoundationPose static (11.46 mm) and hide-carry (7.00 mm) on test16 oracle match the first use exactly.

## test16, oracle-first-frame init (primary) — SECOND USE

Clip-macro surface error mm, mean over seeds (s42 / s43 / s44), rotation deg, failure clips summed over seeds:

| family | static | hide-carry | imm-corr | imm-bias-sf |
|---|---|---|---|---|
| FoundationPose (original) | 11.46 (33.4°) / 6 | 7.00 (21.0°) / 3 | 9.25 (16.6°) / 4 | 5.54 (15.4°) / 3 |
| A (old 86) | 24.76 (11.9°) / 11 | 6.61 (11.0°) / 6 | 13.40 (10.6°) / 11 | 7.47 (9.5°) / 7 |
| C (+new OMY +Franka train) | 7.33 (12.9°) / 9 | 8.67 (9.9°) / 9 | 9.62 (12.8°) / 10 | **4.97** (5.8°) / 7 |
| D (all data) | 7.48 (7.1°) / 9 | 10.02 (11.3°) / 6 | 11.68 (11.9°) / 10 | 6.97 (8.8°) / 6 |

Registered init (auxiliary): FoundationPose static 10.27 (33.5°), imm-bias-sf 5.47 (16.8°); A imm-bias-sf 6.65; C
imm-bias-sf 5.20; D static 7.55, imm-bias-sf 6.87 mm.

Per seed, imm-bias-sf oracle: C 3.81 / 7.15 / 3.95, D 6.92 / 6.87 / 7.10, A 6.43 / 6.69 / 9.28 mm.

## Findings

1. **Against the original FoundationPose:** the best geometry setting on test16 is C + imm-bias-sf, 4.97 mm (5.8°) vs
   11.46 mm (33.4°) for the original tracker without a filter, and vs 5.54 mm (15.4°) for FoundationPose with the same
   filter. The mean gain over FoundationPose + filter is small (0.6 mm, 2 of 3 seeds better); rotation is much better
   (5.8° vs 15.4°).
2. **More data did not help on test16 overall.** D − C with imm-bias-sf: +2.00 mm oracle (+3.12 / −0.28 / +3.16), +1.67
   registered. D − A: −0.50 oracle, +0.21 registered. On validation16 D + imm-bias-sf is 1.30 / 1.44 mm (A 1.17 / 1.28).
3. **The difference is almost entirely one scenario, relative_motion (object moving relative to the gripper; 4 of the 16
   test clips).** With imm-bias-sf (oracle), box_relative_motion_04 is 65.8-69.8 mm for all three D seeds and for A s42 /
   s43, but 22-23 mm for C and 24 mm for FoundationPose; cylinder_relative_motion_04 is 14-20 mm for every model.
   relative_motion (11 sequences) and full_occlusion (7) exist only in the old 86-sequence train set; the new data has
   none, so their share of the training data drops as data is added (not verified as the cause).
   - Supplementary view, chosen after seeing the results (not in the plan), test16 without the 4 relative_motion clips,
     oracle: D + imm-bias-sf **1.85 mm (3.3°)**, C 3.14 (3.4°), A 3.86 (4.8°), FoundationPose + imm-bias-sf 3.80 (15.4°),
     original FoundationPose 8.80 mm (30.5°). Registered: all filters about 2.9-3.7 mm, rotation 14-17°.
4. **More data makes the refiner itself much more robust:** static (no filter) test16 oracle A 24.76 → C 7.33 / D 7.48 mm;
   full_occlusion 108 → 27 / 24 mm; D static rotation 7.1° (A 11.9°). On validation16 D static is 2.24 mm (A 4.08).
5. **Which rule passes the old criteria on test16:** c1 (full occlusion fixed) holds for hide-carry and imm-bias-sf in every
   family. c2 (no visible scenario worse than static by > 0.5 mm) fails for every geometry family, because relative_motion
   and release_retreat get worse with the rules; it holds for FoundationPose + imm-bias-sf in both inits.

## What this means

- The refiner + imm-bias-sf combination is the best on test16 (C) and the same family of methods is best on every other set,
  but the gain depends on the checkpoint mostly through relative_motion, where all methods still fail (14-70 mm).
- relative_motion is the main open problem. It is a data gap (no new relative_motion data) and a filter-logic gap (the
  HELD / bias model assumes the object stays put in the hand).
- test16 has now been used twice. It should not be used for tuning; a new test set would be needed for any later claim.

## Limits

- 16 test clips, 3 objects, 4 relative_motion clips; seed spread is large (C 3.8-7.2 mm).
- IMM / bias parameters were fitted with A-s42 measurements and used unchanged for C and D.
- The "without relative_motion" view was chosen after seeing the results.
