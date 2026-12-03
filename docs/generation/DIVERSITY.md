# Scenario diversity: design, rationale, and evidence

The pipeline now varies **what the robot does and where it is seen**, with an explicit experimental design. The previous implementation established physical capture, synchronized RGB-D, robot portability, lighting replay, and acceptance gates. It still repeated a narrow set of paths in one workstation. This update addresses that limitation with versioned motion recipes and procedural scene contexts, then measures the coverage of the samples that actually pass validation.

The objective is to reduce identifiable shortcuts and broaden the situations available for training and analysis. More scenarios alone do **not** prove that a dataset or a model is unbiased. Generalization still needs evaluation on independent trajectories, contexts, objects, and robots.

## Qualified result

The [December 2–3 gallery](diversity-20261202/README.md) contains **18 accepted OMY captures** across the balanced box/cylinder selection, plus **one new native Franka trial**. The unique-ID delivery has **8,436 selected frames**. All 19 pass eleven stages, including the new numerical control-point Jacobian audit. [Download data and provenance](diversity-20261202/DATA.md).

The gallery reports achieved motion, visibility/frame imbalance, lighting consistency, and failed/corrected controller evidence. The box and cylinder cover all nine selected cells each; the full 54-cell OMY plan remains incomplete. The new Franka result covers compact motion in the desk context, alongside the previously published three-condition box POC. Neither result establishes arbitrary-arm support or an unbiased trained model.

## How the reusable pipeline fits together

```mermaid
flowchart TD
  P[Versioned plan: robot, object, condition, motion, context] --> S[Explicit selected cells and seeds]
  S --> A[Native robot adapter and qualified physical settings]
  A --> C[Synchronized physical capture and measured states]
  C --> G[Behavior, FK, numerical Jacobian, geometry and image gates]
  G -->|pass all stages| D[Unique-ID development cohort and payload checksums]
  G -->|fail| F[Retained diagnostic evidence]
  D --> M[Coverage, measured motion, visibility and media]
  C --> R[Recorded-state lighting replay]
  R --> L[Separate geometry checks and appearance qualification]
```

Plans and analysis are shared; control frames, drive gains, grasp parameters, asset geometry, and collision assumptions remain robot/object-specific. Every new combination is a qualification attempt. Lighting variants reuse recorded states and therefore do not enlarge the count of physical executions. The coverage ledger measures what passed, while failed attempts remain available to explain gaps and corrections.

## Why keep the three conditions?

The three conditions vary the **relationship between robot motion and object motion**. That relationship is central to a robot-aware pose tracker: the robot can be a useful motion cue, an occluder, or a cue that has stopped being valid.

| Condition | Physical context | Why generate it? | Required evidence |
| --- | --- | --- | --- |
| A: noncontact occlusion | The object stays on the table while the robot crosses its viewing ray | Prevent a shortcut that treats nearby robot motion, or closed fingers, as proof that the object is being carried; include disappearance and recovery of visual evidence | No robot–target contact or significant object drift; measured visibility reduction; clear recovery interval |
| B: grasp and transport | Contact changes from free object to physical grasp, then lift and carry | Provide examples where robot motion becomes informative; vary travel direction, distance, speed, curvature, and rotation instead of learning one repeated trajectory | Bilateral contact, sufficient clearance and displacement, bounded object-to-gripper slip, synchronized observations |
| C: placement, release, retreat | The object becomes table-supported and stays behind as the robot leaves | Teach/evaluate when a previously useful carry assumption must stop; separate robot departure from object motion | Support before release, stable final object, contact clearance and robot retreat |

B captures include the full manipulation sequence, whereas C selects its later release portion from a separate capture. They are not disjoint semantic classes at every frame. Phase and contact labels are privileged analysis/supervision; they are not inference inputs.

The v2 B selection excludes the explicit joint-drive preposition warmup and starts at the subsequent approach phase or the existing pre-descent lead-in, whichever is later. This phase-based rule preserves a meaningful initialization interval; the unchanged visibility gate still requires a clear start. Warmup remains in the raw capture. A and C retain their existing selection rules.

Supported release does not imply zero object motion throughout opening and settling. The audit measures object and effector motion over release/retreat separately from carry and from the final stability window. Inspect those transients alongside the behavior report; a stationary final tail must not be described as a completely stationary release interval.

