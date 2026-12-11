# 2026-12-08 tracking data request: progress

Request: [TRACKING_DATA_REQUEST_20261208.md](../../requests/TRACKING_DATA_REQUEST_20261208.md). Live counts: [tally.md](tally.md), regenerated with
`python scripts/tally_request_20261208.py --output docs/generation/request-20261208/tally.md`. A clip counts only if the runner accepted it: every technical, geometry and scenario gate passed. Rejected attempts stay in their batch folders with their status, settings, logs and preview video; their bulk data (`raw/`, `sample/`, `geometry/`) was deleted to free disk space, last on 2026-12-11. The coverage audit reads only `episode.json` and `status.json` for them.

## Status (2026-12-11)

| | relative_motion | full_occlusion | hidden_grasp |
|---|---|---|---|
| OMY | 25 / 24 done | 17 / 16 done | 8 / 8 done |
| Franka | 14 / 12 done | 8 / 8 done (1 short, 7 long) | 4 / 4 done |

| item | state |
|---|---|
| OMY training clips | done (batches `outputs/request_20261208_tuning_00x`, `_batch_011`–`_014`) |
| Franka training clips | done. Only one short full occlusion passed; the other seven are long (see deviations). `franka_005` was cut off by a reboot; `franka_005b` lost 12 clips to a launch error (see below) and they were recaptured as `franka_005c` |
| `test2` (30 clips: OMY 20, Franka 10) | done. OMY (`test2_omy_002`, `_003`): 4 clips per scenario type; objects asymmetric 6, box 7, marker 7. Franka (`test2_franka_001`–`_004`): 2 per scenario type; objects box 5, asymmetric 3, marker 2 (see deviations). No parent group is shared with training. Spares not delivered: `omy_box_full_occlusion_long_00_compact_desk_view_overhead`, `franka_panda_box_relative_motion_twist_02_compact_desk_view_baseline`. `test2_omy_001` accepted the same two asymmetric release_retreat episodes as `_002`; the `_002` captures are delivered. Some test2 episode names repeat training names; they are different clips (own seeds and parent groups), so test2 is delivered in its own folder and the tally keys on split + name |
| Delivery | training: `outputs/request_20261208_delivery_train` (76 sequences, 42,627 frames), index [collection_index_train.json](collection_index_train.json). test2: `outputs/request_20261208_delivery_test2` (30 sequences, 14,270 frames), index [collection_index_test2.json](collection_index_test2.json). Published on 2026-12-11 as pre-release [`data-generation-request-20261208`](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-request-20261208): 166 archives, all 335 assets verified. Download instructions are in [DATA.md](DATA.md) and the receipt is [publication.json](publication.json) |
| Lighting variants (side, weak_diffuse) | done: every variant passed. Training: `outputs/request_20261208_lighting_train`, 152 variants, 85,254 frames, from the 76 training clips. test2: `outputs/request_20261208_lighting_test2`, 60 variants, 28,540 frames, from the 30 test2 clips. A lighting variant replays its parent clip, so it adds no independent episode and keeps the parent's split. Rerun with `scripts/run_lighting_cohort.py --collection <index> --resume` |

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
- **Franka short full occlusion: 1 of 8.** The other seven Franka full-occlusion clips are long. With hand yaw 0 the short sweep misses the camera ray (visible fraction 1.0 throughout). With the hand at the object's grasp yaw, the least-visible frame still showed 12% (box) and 23% (marker) of the object; the limit is 5% (`franka_006`).
- **Franka test2 has no marker partial occlusion.** The 19 mm marker is either too visible or fully hidden. With the occluder 5–25 mm off the object, or the fingers open 20 mm, at least 59.5% stayed visible, with fewer than 15 frames at or below 60%. With closed fingers at hand yaw 0 it disappears completely (0%), which partial occlusion forbids. The box and the asymmetric object take the two Franka partial-occlusion slots, so Franka test2 objects are box 5, asymmetric 3, marker 2 instead of 4, 3, 3.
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
| franka_006 | regrasp under the 1,200-frame bound; short full occlusion at the object's grasp yaw | box and marker regrasp, marker long full occlusion. Rejected: short full occlusion ×2 (least visible 12% and 23%; limit 5%) |
| test2_franka_001 | first test2 batch | 7 of 13: box grasp-transport, release-retreat and long full occlusion; marker release-retreat and long full occlusion; asymmetric grasp-transport and push. Marker and asymmetric partial occlusion too visible (least visible 64–67%) |
| test2_franka_002 | partial occlusion: occluder 5 mm from the object | box twist ×2 (one spare). Marker and asymmetric partial occlusion still at 58–60% |
| test2_franka_003 | partial occlusion: fingers open 20 mm | box partial occlusion. Marker 69%, asymmetric 60% |
| test2_franka_004 | partial occlusion: closed fingers, hand yaw 0 | asymmetric partial occlusion (least visible 22%). Marker fully hidden (0%): fails the partial-only rule |
