# GPU qualification — 2026-12-01

Host: RTX 5080 (16 GB), NVIDIA driver 595.99.02, Isaac Sim 6.2.
Branch: `feat/data-generation-pipeline-v1`, based on upstream `e6b4649`.
These are development runs. They do not change the existing delivered datasets.
Artifact paths below are relative to the repository; outputs are excluded from Git.

## Executed checks

| Check | Result | Evidence |
| --- | --- | --- |
| Original OMY box occlusion qualification | Passed all ten runner stages, 240 selected frames | `outputs/generation_omy_qualification_002/summary.json` |
| Synchronized OMY box occlusion | Passed all gates; 240 selected frames; robot depth p95 max 0.4776 mm | `outputs/generation_omy_qualification_004/omy_box_partial_occlusion_00/status.json` |
| Synchronized OMY box grasp/transport | Passed all gates; 768 selected frames; robot depth p95 max 0.4791 mm | `outputs/generation_omy_qualification_004/omy_box_grasp_transport_00/status.json` |
| Synchronized OMY box release/retreat | Passed all gates; 304 selected frames; robot depth p95 max 0.4772 mm | `outputs/generation_omy_qualification_004/omy_box_release_retreat_00/status.json` |
| Baseline recorded-state replay | Passed all 240 frames | `outputs/generation_omy_baseline_replay_001/replay_report.json` |
| Weak diffuse lighting replay | Mask IoU 1.0; maximum per-frame depth p95 0.4783 mm | `outputs/generation_omy_lighting_001/replay_report.json` |
| Side lighting replay | Mask IoU 1.0; maximum per-frame depth p95 0.4783 mm | `outputs/generation_omy_lighting_002/replay_report.json` |
| Weak diffuse replay from synchronized parent | Passed 240 frames, source physics timestamps preserved; mask IoU 1.0; maximum depth p95 0.4783 mm | `outputs/generation_omy_lighting_003/replay_report.json` |
| Franka Panda joint actuation and FK | Passed 180 frames, zero joint-limit violation frames; asset and generator hashes recorded | `outputs/generation_franka_dynamics_002/report.json` |

The two lighting variants replay the same physical parent. They add **zero**
independent episodes. Mid-episode images were inspected, but full temporal
appearance qualification and derivative packaging are still pending; both
`appearance_review_passed` and `accepted_for_training` remain false.

## Capture synchronization defect and correction

The first box grasp/transport and release/retreat attempts passed physical behavior
and numerical FK, but failed the exported-geometry depth gate. Both remain rejected
under `outputs/generation_omy_qualification_003`.

In grasp raw frames 844 and 864, depth was byte-for-byte identical to the preceding
frame even though the maximum joint changes were about 0.00719 rad. Robot depth
p95 was 5.556 mm and 4.291 mm, respectively, beyond the unchanged 3 mm gate.
Target mask IoU remained 1.0, illustrating why object masks alone cannot establish
robot/image synchronization.

The new opt-in synchronized capture mode, enabled by the shared runner:

1. Disables asynchronous rendering and automatic capture-on-play.
2. Advances at 30 Hz, pauses after rendering, then flushes rendering at zero time.
3. Copies sensor arrays before the next simulator update.
4. Compares the renderer's `ReferenceTime` against
   `SimulationManager.get_simulation_time()` and checks the 30 Hz physics cadence.
5. Exports physics and image timestamps; the validator and public reader reject
   missing, nonfinite or mismatched timestamps for synchronized captures.

An initial probe incorrectly compared render time with timeline time and failed.
The corrected 12-frame probe showed physics and render clocks agreeing to below
1 ns while timeline time was 1/60 s behind. No constant offset is applied to labels.
Probe artifacts are retained in `outputs/generation_sync_probe_001` through `_004`.
Capture/replay/Franka scripts also now return a nonzero process status on exceptions;
Isaac's default fast shutdown otherwise reports exit code zero.