The rationale is grounded in the repository's [motion-baseline experiment plan](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/b249a69a219461b1ba2541d5923e8910675d4eed/docs/OMY_MOTION_BASELINE_EXPERIMENTS.md) and [hidden-policy plan](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/468fb568d8323c333e109f34ea42210f92d84012/docs/OMY_HIDDEN_POLICY_PLAN.md). Those documents identify the mismatch between always assuming a rigid grasp and the noncontact/pregrasp/postrelease intervals. Applying that finding to generation is a design inference, not a new tracker result.

## Why these environment contexts?

Each context can be combined with every motion recipe and every condition. Its identity is recorded independently of the task label.

| Context | What physically changes in the scene | Reason for inclusion | Scope |
| --- | --- | --- | --- |
| Workbench | Preserves the original workstation | Reference context for comparing the new motions against earlier data | Existing camera, robot mounting, and table geometry |
| Desk | Wood-colored support material; static monitor, stand, keyboard, notebook | Varies local tabletop appearance and full-frame clutter for context/registration diagnostics | Props stay outside the intended manipulation area; no keyboard or notebook interaction |
| Shelf backdrop | Three shelves, uprights, and colored books behind the workspace; neutral support material | Adds repeated vertical/horizontal structures and dense background objects, motivated by the request for bookshelf-like contexts | **Not in-shelf manipulation:** no shelf reach, insertion, retrieval, or narrow-clearance grasp is claimed |

These are procedural context variants of one validated workstation, not three independently modeled rooms. Props are simple geometric proxies, not photorealistic scanned furniture. The robot base, support height, camera calibration, and target model remain fixed within a configuration. Changing those factors is valuable future work, but requires new reachability, collision, calibration, and physical qualification. The current change avoids representing a background swap as a new manipulation task.

Workspace qualification must account for object extent. A wide-arc cylinder placement at the original origin ended next to the fixed robot base and failed the no-robot-contact release gate. Its final 30 frames retained 120 zero-impulse contact records, while the earlier opening phase recorded base-contact impulses up to 0.537 N·s. The final clearance gate and the earlier force-bearing contact are separate observations. The separate [diversity capture configuration](../../configs/generation/omy_diversity_capture.json) specifies an opt-in 50 mm shift of the cylinder starting position along negative Y, away from the base. Context/profile labels alone do not make a trajectory collision-free; this setting requires its own physical qualification. Legacy captures ignore the new `diversity_target_xy_m` field.

The current [visual bridge](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/468fb568d8323c333e109f34ea42210f92d84012/src/robot_conditioned_pose/upstream.py) builds crops around the object-pose hypothesis, using object diameter and a crop ratio. Distant props may therefore never reach the pose refiner. This limits the inference we can make from attractive full-frame environment differences. Local tabletop appearance, illumination, robot/object occlusion, and motion are more direct variations of its inputs. Audit the actual crops/features before claiming that background props improve tracking; context variety here is an experimental factor, not an established model benefit.

Background props are authored under `/World/Background/DiversityContext`, with static collision geometry. The geometry auditor includes them in the observed scene and removes the background for the target's amodal reference. Their settings are exported with the capture scene. A USD test verifies that context construction preserves the support transform and dimensions.

The OMY asset's robot self-collisions remain disabled. The acceptance checks validate target interaction, support, measured geometry, and observations; they do not certify arm self-collision clearance. Asset collision filtering is part of the remaining robot-specific qualification scope, alongside controller tuning.

## What changes in the motion?

The versioned recipes change drive-controller targets rather than simply choosing a new random seed. The object still moves through simulated contact; there is no attachment or object teleport during manipulation.

| Profile | Requested XY carry displacement | Lift | Yaw change | Shape and timing | Reason |
| --- | --- | --- | --- | --- | --- |
| Compact | +45, −40 mm | 100 mm | +30° | Straight carry over 60 frames | Shorter motion and a different direction from the original carry |
| Wide arc | +90, +55 mm | 160 mm | −60° | Curved path with 40 mm lateral bend over 90 frames | Larger workspace and orientation coverage; nonlinear image motion |
| Pause/reverse | −55, +65 mm | 130 mm | +45° | Curved path; advance, pause, reverse, advance over 120 frames | Break constant-speed and monotonic-motion assumptions; separate path length from endpoint displacement |

