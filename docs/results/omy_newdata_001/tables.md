# New-data stress test (oracle-first-frame init)

Missing evaluations: 0.

## OMY-L (62 sequences)

| family | policy | all mm | grasp_transport | partial_occlusion | release_retreat | worst scenario change vs static | rot deg | ADD-S mm | failure clips |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| geometry-none | static | 17.43 | 39.94 | 1.05 | 9.94 |  | 19.70 | 13.76 | 38 |
| geometry-none | hide-hold | 9.83 | 20.56 | 1.05 | 7.44 | +0.00 | 15.19 | 7.10 | 34 |
| geometry-none | hide-carry | 9.18 | 20.86 | 1.05 | 4.82 | +0.00 | 15.92 | 6.50 | 29 |
| geometry-none | imm-corr | 6.95 | 15.07 | 0.81 | 4.51 | -0.24 | 12.29 | 4.73 | 19 |
| geometry-none | imm-bias-s | 7.75 | 17.46 | 0.71 | 4.48 | -0.34 | 15.88 | 5.39 | 24 |
| geometry-none | imm-bias-sf | 7.27 | 16.17 | 0.71 | 4.43 | -0.34 | 16.40 | 4.67 | 24 |
| FoundationPose | static | 14.55 | 33.32 | 3.24 | 5.42 |  | 17.62 | 10.87 | 8 |
| FoundationPose | hide-hold | 11.46 | 15.57 | 3.24 | 16.48 | +11.06 | 11.16 | 8.31 | 11 |
| FoundationPose | hide-carry | 9.77 | 20.34 | 3.24 | 4.84 | +0.00 | 11.02 | 7.21 | 9 |
| FoundationPose | imm-corr | 8.34 | 19.93 | 1.61 | 2.37 | -1.63 | 8.89 | 6.36 | 4 |
| FoundationPose | imm-bias-s | 6.19 | 14.11 | 1.37 | 2.39 | -1.87 | 6.12 | 4.52 | 4 |
| FoundationPose | imm-bias-sf | 5.88 | 13.37 | 1.37 | 2.25 | -1.87 | 6.66 | 4.47 | 4 |

## OMY-O (31 sequences)

| family | policy | all mm | grasp_transport | partial_occlusion | release_retreat | worst scenario change vs static | rot deg | ADD-S mm | failure clips |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| geometry-none | static | 8.07 | 17.84 | 1.02 | 4.76 |  | 15.74 | 5.28 | 13 |
| geometry-none | hide-hold | 7.11 | 14.75 | 1.02 | 5.20 | +0.44 | 13.15 | 4.79 | 15 |
| geometry-none | hide-carry | 7.21 | 14.89 | 1.02 | 5.38 | +0.62 | 15.76 | 4.69 | 15 |
| geometry-none | imm-corr | 6.95 | 15.32 | 0.81 | 4.23 | -0.21 | 12.22 | 4.77 | 10 |
| geometry-none | imm-bias-s | 5.79 | 12.83 | 0.68 | 3.44 | -0.34 | 10.47 | 4.03 | 9 |
| geometry-none | imm-bias-sf | 7.02 | 16.13 | 0.68 | 3.64 | -0.34 | 13.76 | 4.69 | 9 |
| FoundationPose | static | 13.13 | 30.41 | 3.93 | 3.24 |  | 20.04 | 10.05 | 4 |
| FoundationPose | hide-hold | 8.30 | 15.68 | 3.93 | 4.60 | +1.37 | 13.77 | 5.60 | 6 |
| FoundationPose | hide-carry | 10.04 | 20.35 | 3.93 | 4.90 | +1.67 | 14.10 | 7.21 | 6 |
| FoundationPose | imm-corr | 8.54 | 20.51 | 1.63 | 2.37 | -0.87 | 8.61 | 6.62 | 2 |
| FoundationPose | imm-bias-s | 7.36 | 17.44 | 1.47 | 2.26 | -0.98 | 10.25 | 5.23 | 2 |
| FoundationPose | imm-bias-sf | 7.00 | 16.47 | 1.47 | 2.18 | -1.05 | 8.65 | 5.06 | 2 |

## Franka (9 sequences)

