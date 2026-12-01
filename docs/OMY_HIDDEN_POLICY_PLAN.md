# OMY stage 2: no visual update while hidden (omy_hidden_policy_001) — plan

Written 2026-12-01, before any stage-2 validation evaluation. Branch `feat/omy-hidden-policy` (from `e3dfc49`).
Test 16 withheld. No retraining in this stage.

## Question

When the object is judged hidden, the image carries no evidence about it, yet every current tracker still refines against
the image and is pulled onto the occluder (frame-gate videos; `OMY_FAILURE_ANALYSIS.md`). Does skipping the visual
update while hidden, and propagating with robot information instead, reduce occlusion failures without changing
visible-frame behaviour? This is the "no measurement → predict only" rule of a Kalman-style tracker, with the robot as
the motion model — something plain FoundationPose (`track_one`: refine from the previous pose every frame, no visibility
check, no re-detection) does not have.

## Step 0 diagnosis (done; validation clips were looked at, so this is recorded as such)

Per-frame logs of the stage-1 `dual-hold` runs (geometry-none-s42) against GT, for diagnosis only:

1. **box_full_occlusion_03:** the gripper reads *closed* in every frame, but the object rests on the table while the
   closed hand sweeps in front of it (object world motion 0 mm). `dual-hold` attaches it to the hand → error up to 40 mm.
   Static refinement is also pulled to the arm (up to 35 mm); simply holding the pose would have kept it near 0.
2. **cylinder_grasp_transport_03:** object really carried; attach while hidden keeps 1.6 mm vs static up to 20 mm.
3. Finger closure alone cannot separate holding from an empty closed gripper (TRAIN check: the held fraction per
   closure bin is 0.00 at 0.79–0.80, 1.00 at 0.82–0.83, depending on object width).

Consequence: attach only on evidence that the object moved with the hand.

## Policies (fixed now)

| policy | visible | hidden |
|---|---|---|
| static (existing results) | refine from static propagation | same |
| **hide-hold** | identical to static | static propagation (camera motion removed), no refinement |
| **hide-carry** | identical to static | attached propagation if gripper closed AND `CarryEvidence`; else static; no refinement |

- Hidden: `SurfaceProbe` hidden fraction at the propagated pose > 0.85, τ = 0.1 diameter (stage-1 `calibration.json`,
  TRAIN only, balanced accuracy 0.977). Gripper closed: mean finger joint > 0.4508 (TRAIN Otsu). Unchanged.
- `CarryEvidence`: over the last 10 frames judged visible, using the tracker's own output poses and measured FK: if the
  effector moved < 5 mm net, keep the previous decision (initially not carried); else carried = object displacement in
  the effector frame < its displacement in the world frame. Rule values fixed, not tuned.
- TRAIN check with GT poses (best case; `check_carry_evidence.json`): on hidden frames with a moving hand, closed-only
  attaches wrongly 217 times (balanced accuracy 0.784); closed AND carried 5 times (0.957).

## Runs

- Models (best.pt, no retraining): rollout P s42/43/44 and M s42/43/44 (`omy_rollout_cand_001`), geometry-none
  s42/43/44 (`omy_frame_gate_002`), original FoundationPose (method visual).
- Policies hide-hold and hide-carry; inits oracle-first-frame (primary) and registered (auxiliary, oracle-mask-assisted).
  10 models × 2 policies × 2 inits = 40 runs of val16, 2 iterations.
- Static baselines are the existing evaluations of the same checkpoints and initial poses.

## Checks before reading results

- Smoke: one clip, both policies; a clip with no hidden frame must be bit-identical to static.
- Over the full run: every clip with no frame judged hidden must match its static result exactly; otherwise stop and
  report as a bug.

## Success criteria (fixed now)

Per model family, paired with static for the same checkpoint and init:
1. full_occlusion scenario mean improves for all 3 seeds (FoundationPose: single run, reported separately);
2. visible-dominated scenarios (partial_occlusion, relative_motion, release_retreat, grasp_transport) do not get worse by
   more than 0.5 mm on the scenario mean in any seed;
3. rotation error is reported as primary; ADD-S supplementary; lost_final50 and failure-analysis outcomes kept separate.
Stage-0 training noise (±9 mm on the val16 mean) does not apply here because the checkpoints are identical; paired
differences come from the policy only (evaluation is deterministic).

## Next, only if criteria are met

Stage 3: retrain M′ (rollout candidates from frames judged visible only) vs P and M with the winning policy, 3 seeds;
then more seeds. Neither starts automatically.
