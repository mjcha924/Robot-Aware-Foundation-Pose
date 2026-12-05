# Qualification, coverage and evaluation checkpoint — December 5

The pipeline is **not yet qualified as complete**. This checkpoint adds stronger physical acceptance, a prospective validation allocation, and measured tracking analysis. New planned captures are not included in the accepted dataset totals.

## Capture update — 21:48 KST

Memory became available again and attempt 02 ran, stopping at **17:12 KST** on the technical visibility gate. The self-collision correction worked in this trial: all 922 recorded frames passed, with zero reported self-contact events. Behavior, FK, control Jacobian and exported geometry also passed. However, the selected A sweep left **66.2–100%** of the target visible, with **zero** frames meeting the required occlusion criterion. [Full rejection evidence](evidence/franka_a_attempt02_rejection.json). The queue was stopped by qualification, not continuously waiting for memory.

For attempt 03, A now uses a configurable **0.005 m per-finger opening** (nominal 0.010 m gap), between the rejected fully closed and fully open commands. The adapter records the explicit CLI argument; capture diagnostics record the commanded target. Native joint bounds are validated before simulation. Collision, visibility and all other thresholds remain unchanged. This spacing is a candidate requiring physical qualification, not a claimed successful fix. Both failed attempts remain intact and accepted new captures remain **0/10**.

The queue is restarted to wait for 7,000 MiB free GPU memory. After this change, **213 CPU tests passed with 9 environment skips**, and **70/70 Isaac Python generation tests passed**. [CPU log](evidence/attempt03_software_tests.log) · [Isaac log](evidence/attempt03_isaac_tests.log).

## Capture update — 16:22 KST

GPU memory briefly became available and the first Franka A capture completed, but the self-collision gate rejected it. The empty gripper was commanded closed during the non-contact sweep. The recorded failures are exclusively right-finger/left-finger contact: 3,375 events across 844 approach/sweep frames, with maximum impulse 0.0009889 N·s. [Rejection evidence and source hashes](evidence/franka_a_attempt01_rejection.json).

The controller now keeps both fingers at the native 0.04 m open target during A and records that command in its diagnostics. B/C gripper control and every acceptance threshold remain unchanged. This is a controller correction awaiting a new physical trial, not an accepted fix. The queue resumes with a fresh attempt when at least 7,000 MiB GPU memory is free; the original failed attempt remains intact. Accepted new captures remain **0/10**. The observed rejection confirms that robot/robot contact reporting is active, but does not qualify the corrected scene.

After the correction, the CPU suite again passed 212 tests with 9 environment skips, and all 69 Isaac Python generation tests passed. [CPU retry log](evidence/retry_software_tests.log) · [Isaac retry log](evidence/retry_isaac_tests.log).

## What changed

| Target | Change | Evidence / remaining work |
| --- | --- | --- |
| Physical correctness | Native OMY and Franka captures can enable articulation self-collision, record robot/robot contacts at physics substeps, and reject force-bearing contact or excessive penetration | Software tests pass; actual new simulator captures and a contact-report positive control remain pending |
| Franka A/B/C coverage | Ten explicitly selected trials include missing compact A views, a fresh wide-arc B trial, and changed-placement B/C repetitions | Queued; zero new accepted captures at this checkpoint |
| More varied observations | Changed placements, reference/middle/right camera views, compact/wide/pause-reverse profiles | Accepted physical results must demonstrate the intended changes; recipes alone are not data |
| Lighting completeness | Every accepted new parent is required to receive weak diffuse and side variants | Existing 34-parent collection has all three lights; the new batch still needs capture and replay |
| Evaluation separation | Reserve Franka/box/pause_reverse across A/B/C and all related views/lighting | Protocol fixed before capture; reject training overlap in either direction, including later training batches |
| Tracking evidence | Analyze existing static-policy runs with file, frame-identity, checkpoint and source checks | Development stress test; the prospective reserved-family evaluation is a separate pending stage |
| Reproducible execution | Resource-aware, single-instance queue checks the frozen selection and stops on failure | Background service records live progress; planned and accepted counts remain separate |

Both native assets previously had self-collision disabled. The new gate does not retroactively certify those old captures. Its scope is authored collision shapes and recorded frames; joint-disabled pairs remain explicit, startup updates are excluded, and it does not establish hardware safety. Failures must be diagnosed and retained, without relaxing acceptance thresholds.

## Why these trials

The [prospective plan](../COMPLETION_PLAN.md) and [frozen protocol](../../../configs/generation/completion_protocol_20261205.json) select seven development trials and three reserved validation trials. Franka compact A fills an actual gap in the latest collection. Wide-arc B tests larger movement extent; the duration policy can remove only surplus approach footage while preserving the manipulation and recovery. Changed-placement repetitions use an explicit +20 mm X / −15 mm Y offset, so a new seed alone cannot masquerade as physical variation.

The reserved Franka pause/reverse family exercises temporal changes across occlusion, carry, and release. It is absent from the supplied generation-training collection. All derivatives stay in validation. Three physical trials remain a small validation sample, and unknown upstream pretraining overlap is not certified.

