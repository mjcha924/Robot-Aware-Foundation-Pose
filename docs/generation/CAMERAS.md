# Camera viewpoint coverage

**December 4 follow-up:** [Cross-object, motion and camera expansion](growth-20261204/README.md) adds 9 accepted sequences / 4,039 frames, including cylinder viewpoints and middle-angle native Franka release.

Completed camera pilot: **6 accepted sequences / 2,954 frames**. See the [camera gallery and qualification matrix](cameras-20261203/README.md).

The December 2–3 diversity release varied motion, workstation context and lighting while keeping one reference camera per robot. That leaves a viewpoint gap: projected arm/object overlap, visible object faces, depth discontinuities and foreshortening depend on camera pose. Version 3 plans add an explicit fixed-camera factor to the existing three physical conditions.

See the [matched-state image gallery and qualification evidence](cameras-20261203/README.md).

## Design

| View | Definition | Reason |
| --- | --- | --- |
| Baseline | Preserve the robot's reference camera exactly | Compare with the existing accepted cohort |
| Overhead | 80° elevation, reference azimuth | Expose top surfaces and test overlap between the arm, gripper and target; 80° avoids the world-Z look-at singularity |
| Oblique left | 45° elevation, −35° azimuth relative to the reference | Show different object faces and lateral arm/object overlap |
| Oblique right | 45° elevation, +35° azimuth relative to the reference | Check the opposite side rather than binding all data to one favorable approach direction |
| Middle oblique (targeted follow-up) | 60° elevation, +20° azimuth relative to the reference | Test a release view between the heavily occluded overhead view and the clearer lower views, retaining the same initialization and occlusion requirements |

The orbit preserves the reference look point and camera-to-look distance. Resolution and authored intrinsics remain fixed. Left/right name signed world-Z azimuth offsets, not image-space translations. These are fixed external cameras, not wrist cameras or moving-camera sequences. Absolute eye/look coordinates and optical camera poses are recorded so names do not substitute for calibration.

The same view is crossed with A (noncontact occlusion), B (grasp/transport), and C (supported release/retreat). For A, the controller uses the selected camera ray when positioning its occlusion sweep. A different camera can change the physical sweep and does not guarantee a valid occlusion interval. B/C retain their world-space motion recipes. Each resulting sequence must pass the existing physical, geometry, visibility, initialization and delivery gates.

Acceptance is specific to the existing occlusion benchmark. It requires at least 15 frames with visible/amodal area ≥0.8 and at least 15 with area ≤0.6, plus task-specific initialization and a two-second clear recovery. A additionally prohibits fully hidden frames because its current scenario is **partial** occlusion. Consequently, an entirely clear manipulation view or a full-occlusion A sequence can have correct physics and geometry yet fail the requested benchmark. Report that reason separately; rejection is not automatically a camera/calibration defect. A future clear-control or full-occlusion cohort would need an explicit protocol and labels, not a silent change to these gates.

## Implementation and qualification boundary

- [Camera recipes](../../src/data_generation/cameras.py) validate finite, nonsingular poses and resolve robot-relative orbits.
- [Version 3 planning](../../src/data_generation/plan.py) creates unique camera episode IDs. V1/V2 plans retain their original IDs and behavior.
- OMY receives resolved camera arguments; native Franka now accepts camera arguments and uses the actual camera eye for its occlusion ray.
- The runner verifies **every recorded optical camera pose against the requested pose** before accepting a camera episode. This catches an ignored override, an optical/USD coordinate-convention mistake, or unintended camera drift.
- Fresh captures regenerate RGB, depth and masks, record the camera pose on every frame, and rerun exported-model reprojection and delivery checks for that view. Image-space observations and labels must correspond to the selected camera even when the world-space motion recipe is shared.
- The coverage audit reports viewpoint alone and crossed with every other factor. Planned cameras and rejected captures do not count as accepted data.
- Camera siblings retain matched seeds and conservative parent/family groups across contexts, conditions and lighting. Keep these groups together when making splits. Repeated physical runs are not assumed to produce identical trajectories.

The full OMY plan has 216 requested captures (2 objects × 3 conditions × 3 motions × 3 contexts × 4 views); the Franka box plan has 108. These are plans, not delivered counts. The initial OMY camera pilot holds the box, compact motion and workbench fixed and crosses all three conditions with the three added views (9 requested captures). It cannot establish camera coverage for the cylinder, other motions or every environment.

The separate [middle-angle release plan](../../configs/generation/omy_viewpoints_release.json) adds one targeted OMY follow-up after the initial pilot. It does not expand the original four-view matrices silently. Camera recipes that are not selected in a plan do not change that plan's fingerprint.

## Reproduction

Use the existing configured Isaac environment and a fresh output directory:

```bash
python scripts/run_generation.py --plan configs/generation/omy_viewpoints.json --mode plan
OMNI_KIT_ACCEPT_EULA=YES python scripts/run_generation.py \
  --plan configs/generation/omy_viewpoints.json --mode capture \
  --capture-config configs/generation/omy_diversity_capture.json \
  --episode-file configs/generation/omy_viewpoints_pilot_selection.json \
  --output outputs/my_camera_pilot
python scripts/audit_generation_diversity.py outputs/my_camera_pilot \
  --output outputs/my_camera_audit
```

The [Franka plan](../../configs/generation/franka_viewpoints.json) uses `configs/generation/franka_capture.json` and the native Panda adapter. Select explicit episode IDs with `--episode`.

For a fast matched-state design screen before physical capture:

```bash
OMNI_KIT_ACCEPT_EULA=YES python scripts/preview_generation_views.py \
  --parent outputs/accepted_run/accepted_episode \
  --output outputs/my_camera_screen
```

The screen exports RGB comparisons, sampled visibility/framing measurements, intrinsics, camera extrinsics and target transforms. Its baseline mask/pose reproduction is checked against the accepted source. Sparse previews are **not accepted training sequences**, and pixelwise mask/depth equality is not expected across different viewpoints. Full exported-model geometry validation remains necessary for actual camera captures.

`scripts/screen_generation_camera_frusta.py --cohort <accepted-cohort> --output <new-report.json>` provides a CPU-only all-frame mesh-projection screen before rendering. Keep the original capture configurations available at the cohort's recorded source paths: they define each robot's reference look point and range. This checks whether the target fits the new view, not whether the robot hides it or whether a new controller trajectory is valid.

Broader camera coverage does not establish unbiased tracking or real-world transfer. Later evaluation should hold out camera poses or angular regions and report results per condition and visibility range, with related motion/lighting families kept together. These four fixed views do not cover focal-length changes, camera calibration errors, sensor noise, moving cameras, wrist mounting or all possible azimuths.