NVIDIA documents the separate physics, timeline and renderer clocks in
[Multi-Tick Rendering](https://docs.isaacsim.omniverse.nvidia.com/latest/sensors/isaacsim_sensors_multitick_rendering.html),
and the throttling extension's asynchronous frame-skipping behavior in
[Replicator Troubleshooting](https://docs.isaacsim.omniverse.nvidia.com/latest/replicator_tutorials/troubleshooting.html).

The fresh three-condition rerun passed **3 of 3** attempts in
`outputs/generation_omy_qualification_004/summary.json`: 240 occlusion frames
(8 s), 768 grasp/transport frames (25.6 s), and 304 release/retreat frames
(10.13 s). All ten stages passed per episode, including scenario and delivery
audits. Across 2,467 raw frames, the maximum image/physics time difference was
approximately 1 ns. Target mask IoU was at least 0.99817 across the selected clips.
Old rejected captures are not patched or relabeled. Each sample contains
`review.mp4` and `validation/geometry_overlay.mp4`.
In the fresh grasp capture, frames 844 and 864 have 16,435 and 15,451 changed depth
pixels relative to their predecessors, with the same measured joint changes as
the original attempt. All 971 raw grasp frames have image/physics timestamp
differences no greater than approximately 1 ns.

The grasp physically lifted the box at least 84.5 mm, transported it 45.24 mm
with 51.05 degrees of rotation, and had less than 0.056 mm of relative translation
drift during transport. Supported release and retreat passed the independent
contact, stability and clearance checks. These results cover the box, first
repetition only; they are not the complete 18-episode qualification matrix.

## Franka scope

The cached current Isaac asset is
`outputs/franka_usd_cache_001/Isaac/Robots/FrankaRobotics/FrankaEmika/panda_instanceable.usd`.
Its 15 downloaded dependency files total 10,156,551 bytes and have recorded hashes
in `outputs/franka_usd_cache_001/asset_manifest.json`. USD composition opened with
no reported composition errors. Built-in MDL materials resolve from the simulator.

The measured dynamics test uses all seven revolute arm joints and both prismatic
fingers. Maximum FK error was 0.02143 mm / 0.02442 degrees. The fingers traversed
39.559 and 39.577 mm with no joint-limit violations.
The second run reproduced the first run's metrics and added asset/generator hashes
and interpreter/simulator versions to its report.

That initial test qualified measured-state kinematics and bounded actuation only.
The continued physical task results are below. The older inspected URDF and current
USD are separately pinned assets; equivalence is not assumed.

### Continued physical task qualification

`scripts/qualify_franka_tasks.py` now runs a native seven-joint task-space
controller and both prismatic finger drives with the shared synchronized capture
helper. It records RGB-D, masks, joint states, link poses and all-substep target
contacts. Its robot contract supplies the two finger contact names to the existing
behavior validator. The generalized validator reproduces the three accepted OMY
behavior reports exactly.

- `outputs/generation_franka_tasks_001` was interrupted and explicitly rejected:
  removing a local USD prim had left the referenced OMY active. The scene now
  deactivates that composed prim before adding Panda.
- `outputs/generation_franka_tasks_002` failed the physical grasp gate. Pinching
  across the upright box's 73 mm width left too little approach clearance within
  the 80 mm opening; the box was knocked over. It was never lifted. Its measured
  FK and joint-limit checks still passed, demonstrating why FK alone is insufficient.
- `outputs/generation_franka_tasks_003/report.json` **passed physical B and C**
  using a 90-degree pinch orientation across the box's 30 mm thickness and IK gain
  2. The joint-step bound and drive force limits were retained. The 1,258-frame
  trial recorded a 120.24 mm maximum lift, 79.37 mm transport, 25.73-degree rotation,
  and 0.0370 mm maximum relative translation drift during transport. Both fingers
  contacted the box during the hold. Table support preceded release, final object
  drift was zero, and no robot contact remained. Maximum FK error was 0.000810 mm /
  0.02438 degrees with zero joint-limit violation frames.

The exported geometry contains all 11 Panda links under
`outputs/generation_franka_geometry_001`. The shared geometry auditor accepts the
typed inventory, including its prismatic finger units. Its 853-frame replay is
stored under `outputs/generation_franka_geometry_audit_002`.
**All 853 frames passed**: target mask IoU was 1.0; maximum per-frame robot depth
p95 was 0.4770 mm. Robot depth sample counts stayed within 21,710–23,940 pixels.

The first replay audit (`generation_franka_geometry_audit_001`) was rejected during
overlay review even though its numeric report passed: some frames classified
large table regions as robot, diluting the depth statistic. The corrected auditor
disables asynchronous rendering, uses two render subframes and copied arrays,
and explicitly labels the background. Semantic label maps and robot pixel counts
are now included in its report. The three prior accepted OMY audits had robot
depth sample counts within 19,544–24,371 pixels; none showed the large table-region
counts observed in the rejected Franka audit (up to 167,696 in inspected frames).

Review video: `outputs/generation_franka_tasks_003/review/pick_place.mp4` (source
frames 405–1257). This is one physical execution containing both B and C phases,
not two independent episodes. The report keeps `accepted_for_training=false`.
Full noncontact occlusion qualification, visibility/packaging gates and tracker
evaluation are still needed to complete the multi-robot dataset POC.

## Software checks

- FoundationPose environment: repository suite passed, 147 tests run, 5 skipped.
- Isaac environment: all 18 generation tests passed, including USD-dependent tests.
- Existing-data regression: 111 clips / 36,140 frames passed generic FK checks;
  16 held-out test clips were excluded. Report:
  `outputs/generation_v1_regression_002/report.json`.

Test logs and interpreter/command records are preserved in
`outputs/generation_v1_software_checks_001`.

After the continued Franka and shared-renderer changes, the repository suite
passed with **149 tests run / 6 skipped**; the Isaac generation suite passed all
**20 tests**. Logs and cross-referenced GPU reports are in
`outputs/generation_v1_software_checks_002`. Additional checks passed:

- `generation_shared_capture_smoke_001`: 12 OMY frames through the shared clock
  helper, maximum image/physics difference below 0.7 ns.
- `generation_omy_geometry_smoke_001`: 32 legacy OMY frames through the corrected
  auditor, including the two formerly stale source-frame indices.
- `generation_omy_lighting_004`: 240 synchronous side-light replay frames,
  target mask IoU 1.0, maximum depth p95 0.4783 mm.
- The Franka review video independently decoded as 853 frames at 30 fps.

The full repository suite belongs in the FoundationPose environment because it
needs `nvdiffrast`; the Isaac environment separately exercises USD functionality.


## December 2: complete shared-runner Franka box POC

Run: `outputs/generation_franka_qualification_004`. All three requested box
episodes passed all ten runner stages with the existing OMY acceptance gates.
This supersedes the earlier pending Franka integration status for the box only.
See [the new gallery and detailed changes](franka-20261202/README.md).

| Condition | Raw frames | Selected interval | Selected frames | Minimum visible fraction | Maximum robot depth p95 |
| --- | ---: | --- | ---: | ---: | ---: |
| Partial occlusion | 902 | [542, 902) | 360 | 0.593093 | 0.477512 mm |
| Grasp/transport | 1,258 | [405, 1258) | 853 | 0.566711 | 0.476970 mm |
| Release/retreat | 1,261 | [757, 1261) | 504 | 0.579416 | 0.476710 mm |

Occlusion: zero object drift and zero robot/object contact during the sweep.
Grasp: bilateral contact, minimum hold clearance 71.72 mm, transport 79.37 mm /
25.73 degrees, relative translation drift 0.0370 mm. Separate release trial:
table support before opening, final object drift zero, no remaining robot
contact, and 207.80 mm retreat. All recorded joint limits passed. Geometry mask
IoU was 1.0 for A/B and at least 0.997126 for C.

The grasp run exactly reproduces the previous standalone trial's measured
joints and object transforms. It proves runner integration, not extra motion
diversity. The initial occlusion probe `generation_franka_occlusion_001` passed
physical/FK checks but obscured too little of the box; its evidence is retained.
The accepted sweep moved 1 cm closer to the viewing ray without changing gates.

Compatibility: 153 repository tests run, 6 skipped; all 24 generation tests pass
under Isaac Python; 111 legacy OMY clips / 36,140 frames pass regression, with
16 held-out test clips excluded. An existing OMY package also passes all updated
technical gates. Logs and reports are in
`outputs/generation_franka_integration_checks_001`. Every recorded source hash
from the full qualification run still matched when the run finished.

Franka lighting: side replay `generation_franka_lighting_002` and weak replay
`generation_franka_lighting_003` both completed with exit code zero and all 360
frames passing geometry consistency (mask IoU 1.0, depth p95 maximum below
0.478 mm). The earlier weak replay `_001` completed its frame report but returned
143 during shutdown; it is retained and excluded from the published comparison.
The successful derivatives remain unaccepted for training. Original-color media
is in `outputs/generation_franka_lighting_examples_001` and the new gallery.
