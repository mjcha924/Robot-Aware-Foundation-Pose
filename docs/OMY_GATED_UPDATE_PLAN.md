# OMY stage 2c: measurement gating on frames judged hidden (omy_hidden_policy_003) — plan

Written 2026-12-02, before any stage-2c evaluation. Branch `feat/omy-hidden-policy`. Test 16 withheld. No retraining.

## Why (validation was looked at; recorded as such)

Stage 2/2b: hide-carry fails on one release clip (box_release_retreat_03) in 3 of 9 geometry checkpoints
(none-s43, P-s43, frame-s42). Frame logs (oracle, none-s43): the plain static tracker keeps 1–2 mm through the release;
the hidden flag fires on frames 120–131 while the object is 20–34 % visible (probe hidden fraction 0.87–0.91, just over the
0.85 threshold; ~0.75 before). Holding the prediction drifts 4 → 19 mm (the object moves differently from both the
static and the attached prediction), and refinement restarting from 19 mm converges to a flipped box. hide-hold drifted to
17 mm and happened to recover. The flag is right in being "heavily occluded"; the error is skipping a measurement that
was still usable.

## Rule (fixed now): gated update

Kalman-style innovation gating: on a frame judged hidden, still compute the measurement (refine from the prediction),
and accept it only if it is consistent with the robot-based prediction.

| policy | visible | hidden |
|---|---|---|
| gate-hold | identical to static | refine from static propagation; accept if displacement ≤ τ, else hold static propagation |
| gate-carry | identical to static | same, with the hide-carry prediction (attached if closed AND CarryEvidence, else static) |

- displacement = mean distance between 512 CAD surface probe points at the refined pose and at the prediction
  (`SurfaceProbe.displacement`; no symmetry handling, so a flip counts as large → hold).
- τ = 0.1 × diameter, the same value already used by the hidden probe (stage-1 train calibration). No new threshold,
  nothing tuned on validation. Hidden threshold 0.85, gripper threshold, CarryEvidence unchanged.
- CarryEvidence is still fed only on frames not judged hidden (unchanged).
- Expected risk: under real full occlusion, refinement may creep onto the occluder in steps smaller than τ per frame.

## Runs

16 checkpoints (none, P, M, frame, constant × s42/43/44, FoundationPose) × 2 policies × 2 inits = 64 runs of val16,
2 iterations. Output `outputs/omy_hidden_policy_003/`. Baselines: static and hide-* from `omy_hidden_policy_001/002`.
(P-s44 has the same weights as none-s44; run anyway, counted once.)

## Checks

Clips with no frame judged hidden must be bit-identical to static (0 mismatches), as before.

## Criteria (fixed now)

Per family, paired with static of the same checkpoint and init: c1 full_occlusion better in every seed;
c2 no visible-dominated scenario worse by > 0.5 mm in any seed. A policy passing c1 and c2 for every family in both
inits becomes the candidate default for a single test16 evaluation (which needs the user's separate approval).
Also reported: failure clips (mean > 10 or final > 50 mm), the release clip per checkpoint, gated-refine acceptance rate on
frames with GT visible/amodal < 0.1 vs ≥ 0.1 (analysis only).
