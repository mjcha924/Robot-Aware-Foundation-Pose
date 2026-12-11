# SG2 grasp-and-transport clip

**Status (2026-12-11): attempt 004 passes every check**: the eight grasp checks against limits committed before the first capture, plus the first clip's clip, FK and replay checks. The packaged sample is `outputs/sg2_asset_001/sample_grasp_004` (522 frames, 17.4 s). Attempts 001–003 failed and are kept below with the diagnosis.

The plan's next experiment ([SG2_HEAD_RGBD_PLAN.md](SG2_HEAD_RGBD_PLAN.md), last section): the right hand actually grasps and carries the box, and the clip also verifies contact and hand–object relative motion. It reuses the head-camera capture, packaging, FK and replay of [SG2_HEAD_RGBD.md](SG2_HEAD_RGBD.md).

## Scenario

`capture_sg2_head.py --mode grasp`. The head is still; the left ZED Mini records 522 frames (17.4 s at 30 Hz):

| segment | frames | what happens |
|---|---:|---|
| static | 30 | hand at its ready pose to the robot's right, gripper open, box fully visible |
| reach | 60 | hand moves to the pre-grasp pose, 10 cm back along the approach axis |
| descend | 45 | hand moves along the approach axis to the grasp pose |
| close | 36 | gripper closes on the box |
| hold | 15 | gripper closed, hand still |
| lift | 60 | hand rises 12 cm |
| transport | 90 | hand carries the box 8 cm toward the robot and 6 cm to its left |
| place | 60 | hand lowers to 4 mm above the grasp height |
| release | 36 | gripper opens |
| retreat | 60 | hand backs off 10 cm along the approach axis and rises 8 cm |
| settle | 30 | hand still, box resting |

- **Grasp.** Across the box's thinnest horizontal side (30 mm; the box stands 89 mm tall with a 73 × 30 mm footprint). The approach axis is tilted 45° from straight down, away from the robot. Designed offline with the shared tree FK before any capture: the opposite finger orientation and a straight-down approach are out of reach; this one keeps every arm joint ≥ 0.17 rad from its limits and every right-arm mesh point ≥ 49 mm above the table along the whole path.
- **Same IK branch throughout.** At the end of the arm unfold, the capture solves the grasp pose first and every other waypoint outward from it, moves to the ready pose in joint space, and only then follows the waypoints in Cartesian space. Solving the ready pose first had put the arm on a branch that reached its joint limits during the lift (offline design run).
- **Physics.** The box is a dynamic rigid body (0.10 kg, convex hull, gravity on) held only by finger contact: no attachment, no pose or velocity setting. Friction as in the OMY grasp captures: fingers 0.9/0.8, box 0.6/0.5, table 0.5/0.4 (static/dynamic); contact offset 1 mm. The robot keeps the first clip's settings (links gravity-free as a stand-in for gravity compensation, stiff position drives). `gripper_r_joint1` is commanded to 1.0 rad with a 10 N·m drive limit; the distal pads meet a 30 mm box near 0.85 rad.
- **Recorded for evaluation.** Every contact involving the box (actors, point count, impulse, separation and, from attempt 003, mean world position) and every contact between the robot and anything else.

## Acceptance

Limits are in [`configs/sg2/grasp_acceptance.json`](../../configs/sg2/grasp_acceptance.json), committed (174906d) before any grasp capture was run, and applied by `scripts/sg2/check_sg2_grasp.py` to the packaged sample:

| check | limit |
|---|---|
| pre-contact (static, reach, descend) | no robot–box contact; resting box drift ≤ 0.5 mm, 0.5° |
| grip (hold, lift, transport, place) | a left and a right finger link touch the box in ≥ 95% of frames |
| hand–object relative motion (lift, transport, place) | box pose in the hand frame within 5 mm, 5° of its pose at the end of hold |
| lift | box rise ≥ 90% of the commanded 12 cm |
| placement | within 10 mm of the commanded carry; lowest point within 2 mm of its start; tilt ≤ 3°; still during settle |
| release | no robot–box contact during settle |
| table clearance | no right arm or hand link touches the table |
| box in image | every projected box vertex inside the image in every frame |

The first clip's checks also run unchanged: `check_sg2_clip.py` (files, clocks, reprojection and mask alignment, depth units; its fixed-box check does not apply), `fk_sg2.py` and `replay_sg2_fk.py` with [`configs/sg2/fk_acceptance.json`](../../configs/sg2/fk_acceptance.json).

## Attempts

| attempt | change | grasp checks | failed | clip / FK / replay |
|---|---|---|---|---|
| 001 | first capture: grasp point 25 mm above the box centre | 6 of 8 | box turned 6.5° (5.04 mm) in the hand at lift-off; landed 13.2 mm from the commanded spot | pass / pass / pass (camera chain 0.0014 mm; mask IoU ≥ 0.9996; depth p95 0.48 mm) |
| 002 | grasp point 15 mm back along the approach axis instead | 5 of 8 | fingers touched the box on the way down (3 frames); 10.2 mm, 9.0° in the hand; landed 24.9 mm off | pass / pass / pass |
| 003 | 001's grasp point; 8 mm torsional contact patch on finger and box colliders | 5 of 8 | box crept and slipped in the hand (28.7 mm, 24.9°); rose 105 of 120 mm; landed 27.2 mm off | pass / pass / pass |
| **004** | grasp point from the contact design below (`--grasp-height 0.0481 --grasp-depth 0.032`), no contact patch | **8 of 8** | none | pass / pass / pass (camera chain 0.0015 mm; mask IoU ≥ 0.9987; depth p95 0.48 mm) |

