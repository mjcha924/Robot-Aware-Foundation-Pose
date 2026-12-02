# Shared data-generation pipeline: implementation checkpoint

**Historical December 1 checkpoint.** [December 2 integration and accepted Franka box POC](franka-20261202/README.md) supersede the Franka integration status below.

2026-12-01. Branch: `feat/data-generation-pipeline-v1`.

This is an implementation checkpoint, **not a completed multi-robot POC**.
GPU access was restored after the session permission change. New OMY capture,
recorded-state replay and Franka actuation/FK qualification now run on the RTX
5080. Existing delivered datasets remain unchanged. The branch is based on
upstream `e6b4649`. Measured GPU results and artifact paths are in
[GPU_QUALIFICATION.md](GPU_QUALIFICATION.md); published data and media are indexed
in [README.md](README.md) and [DATA.md](DATA.md).

## Implemented

- `scripts/run_generation.py`: deterministic plan, environment preflight and a
  shared serial OMY runner for partial occlusion, grasp/transport, release/retreat.
  Physical behavior is checked before expensive geometry replay. Capture, FK,
  geometry, packaging, technical/scenario checks, videos and delivery audit must
  succeed before the attempt status can become accepted. Failed artifacts and
  logs remain. Fresh output directories prevent overwriting existing attempts.
  Synchronized capture checks image time against the physics clock; all three
  box scenarios now pass the full runner. See the GPU report for the rejected
  earlier captures and the stale-depth correction.
- `src/data_generation/adapters.py`: isolates OMY capture arguments and clip
  selection from the shared runner. The validated release safeguards remain.
  Franka declares its joint/link contract but deliberately refuses dynamic
  capture until the controller and physical scenarios are integrated/qualified.
- `scripts/robot_kinematics.py`: typed revolute, prismatic and fixed joints,
  arbitrary unit axes (including the opposite Panda finger axes), explicit base,
  finite/rigid-state checks and graph checks. Both coupled finger states must be
  measured. World attachment joints are excluded; the measured base is supplied.
- `scripts/read_tracking_sample.py` and `robot_surface.py`: common reader and
  surface transforms, accepting either `robot_tracking` or legacy `omy_tracking`
  metadata. Capture frequency comes from metadata. Previous surface positions
  use the preceding base pose. Old OMY imports remain compatibility wrappers;
  both finalizers include all required modules in portable readers.
- `src/data_generation/lighting.py`: explicit, episode-constant USD light
  overrides, prevalidated light paths and configuration hash. Baseline preserves
  authored lights. Weak diffuse and side lighting are exploratory presets; their
  mid-episode renders were inspected, but full temporal appearance qualification
  is still pending.
- `scripts/replay_generation.py`: separate lighting re-render command using
  recorded transforms with physics disabled. It preserves parent/split identity,
  does not increment physical episode count, checks depth/mask agreement and
  records brightness clipping. It produces **raw, unaccepted derivatives**;
  appearance review, portable derivative packaging and feature-cache regeneration
  are still required. Its transform placement is tested with in-memory USD and its
  RTX path has passed baseline and two lighting replay checks on one OMY parent.
- `scripts/inspect_franka_asset.py`: offline Panda URDF inspection with source and
  referenced mesh hashes, joint types/limits/coupling and numerical aperture check.
  This is not USD, collision or dynamics qualification. Separately,
  `qualify_franka_dynamics.py` exercises the cached USD in Isaac and checks
  measured-state FK, authored limits and actual finger excursion.
- `qualify_franka_tasks.py`: native task-space/finger drive control with shared
  clock synchronization and configurable finger contact identities. The box
  pick/place trial passed physical grasp/transport and supported release gates.
  Generic body-local mesh export now covers all 11 Panda links; the geometry
  auditor accepts typed mixed-joint FK. This remains separate from the complete
  dataset runner and tracker acceptance.

## Qualification plans

`configs/generation/omy_qualification.json` and
`configs/generation/franka_panda_qualification.json` each contain:

- 3 objects × 3 task conditions × 2 physical executions = **18 independent episodes**.
- Baseline + 2 planned state-replay lighting variants = **54 videos if all pass**.
- Development role and train split only. These pilots must not become the final
  held-out test set. The runner rejects other role/split values for now.
- Physics and appearance seeds are separate. Altering a lighting preset preserves
  physical parent identity. A fresh attempt of the same parent is not another
  independent episode. There is no automatic retry/threshold-relaxation policy.

