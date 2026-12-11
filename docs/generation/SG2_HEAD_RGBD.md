**Clip generation: PASS · Tracker-reader load: PASS · Right-hand FK: PASS** (2026-12-08, Isaac Sim 6.2 on RTX 5080; every check below was run, none is inferred)

# SG2 Rev.1 head-camera RGB-D clip and right-hand FK

This is the result of [SG2_HEAD_RGBD_PLAN.md](SG2_HEAD_RGBD_PLAN.md). The ROBOTIS AI Worker SG2 Rev.1 follower stands on a fixed base. Its left ZED Mini head camera records one box on the table while:

1. nothing moves;
2. only the head turns;
3. only the right hand passes in front of the box, without touching it;
4. the hand lifts away and the box is visible again.

A second, short diagnostic clip closes and opens the right gripper with the hand in view, because the main clip never moves the fingers.

The FK limits were fixed in [`configs/sg2/fk_acceptance.json`](../../configs/sg2/fk_acceptance.json) before any capture was inspected (commit e75ed67).

## Where the data is

| item | location |
|---|---|
| Archive (both clips, raw captures, exported meshes, URDF, imported USD, logs, licenses) | GitHub pre-release `data-generation-sg2-head-rgbd-20261208`, asset `sg2-head-rgbd.tar.gz` (321 MB) |
| Archive SHA-256 | `f60781d535ff07f993041531eeed9fa830a309b52b163851d7c5ffe555bf2f32` (also in the release `SHA256SUMS`) |
| Main clip (tracker input) | `outputs/sg2_asset_001/sample_main_001/` (manifest SHA-256 `7a9dabd0…3084`) |
| Finger diagnostic clip | `outputs/sg2_asset_001/sample_finger_001/` (manifest SHA-256 `8b96db26…47d7`) |
| Per-file hashes | `file_hashes.json` in each sample (1,589 entries for the main clip, all re-verified after extracting the archive) |

The archive follows the existing release convention: members keep their `outputs/...` paths, and tar hard links store the packaged frames only once.

```
gh release download data-generation-sg2-head-rgbd-20261208 -R mjcha924/Robot-Aware-Foundation-Pose -D release-downloads
(cd release-downloads && sha256sum -c SHA256SUMS)
tar -xzf release-downloads/sg2-head-rgbd.tar.gz -C .
```

## What the clip contains

The sample format is the existing one, extended through the manifest's `robot_tracking` block.

### Tracker inputs

- `rgb/`: 390 frames.
- `depth/`: uint16 millimetres, 0 = invalid.
- `cam_K.txt`.
- `masks/`: first frame only.
- `robot_observations.jsonl`: per frame, the measured positions and velocities of all 31 joints, `T_world_robot_base`, `T_world_camera`, a timestamp, and `source_frame`.
- `previous_robot_state.json`: the state one step before frame 0.
- `robot/joint_inventory.json`.
- `robot/<link>.obj`: the right arm and hand.
- `mesh/object.obj`: the box CAD.

### Clip properties

| property | value |
|---|---|
| Camera | Left ZED Mini optical frame (`zed_camera_left_optical_frame`), OpenCV axes (x right, y down, z forward). Matches the URDF to 8e-17 m and 1e-14°. |
| `K` | fx = fy = 400, cx = 320, cy = 240 at 640 × 480. These are the Isaac Sim render settings, **not** a measured ZED Mini calibration. |
| Depth | Distance along the optical axis (z), in millimetres. Near clip 0.1 m, the ZED Mini minimum. |
| `T_world_camera` | Optical frame → world, one per frame: `p_world = T_world_camera @ p_camera`. |
| Clock | 30 Hz camera, 120 Hz physics. Physics time is zero at frame 0, and image time equals physics time. |

### Segments

| segment | frames | what moves |
|---|---|---|
| static | 000000–000044 | nothing |
| head_only | 000045–000164 | head yaw only: the camera rotates 12.6° and translates 7.6 mm; the box does not move (0 m) |
| arm_only | 000165–000314 | right arm only; the hand crosses in front of the box (visible fraction down to 0.22) with no contact (0 contact events in the whole clip) |
| reappear | 000315–000389 | the hand rises 0.15 m and the box is fully visible again |

