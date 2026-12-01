# Synthetic Data Pipeline for Object Tracking During Robot Manipulation

2026-12-01 · Preliminary design v0.2 · No generation or training has been executed for this proposal.


## Architecture at a glance

![Synthetic Data Generation Pipeline](assets/synthetic_data_pipeline_en.svg)

A reusable pipeline, not a single giant script. Robot-specific behavior lives in an adapter; recording, validation and delivery stay shared.

Configure → Simulate → Record → Validate → Deliver. First complete OMY, then validate reuse on a second robot, and only then scale up.

## 0. Recommended direction

Build a verifiable synthetic data and evaluation pipeline for object tracking during robot manipulation. Developing a general-purpose simulator or a generative video model is outside the scope.

First, modularize the existing OMY generation and validation code, then test reuse on a second robot at small scale. Continue architecture exploration with the existing data, but defer bulk generation until pilot validation passes. Run the robot B pilot before freezing the architecture so that point-cloud input problems are discovered early.

The priorities before the presentation are a reproducible generation plan, observation/ground-truth consistency, and evaluation by condition. Target a successful second-robot pilot; do not make large-scale slip generation or Cosmos a prerequisite. Counts, ranges, and dates below are proposals for discussion, not optimal values or measured results.

## 1. Intended contribution

Research question: Can data that controls robot–object relationships, occlusion, and robot morphology explain and improve the benefits and failure modes of robot-geometry-based tracking?

Three candidate contributions:

- Correctness: a data contract validated for synchronization, coordinate conventions, forward kinematics (FK), projection, and physical behavior.
- Reusability: scenarios, output formats, and checks that remain usable when a robot adapter is replaced.
- Experimental value: evidence that condition diversity is more useful than generating an equal number of similar episodes.

Lighting randomization and automatic pose export are not novel algorithms by themselves. The contribution must come from condition design, validation, analysis, and measured results. Report condition-specific outcomes, costs, and failure causes even if aggregate accuracy does not improve. This plan does not guarantee publication acceptance.

General dexterous-hand control, learning a new manipulation policy, and large-scale Cosmos generation are out of scope. Establish a trustworthy generation–validation–evaluation workflow before increasing the asset count.

## 2. Shared pipeline

Generation plan → physical episode → observation rendering → sensor variations → quality checks → splitting and packaging → fixed-model evaluation → next training-data generation plan.

- Robot adapter: asset paths, hashes and usage terms; joint ordering and limits; base/tool frames; FK, inverse kinematics and control; gripper; visual/collision meshes; contact-link sets.
- Scenario: object-relative task goals and motion phases. Each adapter executes common task goals instead of copying joint trajectories between robots.
- Observation: camera, calibration, lighting, materials and renderer settings. Separate physics and appearance seeds.
- Recorder: simulation timestamps, RGB-D, measured joint/base states, object/link ground truth, contacts and external forces. Record how substep contact times correspond to image times.
- Validator: separate common geometry/synchronization checks from scenario-specific physical checks.
- Dataset builder: record parent relationships, splits, versions, checksums, acceptance/rejection histories and costs.

Provide a replay path from recorded physical states to render the same episode under different lighting. Re-simulation with the same seed does not guarantee identical motion. Recompute camera-frame ground truth and visibility after camera changes, and repeat consistency checks.

## 3. Changes to existing code

The preceding code review examined `feature/omy-tracking-dataset`. The simulator was not run when preparing this document.

- `run_omy_expansion_*`: move duplicated, manually enumerated variants into a declarative plan and a shared runner.
- `render_omy_expansion.py`: extract robot-specific assumptions into adapters and camera/lighting settings into configuration. Check regression against existing OMY outputs.
- `validate_omy_expansion.py`: add measurement-based classification of stable grasp, release, slip and noncontact conditions.
- `audit_omy_recovery_window.py`: associate occlusion intervals with actual object translation, rotation and reappearance conditions.
- `finalize_omy_expansion.py`: add episode/variant hierarchy, split auditing, and accepted/failed counts by condition.
- Training readers and FK/surface samplers: audit OMY-specific joint/link assumptions and add robot-metadata-based paths while preserving existing checkpoint and cache contracts.

Proposed paths: `configs/generation/`, `src/data_generation/`, and `scripts/run_generation.py`. These are not implemented interfaces. For implementation, use a separate `feat/data-generation-pipeline-v1` branch based on `feature/omy-tracking-dataset`; keep Point Transformer work separate. Publishing this proposal on the data-generation branch does not implement these changes.

## 4. Data contract and leakage prevention

`episode_id` identifies an independent physical execution. `variant_id` identifies an appearance, viewpoint or sensor variation. `parent_group_id` groups original episodes with crops, replays and related derivatives. Keep every item in one parent group in the same split. Assign splits before generation, and keep retries in their original slots.

Model inputs: RGB-D, calibration, measured joints/base states, and known robot/object CAD models.

