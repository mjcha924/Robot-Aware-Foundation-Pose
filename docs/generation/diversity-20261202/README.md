# Broader scenarios with measured coverage

**December 2–3, 2026 · Isaac Sim 6.2 · RTX 5080 · development/train data**

The generator now exposes environment context and motion profile as separate, versioned choices. This release adds a balanced OMY cohort across both the box and cylinder, a new native Franka trial, measured coverage, and verified dataset delivery. The aim is to reduce identifiable coverage gaps; this is not evidence that a trained tracker is unbiased or universally transferable.

**[Overall pipeline analysis and scenario rationale](../DIVERSITY.md)** · [All full-resolution RGB/geometry videos](MEDIA.md) · [Data and checksums](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-diversity-20261202)

## What changed, and why

| Area | Change | Why it matters |
| --- | --- | --- |
| Three conditions | Keep noncontact occlusion, grasp/transport, and supported release/retreat; rotate contexts and motions across them | The robot can occlude a stationary object, carry it, or leave it behind. A single relationship must not become a shortcut. |
| Motion | Compact, wide-arc, and pause/reverse controller recipes vary direction, range, curvature, height, orientation, and timing | Vary achieved direction, range, timing, and orientation; compare measured paths with an earlier reference. Motion factors are bundled, so individual causal effects are not isolated. |
| Environment | Workbench, desk, and shelf backdrop, with local support-material changes and static props | Break the single-background association and enable context diagnostics. These are variants of one workstation, not distinct room/task simulations. |
| Object coverage | Apply the same balanced design to a box and cylinder | Preserve a reference object and target cylindrical-object weaknesses identified in development analysis. |
| Correctness | Require actual table-support impulse before release, bound placement targets using measured tool height, and require both grasp and release behavior | Prevent a proximity-only contact report from allowing an unsupported release. Original acceptance thresholds remain unchanged. |
| Reuse and accounting | Explicit selection, accepted-coverage audit, conservative motion-family grouping, unique-ID delivery, verified archives | Separate planned data from accepted data, keep retries and derivatives out of inflated counts, and prevent sequence-ID collisions downstream. |

## Accepted coverage

**18 accepted OMY captures** (9 box + 9 cylinder), **7,592 selected OMY frames**, plus one new Franka capture. The uniquely identified delivery contains **19 sequences / 8,436 frames**.

The OMY ledger contains 41 attempts: 29 accepted attempts, 12 rejected/interrupted attempts, and 18 distinct accepted logical captures after deduplication. Earlier accepted retries are evidence, not additional delivered samples. [Full coverage ledger](evidence/coverage.json) · [Balanced-pair check](evidence/balanced_coverage_check.json).

Within **each object**, every context/condition pair, context/motion pair, and condition/motion pair has one accepted capture. This is a nine-cell pairwise design per object, not the full 27-cell three-factor matrix. The Franka trial is reported separately and is not used to fill the OMY coverage grid.

![Accepted OMY box contexts and conditions](media/contexts_conditions.png)

![Accepted OMY cylinder contexts and conditions](media/cylinder_contexts_conditions.png)

![Planned, attempted, and accepted OMY coverage](media/coverage.png)

The full plan has 54 OMY cells. The unselected cells are untested, not failures. Rejected attempts are retained as evidence and excluded from the delivered cohort. These counts do not turn correlated trajectories or frames into independent experiments.

![Selected frame counts and measured visibility mix](media/visibility_balance.png)

Balancing the number of captures does not balance the number of frames: grasp/transport clips last longer than the occlusion or release intervals. The visibility chart weights sequences equally within each object/condition; its source report also includes raw frame counts. Consider sequence/condition-balanced training sampling and macro-averaged evaluation instead of allowing the longest clips to dominate.

## Actual motion and scenario variation

![Measured box carry trajectories compared with the earlier reference](media/measured_motion.png)

![Measured cylinder carry trajectories](media/cylinder_measured_motion.png)

| Object | B profile | Measured carry path | Endpoint displacement | Rotation path | Backward excursion along net axis |
| --- | --- | --- | --- | --- | --- |
| box | compact | 74.7 mm | 74.4 mm | 39.1° | 0.0 mm |
| box | pause_reverse | 140.1 mm | 69.0 mm | 89.4° | 23.8 mm |
| box | wide_arc | 121.3 mm | 93.0 mm | 68.1° | 0.0 mm |
| cylinder | compact | 70.3 mm | 70.0 mm | 39.1° | 0.0 mm |
| cylinder | pause_reverse | 146.1 mm | 74.7 mm | 87.6° | 25.7 mm |
| cylinder | wide_arc | 123.6 mm | 95.7 mm | 65.5° | 0.0 mm |