Only baseline physical captures are launched by `run_generation.py`. The other
variants remain planned until explicitly rendered and reviewed. Existing
`omy_tracking.accepted` remains the legacy cohort-selection field; new development
attempt acceptance is recorded in `status.json`, with its reports beside it.
This does not promote anything into an existing delivery or training set.

## Commands

Run from the repository root. Planning/preflight need only standard Python:

```bash
python3 scripts/run_generation.py \
  --plan configs/generation/omy_qualification.json --mode plan

python3 scripts/run_generation.py \
  --plan configs/generation/omy_qualification.json --mode preflight
```

On a GPU-capable host, with the existing configured assets/interpreter and the
host's Isaac license setup, qualify one source first:

```bash
python3 scripts/run_generation.py \
  --plan configs/generation/omy_qualification.json --mode capture \
  --episode omy_box_partial_occlusion_00 \
  --output outputs/generation_omy_qualification_new
```

The runner preserves the caller's license environment; it does not set acceptance
variables. It serializes its own GPU work with `outputs/generation_gpu.lock` and
never stops unrelated jobs. Verify GPU availability/resource use before launch.

After that physical parent passes, the simulator Python can render a derivative:

```bash
/home/a09/robotics/isaaclab-so101/examples/isaaclab/.venv/bin/python \
  scripts/replay_generation.py \
  --parent outputs/generation_omy_qualification_002/omy_box_partial_occlusion_00 \
  --variant-index 1 --output outputs/generation_omy_lighting_new
```

This command passed a 240-frame GPU replay check for each lighting preset. A
successful process exit is still not appearance acceptance or a portable training
delivery.

## Measured checks

- Repository suite in the FoundationPose environment: 149 tests, OK, 6 skipped.
  All 20 generation tests pass separately in the Isaac environment. The full suite in
  the Isaac environment exposes its missing FoundationPose-only `nvdiffrast`
  dependency; no application tests were weakened or dependencies mixed.
- Shared FK regression: 111 clips / 36,140 frames from the 45-clip pilot and the
  expansion's 66 train/validation clips. All passed the existing 1 mm / 0.1 degree
  FK limits. Legacy numerical parity and inference-file isolation passed at
  first/middle/last frames. **16 expansion test clips were skipped.**
- Franka static inspection: 11 joints, 9 measured DOFs; 7 revolute, 2 prismatic,
  2 fixed. Open finger joint origins are 0.08000000000000006 m apart. Referenced
  mesh files exist and were hashed. This is origin separation, not a measurement
  of collision-pad clearance.

Local reports (excluded from Git with the existing outputs policy):

- `outputs/generation_v1_regression_002/report.json`
- `outputs/generation_v1_franka_static_001/report.json`
- `outputs/generation_v1_franka_static_001/joint_inventory.json`

Reproduce regression into a fresh report path:

```bash
/home/a09/robotics/isaaclab-so101/examples/isaaclab/.venv/bin/python \
  scripts/audit_generation_regression.py \
  outputs/omy_pilot/dataset outputs/omy_expansion_delivery_20261130_001 \
  --output outputs/generation_v1_regression_003/report.json
```

The inspected local URDF is from the installed
`isaacsim.asset.importer.urdf-2.4.31+107.3.3.lx64.r.cp311` extension under
`~/.local/share/ov/data/exts/v2/`, at
`data/urdf/robots/franka_description/robots/panda_arm_hand.urdf`.
The inspection CLI requires explicit `--urdf`, `--package-root` and a fresh
`--output`. Hashes pin the inspected files; texture dependencies and asset usage
terms still need review before redistribution.

## Remaining work

1. Preserve serial capture/replay scheduling and the image/physics timestamp gates.
2. All three OMY box scenarios passed; extend qualification across objects and
   repetitions before bulk generation.
3. Baseline and two lighting replays passed geometry checks on one parent.
   Extend RGB/depth/mask, timing, shadow and saturation review across objects. Freeze appearance checks during the
   pilot and implement portable derivative packaging with parent split auditing.
4. The current Panda USD is cached; measured joints, actuation, physical box B/C,
   and the 853-frame FK projection audit pass. Extend qualification across assets
   and objects, and verify USD/URDF frame equivalence. Do not assume this older URDF bundle
   is equivalent to every current Franka USD variant.
5. Native Panda control and the box B/C physical trial now pass. Qualify noncontact
   occlusion and complete visibility, packaging and common-runner integration.
   Finger contact identities are generalized; remaining robot-specific packaging
   assumptions still need replacement.
6. Run accepted Franka episodes through the common reader and fixed tracker.
   Report generation validity separately from tracking accuracy. The second-robot
   POC is complete only after these dynamic and tracking checks pass.
