# Stress test on the new generated data, incl. a second robot (plan, before any run)

## Purpose

Run the main trackers on all new data from the data-generation branch (read-only) and see what breaks. This is a stress
test, not an adoption decision: the adoption rule stays tied to validation16. Findings decide what to work on next.

## Data (omy-tracking-dataset, feat/data-generation-pipeline-v1 outputs; read-only)

| group | sequences | source | used before by us |
|---|---:|---|---|
| OMY-L | 62 | generation_lighting_cohort_20261204/dataset, OMY: 31 parents x {side, weak_diffuse} lighting | never |
| OMY-O | 31 | the 31 OMY parents (diversity 18, camera 5, growth 8) | refiners: never. Bias/learned-R tables: fitted on their teacher-forced measurements (TRAIN), so imm-bias numbers here are in-sample for the tables |
| Franka | 9 | 3 physical Franka Panda episodes x {original, side, weak_diffuse} (diversity, camera, growth + lighting cohort) | never |

- All are labelled split=train by the data branch.
- There are 20 parent groups, none shared with expansion validation/test (checked from the manifest fields only).
- Scenarios: grasp_transport, partial_occlusion and release_retreat only. There is no full_occlusion or relative_motion,
  so c1 cannot be tested here.
- OMY-L parents are OMY-O sequences, so OMY-L vs OMY-O on the same parent measures the lighting effect directly.

## Runs

- Init: oracle-first-frame only (GT pose at frame 0, labelled). No registration outputs exist for these sequences.
- Models: geometry-none-s42/43/44 (refiner trained on the old 86 OMY train sequences) and FoundationPose.
- Policies: static, hide-hold, hide-carry, imm-corr, imm-bias-s, imm-bias-sf. Same calibration, IMM / bias parameter
  files and iterations (2) as validation16.
- 102 sequences x 4 models x 6 policies, outputs/omy_newdata_001.

## Franka adaptations (fixed here, before any Franka result)

- The reader accepts the `robot_tracking` manifest block, which has the same fields as `omy_tracking`.
- Effector link: panda_hand.
- Gripper closed:
  - mean of panda_finger_joint1/2 below 0.02 m, the midpoint of their 0-0.04 m range;
  - for OMY the closure measure is above its threshold, so a `closed_below` flag is added to the calibration file;
  - OMY behaviour is unchanged.
- Everything else (hidden threshold 0.85, probe tau, IMM Q / switching, bias tables) is the OMY value, used as is. The
  geometry refiner sees Franka link surface points it was never trained on. This is part of what is tested.

## Reported

Per group (OMY-L, OMY-O, Franka) and scenario, for each model and policy:
- clip-macro surface error mm, rotation deg, ADD-S (supplementary);
- failure clips (mean > 10 mm or lost in final 50 frames);
- change vs static, and the worst scenario change (the c2-style check, limit 0.5 mm);
- lighting effect (OMY-L minus its OMY-O parent);
- anything that crashes, and the failure cases looked at frame by frame.

## Not done here

Any refit or retraining on this data, test16, any change to validation16 conclusions.