The base and the box are fixed (the box is kinematic). In the finger diagnostic clip, `gripper_r_joint1` goes from 0 to 0.90 rad and back to 0.001 rad, over frames 000030–000179.

### Evaluation-only data

These are never tracker input:

- `frames.jsonl`: object ground-truth pose, and the simulator poses of the 13 exported links.
- `validation/`: per-frame target and right-arm masks, contacts, segments, camera, articulation and capture records, plus every report below.

![RGB-D preview, one frame per segment](sg2-20261208/rgbd_preview_main.png)

## Check results

### Clip, reopened from disk

Script: `check_sg2_clip.py`. Every check passed.

- **Files:** frame counts match, image sizes and formats are correct, and the first-frame mask is present.
- **Clocks:** the worst cadence error is 1.9e-15 s.
- **Box fixed:** 0 m and 0°.
- **Head-only:** the camera moves, the box doesn't, and the camera stays still in the other segments (≤0.04 mm).
- **Reprojection and mask alignment:** on 347 unoccluded frames, the projected box hull against the mask has IoU ≥ 0.954 and the centroid is within 0.62 px.
- **Depth units:** the median depth inside the box mask lies within the box's camera-z range.

### Tracker-reader load

Every reader loaded both clips. The main clip was also loaded again from the extracted archive.

- **`scripts/read_tracking_sample.read_tracking_input`** (this repo): frames 0, 100 and 389.
- **`validate_isaac_export.validate_sequence`** (rafp-frame-gate): no errors.
- **`OmySequence`** (rafp-frame-gate):
  - loads 390 frames and 13 links;
  - builds (768, 11) robot point features;
  - its own FK matches the simulator link poses to within 0.0027 mm.

### Right-hand FK

FK input is the recorded measured joints only. The simulator's link poses are the independent reference. No joint was filled in or missing: all 31 moving joints were measured.

| check | limit | main clip | finger clip |
|---|---|---|---|
| Link pose (18 links: base → head chain + right arm/hand, incl. frame-only `end_effector_r_link`) | ≤ 1 mm, ≤ 0.1° | max 0.0029 mm, 0.019° | max 0.0018 mm, 0.0001° |
| Camera chain: FK(`head_link2`) × imported head → optical transform vs `T_world_camera` | ≤ 1 mm, ≤ 0.1° | 0.0098 mm, 0.019° | — |
| Mimic coupling: `gripper_r_joint2..4` vs `joint1` | — | ≤ 6e-5 rad | ≤ 1.2e-5 rad |
| Mask IoU, FK-replayed meshes vs segmentation of the same link set (frames ≥ 500 px) | ≥ 0.90 | min 0.9992 (241 frames) | min 0.9999 (180 frames) |
| Depth p95, rendered FK vs captured (eroded mask interior, ≥ 100 samples) | ≤ 3 mm | max 0.48 mm (250 frames) | max 0.48 mm (180 frames) |

The table includes both segment-separated FK checks:

- **Head-only** (camera chain only): max 0.0098 mm, 0.019°.
- **Arm-only** (arm FK): max 0.0020 mm, 0.019°.

Per-link tables: [main](sg2-20261208/link_errors_main.md), [finger](sg2-20261208/link_errors_finger.md). In the image below:

- **Rows 1–2:** median and worst FK surface-point overlays, head-only then arm-only.
- **Row 3:** FK replay silhouettes (cyan) against the simulator's arm mask (magenta) in the moving camera.

![FK overlays](sg2-20261208/fk_overlays_main.png)

## Failures and deviations found on the way

All of these are fixed in the delivered clip.

