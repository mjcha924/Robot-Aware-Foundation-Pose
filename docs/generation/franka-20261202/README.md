# Franka now passes the shared three-condition pipeline

**December 2, 2026 · RTX 5080 · Isaac Sim 6.2 · box development qualification**

All three Franka box conditions pass the same ten-stage runner used for OMY:
capture, physical behavior, measured-state FK, exported geometry, packaging,
technical acceptance, scenario acceptance, RGB video, overlay video, and delivery
audit. The acceptance thresholds were not relaxed.

This completes the scoped second-robot box POC. It does not establish automatic
support for every robot arm, the full multi-object matrix, or improved tracking
accuracy. See [robot portability and limits](../PORTABILITY.md).

[Download data and checksums](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-franka-20261202) ·
[Earlier OMY and pipeline overview](../README.md) ·
[Measured summary](evidence/summary.json)

![All three Franka conditions, using original captured RGB](media/three_conditions.png)

| Condition | Selected frames | Duration | Minimum visible fraction | Final clear view | Complete runner |
| --- | ---: | ---: | ---: | ---: | --- |
| A: noncontact partial occlusion | 360 | 12.0 s | 59.3% | 5.3 s | Pass |
| B: grasp and transport | 853 | 28.43 s | 56.7% | 5.37 s | Pass |
| C: supported release and retreat | 504 | 16.8 s | 57.9% | 5.37 s | Pass |

These are three separately captured development attempts with **1,717 selected
frames from 3,421 raw frames**. The selected intervals retain an actual preceding
robot observation. Every selected frame underwent geometry replay and delivery
FK checks. Minimum object-mask IoU across the three clips was 0.9971; the maximum
per-frame interior robot-depth p95 was 0.478 mm. This is not a maximum-pixel error.

## A: noncontact occlusion

![Franka occlusion preview](media/partial_occlusion.gif)

[Full RGB video](media/partial_occlusion.mp4) · [Geometry overlay](media/partial_occlusion_overlay.mp4) ·
[Physical evidence](evidence/partial_occlusion_physical.json) · [Scenario checks](evidence/partial_occlusion_scenario.json)

Native joint drives move the gripper across the viewing ray above the stationary
box. The 360-frame sweep has zero measured object drift and zero robot/object
contact events. This is moderate partial occlusion, not complete hiding.
An initial probe hid too little of the object; moving the sweep 1 cm closer to
the viewing ray produced the accepted clip. No visibility threshold was changed.

## B: grasp and transport

![Franka grasp and transport preview](media/grasp_transport.gif)

[Full RGB video](media/grasp_transport.mp4) · [Geometry overlay](media/grasp_transport_overlay.mp4) ·
[Physical evidence](evidence/grasp_transport_physical.json) · [Scenario checks](evidence/grasp_transport_scenario.json)

The hold has bilateral finger contact and at least 71.7 mm of table clearance.
Transport moves the box 79.4 mm and rotates it 25.7°, with 0.037 mm relative
translation drift. The raw execution also includes placement and release.

This deliberately repeats the December 1 standalone grasp recipe through the
shared runner. All recorded joint positions and object transforms match that
earlier execution exactly. It demonstrates integration and reproducibility;
**do not count it as additional motion diversity** over the older trial. Both
remain development/train evidence. [Comparison report](evidence/previous_trial_comparison.json)

## C: supported release and retreat

![Franka supported release preview](media/release_retreat.gif)

[Full RGB video](media/release_retreat.mp4) · [Geometry overlay](media/release_retreat_overlay.mp4) ·
[Physical evidence](evidence/release_retreat_physical.json) · [Scenario checks](evidence/release_retreat_scenario.json)

This separate execution shifts the initial box position by +3 mm in x and
−4 mm in y. The selected clip starts with the object held and retains the full
carry phase, including its occluded portion. The raw data includes the preceding
grasp, so its physical provenance can be checked.

The controller requires table support before opening. The gripper then retreats
20.8 cm; the final object has zero measured drift and no robot contact.

## Lighting on the second robot

![Baseline, weak diffuse, and side lighting on the same Franka state](media/lighting_comparison.png)

![Aligned animated Franka lighting comparison](media/lighting_comparison.gif)

[Full-width comparison video](media/lighting_comparison.mp4) ·
[Weak-light report](evidence/weak_lighting.json) · [Side-light report](evidence/side_lighting.json)

