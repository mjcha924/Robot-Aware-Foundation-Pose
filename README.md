# Effector-Aware FoundationPose

Research workspace for adding robot end-effector context to
[FoundationPose](https://github.com/NVlabs/FoundationPose). The unchanged
pretrained pipeline is preserved as the control for evaluating method changes.

## Complete lighting grid — December 4, 2026

The recent diversity, camera, and growth cohorts now have **baseline, weak diffuse,
and side lighting for all 34 accepted physical sequences**. The release adds
**68 qualified lighting derivatives / 30,858 rendered frame views**. Together,
the collection contains **102 sequence variants / 46,287 observation frame views**;
the number of physical executions stays at 34.

**[Matched-state images, videos, coverage and analysis](docs/generation/lighting-20261204/README.md)** ·
[Download verified lighting data](docs/generation/lighting-20261204/DATA.md) ·
[Lighting design, acceptance and reproduction](docs/generation/LIGHTING.md) ·
[Physical growth and camera coverage](docs/generation/growth-20261204/README.md)

Every derivative preserves its parent's geometry, calibration, timestamps and
split grouping, with new RGB that passes image, temporal-brightness and delivery
checks. Completeness means this declared three-light grid; the wider physical
motion/camera matrix, held-out evaluation and arbitrary-robot support remain open.

## Synthetic data diversity — December 2–3, 2026

The new pipeline adds compact, wide-arc, and pause/reverse motion across workbench,
desk, and shelf-backdrop contexts. **18 OMY box/cylinder captures and one new
Franka trial pass all eleven stages**, delivering **8,436 selected frames**
with unique sequence IDs. Earlier OMY datasets and splits remain unchanged.

![OMY contexts and three physical conditions](docs/generation/diversity-20261202/media/contexts_conditions.png)

**[Overall pipeline analysis: scenarios, rationale, and limits](docs/generation/DIVERSITY.md)** ·
[Videos, lighting, measured motion and correctness evidence](docs/generation/diversity-20261202/README.md) ·
[Verified data downloads](docs/generation/diversity-20261202/DATA.md) ·
[Detailed changes](docs/generation/CHANGES.md)

The cohort broadens measured coverage and fixes controller/support failures exposed
by the new motions. Pairwise coverage is balanced; frame counts are not. This is
development/train data, with no new tracking-accuracy, unbiasedness, or universal
robot-support claim.

## Synthetic data pipeline updates — December 1–2, 2026

Both OMY and Franka now pass all three box conditions through the shared runner:
noncontact partial occlusion, physical grasp/transport, and supported
release/retreat. Franka's complete second-robot box POC adds 1,717 selected frames,
with physical, geometry, visibility, packaging, and delivery checks. Earlier OMY
deliveries remain unchanged.

![Same recorded OMY state under baseline, weak diffuse, and side lighting](docs/generation/media/lighting_comparison.png)

**[Franka: all three conditions, videos, and measured results](docs/generation/franka-20261202/README.md)** ·
[OMY and pipeline overview](docs/generation/README.md) ·
[Robot portability and limits](docs/generation/PORTABILITY.md) ·
[Data downloads](docs/generation/DATA.md)

The galleries include looping previews, full RGB/geometry videos, RGB-D/mask
examples, and correctness fixes. Support remains configuration-specific: the full
object/repetition matrix and tracking evaluation remain incomplete. Lighting
acceptance was still pending in this December 1–2 snapshot; the December 4 update
above qualifies the declared grid for the newer 34-sequence collection. This is reusable infrastructure with demonstrated OMY/Franka box
cases, not automatic support for arbitrary arms or grippers.

## FoundationPose baseline

The unchanged, pretrained model-based FoundationPose demo has passed on the
project machine's RTX 3070. It produced poses for all 737 frames of the mustard
bottle sequence. See [`docs/BASELINE.md`](docs/BASELINE.md) for the reproducible
run record and [`SETUP_STATUS.md`](SETUP_STATUS.md) for the current project
checkpoint.

The upstream FoundationPose source is pinned as a Git submodule under
`third_party/FoundationPose`. Downloaded assets and full generated captures are
kept outside Git; selected documentation media is tracked and qualification data
is distributed as GitHub release assets.

## Isaac Sim result

This is a project-generated OMY/green-tea-bottle frame rendered in Isaac Sim,
then processed by the unchanged pretrained FoundationPose estimator. It is not
an image from the upstream FoundationPose demo. The green box and colored axes
show the estimated 6-DoF bottle pose.

![FoundationPose tracking a bottle rendered in the project Isaac Sim scene](docs/assets/isaac_omy_foundationpose.png)

[Watch the short side-by-side Isaac RGB and FoundationPose overlay](docs/assets/isaac_omy_foundationpose_control.mp4).

The **192-frame corrected-calibration control** includes six completely hidden
bottle frames. Mean translation error rises from 0.94 mm with at least half
the reference visible area to 36.10 mm below that level, peaking at 101.66 mm.
The unchanged estimator completed all frames and remains the control.

**September 22 checkpoint:** robot-link geometry export and a GPU projection
audit now pass on all 192 frames and 11 links (minimum visible robot IoU
98.36%). The audit exposed a stale camera-pose cache after reset randomization;
new captures refresh the camera pose on every frame. This is a calibration
correction, not an effector-aware accuracy improvement. See
[`docs/ROBOT_GEOMETRY.md`](docs/ROBOT_GEOMETRY.md) for results and reproduction.
The [earlier dynamic control](docs/ISAAC_DYNAMIC_CONTROL.md) is retained with
its calibration caveat.

An opt-in **effector-aware registration filter** now screens the original 252
pose candidates using predicted robot occlusion, visible object shape, and
depth. It normally retains 64 candidates, with a full-search fallback for weak
evidence. Tracking is unchanged and the default remains unfiltered. See
[CANDIDATE_FILTERING.md](docs/CANDIDATE_FILTERING.md) for commands, matched
controls, and experimental limitations.
On the initial single-sequence registration test, effector-aware filtering
matched the full baseline's 30/45 successes at 0.68 s versus 2.33 s median
registration time. Geometry-only matched that success count and random selection
scored 31/45, so an accuracy benefit specific to robot awareness is not established.

## Repository layout

- `configs/`: experiment and runtime configuration
- `data/isaac_exports/`: local simulator exports (not committed)
- `docs/`: design notes and handoffs
- `experiments/`: experiment definitions and summaries
- `outputs/`: generated results (not committed)
- `scripts/`: setup, conversion, and evaluation entry points
- `src/foundationpose_adapter/`: integration with upstream FoundationPose
- `src/calibration/`: camera and robot-frame calibration
- `src/masks/`: segmentation-mask preparation
- `src/urdf_render/`: URDF-based geometry rendering
- `src/candidate_pruning/`: end-effector-aware pose candidate filtering
- `src/evaluation/`: metrics and evaluation support

Isaac Sim captures must follow the versioned
[`docs/ISAAC_EXPORT_CONTRACT.md`](docs/ISAAC_EXPORT_CONTRACT.md). Validate a
capture before inference with:

```bash
python3 scripts/validate_isaac_export.py data/isaac_exports/<sequence>
```

The OMY bottle capture and contract-to-FoundationPose entry points are now in
place. Their verification state and the resolved renderer compatibility issue
are recorded in
[`docs/ISAAC_INTEGRATION.md`](docs/ISAAC_INTEGRATION.md).

Evaluate a simulated run against its embedded ground truth with:

```bash
python3 scripts/evaluate_pose_results.py outputs/<run>/poses.jsonl
```

For a single consolidated record of completed work, Git checkpoints, blockers,
and prioritized next steps, see
[`docs/PROJECT_SUMMARY.md`](docs/PROJECT_SUMMARY.md).

The renderer crash diagnosis and recovery gates are documented in
[`docs/ISAAC_CRASH_RECOVERY.md`](docs/ISAAC_CRASH_RECOVERY.md).

After the host driver is restored to the 580 branch, the preferred isolated
OMY capture entry point is `scripts/run_omy_isaac_capture_docker.sh`.

The first passing ten-frame Isaac/OMY control and its pose errors are recorded
in [`docs/ISAAC_CONTROL.md`](docs/ISAAC_CONTROL.md).

For the exact reboot boundary and continuation commands, see
[`docs/RESUME_AFTER_REBOOT.md`](docs/RESUME_AFTER_REBOOT.md).

## Clone

```bash
git clone --recurse-submodules <repository-url>
cd effector-aware-foundationpose
```

For an existing clone, initialize the pinned dependency with:

```bash
git submodule update --init --recursive
```

After installing the upstream image, weights, demo data, and native extension
described in the baseline record, reproduce the unchanged demo with:

```bash
./scripts/run_foundationpose_baseline.sh
```

## Licensing and data

FoundationPose is governed by its own NVIDIA license in the submodule. In
particular, review its research/evaluation and redistribution restrictions
before use. Pretrained weights, demo data, and full simulator exports remain
outside Git. Curated documentation media is tracked; generated qualification
datasets are separate release downloads with their provenance and scope recorded.
