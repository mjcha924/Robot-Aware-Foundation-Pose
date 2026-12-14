# Robot-state error robustness (plan, committed before any run)

Question: how much do the robot filter and the robot-aware refiner degrade when the robot state they
read is wrong, as it will be on a real robot?

Scope: inference only; no training, no parameter refit, no model selection. Existing checkpoints and
filter parameters from omy_final_001. The perturbation replaces the measured robot state (joint
positions, robot base pose) everywhere the tracker reads it: refiner robot points, filter hand pose
(FK) and gripper-closed test. Camera, images, depth, timestamps and ground truth are untouched.

Set: test2 (30 clips), oracle first frame. test2 was already used by the final evaluation; this is a
secondary stress test that selects nothing, so reuse does not bias a choice. Reported as such.

Methods (3): FoundationPose + robot filter (own params), Ours E-s43 + robot filter (own params),
Ours E-s43 without filter. E-s43 is the seed chosen for the AI Worker demo by the median-val16 rule.

Conditions (12), seeded per sequence (NOISE_SEED 2026):
- none (rerun under the same code, the reference)
- joint-noise-0.005 / 0.01 / 0.02 rad: independent per-frame noise on every joint
- joint-bias-0.01 / 0.02 rad: one constant offset per joint per clip (calibration error)
- delay-3 / delay-10 frames: robot state 100 / 333 ms old
- base-offset-5 / 10 mm: camera-robot translation error, fixed random direction per clip
- base-rot-1 / 2 deg: camera-robot rotation error about the base, fixed random axis per clip
Measured effect on the OMY hand at one frame: joint-noise-0.01 ~5 mm, joint-bias-0.02 ~10 mm,
base-rot-2 ~19 mm.

Outputs: mean surface error (mm), failed clips (mean > 10 mm or final > 50 mm), per condition and
method, with paired bootstrap 95% CI of (condition - none) per method. Descriptive; no pass/fail
rule. Headline question: does ours + filter stay below FoundationPose + filter under each condition,
and at which error size does the filter lose its benefit (failures > 0)?
