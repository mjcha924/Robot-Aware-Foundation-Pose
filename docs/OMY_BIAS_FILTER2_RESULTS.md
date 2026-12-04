# Stage 3d results: scaled bias propagation and mode freeze (validation16)

Plan: docs/OMY_BIAS_FILTER2_PLAN.md (written before any run). Code: commit c81ebfb. Runs: outputs/omy_bias_filter_002
(64 runs, 1024 clips, 0 missing, 0 retries, no crash). The runs started from the working tree one minute before the commit,
so run.json says source_commit feb1b23; see outputs/omy_bias_filter_002/README.md.
Analysis: `analyze_hidden_policy.py --root outputs/omy_bias_filter_002 --families none,P,M,frame,constant,FoundationPose --policies imm-bias-s,imm-bias-sf`.
Tables: docs/results/omy_bias_filter_002/ (tables.md, family_summary.md, summarize_bias2.py). No test16 run.

## Summary

Family mean mm, clip-macro, mean over seeds (rotation deg) / failure clips summed over seeds / c1 c2.
- static, hide and imm-corr are from the stage-3 complete analysis; imm-bias is stage 3c.
- "see 3c": that run had a crashed clip (docs/OMY_BIAS_FILTER_RESULTS.md).

Oracle init:

| family | static | hide-hold | hide-carry | imm-corr | imm-bias | imm-bias-s | imm-bias-sf |
|---|---|---|---|---|---|---|---|
| none | 4.08 (7.4°) / 4 | 1.54 (3.8°) / 0 YY | 1.91 (6.0°) / 1 Yn | 1.40 (4.3°) / 0 Yn | 1.42 (3.8°) / 0 YY | 1.14 (3.4°) / 0 YY | 1.17 (3.4°) / 0 YY |
| P | 4.65 (7.2°) / 3 | 1.57 (3.7°) / 0 Yn | 1.93 (5.8°) / 1 Yn | 1.40 (4.4°) / 0 Yn | 1.43 (4.0°) / 0 Yn | 1.26 (3.6°) / 0 Yn | 1.17 (3.5°) / 0 YY |
| M | 6.35 (5.4°) / 2 | 1.47 (3.1°) / 0 Yn | 1.10 (2.9°) / 0 YY | 1.34 (3.4°) / 0 Yn | 2.91 (3.5°) / 1 Yn | 1.22 (2.7°) / 0 YY | 2.54 (3.1°) / 1 YY |
| frame | 7.23 (7.8°) / 4 | 1.57 (4.5°) / 0 YY | 1.98 (5.4°) / 1 Yn | 3.62 (5.0°) / 2 nn | see 3c | 3.96 (4.1°) / 2 nY | 1.20 (3.6°) / 0 YY |
| constant | 3.73 (7.2°) / 3 | 1.54 (3.6°) / 0 Yn | 1.28 (3.8°) / 0 YY | 1.47 (4.5°) / 0 Yn | 1.48 (3.8°) / 0 Yn | 1.14 (3.3°) / 0 YY | 1.28 (4.3°) / 0 YY |
| FoundationPose | 11.78 (26.8°) / 3 | 3.66 (17.3°) / 1 YY | 3.44 (17.2°) / 1 YY | 2.76 (6.1°) / 0 YY | 3.68 (12.6°) / 1 Yn | 3.05 (12.6°) / 1 YY | 2.79 (12.5°) / 1 YY |

Registered init:

| family | static | hide-hold | hide-carry | imm-corr | imm-bias | imm-bias-s | imm-bias-sf |
|---|---|---|---|---|---|---|---|
| none | 5.03 (9.2°) / 5 | 1.60 (3.9°) / 0 YY | 1.23 (3.9°) / 0 YY | 1.41 (4.4°) / 0 Yn | 1.58 (4.1°) / 0 Yn | 1.20 (3.6°) / 0 YY | 1.28 (3.5°) / 0 YY |
| P | 4.93 (8.8°) / 4 | 1.69 (3.7°) / 0 Yn | 1.96 (5.8°) / 1 Yn | 1.42 (4.4°) / 0 Yn | 1.58 (4.3°) / 0 Yn | 1.34 (3.6°) / 0 YY | 2.67 (3.8°) / 1 nY |
| M | 79.33 (5.7°) / 1 | 1.51 (3.2°) / 0 Yn | 1.07 (2.9°) / 0 YY | 1.35 (3.5°) / 0 Yn | 1.63 (3.7°) / 0 nn | 1.32 (3.0°) / 0 YY | 1.23 (3.1°) / 0 YY |
| frame | 7.15 (11.7°) / 8 | 1.88 (8.4°) / 2 YY | 1.64 (8.4°) / 2 YY | 3.58 (5.0°) / 2 Yn | 3.88 (5.2°) / 2 nn | 1.91 (4.1°) / 1 YY | 1.29 (3.8°) / 0 YY |
| constant | 6.99 (8.5°) / 3 | 1.67 (3.7°) / 0 Yn | 1.27 (3.8°) / 0 YY | 1.49 (4.5°) / 0 Yn | 1.64 (4.2°) / 0 Yn | 1.27 (3.7°) / 0 YY | 1.31 (3.8°) / 0 YY |
| FoundationPose | 5.04 (24.5°) / 3 | 3.57 (16.6°) / 1 YY | 3.36 (16.5°) / 1 YY | 2.78 (6.1°) / 0 YY | 3.80 (12.9°) / 1 Yn | 3.29 (12.9°) / 1 YY | 3.11 (13.1°) / 1 YY |

