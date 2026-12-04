# Pipeline changes and lighting examples

Completed camera pilot: **6 accepted sequences / 2,954 frames**. See the [camera gallery and qualification matrix](cameras-20261203/README.md).

The work is on branch `feat/data-generation-pipeline-v1`.
See the [media-rich overview](README.md) and [downloadable data](DATA.md).

## December 4: qualified lighting delivery for the whole declared collection

[Complete coverage, matched-state media and measured quality](lighting-20261204/README.md) · [Data](lighting-20261204/DATA.md) · [Design and commands](LIGHTING.md).

All **34 accepted physical sequences** in the diversity/camera/growth collection now have weak diffuse and side-light derivatives: **68 new variants / 30,858 rendered frame views**. Including the original baselines gives **102 variants / 46,287 observation frame views**. The physical sequence count remains 34; rejected attempts and older qualification-only sets are excluded.

Lighting replay now leads to accepted, portable RGB-D delivery. It checks source and scene hashes, recorded frame identities, exact masks, bounded depth changes, visible-target/exposure quality and relative temporal brightness. Samples preserve original geometry and labels, carry unique IDs and RGB digests, exclude inherited appearance caches, and pass schema/reader/FK/video audits before acceptance. Resume verifies the pinned implementation, parent identity and completed file seals. Packaging requires the entire declared parent/lighting grid, verifies every sealed file and reads every archive back against its checksum manifest.

The gallery includes one aligned three-light grid for every physical parent, comparison animations/videos for every delivered robot/object/condition stratum, coverage and measured-quality figures, and an overall explanation of physical scenarios and contexts. Lighting is balanced within the delivered collection; underlying physical coverage is still uneven. Constant recipes do not establish dynamic-lighting coverage, photorealism, unbiased tracking, real-world transfer or arbitrary-arm support.

## December 4: dataset coverage growth

[New data, rationale and media](growth-20261204/README.md) add **9 accepted sequences / 4,039 frames** from ten physical trials: eight OMY cases across both objects/all three conditions, and one middle-angle native Franka release. The new cases cross cylinder geometry, wider/reversing motions, desk/shelf contexts and camera views. All existing physical, geometry, calibration and acceptance rules remain unchanged. The Franka wide-arc trial passes physics/geometry but is rejected for a 31-second interval above the 30-second duration cap; its evidence is retained and its frames are excluded.

A [portable collection index](growth-20261204/collection_index.json) covers **34 unique sequences / 15,429 frames** across the diversity, camera and growth releases, preserving family grouping and development/train roles. Earlier qualification datasets and lighting derivatives are outside that total. New media include 9 RGB videos, 9 geometry overlays, 9 GIF previews, 9 storyboards and 3 measured-coverage/path figures. This is data/configuration expansion using the existing pipeline, not new model evaluation.

## December 3: fixed-camera viewpoint extension

[Camera design and qualification](CAMERAS.md) adds version 3 plans with baseline, overhead, and two lower oblique views for OMY and Franka, followed by a targeted middle-angle OMY release view. Six new sequences pass all gates, including all three OMY conditions and a native Franka trial. Native capture uses the selected camera, noncontact sweeps follow its viewing ray, and every recorded camera pose must match the request. Coverage includes viewpoint and preserves conservative split grouping. Sparse matched-state previews screen visibility before full capture qualification; they are not new accepted data.

## December 2–3: scenario diversity and controller qualification

[Accepted cohort, videos and measured results](diversity-20261202/README.md) accompany this update.
[Overall design and rationale](DIVERSITY.md) explains the experimental choices;
[rebuilding the evidence](DIVERSITY_BUILD.md) documents the analysis tools.

| Area | New behavior | Dataset implication |
| --- | --- | --- |
| Motion and context | Three versioned motion recipes and three procedural workstation contexts, independently specified in the plan | A balanced selection targets each pair of condition, context, and motion within both OMY objects; full three-way coverage is not claimed |
| Physical control | COM-aware control-point Jacobian, measured placement feedback, support-impulse gating, bounded OMY starting posture, explicit arm gains and object-specific gripper limits | New combinations must physically qualify; successful rendering is insufficient |
| Acceptance | An additional numerical Jacobian stage and both grasp/release behavior gates for v2 manipulation | Existing behavior, geometry, visibility, and penetration thresholds are preserved |
| Initialization | B intervals exclude the explicit preposition warmup while retaining approach | Raw observations are preserved and the same clear-start visibility gate still applies |
| Coverage | Accepted-versus-attempted tables, measured motion/visibility, configuration hashes, conservative family grouping and retry deduplication | Counts describe accepted data rather than the plan; correlated variants should stay together in future splits |
| Delivery | Unique episode IDs, verified observation payloads, preserved original reports, collection index and bounded checksummed archives | New development/train samples can be combined without duplicate `sample` IDs; old deliveries and splits remain unchanged |
| Review | Context grids, measured motion plots, original RGB/overlay videos, matched-state lighting and failed/corrected comparisons | Overall scenario analysis is separate from the media index; no tracker accuracy or universal robot-support claim is introduced |

