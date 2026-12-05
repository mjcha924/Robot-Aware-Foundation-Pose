# Prospective qualification and evaluation — December 5, 2026

This batch addresses the remaining coverage, collision and evaluation gaps after the [lighting release](lighting-20261204/README.md). It is a plan recorded before new captures or reserved-family tracker results. Planned samples are not accepted data.

## Physical trials

The [frozen protocol](../../configs/generation/completion_protocol_20261205.json) selects ten physical trials. Every accepted trial must subsequently receive weak diffuse and side-light variants with the existing lighting gates.

| Allocation | Trials | Reason |
| --- | ---: | --- |
| Franka development | 5 | Add missing compact occlusion at reference/middle views; retry wide-arc transport with an explicit duration rule; add compact transport/release repetitions at a changed placement |
| OMY development | 2 | Box wide-arc release and cylinder compact transport with a 20 mm X / −15 mm Y placement offset, using additional camera views |
| Franka reserved validation | 3 | All A/B/C conditions for the pause/reverse family, which is absent from the supplied generation-training collection |

The reserved family and every related condition, repeat, context, camera or lighting derivative must stay outside training. The runner now supports the explicit `evaluation/validation` role pair in addition to `development/train`; historical manifests and splits are unchanged. A family-reservation check rejects overlap with the supplied training collection. This is not proof of separation from unknown upstream pretraining data.

Both native adapters support explicit per-repetition XY offsets. Changing the random seed alone does not establish physical variation. Actual trajectories and selected intervals will be measured after capture.

## Stronger physical qualification

New capture configurations request enabled articulation self-collision. The capture records the articulation flags, collision shapes, existing joint-pair exclusions and physics-substep robot/robot contact events for every recorded frame. Explicit filtered-pair exceptions require a separate reviewed contract and fail this configuration.

An additional acceptance stage rejects missing coverage, nonfinite records, penetration above 1 mm, or force-bearing self-contact above 1e-6 N·s. Zero-impulse speculative contacts alone are not force-bearing collisions. This is qualification of the authored simulator collision geometry during recorded frames; joint-disabled pairs and pre-recording startup updates are outside the contract. It does not retroactively certify older captures or establish hardware safety.

The optional 900-frame duration policy can shorten only approach footage in B, preserving at least 30 approach frames before descent and the entire remaining task/recovery interval. It cannot trim carry, release or retreat to make a sample pass. Original physical captures and interval-selection evidence are retained. All existing physical, geometry, visibility and duration thresholds remain unchanged.

## Evaluation

An independent run in the `rafp-frame-gate` checkout already evaluates all 102 released variants across four model instances and six policies. Its `OMY_NEWDATA_EVAL_PLAN.md` defines a development stress test with oracle-first-frame initialization. Some bias tables were fitted on the baseline OMY observations; those policy results are in-sample for those tables. This batch will not relabel that stress test as held-out evaluation or modify its running jobs.

The prospective reserved-family comparison fixes FoundationPose and three existing geometry-refiner checkpoints (seeds 42/43/44), static tracking policy, two refinement iterations and oracle-first-frame initialization. The protocol records source/checkpoint hashes before capture. No refitting or training on reserved data is permitted. Report clip-macro surface error, rotation, supplementary ADD-S, failure clips and matched-parent lighting effects; oracle initialization does not test registration. Missing evaluations and rejected physical trials remain visible in the report.

## Execution and scope

Capture selections and configurations are committed under `configs/generation/*completion*20261205*` and `franka_reserved_20261205*`. Generation waits for sufficient free GPU memory; other users' training/evaluation jobs remain running. Only local archive copies whose local SHA-256 matched their verified published GitHub assets were reclaimed for disk space; canonical samples and original captures remain available.

Completion requires accepted physical trials, qualified lighting variants, portable delivery, checksummed media/data publication and the reserved evaluation report. Failures must be diagnosed and retained, not silently omitted or passed by weakening the gates. This batch expands placements and motion/camera coverage; actual in-shelf interaction, arbitrary robots/materials and real-world transfer remain separate work.
