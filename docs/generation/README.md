# Synthetic data pipeline v1: OMY, lighting replay, and Franka

[SG2 head RGB-D capture and right-hand FK handoff plan](SG2_HEAD_RGBD_PLAN.md) · Planned Isaac Sim development clip.

**December 6 continuation:** [Collision-qualified expansion and reserved-family evaluation](completion-20261206/README.md). Nine of ten new physical captures are accepted; the last reserved Franka trial and subsequent lighting/evaluation stages are in progress. The OMY grasp approach now aligns above the target before descending.

**December 5 qualification checkpoint:** [Stronger collision checks, reserved validation families, ten queued physical trials, and tracking analysis](completion-20261205/README.md). Franka A's second attempt passed self-collision but failed the visibility requirement. A smaller finger gap is queued for a fresh trial when GPU memory permits. Planned and rejected trials are excluded from accepted dataset counts.

**December 4 complete lighting grid:** [68 accepted lighting derivatives / 30,858 new rendered views, matched-state media and coverage](lighting-20261204/README.md). All 34 physical parents now have baseline, weak diffuse and side illumination: **102 sequence variants / 46,287 observation frame views**, with no new physical executions. [Download](lighting-20261204/DATA.md) · [Lighting workflow and policy](LIGHTING.md).

**December 4 dataset growth:** [9 new accepted sequences / 4,039 frames, analysis and videos](growth-20261204/README.md). The three diversity/camera/growth cohorts now contain **34 sequences / 15,429 frames**, indexed in the [combined collection](growth-20261204/collection_index.json).

**December 3 camera extension:** 6 accepted sequences / 2,954 frames. [Viewpoint comparisons and qualification results](cameras-20261203/README.md) · [Camera design, calibration checks and pilot scope](CAMERAS.md).

**December 2–3 diversity update:** [18 accepted OMY scenarios, a new Franka trial, lighting and measured results](diversity-20261202/README.md) · [Overall pipeline analysis and scenario rationale](DIVERSITY.md) · [19-sequence / 8,436-frame data release](diversity-20261202/DATA.md).

**December 2 update:** [Franka now passes all three conditions through the shared runner](franka-20261202/README.md).
The page below preserves the December 1 snapshot and its scope.

**December 1, 2026 · RTX 5080 · Isaac Sim 6.2 · development qualification**

The new pipeline turns the existing OMY capture and validation scripts into a
planned, staged workflow; adds measured-state kinematics and geometry tools that
support other robots; and separates physical execution from lighting variation.
Three new OMY box clips pass the complete runner. A native Franka box pick/place
trial passes physical behavior, measured-joint FK, and an independent geometry
replay. This is progress toward a multi-robot dataset, not a completed tracking
benchmark or an accepted lighting-augmented training release.

[Download RGB-D, measured states, labels, and reports](DATA.md) ·
[Release assets](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-v1-20261201) ·
[Implementation and commands](IMPLEMENTATION.md) ·
[Robot portability and limits](PORTABILITY.md) ·
[Full qualification record](GPU_QUALIFICATION.md)

## At a glance

| Qualification | Demonstrated result | Evidence |
| --- | --- | --- |
| OMY partial occlusion | 240 frames / 8.0 s; all runner stages pass | [Report](evidence/occlusion_expansion_acceptance.json) |
| OMY grasp/transport | 768 frames / 25.6 s; all runner stages pass | [Report](evidence/grasp_transport_expansion_acceptance.json) |
| OMY release/retreat | 304 frames / 10.13 s; all runner stages pass | [Report](evidence/release_retreat_expansion_acceptance.json) |
| Lighting replay | Baseline, weak diffuse, side; target mask IoU 1.0; depth p95 ≤ 0.479 mm | [Weak](evidence/weak_lighting.json) / [side](evidence/side_lighting.json) |
| Franka physical trial | 12 cm lift, 7.9 cm transport, 25.7° rotation, < 0.04 mm transport slip | [Physical report](evidence/franka_physical_report.json) |
| Franka geometry replay | All 853 selected frames pass; mask IoU 1.0; robot depth p95 ≤ 0.477 mm | [Geometry report](evidence/franka_geometry.json) |
| Software and compatibility | 149 tests run, 6 skipped; all 20 Isaac generation tests pass; old OMY reader/FK regression passes | [Checks](evidence/software_checks.json) / [regression](evidence/existing_omy_regression.json) |

Depth statistics are the maximum of the **per-frame interior-pixel p95**, not the
largest individual pixel error. Physical and geometry validity do not establish
FoundationPose accuracy.

