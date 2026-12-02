# Occlusion policy: validation-16 tables

Baseline `/run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/outputs/omy_point_transformer_combined_8seeds`; policies `/run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/outputs/omy_occlusion_policy_001`. Checkpoints: 8 seeds x 2 encoders. Test16 not opened.
Missing: none.

## oracle init

| condition | PN2 mean | PT mean | all 16 ckpt mean | lost>50 mm | clean/rec/spin/lost | s/frame |  Δ vs baseline (paired by ckpt) | p | ckpt better |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| baseline | 5.56 | 7.16 | **6.36** | 17/256 | 205/34/2/15 | 0.043 |  | |  |
| hold-attach-depth | 3.59 | 1.72 | **2.65** | 6/256 | 209/41/0/6 | 0.067 | -3.71 ± 4.30 | 0.0009 | 14/16 |
| hold-attach-oracle | 1.16 | 1.17 | **1.16** | 0/256 | 223/33/0/0 | 0.070 | -5.20 ± 4.17 | 0.0000 | 16/16 |
| hold-depth | 14.55 | 13.98 | **14.26** | 48/256 | 176/32/0/48 | 0.063 | +7.90 ± 4.25 | 0.0000 | 0/16 |

### oracle: PT − PN2 paired by seed under each condition

| condition | mean ± sd | p | PT better |
|---|---:|---:|---:|
| baseline | +1.60 ± 5.97 | 0.477 | 4/8 |
| hold-attach-depth | -1.87 ± 3.76 | 0.250 | 3/8 |
| hold-attach-oracle | +0.01 ± 0.08 | 0.852 | 4/8 |
| hold-depth | -0.56 ± 0.38 | 0.008 | 8/8 |

### oracle: per clip, mean over checkpoints (mm) [lost count]

| clip | baseline | hold-attach-depth | hold-attach-oracle | hold-depth |
|---|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.99 [0] | 1.00 [0] | 1.06 [0] | 1.00 [0] |
| asymmetric_partial_occlusion_03 | 0.58 [0] | 0.58 [0] | 0.58 [0] | 0.58 [0] |
| asymmetric_relative_motion_03 | 0.78 [0] | 0.78 [0] | 0.78 [0] | 0.78 [0] |
| asymmetric_release_retreat_03 | 1.12 [0] | 1.13 [0] | 1.11 [0] | 1.13 [0] |
| box_full_occlusion_03 | 59.06 [10] | 0.50 [0] | 0.54 [0] | 0.50 [0] |
| box_grasp_transport_03 | 0.79 [0] | 3.26 [1] | 0.84 [0] | 22.88 [16] |
| box_partial_occlusion_03 | 0.73 [0] | 6.33 [2] | 0.79 [0] | 0.79 [0] |
| box_relative_motion_03 | 0.55 [0] | 0.55 [0] | 0.55 [0] | 0.55 [0] |
| box_release_retreat_03 | 0.71 [0] | 16.83 [3] | 0.83 [0] | 89.21 [16] |
| box_release_retreat_05 | 0.78 [0] | 0.77 [0] | 0.79 [0] | 93.26 [16] |
| cylinder_full_occlusion_03 | 2.00 [0] | 0.66 [0] | 0.66 [0] | 0.66 [0] |
| cylinder_grasp_transport_03 | 8.47 [4] | 2.17 [0] | 2.19 [0] | 4.73 [0] |
| cylinder_grasp_transport_05 | 15.56 [3] | 2.47 [0] | 2.03 [0] | 6.34 [0] |
| cylinder_partial_occlusion_03 | 0.82 [0] | 0.82 [0] | 0.82 [0] | 0.82 [0] |
| cylinder_relative_motion_03 | 3.32 [0] | 3.32 [0] | 3.32 [0] | 3.32 [0] |
| cylinder_release_retreat_03 | 5.52 [0] | 1.28 [0] | 1.66 [0] | 1.67 [0] |

## registered init

| condition | PN2 mean | PT mean | all 16 ckpt mean | lost>50 mm | clean/rec/spin/lost | s/frame |  Δ vs baseline (paired by ckpt) | p | ckpt better |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| baseline | 6.77 | 6.83 | **6.80** | 21/256 | 200/35/5/16 | 0.043 |  | |  |
| hold-attach-depth | 3.58 | 2.26 | **2.92** | 12/256 | 207/37/4/8 | 0.068 | -3.88 ± 4.94 | 0.0082 | 11/16 |
| hold-attach-oracle | 1.15 | 1.17 | **1.16** | 0/256 | 223/33/0/0 | 0.067 | -5.64 ± 3.50 | 0.0000 | 16/16 |
| hold-depth | 14.25 | 14.11 | **14.18** | 48/256 | 175/33/0/48 | 0.063 | +7.38 ± 3.37 | 0.0000 | 0/16 |

### registered: PT − PN2 paired by seed under each condition

| condition | mean ± sd | p | PT better |
|---|---:|---:|---:|
| baseline | +0.05 ± 4.94 | 0.977 | 4/8 |
| hold-attach-depth | -1.32 ± 3.33 | 0.305 | 5/8 |
| hold-attach-oracle | +0.02 ± 0.08 | 0.703 | 3/8 |
| hold-depth | -0.14 ± 0.37 | 0.344 | 4/8 |

### registered: per clip, mean over checkpoints (mm) [lost count]

