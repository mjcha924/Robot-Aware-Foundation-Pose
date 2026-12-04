# Lighting delivery checkpoint — December 4, 2026

The requested lighting expansion is complete and published on branch `feat/data-generation-pipeline-v1` using account **mjcha924**.

[Results, images and videos](lighting-20261204/README.md) · [Data and publication receipt](lighting-20261204/DATA.md) · [Reusable pipeline and commands](LIGHTING.md).

## Delivered scope

- All **34 accepted physical sequences / 15,429 physical-frame timestamps** in the recent diversity, camera and growth collection have baseline, weak diffuse and side illumination.
- Added **68 accepted lighting derivatives / 30,858 rendered frame views**, yielding **102 sequence variants / 46,287 observation frame views**. This adds zero physical executions. Parent and conservative motion-family grouping remain intact; all samples retain development/train roles.
- Coverage includes 31 OMY and 3 Franka parents, box/cylinder geometry, all three conditions across OMY, three motion recipes, three contexts and five fixed-camera profiles. These factors are unevenly represented; full factorial physical coverage is not claimed.
- Media include **34 matched-state grids, 8 comparison videos, 8 GIF previews**, coverage/quality figures, measured factor counts and the rationale for scenario choices.
- All **21 archives** were streamed back against their file manifests; all **45 uploaded assets** matched local sizes and SHA-256 digests before publication.

## Validation and recovery

The final software suite ran 206 tests: 198 passed and 8 USD-dependent cases skipped in that environment. All 54 simulator-environment generation tests passed, including the USD cases. The 23 lighting/release tests passed. Portable-reader checks passed for OMY box, OMY cylinder and Franka box with original captures unavailable and privileged/outside reads blocked. Every derivative passed its own schema, image/geometry, temporal, FK and delivery audits.

All 408 gallery image panels equal their source PNG pixels, and all eight comparison videos retain parent frame counts and 30 fps timing. The exported millimetre depth images and masks match the parents exactly. The separate floating-point replay reports are retained in the evidence archives.

One renderer attempt stopped with GPU device loss before recording frames. Resume verified the same implementation, parents and completed file seals, retained the failed attempt/log, and successfully rerendered the affected variant into `attempt_02`. The recovered variant passed unchanged gates. [Recovery evidence](lighting-20261204/evidence/recovery_events.json).

## Reproduction and continuation

Artifact commit: `a3f5980e973f6d9db53d0398dc2a6345b90c11ed`.
Release: `data-generation-lighting-20261204`.
The [combined index](lighting-20261204/collection_index.json) is the portable consumer entry point; its paths resolve from the common extraction root. The baseline entries refer to their three original physical-data releases.

Local accepted output: `outputs/generation_lighting_cohort_20261204/dataset`.
Local release files: `outputs/generation_lighting_release_20261204`.
Generation, qualification, gallery building, archive verification and publication are complete; no generation or upload worker needs to continue for this release. Use fresh output directories for further work, preserving this published snapshot.

Next expansion should select unexecuted physical camera/motion/context combinations, qualify the new physical captures, and then run both lighting recipes over an explicit accepted collection index. The earlier 31-second Franka wide-arc clip remains rejected under the unchanged 30-second cap. Lighting cannot make that physical sample acceptable.

Open research scope includes broader robot/object/material coverage, additional or dynamic lighting, grouped held-out evaluation and tracking/real-world transfer measurements. The current completion claim is limited to the declared lighting grid; it does not establish universal robot support or unbiased tracking.
