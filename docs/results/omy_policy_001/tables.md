# Stage-1 tracking policies: validation 16, oracle-first-frame, no retraining

Static = existing results (geometry: omy_frame_gate_002 oracle/learned; FoundationPose: omy_expansion_eval_5080_001 oracle/baselines/visual, same initial-pose hash and 2 iterations).

## Clip-macro surface error mm (lost_final50 = clips with final error > 50 mm)

| model | static | attach-closed | dual | dual-hold |
|---|---:|---:|---:|---:|
| geometry-none-s42 | 3.19 (1/16) | 13.61 (2/16) | 5.44 (2/16) | 1.86 (0/16) |
| geometry-none-s43 | 2.89 (1/16) | 4.07 (1/16) | 2.84 (1/16) | 1.93 (0/16) |
| geometry-none-s44 | 6.15 (2/16) | 6.12 (2/16) | 4.39 (1/16) | 6.01 (1/16) |
| geometry-frame-s42 | 14.49 (2/16) | 1.79 (0/16) | 11.79 (2/16) | 8.44 (2/16) |
| geometry-frame-s43 | 3.17 (1/16) | 3.27 (1/16) | 3.21 (1/16) | 6.34 (1/16) |
| geometry-frame-s44 | 4.04 (1/16) | 3.59 (1/16) | 11.04 (2/16) | 1.92 (0/16) |
| foundationpose (visual) | 11.78 (1/16) | 5.17 (0/16) | 5.25 (0/16) | 8.36 (1/16) |

## Per clip, mean over the 6 geometry checkpoints (mm)

| clip | static | attach-closed | dual | dual-hold |
|---|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 1.0 | 1.0 | 1.0 | 1.0 |
| asymmetric_partial_occlusion_03 | 0.6 | 0.6 | 0.6 | 0.6 |
| asymmetric_relative_motion_03 | 0.7 | 0.7 | 0.7 | 0.7 |
| asymmetric_release_retreat_03 | 1.1 | 1.1 | 1.1 | 1.1 |
| box_full_occlusion_03 | 16.5 | 37.5 | 55.0 | 37.0 |
| box_grasp_transport_03 | 0.8 | 0.8 | 0.8 | 0.8 |
| box_partial_occlusion_03 | 0.7 | 0.7 | 0.7 | 0.7 |
| box_relative_motion_03 | 0.6 | 0.6 | 0.6 | 0.6 |
| box_release_retreat_03 | 0.7 | 0.7 | 0.7 | 6.5 |
| box_release_retreat_05 | 0.7 | 0.7 | 0.7 | 0.9 |
| cylinder_full_occlusion_03 | 1.7 | 1.8 | 1.8 | 10.2 |
| cylinder_grasp_transport_03 | 44.9 | 24.0 | 19.0 | 1.7 |
| cylinder_grasp_transport_05 | 9.3 | 6.1 | 9.2 | 2.4 |
| cylinder_partial_occlusion_03 | 0.9 | 0.9 | 0.9 | 0.9 |
| cylinder_relative_motion_03 | 4.3 | 3.7 | 4.2 | 4.2 |
| cylinder_release_retreat_03 | 6.0 | 5.7 | 6.4 | 1.4 |