| family | policy | all mm | grasp_transport | release_retreat | worst scenario change vs static | rot deg | ADD-S mm | failure clips |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| geometry-none | static | 1.16 | 1.14 | 1.19 |  | 1.03 | 1.09 | 0 |
| geometry-none | hide-hold | 1.16 | 1.14 | 1.19 | +0.00 | 1.03 | 1.09 | 0 |
| geometry-none | hide-carry | 1.16 | 1.14 | 1.19 | +0.00 | 1.03 | 1.09 | 0 |
| geometry-none | imm-corr | 1.13 | 1.09 | 1.20 | +0.01 | 0.93 | 1.07 | 0 |
| geometry-none | imm-bias-s | 1.21 | 1.14 | 1.33 | +0.15 | 1.07 | 1.13 | 0 |
| geometry-none | imm-bias-sf | 1.32 | 1.14 | 1.68 | +0.50 | 1.09 | 1.19 | 0 |
| FoundationPose | static | 2.49 | 2.36 | 2.75 |  | 1.00 | 2.26 | 0 |
| FoundationPose | hide-hold | 2.49 | 2.36 | 2.75 | +0.00 | 1.00 | 2.26 | 0 |
| FoundationPose | hide-carry | 2.49 | 2.36 | 2.75 | +0.00 | 1.00 | 2.26 | 0 |
| FoundationPose | imm-corr | 2.47 | 2.32 | 2.78 | +0.04 | 0.90 | 2.26 | 0 |
| FoundationPose | imm-bias-s | 2.39 | 2.19 | 2.78 | +0.04 | 0.91 | 2.16 | 0 |
| FoundationPose | imm-bias-sf | 2.75 | 2.19 | 3.85 | +1.10 | 0.93 | 2.31 | 0 |

## Lighting effect (derivative − original parent, mm; mean over pairs and family models)

| robot | family | policy | side − original | weak_diffuse − original | rot side / weak − original (deg) |
|---|---|---|---:|---:|---|
| omy | geometry-none | static | +11.53 | +7.19 | +3.97 / +3.93 |
| omy | geometry-none | hide-hold | +0.27 | +5.17 | +1.87 / +2.21 |
| omy | geometry-none | hide-carry | +0.56 | +3.38 | +0.31 / +0.01 |
| omy | geometry-none | imm-corr | +0.02 | -0.04 | +0.46 / -0.31 |
| omy | geometry-none | imm-bias-s | +2.89 | +1.02 | +4.86 / +5.95 |
| omy | geometry-none | imm-bias-sf | +0.37 | +0.14 | +3.00 / +2.27 |
| omy | FoundationPose | static | +1.62 | +1.22 | -4.61 / -0.23 |
| omy | FoundationPose | hide-hold | +3.19 | +3.14 | -2.99 / -2.23 |
| omy | FoundationPose | hide-carry | -0.24 | -0.29 | -3.49 / -2.67 |
| omy | FoundationPose | imm-corr | +0.07 | -0.48 | +0.22 / +0.33 |
| omy | FoundationPose | imm-bias-s | -0.66 | -1.69 | -2.83 / -5.42 |
| omy | FoundationPose | imm-bias-sf | -1.24 | -0.99 | -1.79 / -2.18 |
| franka | geometry-none | static | +0.29 | +0.33 | +0.26 / +0.29 |
| franka | geometry-none | hide-hold | +0.29 | +0.33 | +0.26 / +0.29 |
| franka | geometry-none | hide-carry | +0.29 | +0.33 | +0.26 / +0.29 |
| franka | geometry-none | imm-corr | +0.28 | +0.33 | +0.22 / +0.25 |
| franka | geometry-none | imm-bias-s | +0.32 | +0.34 | +0.30 / +0.30 |
| franka | geometry-none | imm-bias-sf | +0.45 | +0.56 | +0.31 / +0.32 |
| franka | FoundationPose | static | +0.21 | +0.24 | +0.18 / +0.12 |
| franka | FoundationPose | hide-hold | +0.21 | +0.24 | +0.18 / +0.12 |
| franka | FoundationPose | hide-carry | +0.21 | +0.24 | +0.18 / +0.12 |
| franka | FoundationPose | imm-corr | +0.21 | +0.24 | +0.15 / +0.09 |
| franka | FoundationPose | imm-bias-s | +0.30 | +0.30 | +0.30 / +0.24 |
| franka | FoundationPose | imm-bias-sf | +1.37 | +0.30 | +0.35 / +0.24 |

## Failure clips (mean > 10 mm or lost in final 50 frames)

