# 2026-12-08 tracking data request: progress

Request: [TRACKING_DATA_REQUEST_20261208.md](../../requests/TRACKING_DATA_REQUEST_20261208.md). Live counts: [tally.md](tally.md), regenerated with
`python scripts/tally_request_20261208.py --output docs/generation/request-20261208/tally.md`. A clip counts only if the runner accepted it: every technical, geometry and scenario gate passed. Rejected attempts stay in their batch folders.

## Status (2026-12-10)

| | relative_motion | full_occlusion | hidden_grasp |
|---|---|---|---|
| OMY | 25 / 24 done | 17 / 16 done | 8 / 8 done |
| Franka | 12 / 12 done | 7 / 8 | 4 / 4 done |

| item | state |
|---|---|
| OMY training clips | done (batches `outputs/request_20261208_tuning_00x`, `_batch_011`–`_014`) |
| Franka training clips | one full-occlusion clip short. The short sweep misses the object since franka_005 (see the tuning log); the long sweep works. `franka_005` was cut off by a reboot; `franka_005b` lost 12 clips to a launch error (see below) and they were recaptured as `franka_005c` |
| `test2` (30 clips: OMY 20, Franka 10) | OMY 17 / 20 (`test2_omy_002`). Rejected: two oblique views where the object is never occluded enough for the visibility gate (asymmetric grasp-transport, asymmetric partial occlusion), and a pause-reverse long full occlusion that stays hidden 2.6 s (3 s minimum). Franka not started. Some test2 episode names repeat training names; they are different clips (own seeds and parent groups), and the tally keys on split + name. Delivery must keep test2 in its own folder. |
| Lighting variants (side, weak_diffuse) | not started; replay accepted clips with `scripts/run_lighting_cohort.py` after cohort delivery (`scripts/deliver_generation_cohort.py`) |
| Delivery | not started; same release convention as [DATA.md](../DATA.md) |

## What each scenario is

- **relative_motion** (failed-grasp mimicry, plus push). Each mechanism is a physical cause, logged in `capture_provenance.json`, never a pose or velocity set on the object:
  - **push:** a world-frame force on the free object during the noncontact occluder sweep.
  - **slip:** a weak grip window, plus a short downward jerk, while carrying.
  - **twist:** a downward force at a lever arm, with a weak grip.
  - **regrasp:** the first grasp is too weak to lift. The robot reopens, re-aims at the measured object pose and grasps again.

  `validation/relative_motion.json` records, per frame, how the object moved relative to the gripper and whether it was in contact. This is for analysis, not training input.
- **full_occlusion_short / long:** the object is near-fully hidden (visible / amodal ≤ 0.05, the user decision of 2026-11-29) for 0.1–1 s (short) or 3–8 s (long).
- **hidden_grasp:** seen from the overhead camera, the gripper covers the object for at least 0.5 s while holding it.

## Deviations from the request

- **Full occlusion is overhead-only.** OMY cannot reach far enough up the camera ray from the baseline or oblique views: at least 12% of the object stayed visible. The Panda is the same; its sweep runs toward the base so the forearm stays off the object.
- **No banana full occlusion.** The banana cannot be fully hidden by either gripper from overhead (at least 12% visible). The marker and the box cover the full-occlusion counts.
- **Marker failed-grasp clips (OMY):** slip, twist and regrasp did not pass. The fingertips meet around the 19 mm marker, which fails the self-collision gate, or the slip stays under 10 mm. The marker has push, full occlusion and hidden grasp. On Franka, the marker twist passed.
- **Franka regrasp clips may be up to 1,200 frames (40 s).** Two Panda grasp attempts plus place, release and retreat do not fit in 900 frames. Every other clip keeps the 900-frame bound.
- **Grip limits differ by robot:** OMY limits gripper torque (N·m); the Panda limits each finger drive's force (N). Recipes are in `configs/generation/*_request_capture_20261208.json`. Marker and banana recipes are scaled from the box by mass and marked `scaled_from_box_by_mass`.

## Franka tuning log

| batch | what changed | accepted |
|---|---|---|
| franka_001 | first GPU run of the port | box hidden grasp |
| franka_002 | sweep toward the base, 0.18 m clear end; softer forces | box twist ×2 |
| franka_003 | regrasp closing floor; slip 1.5–2.5 N; own full-occlusion model | box slip, box long full occlusion ×2, banana twist |
| franka_004 | base-side approach for hidden grasp; push cycle; regrasp clip | banana slip, box/marker twist, box short + long full occlusion, box hidden grasp |
| franka_005 | move in before descending; push after the cover; full-occlusion hand yaw 0; regrasp 1,200 frames | interrupted by reboot after 4 clips (push box, slip box ×2, twist box); remainder in franka_005b |
| franka_005b | same recipes, rerun after the reboot | 12 clips captured but rejected because the runner ran under a Python without numpy (moved to `outputs/_discarded/franka_005b_no_numpy`; launch `run_generation.py` with the Isaac venv Python). Real failures kept: box regrasp and marker slip (the two fingers touch: self-collision), marker hidden grasp ×2 (marker turns ~30° in the grip and drags on the table) |
| franka_005c | recapture of the 12 + the interrupted push | asymmetric/marker push, box/marker long full occlusion ×3, box hidden grasp ×2, box twist. Rejected: short full occlusion ×3 (the hand never reaches the object: visible fraction 1.0 throughout the sweep) and regrasp ×2 (the runner and technical gate still used the 900-frame bound; fixed, regrasp now uses `regrasp_maximum_clip_frames`) |