These are **requested controller values**, not claims about achieved target motion. Control-point translation and object-centre translation can differ as a grasped object rotates about its contact frame. The coverage report measures object and effector trajectories, including range, path length, displacement, peak sampled speed, rotation, and stationary duration. Measured carry statistics are separate from the full selected interval, so approach and retreat do not inflate the reported object transport.

The recipe name does **not** establish a physically stationary midpoint pause. The gallery measures achieved linear and angular speed during the commanded dwell, alongside the full carry path. Use those measurements when selecting data; requested timing and exact Cartesian trajectory following still require configuration-specific qualification.

A uses the same profile names to vary its noncontact sweep direction, extent, height, and timing. Its target object should remain stationary. The OMY sweep keeps a clear beginning and at least two seconds of clear recovery at the end. C varies placement destinations and retreat directions while retaining support and release safeguards. Robot-specific adapters translate the shared recipes into their native controller geometry; a recipe name does not imply identical joint motion on two robots.

Profile names describe the full physical capture. The selected C interval retains the carry tail, placement, release, and retreat; it does not retain the earlier pause/reverse segment. That segment is visible in the selected B interval and preserved in the raw C recording. Coverage measurements use the delivered interval, not unobserved motion outside it.

The changed motions exposed a placement assumption in the original controller: speculative table-contact points can exist with **zero contact impulse** while the gripper still supports the object. The new opt-in controller closes the small hovering gap with a bounded preload and requires measured table/target support impulse before opening. Excessive penetration stops the attempt. Both B and C diversity captures must now pass **both** grasp and supported-release behavior checks, even when the requested clip is B. The existing behavior validator and its thresholds are unchanged; the controller and runner were tightened to meet them.

The cylinder trials exposed a second controller limitation: repeatedly lowering the previous command allowed it to accumulate far below the measured tool when descent lagged. A failed trial requested a control-point height near 0.61 m while the measured control point remained near 1.04 m. The shared [feedback rule](../../src/data_generation/placement_feedback.py) now limits downward command lead to 10 mm relative to measured tool height, reducing that lead as the object approaches table support. It retains the original 3 mm penetration safeguard and support-impulse requirement. Both native adapters use this rule only for opt-in diversity captures; legacy control remains unchanged. Unit tests alone do not qualify its physical behavior.

The bound alone did not fix trajectory tracking. A short simulator probe then identified a **Jacobian reference-point error**: the PhysX link Jacobian is evaluated at its centre of mass, but the controller treated it as the rigid-body origin when shifting to the gripper control point. The measured OMY reference offset was about 103 mm. The [shared point conversion](../../src/data_generation/control.py) uses the body's measured COM offset before applying the control-point offset. Both v2 adapters use it. An additional [numerical Jacobian audit](../../scripts/audit_control_jacobian.py) compares recorded controller Jacobians against finite-difference FK at up to nine sampled states in each capture. This is an eleventh v2 runner stage, alongside the existing all-frame FK and geometry checks. Recorded poses in earlier datasets remain simulator measurements; correcting control does not relabel those observations.

The corrected OMY Jacobian exposed a starting-posture problem: from the straight zero-joint pose, local IK settled on a nearly straight-elbow branch approximately 10 mm from the approach target, exceeding the existing 5 mm convergence test. Increasing the gain alone did not resolve it. The diversity configuration therefore specifies a bent-arm seed reached by a 120-frame smooth joint-drive ramp before Cartesian control, with finite-value, joint-limit, and target-slew checks. No physical state is teleported. The posture requires physical qualification for this asset and workspace; it is not a universal setting for other arms.