| clip | baseline | hold-attach-depth | hold-attach-oracle | hold-depth |
|---|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.99 [0] | 1.01 [0] | 1.06 [0] | 1.01 [0] |
| asymmetric_partial_occlusion_03 | 0.58 [0] | 0.58 [0] | 0.58 [0] | 0.58 [0] |
| asymmetric_relative_motion_03 | 0.78 [0] | 0.78 [0] | 0.78 [0] | 0.78 [0] |
| asymmetric_release_retreat_03 | 1.12 [0] | 1.13 [0] | 1.11 [0] | 1.13 [0] |
| box_full_occlusion_03 | 70.52 [13] | 0.49 [0] | 0.55 [0] | 0.49 [0] |
| box_grasp_transport_03 | 0.79 [0] | 7.61 [7] | 0.84 [0] | 22.72 [16] |
| box_partial_occlusion_03 | 0.73 [0] | 6.35 [2] | 0.81 [0] | 0.79 [0] |
| box_relative_motion_03 | 0.55 [0] | 0.55 [0] | 0.55 [0] | 0.55 [0] |
| box_release_retreat_03 | 0.71 [0] | 16.64 [3] | 0.82 [0] | 88.58 [16] |
| box_release_retreat_05 | 0.78 [0] | 0.78 [0] | 0.79 [0] | 92.49 [16] |
| cylinder_full_occlusion_03 | 2.48 [0] | 0.66 [0] | 0.66 [0] | 0.66 [0] |
| cylinder_grasp_transport_03 | 11.91 [6] | 2.17 [0] | 2.19 [0] | 4.98 [0] |
| cylinder_grasp_transport_05 | 7.03 [2] | 2.49 [0] | 2.02 [0] | 6.31 [0] |
| cylinder_partial_occlusion_03 | 0.83 [0] | 0.83 [0] | 0.83 [0] | 0.83 [0] |
| cylinder_relative_motion_03 | 3.35 [0] | 3.35 [0] | 3.35 [0] | 3.35 [0] |
| cylinder_release_retreat_03 | 5.68 [0] | 1.32 [0] | 1.66 [0] | 1.62 [0] |

## Gating statistics (frames 1.., summed over checkpoints and both inits)

| condition | clip | hold frames | attach frames | gated while simulator visible ≥ 0.5 | mean abs(estimate − simulator visible) |
|---|---|---:|---:|---:|---:|
| hold-attach-depth | asymmetric_grasp_transport_03 | 714 | 0 | 0 | 0.013 |
| hold-attach-depth | asymmetric_release_retreat_03 | 577 | 0 | 0 | 0.015 |
| hold-attach-depth | box_full_occlusion_03 | 625 | 0 | 0 | 0.005 |
| hold-attach-depth | box_grasp_transport_03 | 980 | 1102 | 361 | 0.048 |
| hold-attach-depth | box_partial_occlusion_03 | 355 | 1823 | 360 | 0.067 |
| hold-attach-depth | box_release_retreat_03 | 1025 | 1142 | 797 | 0.089 |
| hold-attach-depth | box_release_retreat_05 | 0 | 370 | 0 | 0.016 |
| hold-attach-depth | cylinder_full_occlusion_03 | 1664 | 0 | 0 | 0.009 |
| hold-attach-depth | cylinder_grasp_transport_03 | 1695 | 1743 | 0 | 0.018 |
| hold-attach-depth | cylinder_grasp_transport_05 | 1684 | 1985 | 0 | 0.019 |
| hold-attach-depth | cylinder_release_retreat_03 | 1862 | 31 | 0 | 0.019 |
| hold-attach-oracle | asymmetric_grasp_transport_03 | 960 | 0 | 0 | 0.000 |
| hold-attach-oracle | asymmetric_release_retreat_03 | 960 | 0 | 0 | 0.000 |
| hold-attach-oracle | box_full_occlusion_03 | 576 | 0 | 0 | 0.000 |
| hold-attach-oracle | box_grasp_transport_03 | 0 | 1120 | 0 | 0.000 |
| hold-attach-oracle | box_partial_occlusion_03 | 0 | 1120 | 0 | 0.000 |
| hold-attach-oracle | box_release_retreat_03 | 0 | 1056 | 0 | 0.000 |
| hold-attach-oracle | box_release_retreat_05 | 0 | 416 | 0 | 0.000 |
| hold-attach-oracle | cylinder_full_occlusion_03 | 1664 | 0 | 0 | 0.000 |
| hold-attach-oracle | cylinder_grasp_transport_03 | 1728 | 1760 | 0 | 0.000 |
| hold-attach-oracle | cylinder_grasp_transport_05 | 1632 | 2048 | 0 | 0.000 |
| hold-attach-oracle | cylinder_release_retreat_03 | 1888 | 96 | 0 | 0.000 |
| hold-depth | asymmetric_grasp_transport_03 | 714 | 0 | 0 | 0.013 |
| hold-depth | asymmetric_release_retreat_03 | 577 | 0 | 0 | 0.015 |
| hold-depth | box_full_occlusion_03 | 625 | 0 | 0 | 0.005 |
| hold-depth | box_grasp_transport_03 | 4668 | 0 | 2507 | 0.150 |
| hold-depth | box_partial_occlusion_03 | 1726 | 0 | 0 | 0.033 |
| hold-depth | box_release_retreat_03 | 6531 | 0 | 4077 | 0.445 |
| hold-depth | box_release_retreat_05 | 6038 | 0 | 4413 | 0.451 |
| hold-depth | cylinder_full_occlusion_03 | 1664 | 0 | 0 | 0.009 |
| hold-depth | cylinder_grasp_transport_03 | 3352 | 0 | 0 | 0.020 |
| hold-depth | cylinder_grasp_transport_05 | 3628 | 0 | 0 | 0.021 |
| hold-depth | cylinder_release_retreat_03 | 1999 | 0 | 0 | 0.019 |

Clips not listed had no gated frames. Estimate − simulator difference is measured along the rollout's own (possibly wrong) pose.

