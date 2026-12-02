# OMY test16 final evaluation (omy_test16_final_001) — plan

Written 2026-12-02, before any test16 file is opened or evaluated. Approved by the user ("둘다 돌려보자": run both
hide-hold and hide-carry on test). This is the single use of the reserved test split for this design; nothing below is
changed after results are seen, and no checkpoint, threshold or rule is selected on test.

## What is fixed (all chosen on train / validation before this point)

- Rules: static (no rule), hide-hold, hide-carry. Code `feat/omy-hidden-policy` at the commit recorded in
  `code_commit.txt`; thresholds from the TRAIN-only `calibration.json` of `omy_policy_001` (hidden > 0.85 at
  τ = 0.1 diameter; gripper closed > 0.4508; CarryEvidence window 10, 5 mm).
- Models (no retraining, no selection):
  - FoundationPose (method visual), the original tracker.
  - geometry fusion, no gate: all existing checkpoints of this configuration —
    `omy_frame_gate_002/training/geometry-none-s{42,43,44}` and `omy_retrain_5080_001/training/temporal-geometry-s{42,43,44}`
    (s44 of the two runs has identical training; reported, counted once).
- Inits: oracle-first-frame (primary) and registered (auxiliary; FoundationPose register with the dataset's oracle
  visible mask, one registration per clip, fixed seed, no retries). Initial poses are generated for the test split with the
  same scripts as the validation ones (`Robot-Aware-Foundation-Pose`, `prepare_omy_initial_poses.py --oracle-first-frame`,
  `prepare_registered_initial_poses.py`) into `outputs/omy_test16_final_001/initial-{oracle,registered}`.
- 7 models × 3 rules × 2 inits = 42 runs of test16, 2 iterations. New output directory `outputs/omy_test16_final_001/`.

## Reported (no pass/fail; numbers are reported as they come)

- clip-macro surface error mm (primary), per scenario; rotation deg (primary alongside); translation; ADD-S supplementary;
  lost_final50 and failure-analysis outcome kept separate; failure clips (mean > 10 mm or final > 50 mm).
- Paired rule − static per checkpoint; hide-hold vs hide-carry; geometry vs FoundationPose under each rule;
  mean ± sd over the geometry checkpoints.
- Check: clips with no frame judged hidden must be bit-identical to static.