Supervision and audit data: object ground truth, simulator link ground truth, segmentation, contacts, external forces and controller phases. Do not automatically expose these as model inputs. Explicitly label registration that uses oracle masks.

Fix conventions for metres, radians, seconds, optical-axis depth and invalid values, the direction of `T_A_B`, quaternion ordering and timestamps. Store corrupted observations separately from clean ground truth.

Record code/asset/configuration hashes, simulator/renderer/driver versions, seeds, commands, acceptance-rule versions, attempt histories and costs. RGB variants require new visual feature caches even when the CNN is frozen.

## 5. Phased data quantities

Q — OMY qualification: 3 objects × 6 scenarios × 1 = 18 development attempts. If slip is not implemented, leave those three slots incomplete. Do not move data inspected during development into the final test split.

R — Second-robot pilot: 3 objects × 3 scenarios (partial occlusion, stable transport, release) × 2 = 18 development episodes. Validate the adapter, FK, control and reader; this is not a definitive performance benchmark.

L — Lighting pilot: add two appearance variants to 18 accepted training episodes, producing 36 derivative videos. Pair them with the original videos. The independent episode count does not increase.

S — OMY expansion target: 3 objects × 6 scenarios × 10 = 180 new independent episodes. Allocate 6 train / 2 validation / 2 test per cell, totaling 108 / 36 / 36. These are separate from development pilots. Decide whether to proceed after measuring acceptance rates and costs.

M — Expand robot B after the architecture stabilizes. Do not commit to 180 episodes per robot immediately. Exclude robot C from training if it is intended for unseen-robot evaluation.

C — Optional Cosmos feasibility study: 6 training episodes × 2 appearances = 12 short variants. Do not use them for main training until consistency is verified.

Counts are acceptance targets. Report attempts and rejection rates, and do not silently replace unfinished cells with other conditions. Audit source duplication when combining old and new datasets.

## 6. Scenarios and difficulty

The six scenarios are stationary-object partial occlusion; stationary-object full/near-full occlusion; stable grasp and transport; release and retreat; independent object motion without robot contact; and relative motion/slip during grasp.

Initial occlusion ranges: 0.3–0.7 s, 1–2 s, and 3–4 s. Explore motion speed at 0.5×, 1× and 1.5× the existing controller timing, but report actual object linear and angular velocities. These ranges are not measured real-world distributions.

Ten episodes per cell cannot cover every combination. Record a balanced partial design and identify missing combinations in a coverage table. Do not require full occlusion in every scenario.

Report strict full occlusion (`target pixels = 0`) separately from near-full occlusion (`visible/amodal ≤ 5%` or `≤ 10%`). Separate occlusion of moving and stationary objects. Retain the existing minimum two-second clear reappearance requirement.

Induce slip through friction, grip and acceleration, then verify hand–object relative pose, continuing contact and whether the object falls. Do not label externally forced noncontact motion as slip. Determine the boundary between normal numerical variation during holding and slip in the pilot, then freeze it before main generation.

Arbitrary motion under complete occlusion may be unobservable. Separate occluded-period errors from recovery time after reappearance. Do not drive the gate using ground-truth phase or contact labels.

## 7. Selecting the second robot

Recommendation: a different arm morphology with a similar parallel gripper. Select based on validated USD/URDF and collision assets, FK, controllers, usage terms and physical access. The robot is not yet selected; dexterous hands are a later extension.

Acceptance sequence: load → joint limits and FK projection → noncontact sweep → stable grasp → release. Do not compare tracking performance before these checks pass.

For the shared point-cloud input, check whether a large arm consumes the fixed point budget, gripper coverage, normals, candidate-frame normalization and radius grouping. Use the current estimated object pose, not ground truth, for object-local sampling. Apply sampling-policy changes to the OMY baseline as well.

Distinguish OMY-only → B, OMY + a small amount of B → separate B evaluation, and OMY + B → unseen C. If B results influence architecture selection, B is no longer an untouched generalization benchmark. Explicitly distinguish development and final evaluation roles.

Match objects and lighting in initial robot comparisons. The same task command does not guarantee the same difficulty; compare actual speeds, visibility and contacts.

## 8. Appearance, sensors and Cosmos

Start with baseline, weak diffuse and side lighting. Intensity 0.5–1.5× baseline and colour temperature 3500–6500 K are exploratory starting ranges. Keep lighting fixed within an episode by default and inspect saturation and dark-region information loss. Do not assign dark lighting only to difficult occlusions.

Start camera variation near the existing viewpoint. Initially preserve the target CAD appearance and vary background/lighting first. Recheck projection and visibility after observation changes.

Evaluate robot-state delays of 1/2/3 frames, small joint noise, and depth dropout/boundary errors separately. Preserve physical ground truth and modify observation copies only. Calibrate ranges to measured sensor errors when available.