Actuator tuning is explicit as well. USD angular-drive stiffness and damping use degrees, while the tensor API exposes the converted drive values; see the [OpenUSD drive schema](https://openusd.org/dev/api/class_usd_physics_drive_a_p_i.html). The original 120/12 USD settings become approximately 6,875/688 in radian units. A diagnostic capture showed a wrist joint drifting against its applied target during transport. The qualified OMY diversity configuration uses 60/1 USD settings and outer-loop IK gain 1, retaining the original motor-force and joint-increment bounds. All retained OMY captures pass the physical checks with these settings; a numerical Jacobian check alone cannot qualify actuator tracking. Legacy capture defaults remain unchanged.

A narrow-cylinder trial also exposed grasp sensitivity: the marker was ejected during finger closure, before the requested wide arc. The v2 capture configuration makes the actuated gripper torque object-specific. The selected cylinder configuration uses a 1 Nm maximum in place of the legacy 30 Nm setting, while retaining the same grasp geometry, joint limits, friction, and acceptance thresholds. This is a simulation qualification setting, not a calibrated hardware recommendation. Its retained manipulation captures pass both grasp and supported-release checks before delivery.

## Experimental design and counting

The OMY v2 plan contains 2 objects × 3 conditions × 3 motion profiles × 3 contexts = **54 planned physical captures**, with three lighting targets per capture. This is a target matrix, not a completed dataset count. Context siblings share one physical-recipe parent group: 18 recipe groups in that plan. Lighting derivatives inherit the same group. Neither 162 planned videos nor thousands of frames are 162 independent motion trials.

The selected batch uses the same balanced nine-cell design for each object, for 18 target captures: each context appears with each condition, and motion profiles rotate across those pairs. Each profile therefore occurs once per condition and once per context within each object. This avoids assigning one environment exclusively to one condition. It is **pairwise coverage, not the full 27-cell three-factor design per object**; three-way interactions remain confounded. Actual accepted coverage is reported separately from this selection target.

| Context | A | B | C |
| --- | --- | --- | --- |
| Workbench | Compact | Wide arc | Pause/reverse |
| Desk | Wide arc | Pause/reverse | Compact |
| Shelf backdrop | Pause/reverse | Compact | Wide arc |

The box provides a controlled reference against earlier qualification. The [failure analysis](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/468fb568d8323c333e109f34ea42210f92d84012/docs/OMY_FAILURE_ANALYSIS.md) found particular weaknesses involving cylinders and low/full visibility on development and validation data. That motivates the cylinder as the second object. This is a focused coverage design, not a representative sample of all object types. Object symmetry remains part of the evaluation contract; adding cylinders is not a reason to change the metric after observing failures.

The new audit reports planned, attempted, and accepted counts for individual factors and factor pairs, and preserves rejected attempts with their failure reasons. Failed wide motions must not silently disappear into an apparently balanced accepted cohort. Repeated attempts are deduplicated for coverage. Identical quantized state traces are flagged; absence of an exact match does not establish absence of near-duplicates.

Balanced capture counts do not imply balanced training exposure. B sequences last longer than A or C; their visibility distributions also differ. The gallery reports selected frame counts and visibility-bin shares averaged with equal weight per sequence. A downstream trainer should explicitly choose sequence/condition sampling weights, while evaluation should report macro-averaged results. Otherwise the longest clips can dominate even a balanced capture design. No training sampler or tracker accuracy result is changed by this generator update.

For future dataset splitting, keep context variants, lighting variants, repeats of the same physical recipe, and retries together. Current output is explicitly development/train data. Existing published pilot/expansion deliveries and their splits are not rewritten.

Parent IDs alone are insufficient to establish independence: B and C may reuse similar full controller paths despite separate captures. The audit therefore also supplies a conservative family index grouped by robot, object, and motion profile across conditions and repeats, plus an explicit deduplicated sample list. Use broader family/context holdouts for subsequent evaluation; the current parent grouping primarily protects against context/lighting sibling leakage.

The audit and cohort index also retain each capture-configuration hash and check it against the accepted sample's provenance. Parent groups deliberately remain conservative across a workspace correction; they do not certify identical physical settings. When combining runs, the last accepted attempt for a logical episode becomes the selected cohort sample, while earlier attempts remain in the evidence ledger. Inspect configuration hashes and actual starting poses when comparing different qualifications.

## How lighting fits

The original accepted cohort uses one reference camera per robot. The subsequent [camera viewpoint extension](CAMERAS.md) adds explicit fixed-view planning, camera-relative occlusion paths, and requested-versus-recorded extrinsic checks. Its qualification results must be counted separately from this release.

Lighting remains a separate axis: baseline, weak diffuse, and directional side lighting. A recorded-state replay changes illumination while preserving measured robot/object poses and camera geometry. This is useful for separating appearance sensitivity from motion sensitivity. It does not create another physical motion trial, and lighting derivatives require their own image/geometry checks and training-acceptance decision.

The prior [OMY lighting evidence](README.md#lighting-change-appearance-while-holding-the-physical-state-fixed) and [Franka gallery](franka-20261202/README.md) remain available. A plan listing three lighting variants does not mean all three have been rendered for each new context. Actual generated counts belong in the accompanying coverage/media report.

## What would demonstrate less biased model behavior?

The current change improves the generator's controllable coverage and its accounting. It does not provide a new trained-model accuracy claim. The repository's [expansion evaluation](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/468fb568d8323c333e109f34ea42210f92d84012/docs/OMY_EXPANSION_EVAL_RESULTS.md) shows why lower one-step training loss is insufficient: rollout behavior can still worsen. Its [robot-state controls](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/blob/468fb568d8323c333e109f34ea42210f92d84012/docs/OMY_ROBOT_TRAINING_CONTROLS_RESULTS.md) also motivate testing whether models actually use valid robot information rather than correlated scene cues.

A subsequent evaluation should hold out whole physical-recipe groups and contexts, use matched initialization, and macro-average per sequence and per A/B/C condition. Report low/full-visibility and reappearance intervals separately, retain geometry-only/visual-only baselines, and use controls for wrong or shuffled robot observations. Compare across several training seeds. Do not select generator settings using the existing held-out test set.

Remaining coverage gaps include unseen rooms, camera viewpoints, mounting arrangements, object placements and materials, independently varied speed/height/range, realistic sensor noise, moving clutter, full-occlusion durations, contact perturbations, and shelf interactions. The three motion profiles bundle several factors, so they cannot isolate the causal effect of speed versus direction. Cross-robot transfer and real-world accuracy also remain separate experiments.

## Reproducing and inspecting the change

Configuration: [OMY design](../../configs/generation/omy_diversity.json), [balanced 18-capture selection](../../configs/generation/omy_diversity_selection.json), [Franka design](../../configs/generation/franka_diversity.json). Implementation: [recipes and contexts](../../src/data_generation/diversity.py), [plan builder](../../src/data_generation/plan.py), [coverage audit](../../scripts/audit_generation_diversity.py). V1 plans retain their original episode IDs and default controller paths. Both adapters accept a v2 design; GPU acceptance must be established per robot, object, and recipe.

```bash
python3 scripts/run_generation.py --plan configs/generation/omy_diversity.json --mode plan
OMNI_KIT_ACCEPT_EULA=YES python3 scripts/run_generation.py \
  --plan configs/generation/omy_diversity.json --mode capture \
  --capture-config configs/generation/omy_diversity_capture.json \
  --episode-file configs/generation/omy_diversity_selection.json \
  --output outputs/my_fresh_diversity_run
python scripts/audit_generation_diversity.py outputs/my_fresh_diversity_run \
  --output outputs/my_fresh_diversity_audit
python scripts/deliver_generation_cohort.py outputs/my_fresh_diversity_run \
  --output outputs/my_fresh_diversity_dataset
```

Use the configured Isaac environment for simulation and a Python environment with NumPy for the audit. Outputs must be fresh directories. Every accepted v2 sample must pass capture, behavior, FK, control-point Jacobian, geometry, packaging, technical, scenario, video, overlay, and delivery stages. An attractive video, a completed capture, or a passing unit test alone is not acceptance.

Use `--episode ID` instead of `--episode-file` for a single capture. The saved selection balances all factor pairs within each object, while the full plan still contains 54 context/motion combinations. Whether the selected cells have actually passed is reported separately in the measured results.

The final delivery step is required for collection use: per-attempt staging packages historically use the generic sequence ID `sample`. The [cohort delivery tool](../../scripts/deliver_generation_cohort.py) deduplicates accepted attempts and assigns each delivered manifest its unique episode ID. It verifies byte-identical observations, labels, models, and original acceptance reports, then repeats the read-only delivery checks (all-frame FK/calibration, video decoding, and reader isolation). Only the manifest's sequence ID changes. `cohort.json`, `splits.json`, and per-file checksums record the handoff; all new samples remain development/train data. Do not concatenate the original staging manifests into a dataset with duplicate IDs.
