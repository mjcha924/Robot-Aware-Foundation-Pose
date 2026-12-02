# OMY stage 2b: hidden policies on the frame-gate checkpoints (omy_hidden_policy_002) — plan

Written 2026-12-02, before any stage-2b evaluation. Branch `feat/omy-hidden-policy`. Test 16 withheld. No retraining.

## Question

In `omy_frame_gate_002`, frame − none differences (+3.15 mm oracle) were smaller than same-config retraining noise, and
were dominated by the two full_occlusion clips, where every arm was pulled onto the occluder. Stage 2
(`OMY_HIDDEN_POLICY_RESULTS.md`) removed most of those failures with hide-hold / hide-carry. With hidden frames handled,
does the learned frame gate (or the constant gate) do better than none on the frames that are still refined?

## Runs (fixed now)

- Checkpoints (best.pt, unchanged): `omy_frame_gate_002/training/geometry-{frame,constant}-s{42,43,44}`.
- Policies hide-hold and hide-carry, identical code, thresholds and `calibration.json` as `omy_hidden_policy_001`.
- Inits oracle-first-frame (primary) and registered (auxiliary, oracle-mask-assisted); val16, 2 iterations.
- 6 checkpoints × 2 policies × 2 inits = 24 runs. Output `outputs/omy_hidden_policy_002/` (new directory).
- none, P, M, FoundationPose hide-policy results are reused from `omy_hidden_policy_001` (same code commit for the policy path).

## Checks

Same as stage 2: every clip with no frame judged hidden must be bit-identical (pose values) to the static evaluation of
the same checkpoint; otherwise stop and report as a bug.

## Criteria (fixed now)

1. Stage-2 criteria c1 / c2 for the frame and constant families (paired with their own static).
2. Gate comparison, paired by seed under the same policy and init: frame − none and constant − none.
   "Gate better" only if the val16 mean is lower in all 3 seeds AND no visible-dominated scenario (grasp_transport,
   partial_occlusion, relative_motion, release_retreat) is worse by > 0.5 mm in any seed. Otherwise "no difference shown".
3. partial_occlusion and rotation error are reported per seed (partial_occlusion is where the geometry path helped).

## Limits known in advance

- 3 seeds; training noise is large (stage 0, same-seed reruns differ by up to 9 mm on the val16 mean), so a gate
  difference is a difference between particular checkpoints unless it is consistent across seeds.
- Validation was inspected for stage-2 design; test split is needed for an unbiased number.