During the commanded pause, measured mean object speeds were box: 0.39 mm/s and 0.04°/s (88% of sampled intervals below both 1 mm/s and 1°/s); cylinder: 0.39 mm/s and 0.04°/s (88% of sampled intervals below both 1 mm/s and 1°/s). A commanded dwell is not automatically a stationary physical hold. [Full measured traces](evidence/pause_profile_measurements.json).

Across selected C clips, object path length during opening/retreat ranges from 4.30 to 5.11 mm. Final stability passes separately; settling transients are retained in the data.

The earlier reference retains legacy controller settings, so the curves describe achieved coverage rather than isolating each recipe’s causal effect. The plots use privileged recorded object poses for offline analysis. Requested targets and achieved motion differ; measured linear/angular speeds during the commanded dwell are reported separately from the recipe name. C clips retain placement/release/retreat and the carry tail, while the earlier pause segment remains in their raw capture.

The looping rows below use original simulator renders. Columns are **workbench, desk, shelf backdrop**. They compare scenarios with different motions; they are not matched-state appearance experiments. Previews use 4 fps and freeze shorter clips at their final frame; full 30 fps RGB and overlay videos are in the [media index](MEDIA.md).

| Condition | Box | Cylinder |
| --- | --- | --- |
| A: noncontact occlusion | ![Box noncontact contexts](media/partial_occlusion.gif) | ![Cylinder noncontact contexts](media/cylinder_partial_occlusion.gif) |
| B: grasp/transport | ![Box carry contexts](media/grasp_transport.gif) | ![Cylinder carry contexts](media/cylinder_grasp_transport.gif) |
| C: supported release/retreat | ![Box release contexts](media/release_retreat.gif) | ![Cylinder release contexts](media/cylinder_release_retreat.gif) |

## Lighting and second-robot check

![Baseline, weak diffuse, and side lighting on the same desk capture state](media/lighting_comparison.png)

![Matched-state lighting replay](media/lighting_comparison.gif)

Baseline, weak diffuse, and side illumination use the same accepted desk/box occlusion recording. Both new replays pass their geometry consistency checks (weak: 240 frames, minimum target-mask IoU 1.000, maximum per-frame depth p95 0.478 mm; side: 240 frames, minimum target-mask IoU 1.000, maximum per-frame depth p95 0.478 mm). These are two appearance derivatives and **zero additional physical captures**. [Weak report](evidence/weak_lighting.json) · [Side report](evidence/side_lighting.json).

Lighting replays change appearance without generating another physical trajectory. Their image geometry is checked, but portable derivative packaging, temporal appearance acceptance, and tracking usefulness remain unqualified. Prior weak-diffuse/side-light examples remain in the [OMY overview](../README.md) and [Franka gallery](../franka-20261202/README.md).

![Franka compact desk trial](media/franka_compact_desk.gif)

The new native Franka compact/desk capture passes all eleven stages and contributes **844 selected frames**. Measured hold clearance is 71.5 mm, carry displacement 60.3 mm, carry rotation 30.0°, and relative carry slip 0.037 mm. Release has measured table support and 0 final robot-contact events. [Physical report](evidence/franka_behavior.json) · [Runner status](evidence/franka_status.json).

The previous [three-condition Franka box POC](../franka-20261202/README.md) remains valid. This new trial checks the shared diversity controller/context on a second arm; it does not qualify every new Franka profile/context, arbitrary robot models, or other grippers.

## Correctness evidence

[Machine-readable correction measurements and source paths](evidence/controller_corrections.json).

The controller now converts the PhysX centre-of-mass Jacobian to the actual gripper control point using the measured body COM offset. An independent finite-difference FK check exposed the earlier 103 mm reference error.

![Independent numerical Jacobian probes](media/jacobian_correction.png) V2 captures now have **eleven** runner stages: the existing ten, plus a sampled controller-Jacobian audit. Numerical correctness alone does not establish task success; the full physical and image checks remain required.

![Measured controller tracking before and after actuator tuning](media/drive_tracking.png)

The controller also needs compatible actuator dynamics. The wrist drifted against its requested correction with the original drive settings, even after the Jacobian passed. The retry changes stiffness, damping, and outer-loop gain together, with force limits retained. This comparison demonstrates the combined configuration change; it does not isolate one gain or establish real-robot tuning.

![Measured placement feedback and command accumulation](media/placement_feedback.png)

The cylinder trial exposed descent-command accumulation: the requested control point reached 0.61 m while the actual tool remained near 1.04 m. A workspace shift alone did not resolve this. The corrected controller combines a COM-aware Jacobian, measured placement feedback, a bounded joint-drive preposition, and explicit OMY actuator/IK settings. The descent lead is capped at 10 mm and reduced near support, while the original penetration and physical-behavior gates remain. The graph compares the same cylinder recipe and workspace before and after these controller corrections; it does not isolate the contribution of each correction.

