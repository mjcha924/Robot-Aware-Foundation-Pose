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

## Results

Pending.