| where | symptom | cause, fix | reproduce |
|---|---|---|---|
| Capture, near clip (`capture_smoke_002`) | Every depth value 20–23 mm; RGB showed a black ring | The 0.02 m near plane sat inside the ZED lens housing. Now 0.1 m, the ZED Mini minimum depth. | set `NEAR_CLIP_M = .02` in `capture_sg2_head.py` |
| Capture, preroll (`capture_smoke_002`) | `Hand did not reach its start pose`. Arm joint 4 held at −0.38 rad against a −1.63 rad command | From the hanging pose, the hand was driven forward into the table front. The preroll now unfolds in joint space first (abduct, then fold elbow and wrist; `UNFOLD_WAYPOINTS`). A tree-FK dry run keeps the arm ≥ 84 mm above the tabletop past its edge. | Empty `UNFOLD_WAYPOINTS` |
| Rendering, `end_effector_{l,r}_link` | A 1 cm red cube between the fingertips | The official URDF has a debug `<box>` visual on these links, which the real robot does not. It is hidden from rendering only (no collision, no mass) and listed in `capture_provenance.json` → `render_only_changes`. It also has no exported mesh: `end_effector_r_link` is recorded as frame-only. | `capture_smoke_003` (kept) |
| Export, `--links` | `Exported 0 link meshes` | The results list shadowed the argument. Fixed; empty selections now fail. | — |

Kept limitations:

- `K` and the camera model are ideal: no distortion and no measured calibration.
- Depth is noiseless.
- The robot runs with gravity off and stiff position drives.
- Only the right arm and hand are exported as tracker geometry. The left arm never enters the view, and the head is the camera.

## Reproduce

Code: branch `feat/sg2-head-rgbd`.

- **Source assets:** `ai_worker` 05ccdf91b75beb63721a43eca0659f5ec512d2a2 and `realsense-ros` bafc21080c5c8e259dadbb309797949aee0dd950 (wrist D405 meshes only).
- **Xacro:** xacro 2.1.2, run offline (no ROS install).
- **Importer:** Isaac Sim 6.2.0.0 with `isaacsim.asset.importer.urdf` 3.11.12. Settings: `fix_base`, no merging, convex-hull collisions, no self-collision. The `Physics` variant is set to `physx`.
- **Hardware:** RTX 5080, driver 595.99.02.

```
ISAAC=<Isaac Sim 6.2 python>; PY=<python with numpy/scipy/trimesh/opencv>; A=outputs/sg2_asset_001
export OMNI_KIT_ACCEPT_EULA=YES
$PY scripts/sg2/build_sg2_urdf.py --ai-worker $A/ai_worker --realsense $A/realsense-ros --xacro-path <dir with xacro 2.1.2> --output $A/urdf
$ISAAC scripts/sg2/convert_sg2_asset.py --urdf $A/urdf/ffw_sg2_follower.urdf --output $A/convert_001
for mode in main finger; do
  $ISAAC scripts/sg2/capture_sg2_head.py --mode $mode --asset $A/convert_001/usd/ffw_sg2_follower/ffw_sg2_follower.usda \
      --asset-record $A/convert_001/asset_record.json --output $A/capture_${mode}_001
  $ISAAC scripts/export_robot_geometry.py --scene $A/capture_${mode}_001/capture_scene.usda \
      --inventory $A/capture_${mode}_001/joint_inventory.json --output $A/right_arm_geometry_${mode}_001 \
      --links $(python3 -c "import json;print(' '.join(json.load(open('$A/capture_${mode}_001/diagnostics.json'))['right_arm_hand_links']))") --skip-empty
  $PY scripts/sg2/package_sg2_clip.py $A/capture_${mode}_001 $A/sample_${mode}_001 --robot-geometry $A/right_arm_geometry_${mode}_001 \
      --model outputs/omy_target_model_001 --sequence-id sg2_head_rgbd_${mode}_001
  $PY scripts/sg2/fk_sg2.py $A/sample_${mode}_001 --raw $A/capture_${mode}_001
  $ISAAC scripts/sg2/replay_sg2_fk.py $A/sample_${mode}_001 --raw $A/capture_${mode}_001
  $PY scripts/sg2/preview_sg2_clip.py $A/sample_${mode}_001 --sheet docs/generation/sg2-20261208/rgbd_preview_${mode}.png
done
$PY scripts/sg2/check_sg2_clip.py $A/sample_main_001
```

The capture defaults are the delivered settings:

- base at (−0.35, −0.705), yaw 90°;
- box at (−0.22, −0.17), yaw 20°;
- lift −0.30 m, head pitch 0.50 rad, head yaw excursion −0.22 rad;
- sweep from +0.20 m to −0.10 m across the view ray, standoff 0.13 m;
- reappear rise 0.15 m.

Each capture takes about 1.5 minutes on the GPU. It takes the shared generation GPU lock, so it does not run concurrently with dataset generation.