The camera variants change projected overlap and visible object surfaces. Lighting replay then changes appearance at matched physical states, which permits paired comparisons. Desk, workbench and shelf-backdrop contexts vary appearance and nearby surfaces; a shelf backdrop is not a shelf-manipulation task. [Scenario rationale](../DIVERSITY.md), [camera design](../CAMERAS.md), and [lighting policy](../LIGHTING.md) describe the broader scope.

## Current accepted dataset

The released collection remains **34 physical parents / 15,429 selected physical timestamps**, with **68 lighting derivatives**: **102 sequence variants / 46,287 observation frame views**. Repeated lighting views do not count as new independent executions. [Matched-state images and videos](../lighting-20261204/README.md) · [download and checksums](../lighting-20261204/DATA.md).

## Measured tracking behavior

The [full tables and per-run evidence](tracking/README.md) cover **408/408 static-policy model-sequence runs**: FoundationPose and three frozen trained-model seeds on all 102 existing variants. [Download raw tracking outputs and checksums](DATA.md). This is a **development stress test**, with the true first-frame pose supplied and frame 0 excluded from tracking means. It is not the reserved validation result and does not test registration.

![Clip-macro tracking error](media/tracking_errors.png)

For OMY, the trained models average **8.07 mm** surface error at baseline, **15.26 mm** under weak diffuse lighting, and **19.60 mm** under side lighting. Failed model-sequence runs increase from **13/93** to **19/93** for both lighting variants. FoundationPose changes from **13.13 mm** to **14.35 / 14.75 mm**, with **4/31** failures at each light. The trained models' baseline advantage therefore does not carry over to both lighting settings.

![Lighting effect for each physical parent](media/paired_lighting.png)

A few severe failures dominate the means. Overhead cylinder transport is especially difficult: seed 42 reaches **849.59 mm mean / 3,762.62 mm final** surface error under side lighting. Seed sensitivity is substantial: side-light changes average **+24.67, +7.05 and +2.87 mm** for seeds 42, 43 and 44. The dots average the three seeds per physical parent, while the full report retains each seed and each failure. These are tracker estimates diverging from the recorded object pose, not physical displacements of the object.

The three Franka physical parents show **2.34 → 2.58 / 2.55 mm** for FoundationPose and **0.95 → 1.28 / 1.24 mm** for the trained models. No run meets the defined failure threshold there, but these are only three box trials covering B/C; they do not establish A robustness or general robot-arm transfer. The prospective reserved A/B/C family is still needed.

This evidence supports keeping difficult camera/lighting combinations in the dataset. It does not justify removing failed tracker cases, claiming the dataset is unbiased, or claiming the model improved. Further development-data growth should prioritize overhead cylinder transport and lighting-sensitive release, while keeping reserved families untouched.

The audit verified frame identities/order, source data hashes, model hashes, and 82 frozen source/input files. **390 runs** used source commit `0c5425214d088d2a07238095f7291b2a8892bdcb`; **18 runs** used `65e141d3c497aec2c80e0e6507374fbdcc3e9a97`. Their entire repository diff only adds the offline `analyze_newdata.py` script; runtime equivalence is recorded explicitly in [results.json](tracking/results.json). This evidence is consumed read-only from the independent evaluation checkout.

## Execution checkpoint

The active unit is `codex-completion-captures-20261205.service`. It waits for at least 7,000 MiB free GPU memory and stops before a trial if disk space falls below 5 GiB. Other training and evaluation jobs remain running. The queue handles physical captures only; completion of that queue does not imply lighting, evaluation, or publication is complete.

Live local state:

```bash
cat outputs/generation_completion_20261205/progress.json
systemctl --user status codex-completion-captures-20261205.service
journalctl --user -u codex-completion-captures-20261205.service -n 30
```

When the service is no longer running, the same queue can resume accepted attempts and retain failures:

```bash
OMNI_KIT_ACCEPT_EULA=YES /home/a09/miniforge3/envs/rafp/bin/python \
  scripts/queue_generation_completion.py \
  --jobs configs/generation/completion_jobs_20261205.json \
  --protocol configs/generation/completion_protocol_20261205.json \
  --output outputs/generation_completion_20261205
```

Changed queue inputs require a fresh output directory. A failed acceptance gate requires diagnosis before retrying. Original attempt directories and logs are retained.

## Validation and next checkpoint

CPU suite: **221 tests, 212 passed and 9 skipped** (eight USD-dependent checks and one GPU-dependent check). Isaac Python generation suite: **69/69 passed**. These are software checks, not a claim that the new collision-enabled scenes have run. [CPU log](evidence/software_tests.log) · [Isaac log](evidence/isaac_tests.log).

Remaining steps are actual collision-enabled qualification (including contact-report verification), accepted physical delivery, two qualified lighting derivatives per accepted parent, the frozen reserved-family tracking runs, and checksummed data/media publication. Keep failures and uncovered cells visible. Additional robot adapters, realistic shelf interaction, broader materials and real-world transfer remain outside this batch.
