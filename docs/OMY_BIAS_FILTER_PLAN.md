# Stage 3c: IMM filter with a correlated measurement bias in the state (plan, before any data or run)

## Why

Stage 3 and 3b (docs/OMY_IMM_FILTER_RESULTS.md, docs/OMY_LEARNED_R_RESULTS.md):
- A per-frame R, fixed or learned and well calibrated per frame, lets hidden-frame measurements pull the pose step by step,
  because the refinement error points the same way frame after frame.
- Scaling R by a correlation factor fixes hidden frames but makes visible measurements too weak, so the filter lags.

Here the correlated part of the measurement error becomes a filter state (colored measurement noise / augmented
state). A persistent pull during occlusion is then explained by the bias, not by moving the pose. On visible frames the
bias is small, so measurements stay strong.

## Model

Per IMM mode the state is the pose (error state xi, 6) plus a measurement bias b (6, same coordinates as xi:
body rotation, world translation). Joint covariance 12 x 12.

- Pose prediction: unchanged (static / held modes, Q and switching from docs/results/omy_filter_001/params/imm.json).
- Bias propagation at frame k, with h_k = probe hidden fraction at the start pose (as before):
  b_k = a(h_k) b_{k-1} + w,
  Var(w) = max(s_b^2(h_k) - a^2 s_b^2(h_{k-1}), (1 - a^2) s_b^2(h_k)).
  This lets the bias variance jump when occlusion starts, instead of growing slowly.
- Measurement: z ⊟ x_hat = xi + b + v, H = [I I], Var(v) = s_v^2(h_k).
- Mixing: as before, on the 12-D state (bias is a plain vector).
- Output: the pose of the more probable mode. Initial bias 0 with covariance s_b^2(h_0).

## Parameters (TRAIN only, per refiner, per h bin; bins as stage 3)

They come from the stage-3b teacher-forced measurements. Every frame has an independent start perturbation, so the part
of the error that persists across consecutive frames is caused by the image (e.g. occluder), which is exactly the bias.

Per h bin (bin of frame k), over consecutive frame pairs of the same sequence:
- the per-axis error covariance at lags 0, 1, 2;
- AR(1) fit: a = c2 / c1 (clipped to [0, 0.999]), s_b^2 = c1 / a, s_v^2 = max(c0 - s_b^2, floor).

Rotation and translation are fitted separately, each isotropic (averaged over axes).

Refiners:
- geometry-none-s42 parameters are used for every geometry checkpoint and family (transfer, as in 3b);
- FoundationPose uses its own.

Data:
- the 86 train sequences already collected (outputs/omy_learned_r_001/measurements);
- PLUS 31 new OMY train sequences from the data-generation branch:
  - sources: omy-tracking-dataset outputs/generation_diversity_dataset_20261202 (18), generation_camera_dataset_20261203
    (5), generation_growth_dataset_20261204 (8);
  - same box/cylinder meshes, new contexts, cameras and motions, split train;
  - no parent group shared with validation/test; Franka sequences not used;
  - collected with the same script and settings into outputs/omy_bias_filter_001/measurements_extra.
- Stability check reported: the parameters fitted on old-only vs new-only data.

## Evaluation (validation16, both inits, same clips, calibration and criteria as stage 2/3)

- Policy `imm-bias`, one variant. 2 inits x (15 geometry checkpoints + FoundationPose) = 32 runs, outputs
  outputs/omy_bias_filter_001/eval.
- Same pre-registered criteria:
  - c1: full_occlusion better than static for every seed;
  - c2: no visible scenario worse than static by > 0.5 mm.
- Adopted only if c1 and c2 pass in both inits for geometry-none and FoundationPose, and the all-scenario mean is not worse
  by > 0.5 mm than the current best for that refiner (hide-hold/hide-carry for geometry, imm-corr for FoundationPose).
- Reported regardless of outcome: rotation, failure clips, the box_full_occlusion_03 creep case, and the fitted a / s_b / s_v.

## Not done here

Any learned network; any test16 run; Franka data.