## OMY: all three conditions

![Twelve frames showing the three OMY conditions](media/omy_conditions_storyboard.png)

The rows show noncontact occlusion, grasp/transport, and release/retreat. Frame
numbers and relative times refer to the selected clips. Controller phase names
are descriptive; measured contacts and object motion determine acceptance.

### A — Partial occlusion without moving the object

![OMY partial occlusion preview](media/omy_occlusion.gif)

[Full RGB video](media/omy_occlusion.mp4) · [Geometry overlay](media/omy_occlusion_overlay.mp4)

The robot passes through the camera's view of a stationary box without contacting
it. Minimum visible fraction is 19.6%; the clip finishes with 4.1 seconds of clear
view. The object remains on the table—the perspective can make the gripper appear
to hold it. This is partial occlusion, not a claim of complete hiding.

### B — Physical grasp, lift, and transport

![OMY grasp and transport preview](media/omy_grasp_transport.gif)

[Full RGB video](media/omy_grasp_transport.mp4) · [Geometry overlay](media/omy_grasp_transport_overlay.mp4)

Both finger pads contact the box. The measured hold has at least 84.5 mm of table
clearance; transport moves the box 45.2 mm and rotates it 51.1°, with less than
0.056 mm relative translation drift. The controller uses joint drives and actual
contact dynamics; it does not attach or teleport the object.

### C — Supported release and retreat

![OMY release and retreat preview](media/omy_release_retreat.gif)

[Full RGB video](media/omy_release_retreat.mp4) · [Geometry overlay](media/omy_release_retreat_overlay.mp4)

The clip starts with the object already held, includes placement and release,
and ends with a clear retreat. Table support must exist before opening. The final
object must be stable and free of robot contact. The existing release safeguards,
including the frozen grasp reference during opening, are preserved.

## What changed in the OMY dataset

| Aspect | Earlier deliveries | This update |
| --- | --- | --- |
| Cohort | 45-clip pilot and 82-sequence expansion delivery | Three new box development clips, one per A/B/C condition; older deliveries remain unchanged |
| Timing | Existing timeline timestamps | New synchronized captures record physics and image times; missing or mismatched image times fail validation |
| Inputs | RGB-D, measured joints/base pose, calibration | Same input boundary, now loaded through a common reader; legacy OMY imports remain compatible |
| Kinematics | OMY-specific revolute-joint implementation | Typed revolute/prismatic/fixed joints, explicit base frames, graph and rigid-transform checks |
| Previous-frame geometry | Previous observations | Previous robot surface uses the preceding base transform as well as preceding joint states |
| Acceptance | Existing technical and physical validators | A shared runner requires capture, behavior, FK, geometry, packaging, scenario, video, and delivery stages to pass |
| Appearance | Authored scene lighting | Planned recorded-state lighting derivatives with separate appearance seeds and preserved parent identity |
| Accounting | Existing delivery splits/cohort selection | New attempts carry explicit development/train role and parent IDs; replays/retries do not add independent physical episodes |

There are **1,312 selected OMY frames from 2,467 raw frames** in the three new
accepted development attempts. They do not increase or overwrite the published
82-sequence cohort. The plan targets 18 independent episodes per robot
(3 objects × 3 conditions × 2 repetitions), with up to 54 videos after lighting
replay; that matrix is not complete. This update qualifies the box's first
repetition only.

Compatibility was checked on **111 existing clips / 36,140 frames**, covering the
pilot and expansion train/validation clips. The 16 expansion test clips were
excluded from this development regression. Existing numerical behavior and the
reader's separation from privileged labels were preserved.

## Lighting: change appearance while holding the physical state fixed

![Baseline, weak diffuse, and side lighting](media/lighting_comparison.png)

![Aligned animated lighting comparison](media/lighting_comparison.gif)

[Full-width comparison video](media/lighting_comparison.mp4)

All three columns show the same accepted OMY occlusion episode and aligned
frames. Physics is disabled during replay; recorded robot, object, and camera
transforms are restored. Original RGB values are used in the comparison image.
GIFs are smaller, color-quantized previews; MP4s and PNG data are available.

| Preset | Configuration | Intended effect |
| --- | --- | --- |
| Baseline | Preserve authored lights | Reference appearance |
| Weak diffuse | Fill/key intensities 500/250; 5000 K | Dimmer, warmer image; reduced detail on the black arm |
| Side | Fill/key intensities 500/1500; 5000/4500 K; key tilted 35° | More directional shading and shadow changes |

