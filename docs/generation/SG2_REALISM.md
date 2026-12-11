# SG2 realism batch (`sg2_realism_001`)

Follow-up to [SG2_HEAD_RGBD.md](SG2_HEAD_RGBD.md) and [SG2_GRASP.md](SG2_GRASP.md): more clips, with the three known limitations of the first clips addressed. Choices made with the user on 2026-12-11:

- a ZED-like rectified camera;
- a parametric ZED depth model;
- 12 clips, from 4 box poses × 3 scenarios.

The batch, its scenarios and its acceptance limits are in [`configs/sg2/batch_realism_001.json`](../../configs/sg2/batch_realism_001.json), committed before any batch clip was captured. `scripts/sg2/run_sg2_batch.py` runs it.

## What changes against the first clips

Every option below is a flag of `capture_sg2_head.py`. All are off by default, so the delivered clips still reproduce.

### Camera: `--camera-preset zedm_vga`

The stock AI Worker configuration ([`ffw_bringup/config/common/zedm.yaml`](https://github.com/ROBOTIS-GIT/ai_worker/blob/05ccdf91b75beb63721a43eca0659f5ec512d2a2/ffw_bringup/config/common/zedm.yaml)) grabs the ZED Mini at VGA, 672 × 376 at 30 fps, and publishes rectified images. The image the tracker would receive therefore has no lens distortion. Its K is the rectified one.

- **Resolution:** 672 × 376 (was 640 × 480).
- **K:** fx = fy = 350 px, principal point at the image centre, giving 87.6° × 56.5°.
  - The rectified view must fit inside the ZED Mini datasheet's maximum field of view of 102° × 57°. The vertical limit needs fx ≥ 346.
  - A published ZED VGA calibration example has fx ≈ 349.8.
  - Intrinsics are calibrated per unit, and no SG2 unit's calibration is available. A real unit's rectified K should replace this one.

### Right camera: `--right-camera`

The right ZED optical frame (`zed_right_camera_optical_frame`, 63 mm baseline in the URDF) is rendered with the same K. Its RGB and depth are packaged in `validation/right_camera/`. They are derivation data for the depth model, not tracker input.

### Depth: `scripts/sg2/zed_depth_model.py`

The stock configuration has ZED depth turned off ([`common_stereo.yaml`](https://github.com/ROBOTIS-GIT/ai_worker/blob/05ccdf91b75beb63721a43eca0659f5ec512d2a2/ffw_bringup/config/common/common_stereo.yaml): `depth_mode: 'NONE'`). FoundationPose on the real robot would use ZED stereo depth once it is turned on.

Each clip gets a second sample, `<id>_zeddepth`. Only its `depth/` is replaced, by the model below. The ideal render stays in `validation/depth_ideal/`, and every other tracker input is the base sample's.

1. **Right-view occlusion.** A left pixel is invalid where it falls outside the right image, or where the right camera's rendered depth is nearer than the point by more than 5 mm + 1%. The ZED SDK leaves those pixels invalid unless fill mode is on, and fill mode is off in the stock configuration.
2. **Edge fattening.** Within 1 px of a jump of more than 3% toward the camera, a pixel takes the nearer depth.
3. **Disparity noise.** σ_d = 0.10 px, a Gaussian field correlated over 2 px, so σ_z = z² σ_d / (fx B).
   - This reproduces the ZED Mini datasheet accuracy at the VGA focal length, read as one standard deviation: 1.5% at 3 m (2018 datasheet), and 1.0% at 2 m and 1.8% at 4 m (later Stereolabs figures).
   - At the box, 0.45–0.6 m away, σ_z is 0.9–1.6 mm.
   - If the datasheet figures were measured at a higher resolution, VGA depth is noisier than this.
4. **Range.** Depth is valid only from 0.1 to 10 m (stock `min_depth`/`max_depth`).

Not modelled:
- the SDK's temporal depth stabilization (the noise is independent per frame);
- confidence filtering;
- failures on textureless surfaces, which the SDK's neural depth mode largely fills.

### Robot dynamics: `--robot-gravity --drive-limits dynamixel --servo-integral-gain 0.25`

- **Gravity** is on for every robot link. The first clips had it off, as a stand-in for gravity compensation.
- **Torque limits** come from the actuator datasheets.
  - The FFW-SG2 spec sheet lists arm joints 1–6 as Dynamixel-Y and joint 7 as Dynamixel-P.
  - The ROBOTIS e-manual gives peak torques of 61.4 N·m for the YM080-230-R099 and 31.7 N·m for the YM070-210 geared units.
  - Which Y model sits on which joint is not published. I assumed YM080 on joints 1–3 and YM070 on joints 4–6.
  - Joint 7 is assumed to be PH42-020 class (5.1 N·m) and the head Dynamixel-X class (10 N·m).
- **Stiffness and damping** are unchanged, a stiff servo.
- **Integral action.** With gravity on and a pure PD drive, the arm settled short of its goals (joint 1 by 7.1 mrad, joint 3 by 3.4 mrad, the lift by 1.4 mm). In the first smoke capture (`capture_realism_smoke_001_failed_sag`) the hand never reached the 4 mm / 1° start-pose tolerance.
  - The real servos do not sag like this. The SG2's Dynamixel-Y configuration runs a velocity loop with an integral gain (`Velocity I Gain` in [`ffw_sg2_follower.ros2_control.xacro`](https://github.com/ROBOTIS-GIT/ai_worker/blob/05ccdf91b75beb63721a43eca0659f5ec512d2a2/ffw_description/ros2_control/ffw_sg2_rev1_follower/ffw_sg2_follower.ros2_control.xacro)), which removes steady-state position error under a constant load.
  - The capture now adds an integral correction to each arm, head and lift goal: gain 0.25 per frame, only within 0.02 rad (or m) of the goal, clamped to 0.05.
  - Each frame records the correction (`servo_integral_correction`). The commanded goals are recorded unchanged.
  - The Dynamixel-Y encoders have 524,288 counts per turn (±262144 position limits), about 0.0007°. Encoder quantization is negligible and is not modelled.

### Scenarios

| scenario | mode | what happens |
|---|---|---|
| `pass` | `main` | still, then the head turns out and back, then the right hand passes in front of the box without contact (partial occlusion), then the box is visible again |
| `grasp` | `grasp` | the right hand picks the box up by its fingertip pads (the [contact design](SG2_GRASP.md)), carries it and puts it down; the head stays still |
| `grasp_head` | `grasp` | as `grasp`, while the head turns 0.12 rad out and back over lift, transport and place (`--carry-head-yaw -0.12`) |

The grasp point is defined in the hand frame, so it carries over to every box yaw. The RH-P12-RN fingers are symmetric under a 180° turn about the approach axis (the hull vertices match to 0.00 mm, the base to 0.14 mm). The planner may pick either hand orientation; the contact geometry is the same.

## Results (2026-12-11)

**10 of 12 clips pass every acceptance item.** `p3_pass` and `p4_pass` fail `check_sg2_clip` on a limit that depends on the image resolution, not on the clips (see below). They are kept and recorded as failures. Every clip has its ZED-depth variant.

A labelled re-check with a revised, resolution-independent definition of an evaluable frame passes all 12 clips and all 12 depth variants. The definition was written after these results; see [the re-check](#re-check-with-the-revised-definition-labelled-written-after-the-results).

| clip | pose (x, y, yaw) | result | box in hand (mm, °) | lift (mm) | place (mm, °) | head turn (°) | clip IoU min | FK replay IoU min | ZED σ ratio | box valid (ZED) |
|---|---|---|---|---|---|---|---|---|---|---|
| p1_grasp | -0.22, -0.17, 20° | pass | 0.44, 0.19 | 119.7 | 0.71, 0.65 | — | 0.950 | 0.9993 | 1.14 | 0.997 |
| p1_grasp_head | -0.22, -0.17, 20° | pass | 0.53, 0.40 | 119.6 | 0.42, 0.34 | 6.9 | 0.950 | 0.9993 | 1.10 | 0.997 |
| p1_pass | -0.22, -0.17, 20° | pass | —, — | — | —, — | — | 0.950 | 0.9991 | 1.07 | 0.970 |
| p2_grasp | -0.20, -0.20, 35° | pass | 0.42, 0.17 | 119.7 | 0.47, 0.23 | — | 0.955 | 0.9993 | 1.16 | 0.994 |
| p2_grasp_head | -0.20, -0.20, 35° | pass | 0.63, 0.30 | 119.7 | 0.35, 0.09 | 6.9 | 0.952 | 0.9996 | 1.10 | 0.994 |
| p2_pass | -0.20, -0.20, 35° | pass | —, — | — | —, — | — | 0.956 | 0.9986 | 1.07 | 0.971 |
| p3_grasp | -0.24, -0.15, 5° | pass | 0.58, 0.47 | 119.7 | 0.39, 0.40 | — | 0.953 | 0.9984 | 1.15 | 0.993 |
| p3_grasp_head | -0.24, -0.15, 5° | pass | 0.58, 0.47 | 119.7 | 0.39, 0.41 | 6.9 | 0.953 | 0.9984 | 1.11 | 0.992 |
| p3_pass | -0.24, -0.15, 5° | FAIL: check_sg2_clip, zed_depth_check_sg2_clip | —, — | — | —, — | — | 0.950 | 0.9988 | 1.05 | 0.972 |
| p4_grasp | -0.19, -0.15, 0° | pass | 0.61, 0.29 | 119.7 | 0.20, 0.03 | — | 0.951 | 0.9981 | 1.14 | 0.992 |
| p4_grasp_head | -0.19, -0.15, 0° | pass | 0.61, 0.29 | 119.7 | 0.20, 0.02 | 6.9 | 0.951 | 0.9981 | 1.09 | 0.992 |
| p4_pass | -0.19, -0.15, 0° | FAIL: check_sg2_clip, zed_depth_check_sg2_clip | —, — | — | —, — | — | 0.950 | 0.9980 | 1.06 | 0.973 |

All 12 clips pass FK (`fk_sg2`) and FK replay. The depth-model consistency check passes on all 12 variants.

- **Grasp under gravity.** In-hand motion is 0.42–0.63 mm and 0.17–0.47°, against 0.12 mm and 0.11° for attempt 004 with gravity off. It is still far inside the 5 mm / 5° limit. Lift is 119.6–119.7 of 120 mm. The box lands 0.20–0.71 mm from the commanded spot, tilted ≤ 0.65°. Only the distal pads touch it.
- **Head turning during the carry** moves the camera 6.9° (limit ≥ 4°). The box stays fully in view. During transport it sits near the top of the image.
  - For p3 and p4, `grasp` and `grasp_head` give the same in-hand and placement numbers to 0.01 mm. Head motion barely couples into the arm on a fixed base: the arm joints agree to ≤ 5e-5 rad and the box path to ≤ 0.07 mm.
  - The clips themselves differ: head yaw differs by 0.12 rad and the images differ.
  - In p1 the box paths diverge by 0.6 mm through contact differences.
- **Servo integral.** In the smoke clip the integral correction held arm joint 1 at 6–9 mrad. Goal error was 0.1 mrad median, with transients up to 2.6 mrad when the load changes.
- **ZED depth model.** On box pixels, the pooled residual spread is 1.05–1.16× the model's predicted σ. That includes the 0.29 mm σ of rounding to millimetres. The median residual is 0.
  - 99.2–99.7% of box pixels stay valid in the grasp clips and about 97% in the pass clips; the losses are occlusion holes beside the hand.
  - Across the whole image, about 5% of pixels fall outside the right view (the left border band) and about 3% are hidden from the right camera.

![One frame per clip: RGB, ideal depth, ZED-model depth](sg2-realism-20261211/batch_sheet.png)

### The two failures

`check_sg2_clip` counts a frame as unoccluded, and so evaluable, if its visible fraction (target mask / projected box hull) is ≥ 0.95. `head_only_reprojection` needs every tenth head-only frame to be evaluable. `first_frame_box_visible` needs the first frame to be.

At 672 × 376, the p3 and p4 poses show the box's narrow side: 2,605 and 2,748 px, against 3,510 and 4,377 for p1 and p2. Edge pixels alone then hold unoccluded frames at 0.939–0.972.

- `p3_pass`: three sampled head-only frames score 0.946–0.948.
- `p4_pass`: two sampled frames score 0.945 and 0.948, and the first frame scores 0.9498.

In both clips the right-arm mask overlaps the box hull by 0 px in every head-only frame and in the first frame. On evaluable frames the reprojection is fine: IoU ≥ 0.950 and centroid ≤ 0.47 px. The measurements are in each clip's `diagnosis.json`.

The batch rule keeps the limits fixed after capture, so both stay failures. For later batches I propose counting a frame as evaluable when the right-arm mask and the projected box hull overlap by zero and the box is inside the image. That definition would be written down before capturing.

### Re-check with the revised definition (labelled, written after the results)

The user asked for the proposal above to be implemented. `check_sg2_clip.py` revision 2 (`--evaluable no_arm_overlap`, now the default) counts a frame as evaluable when two conditions hold:
- the projected box mesh lies inside the image;
- no right-arm mask pixel falls inside the projected box hull.

The IoU ≥ 0.90 and centroid ≤ 2 px limits then apply to every evaluable frame. Under revision 1, a frame with an empty or misaligned box mask was dropped from the check; under revision 2 it fails. `head_only_reprojection` and `first_frame_box_visible` use the same definition. Revision 1 is still available as `--evaluable visible_fraction`. Rerun with it, the edited script reproduces all 24 recorded results (12 clips + 12 depth variants) exactly.

The re-check wrote a separate report, `validation/clip_check_rev2.json`, in each sample, and a summary, `recheck_rev2.json`, in the batch directory. `batch_report.json` and every `clip_check.json` keep revision 1, so `p3_pass` and `p4_pass` remain failures of batch 001 as recorded.

| clip (base and ZED variant agree) | rev 1 | rev 2 | evaluable frames rev 1 → rev 2 | rev 2 min IoU | rev 2 max centroid (px) |
|---|---|---|---|---|---|
| p1_pass | pass | pass | 347 → 342 | 0.953 | 0.36 |
| p2_pass | pass | pass | 345 → 337 | 0.957 | 0.50 |
| p3_pass | **FAIL** | pass | 309 → 322 | 0.944 | 0.43 |
| p4_pass | **FAIL** | pass | 103 → 320 | 0.939 | 0.48 |
| p1_grasp / _head | pass | pass | 220 / 218 → 193 / 192 | 0.964 | 0.13 / 0.29 |
| p2_grasp / _head | pass | pass | 198 → 191 | 0.962 | 0.31 / 0.13 |
| p3_grasp / _head | pass | pass | 154 → 236 | 0.949 | 0.30 |
| p4_grasp / _head | pass | pass | 266 → 255 | 0.963 | 0.40 |

All 24 pass revision 2. No frame was excluded for the box leaving the image. Every exclusion is a frame where the arm covers part of the box: 48–70 frames in the pass clips, and 267–331 in the grasp clips, where the hand holds the box. For the grasp clips the numbers of evaluable frames moved both ways. Revision 1 had counted some frames where the arm covers a few hull pixels (p1, p2, p4). It had also dropped some completely unoccluded frames of the small p3 box.

Batches after 001 use revision 2 by default, and their acceptance is written against it before capture.

## Where the data is

Released as the pre-release [`data-generation-sg2-realism-20261211`](https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/tag/data-generation-sg2-realism-20261211) (tag on 7b31593), 4.78 GB in six assets:

| asset | contents | bytes |
|---|---|---|
| `sg2-realism-p1.tar.gz` … `p4.tar.gz` | the three clips of one pose (`pK_pass`, `pK_grasp`, `pK_grasp_head`), with licenses | 1,173,939,466–1,231,752,919 |
| `sg2-realism-common.tar.gz` | `batch_report.json`, `recheck_rev2.json`, the batch log, the converted URDF, licenses | 6,634,397 |
| `SHA256SUMS` | SHA-256 of the five archives | 444 |

Each archive was downloaded back from GitHub after upload. Its SHA-256 matched, and every member was compared byte for byte with the local file: no mismatches, nothing missing, nothing extra. Sizes, hashes and the method are in [`sg2-realism-20261211/publication.json`](sg2-realism-20261211/publication.json).

Locally the batch is `outputs/sg2_asset_001/batch_realism_001/` (5.1 GB). Per clip `<pose>_<scenario>/`:
- `capture/` (raw, with right-camera frames);
- `geometry/`;
- `sample/` (tracker sample, ideal depth);
- `sample_zeddepth/` (ZED-depth variant);
- `result.json`;
- step logs.

`batch_report.json` collects every result. The smoke clip that preceded the batch is `sample_realism_smoke_002` (+ `_zeddepth`).

## Reproduce

```
SG2_ISAAC_PYTHON=<Isaac Sim 6.2 python> $PY scripts/sg2/run_sg2_batch.py configs/sg2/batch_realism_001.json \
    --output outputs/sg2_asset_001/batch_realism_001
$PY scripts/sg2/summarize_sg2_batch.py outputs/sg2_asset_001/batch_realism_001 \
    --sheet docs/generation/sg2-realism-20261211/batch_sheet.png --table docs/generation/sg2-realism-20261211/results_table.md
```

On the RTX 5080 a clip takes 4.4–6.2 minutes (capture about 4.3 minutes), including geometry export, packaging, checks, FK replay and the depth variant. The batch took 1.1 hours. The batch resumes past clips that have a `result.json`.
