# Stage 4b scale-up results: retraining the geometry refiner on new OMY and Franka data

Plan: docs/OMY_SCALEUP_PLAN.md (written before training). Runs: outputs/omy_scaleup_001 (caches, 6 trainings, 2328
evaluations, 0 missing, 0 retries). Analysis: `scripts/analyze_scaleup.py --output outputs/omy_scaleup_001/analysis`;
tables in docs/results/omy_scaleup_001/tables.md. No test16 run. Held-out runs use oracle-first-frame init.

Run notes:
- The first training start failed: the new duplicate-sequence check treated lighting derivatives (same frames file as their
  parent) as duplicates. Fixed (commit bb87bc8: only overlap between caches is rejected; there was none). The second start
  stopped at the disk guard (9 GB, meant for cache preparation; caches already existed); the guard was moved. Logs kept.
- Training samples: A 5,521; B 10,842 (+5,321 new OMY); C 12,747 (+1,905 Franka). About 22 min per training run.

## validation16 one-step error at best.pt (mm, s42 / s43 / s44)

| model | s42 | s43 | s44 | mean |
|---|---:|---:|---:|---:|
| A | 3.08 | 2.99 | 3.12 | 3.06 |
| B | 2.97 | 2.97 | 2.94 | 2.96 |
| C | 2.87 | 2.96 | 2.94 | 2.92 |

## Tracking, clip-macro surface error mm (mean over seeds; rotation deg)

Held-out OMY without the overhead-camera parent (33 sequences; supplementary view, see below):

| policy | A | B | C | FoundationPose |
|---|---|---|---|---|
| static | 4.20 (2.9°) | 1.14 (2.3°) | 1.13 (2.1°) | 2.97 (14.2°) |
| hide-carry | 1.46 (2.2°) | 1.15 (2.3°) | 1.13 (2.1°) | 3.01 (14.2°) |
| imm-corr | 1.26 (1.9°) | 0.98 (1.9°) | 1.00 (1.8°) | 1.65 (2.1°) |
| imm-bias-sf | 1.17 (1.8°) | 0.95 (1.8°) | 0.96 (1.7°) | 1.53 (2.7°) |

Held-out OMY, all 36 sequences: A 6.2-8.5, B 4.9-6.2, C 6.3-8.2 mm. The 3 overhead sequences (one parent with its two
lighting variants) fail for every model and policy, so they dominate the mean.

Held-out Franka (3 sequences, one group each of grasp_transport, partial_occlusion, release_retreat):

| policy | A | B | C | FoundationPose |
|---|---|---|---|---|
| static | 0.88 | 0.77 | 0.63 | 2.17 |
| imm-corr | 0.83 | 0.73 | 0.60 | 2.13 |
| imm-bias-sf | 0.97 | 0.74 | 0.57 | 1.87 |

validation16 (old OMY distribution, includes full_occlusion and relative_motion):

| init | policy | A | B | C |
|---|---|---|---|---|
| oracle | static | 4.08 / 4 fail | 5.03 / 4 | 5.43 / 6 |
| oracle | hide-carry | 1.91 / 1 | 2.98 / 1 | 3.95 / 3 |
| oracle | imm-corr | 1.40 / 0 | 1.43 / 0 | 1.46 / 0 |
| oracle | imm-bias-sf | 1.17 / 0 | 1.26 / 0 | 1.36 / 0 |
| registered | static | 5.03 / 5 | 3.24 / 2 | 5.15 / 5 |
| registered | hide-carry | 1.23 / 0 | 1.30 / 0 | 1.43 / 1 |
| registered | imm-corr | 1.41 / 0 | 1.44 / 0 | 1.47 / 0 |
| registered | imm-bias-sf | 1.28 / 0 | 1.32 / 0 | 1.38 / 0 |

(mm / failure clips summed over seeds). imm-bias-sf passes c1 and c2 against each family's own static in both inits for A,
B and C; imm-corr fails c2 for all three (as before for A).

## Findings

1. **More OMY data helps on new scenes, for every seed.** Held-out OMY without the overhead parent, paired by seed, B − A:
   static −3.07 mm (−1.8 / −1.8 / −5.6), hide-carry −0.31, imm-corr −0.29, imm-bias-sf −0.22 (every seed negative for
   every policy). B's refiner alone (static 1.14 mm) is as good as A with the best filter (1.17 mm). So the current model
   was limited by its training data, which supports the concern about the first sequences.
2. **Adding Franka helps Franka and does not hurt OMY held-out.** Franka held-out C − B: −0.14 mm for static / hide-carry /
   imm-corr, −0.16 for imm-bias-sf (all 12 seed pairs ≤ 0; the smallest is −0.00). OMY held-out without overhead C − B:
   −0.01 to +0.03 mm. Only 3 Franka held-out clips, and C also has 18 % more samples than B, so this is not a clean
   robot-mixing effect.
3. **validation16 does not improve and is a little worse.** With the filters, B − A is +0.03 to +0.09 mm and C − A +0.06
   to +0.18 mm (both inits). Without filters, full_occlusion gets much worse (static oracle full_occlusion 9.0 → 24.5 / 27.7
   mm) and hide-carry has new release_retreat failures (box_release_retreat_03: B-s42 82.7 mm, C-s44 89.6 mm). The new data
   has no full_occlusion or relative_motion scenarios, which validation16 has. One-step validation error improved
   (3.06 → 2.92 mm) while closed-loop tracking on validation16 did not, so one-step error is not a reliable proxy here.
4. **The overhead failure is not fixed by data.** omy_box_grasp_transport_00_compact_workbench_view_overhead fails for A, B,
   C and FoundationPose with all policies (grasp while hidden, docs/OMY_NEWDATA_EVAL_RESULTS.md cause 1). The C − B
   difference on all 36 OMY sequences (+1.5 to +2.0 mm) comes from these 3 sequences (C-s44 static +6.7 mm).
5. **The filters gain less with a better refiner.** Held-out OMY without overhead: filter vs static is −3.0 mm for A but
   −0.2 mm for B and C. imm-bias-sf stays the best or tied-best policy in every set.

## Limits

- IMM / bias parameters were fitted with A-s42 measurements and transferred to B and C unchanged.
- Held-out: 7 OMY groups and 3 Franka groups (3 Franka clips, no lighting variants); no full_occlusion or relative_motion.
- validation16 has now been used again (stages 3-3d, 4b). B / C best.pt was also selected on validation16 one-step error.
- Model sizes not matched (C > B in samples).

## Not done here

test16, 4a (grasp / release handover), refitting filter parameters for B / C, any decision on replacing A.
