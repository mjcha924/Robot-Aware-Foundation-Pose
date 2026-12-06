# Collision-qualified expansion and reserved-family evaluation

This batch follows the [December 5 checkpoint](../completion-20261205/README.md). Capture and qualification are in progress; planned samples and failed attempts are not accepted data. Final counts, matched lighting media and reserved evaluation results will be added after their checks finish.

## What the pipeline changes accomplish

The common runner now supports both development/training captures and a prospectively reserved validation family. Native OMY and Franka adapters still provide their own assets, kinematics, controller settings and gripper conventions. A shared format is reusable across those robots; a new robot still requires its own qualified adapter and physical trials.

Every new trial requests enabled articulation self-collision and records robot/robot contacts across physics substeps. Acceptance requires the existing motion, grasp/release, FK, calibrated camera, geometry, visibility, timing, schema and delivery checks, plus the new self-contact gate. The scope is authored simulator collision geometry and recorded frames, including asset-declared joint-pair exclusions. Older captures retain their original qualification; this batch does not retroactively certify them under the stronger policy.

The failed trials exposed concrete controller problems. Closing an empty Franka gripper during A caused fingertip contact. Fully opening it removed too much occlusion. The qualified development sweeps instead retain a small gap. OMY's diagonal descent knocked the changed-placement box aside before closure; aligning above the target before lowering produced a successful physical grasp, transport and supported release. [OMY before/after evidence](evidence/omy_staged_descent.json).

Pending capture settings can now be revised with an explicit reason and an input-hash journal. The queue rejects changes to accepted capture recipes, the selected episode ordering, or the frozen protocol and plans. This supports diagnosed retries without silently replacing accepted data or redefining validation membership. Qualifying the requested physical condition is separate from observing model performance; no reserved tracking results were used to tune these capture settings.

![OMY rejected and qualified grasp approaches](media/omy_approach_comparison.png)

The two rows are separate physical executions with the same placement and camera. The failed approach displaced the object before closure; the staged approach retained it through transport. [Recorded image sources and hashes](evidence/omy_approach_media_sources.json).

## Why these scenarios and contexts

The selected trials address specific gaps: Franka compact A at reference and middle views; wide-arc B at an oblique view; changed-placement B/C repetitions; OMY box wide-arc release; and OMY cylinder compact transport. Explicit placement offsets change the physical scene rather than merely changing the seed. The desk context is held fixed for this batch so camera, placement and motion differences are interpretable. Broader workbench and shelf-backdrop coverage remains in the earlier dataset; this batch does not add actual shelf manipulation.

The reserved Franka/box/pause_reverse family covers all three conditions. All its repeats, views and lighting derivatives stay in validation. It is disjoint from the supplied generation-training families, and the chosen refiners were trained on the older OMY collection. Unknown upstream pretraining overlap is not certified. Three reserved physical trials provide a limited comparison, not a universal-generalization claim.

Each accepted physical parent must receive weak diffuse and side-light variants through recorded-state replay. The camera, pose sequence, timestamps and physical episode remain fixed. Separate geometry, exposure, temporal-brightness and delivery checks decide whether the changed RGB observations can be delivered. These are correlated views of one physical execution, not additional independent trials.

## Evaluation protocol

FoundationPose and three frozen geometry-refiner checkpoints use static tracking, two refinement iterations and oracle first-frame pose initialization. Tracking means exclude frame 0. Failure means mean surface error above 10 mm or final-frame surface error above 50 mm. The report will retain raw rotation and ADD-S as supplementary metrics, each seed, failure cases and paired lighting differences. No model refitting or training on this validation family is permitted. Oracle initialization does not test registration.

The separate tracker checkout had advanced after the protocol was recorded. An isolated checkout at `0c5425214d088d2a07238095f7291b2a8892bdcb` restores all 82 frozen source/model/calibration inputs. Two supplementary upstream YAML configuration hashes are [recorded separately](../../../configs/generation/completion_evaluation_inputs_20261206.json); the loaded predictor's semantic configuration was checked against the previous evaluation before reserved inference. The current tracker project is unchanged.

## Storage and reproducibility

Only local archive copies whose size and SHA-256 matched published GitHub release assets were reclaimed. [Recovery ledger](evidence/recoverable_archives.json) identifies every download needed to restore them. Canonical datasets, original captures, models and failure evidence remain intact.

Live capture progress is in `outputs/generation_completion_20261205/progress.json`. The continuation job records delivery, lighting and evaluation progress in `outputs/generation_completion_followthrough_20261206/progress.json`. A physical-queue completion marker does not imply the later stages have finished.

Actual shelf interaction, arbitrary robot arms and objects, broader material variation, dynamic illumination, hardware safety and real-world transfer remain outside this qualification batch.