**Why 001–003 failed.** Attempt 003 recorded where each contact is. In every held frame the fingers touch the box only through the *proximal* links (`l1`, `r1`), within the top 3 mm of the box and 27 mm to one side of its centre; the distal pads never touch it. The finger colliders are convex hulls of the RH-P12-RN link meshes (`convert_sg2_asset.py`, `collision_type='Convex Hull'`), and a proximal link's hull fills its curved inner profile. With the box this deep in the hand, the proximal hulls pinch its top edge while the pads stay 4–6 mm clear. Gravity then acts 27 mm to the side of the pinch, so the box turns about the grip axis as soon as it leaves the table (001, 002). The contact patch in 003 did not address that and the box slid as well. `design_sg2_grasp_contacts.py --check-frame` reproduces this from the captured joints and box pose: at hold frames of 001 and 003 it finds the box inside the `l1` and `r1` hulls only, exactly the links the capture reported. My offline design before 001 had checked the pads' visual gap, not the hulls.

**Redesign (before attempt 004).** `design_sg2_grasp_contacts.py` sweeps the box centre over the hand's x–z plane in 2 mm steps, closes the hull-model gripper in 0.01 rad steps and keeps placements where both distal pads touch first and no proximal link or the gripper base touches by 0.06 rad later (also with the joint spread seen in 003: joint2 +0.05, joints 3–4 −0.03 rad), nothing touches the box while the open hand descends 10 cm along its approach axis, and every finger hull stays 5 mm above the table. 150 of 225 placements in the refined region pass. They are fingertip grasps: the pads close on the upper part of the broad faces. The chosen one puts the pads' contact centre 0.1 mm horizontally from the centre of mass and 40 mm above it, so the box hangs below the grip and lifting it applies almost no torque. It has 8–10 mm of margin to the region where the proximal links touch. In capture terms: `--grasp-height 0.0481 --grasp-depth 0.032`, no contact patch.

## Attempt 004 result

| check | limit | attempt 004 |
|---|---|---|
| pre-contact | 0 contact frames; drift ≤ 0.5 mm, 0.5° | 0 frames; 0.0 mm, 0.0° |
| grip | both fingers in ≥ 95% of frames | 100% of 225 frames, distal pads (`l2`, `r2`) only |
| hand–object relative motion | ≤ 5 mm, 5° | 0.12 mm, 0.11° |
| lift | ≥ 108 mm of 120 | 119.6 mm |
| placement | ≤ 10 mm; bottom ≤ 2 mm; tilt ≤ 3°; still | 0.28 mm; 0.00 mm; 0.08°; 0.0 mm, 0.0° drift |
| release | no contact in settle | none (last contact in release) |
| table clearance | no arm or hand–table contact | none; no robot link touched anything but the box |
| box in image | every vertex, every frame | yes |

Not covered by a limit, reported here:

- **Closing.** The pads touch the box from frame 162 on; centring it moves it 2.8 mm across the table (0.07°) before the lift.
- **Release.** The box is lowered to 4 mm above the table (`--place-clearance`) and released, so it drops 3.5 mm onto the table.

## Reproduce

```
ISAAC=<Isaac Sim 6.2 python>; PY=<python with numpy/scipy/opencv/matplotlib>; A=outputs/sg2_asset_001
export OMNI_KIT_ACCEPT_EULA=YES
$ISAAC scripts/sg2/capture_sg2_head.py --mode grasp [attempt options] --asset $A/convert_001/usd/ffw_sg2_follower/ffw_sg2_follower.usda \
    --asset-record $A/convert_001/asset_record.json --output $A/capture_grasp_NNN
# then export_robot_geometry.py, package_sg2_clip.py, check_sg2_clip.py, check_sg2_grasp.py, fk_sg2.py,
# replay_sg2_fk.py and preview_sg2_clip.py exactly as for the first clip (SG2_HEAD_RGBD.md, Reproduce)
```

Attempt options: 001 none; 002 `--grasp-height 0 --grasp-depth 0.015`; 003 `--torsional-patch-radius 0.008`; 004 `--grasp-height 0.0481 --grasp-depth 0.032`.

Grasp-point design (no simulator; about 5 minutes on 24 cores):

```
$PY scripts/sg2/design_sg2_grasp_contacts.py --capture $A/capture_grasp_003 --geometry $A/right_arm_geometry_grasp_003 \
    --check-frame 510                                  # reproduce 003's contacts
$PY scripts/sg2/design_sg2_grasp_contacts.py --capture $A/capture_grasp_003 --geometry $A/right_arm_geometry_grasp_003 \
    --step .002 --sample .0015 --x-range -.044 -.016 --z-range .148 .176 --output grasp_contact_design.json
```