Intensities are USD renderer settings, not measured lux. Exposure is fixed.
Both nonbaseline variants passed all 240 frames of mask/depth consistency checks.
The dim condition is an appearance stress case. Temporal appearance acceptance,
portable derivative packaging, feature-cache regeneration, and tracking usefulness
remain unqualified; these derivatives are **not accepted training data**.

## Franka: a second robot with sliding fingers

![Franka box pick/place preview](media/franka_pick_place.gif)

[Full RGB video](media/franka_pick_place.mp4) · [Geometry overlay](media/franka_geometry_overlay.mp4)

![Franka approach, closure, carry, and released object](media/franka_storyboard.png)

Franka uses seven revolute arm joints and two prismatic finger joints. The native
task-space controller drives those joints while shared code checks image/physics
synchronization, measured-state FK, finger contacts, object drift, and table support.
The mesh exporter and geometry auditor cover all 11 robot links.

The successful trial has 1,258 raw frames. Its 853-frame review interval contains
both grasp/transport and supported release, so this counts as **one physical
execution**, not two independent source episodes. Final object drift was zero,
the gripper retreated 20.8 cm, and no robot contact remained. No authored joint
limit was violated. Initial trials that retained the old robot or failed to hold
the box are retained as rejected evidence.

The Franka trial remains a qualification artifact. Noncontact occlusion,
complete visibility/packaging gates, common-runner integration, and tracker
evaluation are still required for the full second-robot dataset POC.

## RGB-D and labels

![Aligned RGB, depth visualization, and privileged object mask](media/rgb_depth_mask.png)

RGB, optical-axis depth, measured robot states, and camera calibration are public
observations for the tracker. Depth is stored as uint16 millimetres with zero
invalid; the figure uses display colors only. Object masks, simulator object/link
truth, contacts, and phase labels are privileged supervision/validation data.
The reader requires the caller's previous estimated object pose and does not
silently substitute simulator truth.

## Correctness fixes that the runs exposed

### Stale depth paired with advanced joint states

![Rejected and corrected depth changes at the same motion step](media/capture_sync_correction.png)

In the rejected OMY grasp capture, raw frames 844 and 864 reused the preceding
depth image while measured joints advanced by about 0.00719 rad. The robot depth
audit failed its unchanged 3 mm gate. Synchronous paused capture, copied sensor
arrays, and explicit image/physics clock checks corrected the pairing. The new
frame 844 has 16,435 changed depth pixels; all 2,467 OMY raw frames have clock
differences no greater than approximately 1 ns.

### A numeric geometry pass was insufficient when the mask was wrong

![Rejected robot mask including the table and corrected robot mask](media/audit_mask_correction.png)

Review of the first Franka replay exposed table pixels entering the robot mask,
which diluted the depth error statistic. That audit was rejected despite its
numeric pass. The corrected auditor disables asynchronous rendering, copies
arrays, uses two render subframes, and explicitly labels the background. It also
records label maps and robot pixel counts. All 853 corrected frames passed, with
robot sample counts between 21,710 and 23,940 pixels.

![Verified OMY and Franka geometry contours](media/geometry_comparison.png)

Green contours show the object; cyan contours show the robot. Overlay review and
measured reports are both useful—an attractive rendered scene alone does not
establish correct labels.

## How the pipeline is organized

```mermaid
flowchart LR
  P[Plan: robot, object, condition, seeds] --> A[Robot-specific control adapter]
  A --> C[Synchronized physical capture]
  C --> V[Behavior + FK + geometry gates]
  V --> K[Package + scenario + delivery checks]
  K --> D[Accepted development sample]
  D --> R[Recorded-state lighting replay]
  L[Appearance configuration and seed] --> R
  R --> G[Mask/depth consistency + appearance review]
  G --> U[Derivatives awaiting training acceptance]
```

The existing OMY physical and geometry checks are coordinated by the new runner,
not replaced. Robot control still needs robot-specific configuration and
qualification. Shared FK, readers, capture synchronization, geometry export,
and validation contracts reduce the amount of code that must be changed.

Every attempt uses a fresh directory. Seeds, source hashes, commands and reports
make it traceable; failures are retained. Parent groups keep physical episodes
and their appearance variants together. The runner only generates development
data and does not silently turn qualification clips into a held-out benchmark.

See [DATA.md](DATA.md) for archive contents, checksums, extraction, and limitations;
[CHANGES.md](CHANGES.md) for the concise change list; and
[GPU_QUALIFICATION.md](GPU_QUALIFICATION.md) for the detailed run history.
