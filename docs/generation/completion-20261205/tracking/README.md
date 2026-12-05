# Frozen tracker results across lighting and robots

Completed **408/408 model-sequence runs**; missing: 0. Each sequence is weighted equally within its robot/lighting group; the trained-model row averages three frozen training seeds.

Initialization supplies the true first-frame pose, which is excluded from tracking means. These results do not test registration or establish unbiased real-world performance. Dataset roles remain those in the supplied index.
Source commits and verified equivalence are recorded in results.json. An earlier commit is accepted only when the entire repository diff changes solely the offline analyze_newdata.py script; weights and source data are independently hashed.

| Robot | Lighting | Model | Sequences | Surface error mm | Rotation deg | ADD-S mm | Failed model-sequence runs |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| franka_panda | baseline | FoundationPose | 3 | 2.340 | 0.90 | 2.189 | 0/3 |
| franka_panda | baseline | geometry-none | 3 | 0.954 | 0.84 | 0.924 | 0/9 |
| franka_panda | weak_diffuse | FoundationPose | 3 | 2.577 | 1.01 | 2.308 | 0/3 |
| franka_panda | weak_diffuse | geometry-none | 3 | 1.281 | 1.14 | 1.189 | 0/9 |
| franka_panda | side | FoundationPose | 3 | 2.545 | 1.07 | 2.290 | 0/3 |
| franka_panda | side | geometry-none | 3 | 1.242 | 1.11 | 1.155 | 0/9 |
| omy | baseline | FoundationPose | 31 | 13.126 | 20.04 | 10.052 | 4/31 |
| omy | baseline | geometry-none | 31 | 8.074 | 15.74 | 5.278 | 13/93 |
| omy | weak_diffuse | FoundationPose | 31 | 14.346 | 19.81 | 10.224 | 4/31 |
| omy | weak_diffuse | geometry-none | 31 | 15.261 | 19.68 | 11.725 | 19/93 |
| omy | side | FoundationPose | 31 | 14.750 | 15.44 | 11.509 | 4/31 |
| omy | side | geometry-none | 31 | 19.602 | 19.72 | 15.802 | 19/93 |

Failure means average tracked-frame surface error > 10 mm or final-frame error > 50 mm. The failure denominator includes each model seed separately. Primary surface error uses declared mesh symmetries; raw rotation and ADD-S are supplementary.

## Paired lighting effect

Positive values mean higher error than the same physical parent under baseline lighting. Views of one parent are correlated observations.

| Robot | Light | Model | Parent pairs | Change in mean surface error mm |
| --- | --- | --- | ---: | ---: |
| franka_panda | weak_diffuse | foundationpose | 3 | +0.237 |
| franka_panda | weak_diffuse | geometry-none-s42 | 3 | +0.327 |
| franka_panda | weak_diffuse | geometry-none-s43 | 3 | +0.339 |
| franka_panda | weak_diffuse | geometry-none-s44 | 3 | +0.314 |
| franka_panda | side | foundationpose | 3 | +0.206 |
| franka_panda | side | geometry-none-s42 | 3 | +0.276 |
| franka_panda | side | geometry-none-s43 | 3 | +0.305 |
| franka_panda | side | geometry-none-s44 | 3 | +0.281 |
| omy | weak_diffuse | foundationpose | 31 | +1.221 |
| omy | weak_diffuse | geometry-none-s42 | 31 | +11.504 |
| omy | weak_diffuse | geometry-none-s43 | 31 | +0.236 |
| omy | weak_diffuse | geometry-none-s44 | 31 | +9.823 |
| omy | side | foundationpose | 31 | +1.625 |
| omy | side | geometry-none-s42 | 31 | +24.667 |
| omy | side | geometry-none-s43 | 31 | +7.052 |
| omy | side | geometry-none-s44 | 31 | +2.866 |

## Largest mean errors

| Sequence | Model | Mean surface error mm | Final error mm |
| --- | --- | ---: | ---: |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | geometry-none-s42 | 849.594 | 3762.618 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | geometry-none-s42 | 396.438 | 938.285 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | geometry-none-s44 | 277.302 | 385.187 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | foundationpose | 268.390 | 417.934 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | foundationpose | 225.238 | 313.489 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | foundationpose | 214.984 | 283.097 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | geometry-none-s44 | 154.547 | 1118.755 |
| omy_box_release_retreat_00_compact_desk__lighting_side | geometry-none-s43 | 141.927 | 251.353 |
| omy_box_release_retreat_00_compact_desk__lighting_weak_diffuse | geometry-none-s44 | 111.786 | 215.692 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_weak_diffuse | geometry-none-s43 | 110.022 | 191.503 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | geometry-none-s43 | 109.980 | 195.998 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead__lighting_side | geometry-none-s43 | 108.895 | 182.554 |
| omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | foundationpose | 99.026 | 167.484 |
| omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | foundationpose | 98.311 | 167.763 |
| omy_box_grasp_transport_00_compact_workbench_view_overhead | geometry-none-s42 | 90.481 | 171.352 |
| omy_box_grasp_transport_00_compact_workbench_view_overhead | foundationpose | 82.156 | 86.887 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | geometry-none-s42 | 81.366 | 1.289 |
| omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | geometry-none-s42 | 78.572 | 95.704 |
| omy_cylinder_grasp_transport_00_wide_arc_desk_view_overhead | geometry-none-s44 | 78.569 | 0.854 |
| omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | geometry-none-s42 | 70.465 | 57.696 |