Both planned lighting variants passed all 360 recorded frames. Object-mask IoU
was 1.0 throughout; maximum per-frame depth p95 was 0.4775 mm. Robot, object, and
camera transforms were restored from the accepted occlusion capture without
re-simulating physics. The comparison uses original rendered RGB values.

The first weak-light attempt completed its geometry report but returned process
code 143 during shutdown; it is retained as an unsuccessful process attempt.
The replacement weak-light run and side-light run both returned zero and supply
the gallery. Geometry consistency is qualified; temporal appearance acceptance,
portable derivative packaging, feature-cache regeneration, and training/tracking
usefulness remain unqualified. These variants add no physical episodes.

## Integration changes

- The runner selects an explicit robot adapter and rejects a mismatch between
  the plan and capture configuration. Franka currently allows the box only;
  unsupported objects fail before capture.
- Franka capture applies the shared lighting settings and records computed
  object mass, inertia, and center of mass for the existing physics checks.
- The parent runner passes its held GPU-lock file descriptor to the capture
  subprocess. This preserves serialization without having the child reject its
  own parent’s lock.
- FK and joint-limit checks accept typed inventories. Prismatic finger limits
  stay in metres; they are not converted from degrees. Limit tolerances are
  0.001 rad for revolute joints and 0.0001 m for prismatic joints.
- New Franka packages use `robot_tracking`, carry the robot contact contract,
  and specify position units in joint order. Existing OMY packages retain
  `omy_tracking`; the shared validators and readers accept both.
- Release interval selection retains the held-object carry phase. Selecting
  only the last second of carry would omit the occluded portion of this recipe.
- A failed geometry report stops the runner immediately, even when the audit
  process itself returned successfully.

## Compatibility and remaining scope

All **153 repository tests** completed with 6 skipped, and all **24 generation
tests** passed in the Isaac environment. The legacy OMY regression passed on
111 clips / 36,140 frames, excluding the 16 held-out expansion test clips. An
existing OMY occlusion package also passed every updated technical check.
[Software checks](evidence/report.json) · [Regression](evidence/omy_regression.json) ·
[OMY acceptance](evidence/omy_compatibility_acceptance.json)

The earlier OMY pilot, expansion delivery, and December 1 release remain intact.
Runner acceptance here means development qualification. Final cohort/training
acceptance is still false in the packaged metadata. Multiple objects and
repetitions, broader physical variation, appearance acceptance, and tracking
evaluation remain outside this completed box POC.

## Reproduce and inspect

Configure the Python executable and local dependencies in
[`franka_capture.json`](../../../configs/generation/franka_capture.json), then use
the common entry point with a fresh output directory:

```bash
python scripts/run_generation.py \
  --plan configs/generation/franka_panda_qualification.json \
  --capture-config configs/generation/franka_capture.json \
  --mode capture \
  --episode franka_panda_box_partial_occlusion_00 \
  --episode franka_panda_box_grasp_transport_00 \
  --episode franka_panda_box_release_retreat_00 \
  --output outputs/franka_new_attempt
```

The runner preserves the caller's Isaac EULA environment setting. Configuration
paths refer to the pinned simulator asset cache and previously qualified object
and robot geometry. This is not a standalone simulator installation.

The release contains two archives totaling **1.20 GB**, with 19,597 files.
[Archive catalog](release_catalog.json) · [SHA-256 checksums](SHA256SUMS)

```bash
gh release download data-generation-franka-20261202 \
  --repo mjcha924/Robot-Aware-Foundation-Pose --dir /tmp/franka-release
(cd /tmp/franka-release && sha256sum -c SHA256SUMS)
tar -xzf /tmp/franka-release/franka-three-conditions.tar.gz -C .
tar -xzf /tmp/franka-release/franka-lighting-replays.tar.gz -C .
```

Use a fresh checkout when extracting to avoid overwriting local attempts.
Release archives retain `outputs/...` paths and include raw RGB-D, selected
packages, measured states, privileged labels, stage logs, and reports. Extract
at the repository root. The public sample reader uses package-relative paths;
recorded provenance and validation commands retain original absolute paths and
need relocation when re-running validators elsewhere. See the existing
[data format and extraction guide](../DATA.md) for these distinctions, asset
dependencies, and the public/privileged boundary. The gallery was generated by
[`package_franka_qualification.py`](../../../scripts/package_franka_qualification.py).