| policy | model | sequence | group | mean mm | static mm | rot deg |
|---|---|---|---|---:|---:|---:|
| hide-carry | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 78.5 | 82.2 | 14.5 |
| hide-carry | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 78.2 | 98.3 | 15.6 |
| hide-carry | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 78.4 | 99.0 | 15.8 |
| hide-carry | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 116.7 | 225.2 | 35.9 |
| hide-carry | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 118.0 | 268.4 | 37.9 |
| hide-carry | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 117.7 | 215.0 | 36.1 |
| hide-carry | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left | OMY-O | 12.7 | 12.7 | 121.5 |
| hide-carry | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_side | OMY-L | 13.7 | 13.7 | 134.0 |
| hide-carry | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_weak_diffuse | OMY-L | 13.0 | 13.0 | 125.1 |
| hide-carry | foundationpose | omy_cylinder_partial_occlusion_00_pause_reverse_shelf_backdrop | OMY-O | 12.4 | 12.4 | 118.1 |
| hide-carry | foundationpose | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 13.9 | 7.5 | 20.2 |
| hide-carry | foundationpose | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 13.7 | 11.4 | 19.3 |
| hide-carry | foundationpose | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 13.3 | 7.0 | 27.7 |
| hide-carry | foundationpose | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 14.6 | 5.5 | 19.3 |
| hide-carry | foundationpose | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 14.8 | 6.1 | 20.7 |
| hide-carry | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 77.9 | 90.5 | 31.4 |
| hide-carry | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 77.8 | 78.6 | 30.3 |
| hide-carry | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 77.7 | 70.5 | 31.0 |
| hide-carry | geometry-none-s42 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 10.7 | 10.8 | 90.8 |
| hide-carry | geometry-none-s42 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 11.0 | 10.9 | 91.7 |
| hide-carry | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_weak_diffuse | OMY-L | 10.0 | 10.0 | 97.8 |
| hide-carry | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 66.6 | 81.4 | 19.9 |
| hide-carry | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 66.4 | 849.6 | 22.5 |
| hide-carry | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 305.4 | 396.4 | 35.2 |
| hide-carry | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 14.0 | 7.5 | 105.9 |
| hide-carry | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 14.1 | 15.7 | 104.2 |
| hide-carry | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 13.0 | 14.7 | 99.2 |
| hide-carry | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 52.2 | 40.4 | 14.4 |
| hide-carry | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 52.3 | 58.6 | 14.1 |
| hide-carry | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 81.9 | 40.6 | 32.0 |
| hide-carry | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk | OMY-O | 10.9 | 7.5 | 86.0 |
| hide-carry | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 11.4 | 10.7 | 86.0 |
| hide-carry | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 12.1 | 11.5 | 92.2 |
| hide-carry | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 66.7 | 110.0 | 19.4 |
| hide-carry | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 65.6 | 108.9 | 20.4 |
| hide-carry | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 66.0 | 110.0 | 19.8 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 11.3 | 12.7 | 61.1 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 10.6 | 15.6 | 60.8 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 12.7 | 15.6 | 99.0 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid | OMY-O | 10.2 | 10.2 | 76.0 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid__lighting_side | OMY-L | 14.2 | 14.2 | 134.1 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 20.4 | 17.2 | 139.4 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 18.9 | 17.2 | 133.1 |
| hide-carry | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 17.0 | 17.2 | 127.8 |
| hide-carry | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 77.2 | 39.7 | 30.5 |
| hide-carry | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 77.9 | 40.0 | 29.3 |
| hide-carry | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 77.4 | 39.8 | 30.5 |
| hide-carry | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk | OMY-O | 10.8 | 9.5 | 88.3 |
| hide-carry | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 10.8 | 10.2 | 77.8 |
| hide-carry | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_side | OMY-L | 10.2 | 10.2 | 101.1 |
| hide-carry | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_weak_diffuse | OMY-L | 10.2 | 10.2 | 101.1 |
| hide-carry | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 65.4 | 78.6 | 23.3 |
| hide-carry | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 115.9 | 154.5 | 31.2 |
| hide-carry | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 119.0 | 277.3 | 31.4 |
| hide-carry | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 14.7 | 12.9 | 113.8 |
| hide-carry | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 14.4 | 15.5 | 111.0 |
| hide-carry | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 12.2 | 8.7 | 72.4 |
| hide-carry | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 19.5 | 15.2 | 95.1 |
| hide-carry | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 16.3 | 15.3 | 114.5 |
| hide-hold | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 78.5 | 82.2 | 14.5 |
| hide-hold | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 78.2 | 98.3 | 15.6 |
| hide-hold | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 78.4 | 99.0 | 15.8 |
| hide-hold | foundationpose | omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid__lighting_side | OMY-L | 108.2 | 2.0 | 9.2 |
| hide-hold | foundationpose | omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid__lighting_weak_diffuse | OMY-L | 107.2 | 2.0 | 8.1 |
| hide-hold | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 66.2 | 225.2 | 27.0 |
| hide-hold | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 65.2 | 268.4 | 28.5 |
| hide-hold | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 65.0 | 215.0 | 27.9 |
| hide-hold | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left | OMY-O | 12.7 | 12.7 | 121.5 |
| hide-hold | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_side | OMY-L | 13.7 | 13.7 | 134.0 |
| hide-hold | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_weak_diffuse | OMY-L | 13.0 | 13.0 | 125.1 |
| hide-hold | foundationpose | omy_cylinder_partial_occlusion_00_pause_reverse_shelf_backdrop | OMY-O | 12.4 | 12.4 | 118.1 |
| hide-hold | foundationpose | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 13.0 | 7.5 | 21.5 |
| hide-hold | foundationpose | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 14.0 | 11.4 | 21.4 |
| hide-hold | foundationpose | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 14.7 | 7.0 | 21.7 |
| hide-hold | foundationpose | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 15.8 | 5.5 | 22.7 |
| hide-hold | foundationpose | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 15.9 | 6.1 | 23.2 |
| hide-hold | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 77.9 | 90.5 | 31.4 |
| hide-hold | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 77.8 | 78.6 | 30.3 |
| hide-hold | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 77.7 | 70.5 | 31.0 |
| hide-hold | geometry-none-s42 | omy_box_release_retreat_00_wide_arc_desk_view_oblique_mid__lighting_weak_diffuse | OMY-L | 108.4 | 1.4 | 8.4 |
| hide-hold | geometry-none-s42 | omy_cylinder_grasp_transport_00_pause_reverse_desk | OMY-O | 10.2 | 8.6 | 51.9 |
| hide-hold | geometry-none-s42 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 12.6 | 10.8 | 91.8 |
| hide-hold | geometry-none-s42 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 12.4 | 10.9 | 93.6 |
| hide-hold | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_weak_diffuse | OMY-L | 10.0 | 10.0 | 97.8 |
| hide-hold | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 66.6 | 81.4 | 19.9 |
| hide-hold | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 66.4 | 849.6 | 22.5 |
| hide-hold | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 377.1 | 396.4 | 24.1 |
| hide-hold | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 14.8 | 7.5 | 104.3 |
| hide-hold | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 17.2 | 14.7 | 95.5 |
| hide-hold | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 14.1 | 15.7 | 19.6 |
| hide-hold | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 13.3 | 14.7 | 16.6 |
| hide-hold | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 14.9 | 14.9 | 18.5 |
| hide-hold | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 52.2 | 40.4 | 14.4 |
| hide-hold | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 52.3 | 58.6 | 14.1 |
| hide-hold | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 81.9 | 40.6 | 32.0 |
| hide-hold | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 12.1 | 10.7 | 85.2 |
| hide-hold | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 12.5 | 11.5 | 90.5 |
| hide-hold | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 66.7 | 110.0 | 19.4 |
| hide-hold | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 65.6 | 108.9 | 20.4 |
| hide-hold | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 66.0 | 110.0 | 19.8 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 11.9 | 12.7 | 59.2 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 11.3 | 15.6 | 60.0 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 16.6 | 15.6 | 98.2 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid | OMY-O | 10.2 | 10.2 | 76.0 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid__lighting_side | OMY-L | 14.2 | 14.2 | 134.1 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 21.8 | 17.2 | 136.1 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 21.2 | 17.2 | 131.0 |
| hide-hold | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 21.9 | 17.2 | 121.9 |
| hide-hold | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 77.2 | 39.7 | 30.5 |
| hide-hold | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 77.9 | 40.0 | 29.3 |
| hide-hold | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 77.4 | 39.8 | 30.5 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk | OMY-O | 11.2 | 9.5 | 88.6 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 12.3 | 10.2 | 94.8 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 12.5 | 11.1 | 93.9 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_side | OMY-L | 10.2 | 10.2 | 101.1 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_weak_diffuse | OMY-L | 10.2 | 10.2 | 101.1 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 65.4 | 78.6 | 23.3 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 65.2 | 154.5 | 22.2 |
| hide-hold | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 65.4 | 277.3 | 22.1 |
| hide-hold | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 11.9 | 12.9 | 63.2 |
| hide-hold | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 14.6 | 15.5 | 111.0 |
| hide-hold | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 13.4 | 8.7 | 59.7 |
| hide-hold | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 19.5 | 15.2 | 95.1 |
| hide-hold | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 12.8 | 8.4 | 23.9 |
| hide-hold | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 15.0 | 15.3 | 56.3 |
| imm-bias-s | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 99.2 | 82.2 | 80.1 |
| imm-bias-s | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 84.0 | 98.3 | 83.5 |
| imm-bias-s | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 52.8 | 99.0 | 8.0 |
| imm-bias-s | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 69.1 | 225.2 | 82.2 |
| imm-bias-s | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 65.8 | 268.4 | 37.8 |
| imm-bias-s | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 65.3 | 215.0 | 37.7 |
| imm-bias-s | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 42.7 | 90.5 | 7.2 |
| imm-bias-s | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 43.1 | 78.6 | 7.5 |
| imm-bias-s | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 82.7 | 70.5 | 50.7 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 64.9 | 81.4 | 24.3 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 63.8 | 849.6 | 23.8 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 64.1 | 396.4 | 24.5 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 11.8 | 12.1 | 99.5 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 12.4 | 14.7 | 100.8 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 11.6 | 15.7 | 102.6 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 12.5 | 14.7 | 97.0 |
| imm-bias-s | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 12.5 | 14.9 | 105.8 |
| imm-bias-s | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 41.0 | 40.4 | 10.0 |
| imm-bias-s | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 79.6 | 58.6 | 47.7 |
| imm-bias-s | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 42.8 | 40.6 | 9.6 |
| imm-bias-s | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 10.4 | 11.5 | 93.2 |
| imm-bias-s | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 63.2 | 110.0 | 26.8 |
| imm-bias-s | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 63.6 | 108.9 | 28.7 |
| imm-bias-s | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 64.1 | 110.0 | 28.8 |
| imm-bias-s | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 11.8 | 15.6 | 101.1 |
| imm-bias-s | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 13.2 | 17.2 | 104.4 |
| imm-bias-s | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 12.3 | 17.2 | 103.1 |
| imm-bias-s | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 84.8 | 39.7 | 12.6 |
| imm-bias-s | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 264.6 | 40.0 | 20.0 |
| imm-bias-s | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 82.9 | 39.8 | 15.3 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 63.9 | 78.6 | 27.8 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 63.8 | 154.5 | 30.3 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 64.0 | 277.3 | 29.8 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 10.8 | 12.9 | 59.1 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 12.4 | 15.5 | 102.7 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 11.8 | 8.7 | 100.5 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 12.6 | 15.2 | 110.5 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 11.9 | 8.4 | 103.0 |
| imm-bias-s | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 12.4 | 15.3 | 108.9 |
| imm-bias-sf | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 93.5 | 82.2 | 79.2 |
| imm-bias-sf | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 56.7 | 98.3 | 13.9 |
| imm-bias-sf | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 49.3 | 99.0 | 9.2 |
| imm-bias-sf | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 65.0 | 225.2 | 33.2 |
| imm-bias-sf | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 66.9 | 268.4 | 89.7 |
| imm-bias-sf | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 80.3 | 215.0 | 90.6 |
| imm-bias-sf | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 83.3 | 90.5 | 48.3 |
| imm-bias-sf | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 88.5 | 78.6 | 52.8 |
| imm-bias-sf | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 79.7 | 70.5 | 47.8 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 70.3 | 81.4 | 82.8 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 64.7 | 849.6 | 22.7 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 67.1 | 396.4 | 65.2 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 11.1 | 12.1 | 99.9 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 11.4 | 14.7 | 102.0 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 11.5 | 15.7 | 101.8 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 11.7 | 14.7 | 97.5 |
| imm-bias-sf | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 18.2 | 14.9 | 95.5 |
| imm-bias-sf | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 54.3 | 40.4 | 33.8 |
| imm-bias-sf | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 87.7 | 58.6 | 51.5 |
| imm-bias-sf | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 87.1 | 40.6 | 51.8 |
| imm-bias-sf | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 10.1 | 10.7 | 88.9 |
| imm-bias-sf | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 117.8 | 110.0 | 67.7 |
| imm-bias-sf | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 64.3 | 108.9 | 28.7 |
| imm-bias-sf | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 70.1 | 110.0 | 63.7 |
| imm-bias-sf | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 11.6 | 15.6 | 103.0 |
| imm-bias-sf | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 13.0 | 17.2 | 99.6 |
| imm-bias-sf | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 12.3 | 17.2 | 103.2 |
| imm-bias-sf | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 75.9 | 39.7 | 38.9 |
| imm-bias-sf | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 85.3 | 40.0 | 45.7 |
| imm-bias-sf | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 72.2 | 39.8 | 38.6 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 10.2 | 11.1 | 88.3 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 64.8 | 78.6 | 32.9 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 64.5 | 154.5 | 32.6 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 64.4 | 277.3 | 29.2 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 12.2 | 12.9 | 107.2 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 11.8 | 15.5 | 103.8 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 12.2 | 8.7 | 103.3 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 12.7 | 15.2 | 111.3 |
| imm-bias-sf | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 11.7 | 8.4 | 102.0 |
| imm-corr | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 96.8 | 82.2 | 81.6 |
| imm-corr | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 96.7 | 98.3 | 82.9 |
| imm-corr | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 80.7 | 99.0 | 93.4 |
| imm-corr | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 108.6 | 225.2 | 92.5 |
| imm-corr | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 109.4 | 268.4 | 95.3 |
| imm-corr | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 108.7 | 215.0 | 95.6 |
| imm-corr | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 48.7 | 90.5 | 10.0 |
| imm-corr | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 48.9 | 78.6 | 10.1 |
| imm-corr | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 49.1 | 70.5 | 10.0 |
| imm-corr | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 70.3 | 81.4 | 23.3 |
| imm-corr | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 69.7 | 849.6 | 21.9 |
| imm-corr | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 69.5 | 396.4 | 21.2 |
| imm-corr | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 14.5 | 15.7 | 114.5 |
| imm-corr | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 14.0 | 14.7 | 108.4 |
| imm-corr | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 14.1 | 14.9 | 109.9 |
| imm-corr | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 49.9 | 40.4 | 11.7 |
| imm-corr | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 48.0 | 58.6 | 11.7 |
| imm-corr | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 50.2 | 40.6 | 10.8 |
| imm-corr | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 67.8 | 110.0 | 31.9 |
| imm-corr | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 67.3 | 108.9 | 34.9 |
| imm-corr | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 66.5 | 110.0 | 32.3 |
| imm-corr | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 14.3 | 17.2 | 109.0 |
| imm-corr | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 14.1 | 17.2 | 104.7 |
| imm-corr | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 14.4 | 17.2 | 110.4 |
| imm-corr | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 87.4 | 39.7 | 53.0 |
| imm-corr | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 81.9 | 40.0 | 51.9 |
| imm-corr | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 81.0 | 39.8 | 52.7 |
| imm-corr | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 115.8 | 78.6 | 49.1 |
| imm-corr | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 111.9 | 154.5 | 44.1 |
| imm-corr | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 113.1 | 277.3 | 45.2 |
| imm-corr | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 10.4 | 12.9 | 58.3 |
| imm-corr | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 10.8 | 15.5 | 58.1 |
| imm-corr | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 14.5 | 15.2 | 119.5 |
| imm-corr | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 13.8 | 8.4 | 115.9 |
| imm-corr | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 14.0 | 15.3 | 112.8 |
| static | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 82.2 | 82.2 | 105.1 |
| static | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 98.3 | 98.3 | 79.8 |
| static | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 99.0 | 99.0 | 85.2 |
| static | foundationpose | omy_box_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 39.8 | 39.8 | 66.8 |
| static | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 225.2 | 225.2 | 89.4 |
| static | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 268.4 | 268.4 | 85.1 |
| static | foundationpose | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 215.0 | 215.0 | 113.8 |
| static | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left | OMY-O | 12.7 | 12.7 | 121.5 |
| static | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_side | OMY-L | 13.7 | 13.7 | 134.0 |
| static | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_weak_diffuse | OMY-L | 13.0 | 13.0 | 125.1 |
| static | foundationpose | omy_cylinder_partial_occlusion_00_pause_reverse_shelf_backdrop | OMY-O | 12.4 | 12.4 | 118.1 |
| static | foundationpose | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 11.4 | 11.4 | 60.3 |
| static | geometry-none-s42 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_weak_diffuse | OMY-L | 51.1 | 51.1 | 11.8 |
| static | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 90.5 | 90.5 | 44.6 |
| static | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 78.6 | 78.6 | 14.9 |
| static | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 70.5 | 70.5 | 74.4 |
| static | geometry-none-s42 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 10.8 | 10.8 | 88.0 |
| static | geometry-none-s42 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 10.9 | 10.9 | 89.7 |
| static | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_weak_diffuse | OMY-L | 10.0 | 10.0 | 97.8 |
| static | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 81.4 | 81.4 | 50.4 |
| static | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 849.6 | 849.6 | 120.6 |
| static | geometry-none-s42 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 396.4 | 396.4 | 69.7 |
| static | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 12.1 | 12.1 | 63.3 |
| static | geometry-none-s42 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 14.7 | 14.7 | 104.1 |
| static | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 15.7 | 15.7 | 126.4 |
| static | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 14.7 | 14.7 | 114.0 |
| static | geometry-none-s42 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 14.9 | 14.9 | 115.6 |
| static | geometry-none-s43 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_side | OMY-L | 50.9 | 50.9 | 9.1 |
| static | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 40.4 | 40.4 | 9.3 |
| static | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 58.6 | 58.6 | 11.6 |
| static | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 40.6 | 40.6 | 9.2 |
| static | geometry-none-s43 | omy_box_release_retreat_00_compact_desk__lighting_side | OMY-L | 141.9 | 141.9 | 62.2 |
| static | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 10.7 | 10.7 | 87.4 |
| static | geometry-none-s43 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 11.5 | 11.5 | 93.8 |
| static | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 110.0 | 110.0 | 56.3 |
| static | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 108.9 | 108.9 | 51.0 |
| static | geometry-none-s43 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 110.0 | 110.0 | 53.7 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 12.7 | 12.7 | 60.7 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 15.6 | 15.6 | 107.0 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 15.6 | 15.6 | 106.7 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid | OMY-O | 10.2 | 10.2 | 76.0 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_compact_desk_view_oblique_mid__lighting_side | OMY-L | 14.2 | 14.2 | 134.1 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 17.2 | 17.2 | 132.9 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_side | OMY-L | 17.2 | 17.2 | 129.1 |
| static | geometry-none-s43 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 17.2 | 17.2 | 128.4 |
| static | geometry-none-s44 | omy_box_grasp_transport_00_compact_shelf_backdrop | OMY-O | 66.5 | 66.5 | 32.6 |
| static | geometry-none-s44 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_side | OMY-L | 64.7 | 64.7 | 12.8 |
| static | geometry-none-s44 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_weak_diffuse | OMY-L | 51.2 | 51.2 | 12.2 |
| static | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | OMY-O | 39.7 | 39.7 | 9.8 |
| static | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | OMY-L | 40.0 | 40.0 | 10.0 |
| static | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | OMY-L | 39.8 | 39.8 | 9.9 |
| static | geometry-none-s44 | omy_box_release_retreat_00_compact_desk__lighting_weak_diffuse | OMY-L | 111.8 | 111.8 | 25.7 |
| static | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_side | OMY-L | 10.2 | 10.2 | 74.2 |
| static | geometry-none-s44 | omy_cylinder_grasp_transport_00_pause_reverse_desk__lighting_weak_diffuse | OMY-L | 11.1 | 11.1 | 90.0 |
| static | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_side | OMY-L | 10.2 | 10.2 | 101.1 |
| static | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_oblique_right__lighting_weak_diffuse | OMY-L | 10.2 | 10.2 | 101.1 |
| static | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | OMY-O | 78.6 | 78.6 | 54.4 |
| static | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | OMY-L | 154.5 | 154.5 | 60.2 |
| static | geometry-none-s44 | omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | OMY-L | 277.3 | 277.3 | 106.8 |
| static | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk | OMY-O | 12.9 | 12.9 | 67.1 |
| static | geometry-none-s44 | omy_cylinder_release_retreat_00_compact_desk__lighting_side | OMY-L | 15.5 | 15.5 | 110.0 |
| static | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench | OMY-O | 15.2 | 15.2 | 115.5 |
| static | geometry-none-s44 | omy_cylinder_release_retreat_00_pause_reverse_workbench__lighting_weak_diffuse | OMY-L | 15.3 | 15.3 | 115.3 |
