# Stage 4: fixes from the new-data stress test, and OMY + Franka mixed training (plan, before any run)

Why: docs/OMY_NEWDATA_EVAL_RESULTS.md. The main failures come from mode / hidden decisions that need visual evidence
(grasp while hidden, self-locking hidden test, false hidden on Franka). The second request is to train with OMY and
Franka data mixed.

## 4a. Kinematic grasp / release handover (no training)

Runtime inputs only (gripper state from joints, effector FK, current estimate). Rule fixed here, before any run:

- **Grasp onset** (gripper closed changes from open to closed at frame k, or is closed at frame 0): if the estimated object
  centre is within `0.5 * mesh diameter + 30 mm` of the grasp point (world frame), the object is taken as held. The
  grasp point is the midpoint of two distal finger link origins from measured FK (`--grasp-links`): OMY
  rh_p12_rn_l2 / rh_p12_rn_r2, Franka panda_leftfinger / panda_rightfinger.
  - Amendment (2026-12-06, before any evaluation run): the first version used the effector link origin. A code smoke run
    on one new-data clip fired no grasp event; FK shows link6 is about 250 mm and panda_hand about 120 mm from a grasped
    object, while the finger midpoint is 34-61 mm (4 new-data clips, GT used only for this geometry check). The smoke
    run's error numbers are not used for anything.
  - Held means: hide-carry `carried = True`; IMM filters: mode probabilities set to (STATIC 0.01, HELD 0.99).
- **Release** (closed changes to open): hide-carry `carried = False`; IMM mode probabilities set to (0.99, 0.01).
- Nothing else changes: same calibration, thresholds, IMM / bias parameter files, mode freeze in imm-bias-sf (the reset is
  applied regardless of h).
- Variants (flag `--grasp-handover` on the existing policies): `hide-carry-g`, `imm-corr-g`, `imm-bias-sf-g`.
- Expected effect: cause 1 (overhead grasp) and cause 4 (Franka starts closed). Cause 2 (no recovery after release) is
  not addressed directly; whether it disappears because the pose at release is now right is reported. Cause 3 (marker
  roll flip) is a refiner limitation and is not addressed.

Evaluation:
- validation16, both inits, geometry-none s42/43/44 and FoundationPose. This is another use of validation16 (stages 3, 3b,
  3c, 3d before); labelled.
- New data (102 sequences, oracle init), same models.
- Adoption rule unchanged (c1, c2 in both inits; mean within 0.5 mm of the current best). New-data results are reported
  next to it, not used for the rule.
- Reported regardless of outcome: rotation, failure clips, the four cause clips by name.

## 4b. OMY + Franka mixed training (geometry refiner)

Data available now (read-only, data-generation branch):
- OMY: 31 new parents (+62 lighting derivatives).
- Franka: 3 parents (+6 lighting derivatives). The data branch has 5 more Franka trials accepted on 2026-12-06 but not yet
  released (its batch stopped with an error at 5/10). With 3 parents a Franka held-out set is not meaningful, so 4b
  waits for the release. Preparation (split, cache code) is done now.

Data-branch state checked 2026-12-06 (read-only): 5 new Franka trials accepted (4 new parent groups, split=train,
role=development) in generation_completion_20261205, physical capture only (no lighting derivatives yet); the batch stopped
on an OMY trial that failed its behaviour check; no generation process is running. The data branch reserves the
Franka / box / pause_reverse family (all views and lighting) as its own validation set; those sequences are never used for
training or tuning here.

Split (fixed before training, by parent group only, never by results):
- new parents are split train / held-out by `sha256(parent_group) mod 3 == 0` -> held-out (about 1/3), separately for
  OMY and Franka; lighting derivatives follow their parent;
- if the Franka held-out set is empty, the first Franka parent group in sorted order (all its parents) is moved there.
  (Corrected 2026-12-06 before any training: the first version moved a single parent, which split one group.)

Models (geometry mode, seeds 42/43/44, same epochs / lr / batch / best.pt rule as the existing geometry-none):
- A: existing geometry-none (old 86 OMY train);
- B: old 86 + new OMY train parents;
- C: B + Franka train parents.
- B vs C isolates adding Franka; A vs B isolates more OMY data.

Evaluation (oracle init): held-out OMY, held-out Franka, validation16 (OMY regression check); policies static and imm-corr
(primary: their parameters were fitted on old train only) and imm-bias-sf (secondary: its bias tables were fitted with all
31 new OMY parents, including the held-out ones, so it is in-sample there).

Work needed before 4b: training-cache preparation for `robot_tracking` (Franka) sequences, including Franka link surface
points; check against the existing cache for OMY sequences (identical output for an OMY sequence).

## Not done here

test16; changing metrics or the validation split; any parameter refit.