## Adoption rule (pre-registered, unchanged)

The rule is c1 and c2 in both inits, plus an all-scenario mean within 0.5 mm of the current best.

**geometry-none** (current best: hide-hold oracle 1.54, hide-carry registered 1.23):

| variant | c1 c2 oracle | c1 c2 registered | mean oracle | mean registered | result |
|---|---|---|---:|---:|---|
| imm-bias-s | YY | YY | 1.14 | 1.20 | **passes** |
| imm-bias-sf | YY | YY | 1.17 | 1.28 (+0.04) | **passes** |

**FoundationPose** (current best: imm-corr 2.76 / 2.78 mm, 6.1° rotation):

| variant | c1 c2 both inits | mean oracle | mean registered | result |
|---|---|---:|---:|---|
| imm-bias-s | yes | +0.29 | +0.503 | fails the mean limit by 0.003 mm |
| imm-bias-sf | yes | +0.03 | +0.33 | **passes** |

- imm-bias-sf is the only variant that passes the rule for both refiners.
- **For geometry**, this is the first filter that passes in both inits. It is also better than the hide rules on the mean:
  1.17 vs 1.54 mm oracle. Rotation is 3.4-3.5° vs 3.8-3.9°.
- **For FoundationPose**, the rule passes, but rotation is much worse than imm-corr (12.5-13.1° vs 6.1°) and there is
  1 failure clip vs 0. The rule does not cover rotation. Because rotation is a primary metric, imm-corr is still
  preferable for FoundationPose; the choice is left to the user.
- **Choosing between the two variants:** picking imm-bias-sf over imm-bias-s uses validation results. Both variants were
  planned in advance, but the choice between them was not.
- **Other families:**
  - imm-bias-s fails c2 in P oracle (+0.52 mm) and c1 in frame oracle (s43 box_full_occlusion_03, 75 mm).
  - imm-bias-sf fails c1 in P registered (s42 box_full_occlusion_03, 68.8 mm, static 39.8 mm).

## Stage-3c failure cases

Clip mean surface error, mm:

| case | static | imm-corr | 3c imm-bias | 3d -s | 3d -sf |
|---|---:|---:|---:|---:|---:|
| oracle frame-s42 cylinder_grasp_transport_05 | 5.2 | 34.3 | crash | 62.0 | 1.5 |
| registered frame-s43 box_full_occlusion_03 | 2.4 | 0.5 | 67.3 | 0.9 | 0.8 |
| oracle M-s44 box_full_occlusion_03 | 162.3 | 0.6 | 68.0 | 0.8 | 0.6 |
| oracle none-s44 box_full_occlusion_03 (creep case) | 44.7 | 0.8 | 1.5 | 0.5 | 0.6 |
| oracle FoundationPose cylinder_relative_motion_03 | 13.3 | 6.1 | 13.7 | 13.2 | 13.2 |

- relative_motion is no longer a problem for geometry (worst visible change for none: −0.08 mm oracle, +0.06 mm
  registered; it was +0.81 mm in 3c).
- FoundationPose cylinder_relative_motion_03 is unchanged (13 mm, same as static); imm-corr is better there (6 mm).

## Remaining failures

box_full_occlusion_03 still fails for some checkpoints, about 68-75 mm with the pose following the gripper. Which
checkpoint fails depends on the variant:
- s: frame-s43 oracle;
- sf: M-s43 oracle and P-s42 registered.

The mode freeze does not remove this completely. Not investigated yet: the switch may happen before h passes 0.85, or
through the Markov switching.

## Limits

- validation16 has been used for stages 3, 3b, 3c and 3d. Both 3d changes were designed after looking at 3c validation
  logs (the first is backed by a TRAIN check).
- The improvement over hide rules (about 0.3 mm) is small, on 16 clips and 3 objects.
- An unbiased number needs test16. This would be the second use of test16 and must be labelled so. Not run without the
  user's approval.