Cosmos is an RGB appearance-variation plugin, not a replacement for physics or ground-truth generation. Structural conditioning does not guarantee preservation of existing ground truth. Inspect generated RGB for silhouettes, occlusion boundaries, reappearance timing, object identity, temporal consistency and depth alignment. Reusing original masks is not evidence of consistency.

Consider background-focused variation first, but inspect compositing boundaries and shadows. Exclude unverified videos from pose supervision. Do not promise RTX 5080 feasibility or cost before measuring VRAM and speed for the selected model, resolution and duration. Cosmos is not a dependency of the presentation's core deliverables.

## 9. Quality gates and selection bias

1. Schema, finite states, timing, units and joint order.
2. CAD projection, measured-joint FK versus audit ground truth, and RGB-depth consistency.
3. Actual physical behavior, penetration, contact, support and slip.
4. Agreement between measured visibility/reappearance/object motion and the assigned scenario.
5. Parent-group split integrity, checksums, privileged-data isolation in readers, and delivery completeness.

Do not relax existing thresholds without justification. Version changes and reapply them to affected data. Establish new criteria in the pilot and freeze them before main generation.

Do not accept only episodes that a tracker handles well. Separate technical quality from model performance. Failed grasps may be rejected from successful-grasp scenarios, but preserve raw data and reasons. Physically valid drops can become a separate future condition.

Specify maximum retries and adjustable controller settings per slot. If test results are used to change the generator or model, a new untouched test is needed. Parent episodes, not individual frames, are the unit of data independence.

## 10. Model and data experiments

During PN2/PT and rollout exploration, evaluate fixed checkpoints on new data. Run data ablations after choosing the model.

A: existing data plus additional episodes from the existing distribution.
B: existing data plus an equal number of balanced new-scenario episodes.
C: the same parent episodes as B, with lighting variants.

Match added independent-episode count, steps, seeds and initialization for A/B. For C, match parent sampling and total steps, varying only appearance selection. A one-seed pilot is a functional check; report all three seeds for final comparisons when feasible.

Use fixed validation/test sets, oracle initialization as primary and registration initialization as secondary, stating the mask protocol. Retain existing surface metrics and report translation/rotation, symmetry-aware auxiliary metrics, and failures/recovery by scenario, object, robot and occlusion duration.

Freeze recovery thresholds and consecutive-frame rules in advance. Do not discard unrecovered clips. Report paired episode results and seed variability rather than confidence intervals that treat frames as independent samples.

Synthetic-only results do not establish real-world generalization. Real data require checks on ground-truth accuracy and the influence of visible markers. Without quantitative ground truth, restrict claims to qualitative evaluation.

## 11. Schedule, cost and completion criteria

December 1–3: data contract, adapter boundaries, plan, OMY regression and representative generation-cost measurement.
December 4–7: OMY qualification, robot B pilot and lighting pilot.
December 8–11: expand accepted conditions only, evaluate fixed models and run controlled training.
December 12–14: freeze settings and prepare results, failures and demonstrations.
December 15: presentation. Decide later on slip expansion, a third robot, scale experiments and Cosmos adoption.

This is a proposed schedule, not an execution guarantee. If robot B grasping remains unstable, report only the validated noncontact scope. Separate generation and training resource schedules if they share a GPU; do not stop existing jobs.

Measure capture/render, audits, encoding, cache generation and storage bytes on representative attempts. Estimate cost as acceptance target / measured acceptance rate × per-attempt cost + final auditing cost, and report scenario differences.

MVP completion requires a shared OMY runner, a frozen plan, manifests and validation reports, a split audit, and reproducible condition-specific evaluation of a fixed model. Multi-robot completion additionally requires accepted B episodes and actual tracking execution. Completing 180 episodes or Cosmos is not required for the MVP.

## 12. Decisions to settle together

Defaults: tracking-specific pipeline, a parallel-gripper robot B, qualification before scale, and Cosmos deferred.

Open decisions: (1) accessible robot B assets and physical robot candidates; (2) generation host, storage and simulator version; (3) time allocated to slip-control development. Shared data-contract and OMY-adapter design can proceed before these decisions are settled.

The implementation handoff must fix actual asset revisions, acceptance thresholds, runner and stage commands. Do not present nonexistent scripts or unverified paths as executable instructions. This document is a proposal, not a report of generator implementation, data production or training.

## References

- Existing generation code: https://github.com/mjcha924/Robot-Aware-Foundation-Pose/tree/feature/omy-tracking-dataset/scripts
- Generation configuration: https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/feature/omy-tracking-dataset/configs/omy_tracking/pilot_capture.json
- Isaac SDG: https://docs.isaacsim.omniverse.nvidia.com/6.1.0/replicator_tutorials/tutorial_replicator_sdg_workflows.html
- Replicator: https://docs.omniverse.nvidia.com/extensions/latest/ext_replicator/randomizer_details.html
- Cosmos: https://github.com/nvidia-cosmos/cosmos-transfer2.5

External references support capabilities and approaches. Quantities, timing and priorities are project-specific proposals.