![Cylinder closure and measured contact impulse](media/gripper_closure.png)

The marker could also be ejected during closure, before the wide arc started. The cylinder-specific gripper torque setting changes from 30 to 1 Nm while retaining the grasp geometry, friction, and joint limits. During closure, maximum horizontal object displacement falls from 287.0 mm to 2.93 mm in this matched recipe comparison. The retained grasp has a larger maximum summed contact impulse because contact persists; this is not evidence of uniformly lower contact forces. Physical grasp/release acceptance remains separate from the actuator setting. These are simulation assumptions, not calibrated hardware values.

![Cylinder workspace and final robot-contact comparison](media/workspace_clearance.png)

The initial cylinder release retained 120 robot/base contact records in its final 30 frames and failed the conservative contact-clearance gate. Those final records had zero impulse, while the earlier opening phase recorded base-contact impulses up to 0.537 N·s. The final clearance gate and the earlier force-bearing contact are separate observations. The qualified cylinder workspace shifts its starting origin 50 mm along negative Y, away from the base, and every retained motion is physically checked there. Object shape and robot configuration require qualification; a shared recipe name is not a collision-free guarantee.


![Actual table support before release](media/support_correction.png)

The first compact box attempt had speculative table-contact points with zero support impulse and failed the supported-release behavior check. The corrected controller adds a bounded preload, waits for actual support impulse, and rejects excessive penetration. The corrected retry passes both B and C behavior checks. The behavior validator, geometry validator, and thresholds were not relaxed.

All **19 delivered sequences pass eleven stages**, including measured behavior, all-frame FK, sampled numerical controller Jacobians, observed geometry, visibility/scenario checks, and read-only delivery validation. The full software suite ran **176 tests (7 USD-dependent skips)**; the Isaac environment passed **47 generation tests**, including all seven skipped cases. [Software checks](evidence/software_checks.json) · [Unchanged validator/threshold contract](evidence/acceptance_contract.json) · [Capture-source commit parity](evidence/capture_source_parity.json). Across selected frames, the maximum reported FK translation error is 0.78 µm; the maximum per-frame robot interior-depth p95 is 0.483 mm. These depth figures are not maximum individual pixel errors. [Cohort qualification summary](evidence/qualification_summary.json).

Two cylinder captures with the corrected arm controller, before the object-specific gripper torque change, reproduced all 844 recorded joint states, object/effector poses, and physics timestamps exactly. Four sampled depth/mask pairs were pixel-identical; RGB differences averaged 0.43–0.47 on the 8-bit scale. The first capture failed the clip-initialization visibility check; the selection correction changes the delivered interval, not its physical recording. [Repeat evidence](evidence/final_controller_repeat.json). This one-configuration repeat does not establish repeatability for every configuration or bitwise renderer determinism. Original physical captures and their acceptance reports are preserved; the final cohort changes only each manifest's sequence ID and repeats read-only delivery checks on byte-verified payloads.

## Downloads and use

[Release assets](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-diversity-20261202) · [Archive catalog and SHA-256](release_catalog.json) · [Checksums](SHA256SUMS) · [Download instructions and contents](DATA.md) · [Rebuild reports and media](../DIVERSITY_BUILD.md).

Earlier OMY pilot/expansion deliveries and their splits remain unchanged. This is an **additional development/train cohort**, not a replacement held-out benchmark. Do not mix parent/context/lighting siblings or related B/C motion families across future splits.

Use `dataset-*` archives for the uniquely identified dataset and its index. The other capture archives preserve original raw recordings, staging samples, and qualification provenance; they include the selected sources and historical accepted retries, not additional canonical sequences. Supplement archives contain lighting/evidence. Extract archives at the repository root to retain their `outputs/...` paths. Camera, joint, image, mesh, and label paths inside delivered samples remain local; historical provenance paths may reference the original machine. Original simulator assets, installation, and previous deliveries are not bundled. See [dependencies and relocation](../DATA.md).

## What the evidence does not establish

The contexts share a fixed camera, mounting, workspace, and initial placement configuration. The OMY asset disables arm self-collisions, and current acceptance does not certify arm self-collision clearance. Books are backdrop props: no in-shelf manipulation is claimed. Distant props may fall outside FoundationPose's object-centered crop, so full-frame visual variety alone cannot establish a useful model-input change. Lighting, local support appearance, visibility, and actual motion are more direct input variations.

The cohort does not cover unseen rooms, independent sweeps of every motion factor, moving clutter, realistic sensor noise, deliberate long full-occlusion episodes, or real-world transfer. No new model was trained or evaluated for this release. The [overall analysis](../DIVERSITY.md) explains the experiment rationale, evidence from repository development studies, remaining confounds, and the held-out evaluations needed to assess generalization.