## December 2: shared-runner Franka qualification

All three Franka box conditions now pass the same runner as OMY. New work includes
explicit adapter selection, inherited GPU locking, metre-based prismatic limits,
`robot_tracking` metadata, computed object physics evidence, and release interval
selection that retains its occluded carry phase. [Media and results](franka-20261202/README.md)
document the unchanged gates, compatibility checks, and remaining limits.

## December 1 snapshot

| Area | What changed | Why it matters |
| --- | --- | --- |
| Running experiments | Existing OMY scripts are orchestrated by one deterministic plan and stage runner | The same command sequence, reports and acceptance policy are applied to each selected condition |
| Robot portability | Typed revolute, prismatic and fixed-joint FK, explicit base frames, and a shared observation reader | Panda's seven arm joints and two sliding fingers fit the same measured-state representation; OMY readers remain compatible |
| Appearance variation | Lighting is configured separately and replayed from recorded robot, object and camera poses | Lighting effects can be compared without changing the underlying physical execution |
| Capture correctness | Paused synchronous rendering, copied sensor arrays, and image/physics clock checks | Fixes observed stale depth frames that had been paired with advanced joint states |
| Physical validity | Existing grasp, slip, support and release checks remain gates; finger contact identities can come from a robot contract | Robot-specific names no longer have to be embedded in the bilateral-contact check |
| Reproducibility | Separate physics/appearance seeds, source hashes, fresh attempt directories, explicit failed reports | Failed attempts stay inspectable; reruns and lighting derivatives are not counted as new independent episodes |
| Dataset boundary | Public readers load measured robot observations and RGB-D; simulator object truth stays in validation files | Tracking inputs remain separate from privileged labels |

The earlier pipeline already contained physical and geometry validators. The new
runner coordinates and requires them; it does not invent those checks or replace
measured behavior with commanded trajectories.

## Lighting examples

Artifacts from the same accepted OMY **noncontact occlusion** parent, frame 120:

- Figure: `outputs/generation_lighting_examples_001/lighting_comparison.png`
- Eight-second video: `outputs/generation_lighting_examples_001/lighting_comparison.mp4`
- Input paths, frame alignment and source hashes: `outputs/generation_lighting_examples_001/comparison.json`

Columns are **baseline**, **weak diffuse**, and **side lighting**. The comparison
uses original rendered RGB values; there is no brightness correction or synthetic
image editing. Robot/object/camera poses are identical across variants.
The box remains on the table; perspective can make the gripper appear to hold it.

Baseline preserves the authored scene lights. Weak diffuse uses fill/key
intensities 500/250 and 5000 K. Side lighting uses 500/1500, fill/key temperatures
5000/4500 K, and a 35-degree tilt of the key light. These are USD renderer intensity
settings, not measured illuminance in lux. Exposure is fixed.

Both variants passed the 240-frame geometry comparison: target mask IoU 1.0 and
maximum per-frame depth p95 of 0.4783 mm. The dim condition visibly removes detail
from the black arm and is an appearance stress condition. These checks establish
geometric consistency, not improved tracking accuracy or training usefulness.

## December 1 demonstrated scope

- OMY box: all three conditions passed end-to-end—partial occlusion,
  grasp/transport, and release/retreat. Other objects/repetitions still require
  qualification under this runner.
- Franka: the asset and all nine measured DOFs passed actuation/FK qualification.
  `qualify_franka_tasks.py` adds a native task-space controller and synchronized
  RGB-D/contact capture. A physical box pick/place trial now passes the shared
  grasp/transport and supported-release behavior gates. It lifted the box 12 cm,
  transported it 7.9 cm with 25.7-degree rotation, and had under 0.04 mm of relative
  translation drift during transport. Its reports are separate from full dataset
  and tracker acceptance. Independent geometry replay also passed all 853 selected
  frames: target mask IoU 1.0, maximum robot depth p95 0.477 mm. A review video is at
  `outputs/generation_franka_tasks_003/review/pick_place.mp4`.
- Lighting derivatives remain outside accepted training delivery until temporal
  appearance review, portable packaging and feature-cache checks are complete.

Measured GPU details and artifact paths are in [GPU_QUALIFICATION.md](GPU_QUALIFICATION.md).
