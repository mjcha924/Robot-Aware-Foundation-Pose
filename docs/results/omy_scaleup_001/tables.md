# Stage 4b scale-up: held-out data and validation16

Missing evaluations: 0.
All held-out runs use oracle-first-frame init. FoundationPose is not retrained (reference).

## heldout-OMY (oracle), all: 36 sequences

| family | policy | all mm (s42/s43/s44) | grasp_transport | partial_occlusion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A | static | 8.47 (9.42/6.55/9.44) | 22.58 | 1.17 | 2.16 | 4.46 | 5.61 | 14 |
| A | hide-carry | 7.37 (7.93/6.47/7.72) | 19.29 | 1.17 | 2.16 | 4.29 | 4.82 | 9 |
| A | imm-corr | 6.20 (5.30/5.25/8.06) | 16.23 | 0.92 | 2.01 | 3.80 | 3.85 | 9 |
| A | imm-bias-sf | 7.68 (8.08/7.41/7.56) | 20.99 | 0.77 | 1.79 | 5.43 | 4.86 | 9 |
| B | static | 6.19 (7.23/5.01/6.33) | 16.26 | 1.17 | 1.11 | 4.40 | 3.84 | 9 |
| B | hide-carry | 6.17 (5.60/6.77/6.15) | 16.20 | 1.17 | 1.11 | 3.60 | 3.98 | 9 |
| B | imm-corr | 4.86 (4.94/4.78/4.85) | 12.63 | 0.94 | 1.06 | 2.42 | 2.96 | 9 |
| B | imm-bias-sf | 6.08 (6.18/4.45/7.62) | 16.50 | 0.80 | 1.10 | 3.80 | 3.85 | 9 |
| C | static | 8.15 (6.08/5.36/13.02) | 22.16 | 1.14 | 1.20 | 4.76 | 5.62 | 9 |
| C | hide-carry | 6.74 (7.17/6.13/6.91) | 17.91 | 1.14 | 1.20 | 3.55 | 4.35 | 9 |
| C | imm-corr | 6.33 (5.44/4.92/8.62) | 16.99 | 0.94 | 1.17 | 2.92 | 4.11 | 9 |
| C | imm-bias-sf | 7.78 (8.15/7.22/7.98) | 21.55 | 0.80 | 1.20 | 4.74 | 5.09 | 9 |
| FoundationPose | static | 10.49 | 24.94 | 3.78 | 1.69 | 20.50 | 6.02 | 6 |
| FoundationPose | hide-carry | 9.29 | 21.37 | 3.78 | 1.69 | 14.25 | 5.68 | 6 |
| FoundationPose | imm-corr | 9.13 | 24.33 | 1.54 | 1.49 | 9.10 | 5.70 | 3 |
| FoundationPose | imm-bias-sf | 6.95 | 18.07 | 1.38 | 1.42 | 5.29 | 4.50 | 3 |

Paired by seed (same policy), mm, negative = better: B − A, C − B, C − A

| policy | B − A | C − B | C − A |
|---|---|---|---|
| static | -2.28 (-2.19/-1.54/-3.11) | +1.96 (-1.15/+0.35/+6.69) | -0.31 (-3.33/-1.19/+3.58) |
| hide-carry | -1.20 (-2.33/+0.30/-1.57) | +0.57 (+1.58/-0.64/+0.76) | -0.63 (-0.75/-0.34/-0.81) |
| imm-corr | -1.35 (-0.36/-0.47/-3.21) | +1.47 (+0.50/+0.15/+3.76) | +0.12 (+0.14/-0.33/+0.55) |
| imm-bias-sf | -1.60 (-1.90/-2.96/+0.06) | +1.70 (+1.97/+2.77/+0.36) | +0.10 (+0.07/-0.19/+0.42) |

## heldout-OMY (oracle), without overhead camera (supplementary): 33 sequences

| family | policy | all mm (s42/s43/s44) | grasp_transport | partial_occlusion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A | static | 4.20 (3.02/2.91/6.67) | 11.64 | 1.17 | 2.16 | 2.90 | 3.32 | 5 |
| A | hide-carry | 1.46 (1.57/1.41/1.38) | 1.57 | 1.17 | 2.16 | 2.22 | 1.18 | 0 |
| A | imm-corr | 1.26 (1.34/1.24/1.21) | 1.45 | 0.92 | 2.01 | 1.90 | 1.08 | 0 |
| A | imm-bias-sf | 1.17 (1.19/1.14/1.18) | 1.54 | 0.77 | 1.79 | 1.79 | 1.01 | 0 |
| B | static | 1.14 (1.21/1.12/1.07) | 1.08 | 1.17 | 1.11 | 2.32 | 0.95 | 0 |
| B | hide-carry | 1.15 (1.21/1.11/1.11) | 1.11 | 1.17 | 1.11 | 2.32 | 0.95 | 0 |
| B | imm-corr | 0.98 (1.01/0.99/0.93) | 1.00 | 0.94 | 1.06 | 1.90 | 0.84 | 0 |
| B | imm-bias-sf | 0.95 (1.01/0.91/0.93) | 1.15 | 0.80 | 1.10 | 1.84 | 0.83 | 0 |
| C | static | 1.13 (1.13/1.10/1.14) | 1.06 | 1.14 | 1.20 | 2.08 | 0.95 | 0 |
| C | hide-carry | 1.13 (1.14/1.11/1.14) | 1.08 | 1.14 | 1.20 | 2.09 | 0.95 | 0 |
| C | imm-corr | 1.00 (1.00/0.99/1.02) | 1.02 | 0.94 | 1.17 | 1.79 | 0.87 | 0 |
| C | imm-bias-sf | 0.96 (0.95/0.94/0.99) | 1.12 | 0.80 | 1.20 | 1.69 | 0.84 | 0 |
| FoundationPose | static | 2.97 | 2.20 | 3.78 | 1.69 | 14.18 | 1.71 | 3 |
| FoundationPose | hide-carry | 3.01 | 2.36 | 3.78 | 1.69 | 14.15 | 1.70 | 3 |
| FoundationPose | imm-corr | 1.65 | 1.97 | 1.54 | 1.49 | 2.11 | 1.51 | 0 |
| FoundationPose | imm-bias-sf | 1.53 | 1.92 | 1.38 | 1.42 | 2.66 | 1.36 | 0 |

Paired by seed (same policy), mm, negative = better: B − A, C − B, C − A

| policy | B − A | C − B | C − A |
|---|---|---|---|
| static | -3.07 (-1.80/-1.80/-5.60) | -0.01 (-0.08/-0.01/+0.07) | -3.07 (-1.89/-1.81/-5.53) |
| hide-carry | -0.31 (-0.36/-0.30/-0.27) | -0.01 (-0.07/-0.00/+0.03) | -0.32 (-0.44/-0.30/-0.24) |
| imm-corr | -0.29 (-0.33/-0.25/-0.28) | +0.03 (-0.01/-0.01/+0.09) | -0.26 (-0.34/-0.25/-0.19) |
| imm-bias-sf | -0.22 (-0.18/-0.23/-0.25) | +0.01 (-0.07/+0.04/+0.05) | -0.21 (-0.24/-0.19/-0.19) |

## heldout-Franka (oracle), all: 3 sequences

| family | policy | all mm (s42/s43/s44) | grasp_transport | partial_occlusion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A | static | 0.88 (0.89/0.88/0.88) | 0.99 | 0.73 | 0.93 | 0.85 | 0.86 | 0 |
| A | hide-carry | 0.88 (0.89/0.88/0.88) | 0.99 | 0.73 | 0.93 | 0.85 | 0.86 | 0 |
| A | imm-corr | 0.83 (0.84/0.83/0.82) | 0.94 | 0.68 | 0.87 | 0.79 | 0.81 | 0 |
| A | imm-bias-sf | 0.97 (0.81/1.27/0.82) | 1.43 | 0.64 | 0.84 | 0.80 | 0.87 | 0 |
| B | static | 0.77 (0.89/0.69/0.74) | 0.92 | 0.60 | 0.80 | 0.80 | 0.76 | 0 |
| B | hide-carry | 0.77 (0.89/0.69/0.74) | 0.92 | 0.60 | 0.80 | 0.80 | 0.76 | 0 |
| B | imm-corr | 0.73 (0.85/0.63/0.71) | 0.88 | 0.54 | 0.77 | 0.73 | 0.71 | 0 |
| B | imm-bias-sf | 0.74 (0.84/0.64/0.72) | 0.90 | 0.54 | 0.77 | 0.76 | 0.72 | 0 |
| C | static | 0.63 (0.64/0.66/0.60) | 0.72 | 0.47 | 0.71 | 0.80 | 0.62 | 0 |
| C | hide-carry | 0.63 (0.64/0.66/0.60) | 0.72 | 0.47 | 0.71 | 0.80 | 0.62 | 0 |
| C | imm-corr | 0.60 (0.60/0.63/0.56) | 0.68 | 0.42 | 0.68 | 0.74 | 0.58 | 0 |
| C | imm-bias-sf | 0.57 (0.57/0.62/0.53) | 0.69 | 0.36 | 0.67 | 0.71 | 0.56 | 0 |
| FoundationPose | static | 2.17 | 2.42 | 2.03 | 2.04 | 1.05 | 2.05 | 0 |
| FoundationPose | hide-carry | 2.17 | 2.42 | 2.03 | 2.04 | 1.05 | 2.05 | 0 |
| FoundationPose | imm-corr | 2.13 | 2.38 | 1.98 | 2.02 | 1.00 | 2.02 | 0 |
| FoundationPose | imm-bias-sf | 1.87 | 2.17 | 1.56 | 1.87 | 0.93 | 1.77 | 0 |

Paired by seed (same policy), mm, negative = better: B − A, C − B, C − A

| policy | B − A | C − B | C − A |
|---|---|---|---|
| static | -0.11 (-0.00/-0.19/-0.14) | -0.14 (-0.25/-0.03/-0.14) | -0.25 (-0.25/-0.22/-0.28) |
| hide-carry | -0.11 (-0.00/-0.19/-0.14) | -0.14 (-0.25/-0.03/-0.14) | -0.25 (-0.25/-0.22/-0.28) |
| imm-corr | -0.10 (+0.01/-0.19/-0.12) | -0.14 (-0.26/-0.00/-0.14) | -0.23 (-0.24/-0.20/-0.26) |
| imm-bias-sf | -0.23 (+0.03/-0.63/-0.09) | -0.16 (-0.27/-0.02/-0.19) | -0.39 (-0.25/-0.65/-0.28) |

## val16 (oracle), all: 16 sequences

| family | policy | all mm (s42/s43/s44) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | static | 4.08 (3.19/2.89/6.15) | 9.00 | 7.69 | 0.70 | 1.85 | 2.23 | 7.42 | 2.23 | 4 |
| A | hide-carry | 1.91 (1.22/3.35/1.15) | 0.97 | 1.42 | 0.70 | 1.85 | 3.83 | 6.02 | 0.96 | 1 |
| A | imm-corr | 1.40 (1.38/1.41/1.41) | 0.62 | 1.34 | 0.55 | 2.80 | 1.44 | 4.35 | 1.00 | 0 |
| A | imm-bias-sf | 1.17 (1.17/1.23/1.12) | 0.54 | 1.48 | 0.56 | 1.65 | 1.29 | 3.44 | 0.91 | 0 |
| B | static | 5.03 (2.02/7.71/5.36) | 24.48 | 4.00 | 0.71 | 1.79 | 2.00 | 10.57 | 2.24 | 4 |
| B | hide-carry | 2.98 (6.31/1.30/1.34) | 0.89 | 1.53 | 0.71 | 1.79 | 8.08 | 5.09 | 2.07 | 1 |
| B | imm-corr | 1.43 (1.38/1.33/1.58) | 0.86 | 1.26 | 0.53 | 2.87 | 1.48 | 4.23 | 1.02 | 0 |
| B | imm-bias-sf | 1.26 (1.22/1.18/1.39) | 0.62 | 1.69 | 0.58 | 1.81 | 1.25 | 3.64 | 0.96 | 0 |
| C | static | 5.43 (8.05/4.08/4.17) | 27.68 | 4.45 | 0.69 | 1.72 | 1.65 | 11.04 | 2.63 | 6 |
| C | hide-carry | 3.95 (3.86/1.27/6.71) | 0.83 | 2.32 | 0.69 | 1.72 | 11.24 | 7.49 | 2.26 | 3 |
| C | imm-corr | 1.46 (1.41/1.47/1.50) | 0.86 | 1.52 | 0.53 | 2.76 | 1.42 | 4.04 | 1.05 | 0 |
| C | imm-bias-sf | 1.36 (1.42/1.40/1.25) | 0.73 | 2.15 | 0.55 | 1.71 | 1.21 | 3.89 | 1.02 | 0 |

Paired by seed (same policy), mm, negative = better: B − A, C − B, C − A

| policy | B − A | C − B | C − A |
|---|---|---|---|
| static | +0.95 (-1.17/+4.82/-0.80) | +0.41 (+6.03/-3.62/-1.19) | +1.35 (+4.86/+1.19/-1.99) |
| hide-carry | +1.07 (+5.09/-2.05/+0.18) | +0.96 (-2.45/-0.03/+5.37) | +2.04 (+2.64/-2.08/+5.56) |
| imm-corr | +0.03 (-0.00/-0.07/+0.17) | +0.03 (+0.03/+0.14/-0.09) | +0.06 (+0.03/+0.06/+0.08) |
| imm-bias-sf | +0.09 (+0.05/-0.05/+0.26) | +0.10 (+0.20/+0.23/-0.13) | +0.18 (+0.25/+0.17/+0.13) |

## val16 (registered), all: 16 sequences

| family | policy | all mm (s42/s43/s44) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | static | 5.03 (5.80/2.91/6.38) | 16.34 | 7.43 | 0.69 | 1.84 | 2.62 | 9.15 | 2.59 | 5 |
| A | hide-carry | 1.23 (1.20/1.28/1.23) | 0.85 | 1.52 | 0.69 | 1.84 | 1.09 | 3.94 | 0.92 | 0 |
| A | imm-corr | 1.41 (1.39/1.41/1.42) | 0.63 | 1.33 | 0.56 | 2.82 | 1.45 | 4.38 | 1.01 | 0 |
| A | imm-bias-sf | 1.28 (1.28/1.32/1.24) | 0.63 | 1.59 | 0.70 | 1.76 | 1.36 | 3.54 | 1.01 | 0 |
| B | static | 3.24 (2.24/2.86/4.61) | 9.61 | 3.96 | 0.72 | 1.79 | 2.31 | 7.24 | 1.54 | 2 |
| B | hide-carry | 1.30 (1.25/1.28/1.37) | 0.84 | 1.67 | 0.72 | 1.79 | 1.24 | 4.14 | 0.96 | 0 |
| B | imm-corr | 1.44 (1.40/1.34/1.59) | 0.89 | 1.26 | 0.55 | 2.88 | 1.49 | 4.25 | 1.03 | 0 |
| B | imm-bias-sf | 1.32 (1.26/1.31/1.39) | 0.67 | 1.77 | 0.70 | 1.77 | 1.33 | 3.49 | 1.04 | 0 |
| C | static | 5.15 (8.23/1.81/5.41) | 25.28 | 4.47 | 0.69 | 1.71 | 1.69 | 11.76 | 2.00 | 5 |
| C | hide-carry | 1.43 (1.80/1.27/1.21) | 0.86 | 2.34 | 0.69 | 1.71 | 1.13 | 4.30 | 0.95 | 1 |
| C | imm-corr | 1.47 (1.42/1.48/1.51) | 0.87 | 1.53 | 0.54 | 2.76 | 1.43 | 4.04 | 1.06 | 0 |
| C | imm-bias-sf | 1.38 (1.29/1.51/1.33) | 0.70 | 2.04 | 0.67 | 1.83 | 1.25 | 3.53 | 1.09 | 0 |

Paired by seed (same policy), mm, negative = better: B − A, C − B, C − A

| policy | B − A | C − B | C − A |
|---|---|---|---|
| static | -1.79 (-3.56/-0.05/-1.77) | +1.91 (+5.99/-1.05/+0.80) | +0.12 (+2.43/-1.10/-0.98) |
| hide-carry | +0.07 (+0.06/+0.00/+0.14) | +0.12 (+0.55/-0.02/-0.16) | +0.19 (+0.60/-0.01/-0.02) |
| imm-corr | +0.03 (+0.01/-0.07/+0.17) | +0.03 (+0.02/+0.14/-0.08) | +0.06 (+0.03/+0.07/+0.08) |
| imm-bias-sf | +0.04 (-0.02/-0.01/+0.16) | +0.05 (+0.03/+0.20/-0.06) | +0.10 (+0.01/+0.19/+0.10) |

## validation16 criteria per family (own static): c1 full_occlusion better for every seed; c2 no visible scenario worse by > 0.5 mm

| init | family | policy | c1 | c2 (worst visible change) |
|---|---|---|---|---|
| oracle | A | hide-carry | Y | n (+6.20) |
| oracle | A | imm-corr | Y | n (+1.11) |
| oracle | A | imm-bias-sf | Y | Y (-0.08) |
| oracle | B | hide-carry | Y | n (+19.74) |
| oracle | B | imm-corr | Y | n (+1.46) |
| oracle | B | imm-bias-sf | Y | Y (+0.18) |
| oracle | C | hide-carry | Y | n (+21.88) |
| oracle | C | imm-corr | Y | n (+1.13) |
| oracle | C | imm-bias-sf | Y | Y (+0.09) |
| registered | A | hide-carry | Y | Y (+0.00) |
| registered | A | imm-corr | Y | n (+1.12) |
| registered | A | imm-bias-sf | Y | Y (+0.06) |
| registered | B | hide-carry | Y | Y (+0.00) |
| registered | B | imm-corr | Y | n (+1.47) |
| registered | B | imm-bias-sf | Y | Y (+0.17) |
| registered | C | hide-carry | Y | Y (+0.00) |
| registered | C | imm-corr | Y | n (+1.15) |
| registered | C | imm-bias-sf | Y | Y (+0.27) |

## Failure clips (mean > 10 mm or lost in final 50 frames)

| set | init | policy | model | sequence | mean mm | rot deg |
|---|---|---|---|---|---:|---:|
| heldout-OMY | oracle | hide-carry | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | 78.5 | 14.5 |
| heldout-OMY | oracle | hide-carry | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 78.2 | 15.6 |
| heldout-OMY | oracle | hide-carry | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 78.4 | 15.8 |
| heldout-OMY | oracle | hide-carry | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left | 12.7 | 121.5 |
| heldout-OMY | oracle | hide-carry | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_side | 13.7 | 134.0 |
| heldout-OMY | oracle | hide-carry | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_weak_diffuse | 13.0 | 125.1 |
| heldout-OMY | oracle | hide-carry | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 68.8 | 18.4 |
| heldout-OMY | oracle | hide-carry | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 46.0 | 13.3 |
| heldout-OMY | oracle | hide-carry | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 46.8 | 14.1 |
| heldout-OMY | oracle | hide-carry | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 78.6 | 18.2 |
| heldout-OMY | oracle | hide-carry | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 75.9 | 17.4 |
| heldout-OMY | oracle | hide-carry | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 52.5 | 16.3 |
| heldout-OMY | oracle | hide-carry | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 79.4 | 31.5 |
| heldout-OMY | oracle | hide-carry | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 52.7 | 14.5 |
| heldout-OMY | oracle | hide-carry | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 52.5 | 14.7 |
| heldout-OMY | oracle | hide-carry | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 79.6 | 17.2 |
| heldout-OMY | oracle | hide-carry | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 62.9 | 36.5 |
| heldout-OMY | oracle | hide-carry | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 78.2 | 29.8 |
| heldout-OMY | oracle | hide-carry | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 52.6 | 14.4 |
| heldout-OMY | oracle | hide-carry | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 79.0 | 16.5 |
| heldout-OMY | oracle | hide-carry | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 52.4 | 15.0 |
| heldout-OMY | oracle | hide-carry | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 79.1 | 16.2 |
| heldout-OMY | oracle | hide-carry | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 52.5 | 14.5 |
| heldout-OMY | oracle | hide-carry | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 79.5 | 16.5 |
| heldout-OMY | oracle | hide-carry | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 77.9 | 31.4 |
| heldout-OMY | oracle | hide-carry | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 77.8 | 30.3 |
| heldout-OMY | oracle | hide-carry | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 77.7 | 31.0 |
| heldout-OMY | oracle | hide-carry | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 52.2 | 14.4 |
| heldout-OMY | oracle | hide-carry | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 52.3 | 14.1 |
| heldout-OMY | oracle | hide-carry | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 81.9 | 32.0 |
| heldout-OMY | oracle | hide-carry | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 77.2 | 30.5 |
| heldout-OMY | oracle | hide-carry | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 77.9 | 29.3 |
| heldout-OMY | oracle | hide-carry | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 77.4 | 30.5 |
| heldout-OMY | oracle | imm-bias-sf | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | 93.5 | 79.2 |
| heldout-OMY | oracle | imm-bias-sf | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 56.7 | 13.9 |
| heldout-OMY | oracle | imm-bias-sf | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 49.3 | 9.2 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 46.5 | 11.7 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 72.0 | 16.0 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 70.5 | 13.7 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 46.2 | 11.8 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 58.9 | 26.9 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 25.0 | 6.1 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 88.3 | 53.4 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 73.3 | 46.9 |
| heldout-OMY | oracle | imm-bias-sf | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 82.2 | 41.4 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 51.6 | 31.3 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 86.4 | 49.8 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 124.2 | 19.1 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 60.7 | 66.3 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 80.6 | 48.0 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 87.3 | 52.7 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 48.5 | 12.5 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 122.0 | 15.8 |
| heldout-OMY | oracle | imm-bias-sf | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 84.3 | 49.6 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 83.3 | 48.3 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 88.5 | 52.8 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 79.7 | 47.8 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 54.3 | 33.8 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 87.7 | 51.5 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 87.1 | 51.8 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 75.9 | 38.9 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 85.3 | 45.7 |
| heldout-OMY | oracle | imm-bias-sf | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 72.2 | 38.6 |
| heldout-OMY | oracle | imm-corr | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | 96.8 | 81.6 |
| heldout-OMY | oracle | imm-corr | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 96.7 | 82.9 |
| heldout-OMY | oracle | imm-corr | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 80.7 | 93.4 |
| heldout-OMY | oracle | imm-corr | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 48.2 | 8.2 |
| heldout-OMY | oracle | imm-corr | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 48.1 | 8.3 |
| heldout-OMY | oracle | imm-corr | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 48.4 | 8.4 |
| heldout-OMY | oracle | imm-corr | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 47.0 | 8.8 |
| heldout-OMY | oracle | imm-corr | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 46.2 | 7.6 |
| heldout-OMY | oracle | imm-corr | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 46.0 | 8.1 |
| heldout-OMY | oracle | imm-corr | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 48.0 | 7.9 |
| heldout-OMY | oracle | imm-corr | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 47.7 | 7.7 |
| heldout-OMY | oracle | imm-corr | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 48.3 | 8.3 |
| heldout-OMY | oracle | imm-corr | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 61.4 | 38.3 |
| heldout-OMY | oracle | imm-corr | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 50.9 | 14.7 |
| heldout-OMY | oracle | imm-corr | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 50.6 | 15.7 |
| heldout-OMY | oracle | imm-corr | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 46.5 | 8.7 |
| heldout-OMY | oracle | imm-corr | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 53.1 | 13.3 |
| heldout-OMY | oracle | imm-corr | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 45.2 | 8.9 |
| heldout-OMY | oracle | imm-corr | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 115.2 | 14.8 |
| heldout-OMY | oracle | imm-corr | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 47.3 | 7.8 |
| heldout-OMY | oracle | imm-corr | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 113.9 | 15.7 |
| heldout-OMY | oracle | imm-corr | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 48.7 | 10.0 |
| heldout-OMY | oracle | imm-corr | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 48.9 | 10.1 |
| heldout-OMY | oracle | imm-corr | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 49.1 | 10.0 |
| heldout-OMY | oracle | imm-corr | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 49.9 | 11.7 |
| heldout-OMY | oracle | imm-corr | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 48.0 | 11.7 |
| heldout-OMY | oracle | imm-corr | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 50.2 | 10.8 |
| heldout-OMY | oracle | imm-corr | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 87.4 | 53.0 |
| heldout-OMY | oracle | imm-corr | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 81.9 | 51.9 |
| heldout-OMY | oracle | imm-corr | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 81.0 | 52.7 |
| heldout-OMY | oracle | static | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead | 82.2 | 105.1 |
| heldout-OMY | oracle | static | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 98.3 | 79.8 |
| heldout-OMY | oracle | static | foundationpose | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 99.0 | 85.2 |
| heldout-OMY | oracle | static | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left | 12.7 | 121.5 |
| heldout-OMY | oracle | static | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_side | 13.7 | 134.0 |
| heldout-OMY | oracle | static | foundationpose | omy_cylinder_partial_occlusion_00_compact_desk_view_oblique_left__lighting_weak_diffuse | 13.0 | 125.1 |
| heldout-OMY | oracle | static | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 92.2 | 63.9 |
| heldout-OMY | oracle | static | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 66.4 | 67.2 |
| heldout-OMY | oracle | static | geometry-B-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 61.7 | 11.7 |
| heldout-OMY | oracle | static | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 38.9 | 8.1 |
| heldout-OMY | oracle | static | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 45.1 | 9.4 |
| heldout-OMY | oracle | static | geometry-B-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 59.6 | 10.1 |
| heldout-OMY | oracle | static | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 89.4 | 54.8 |
| heldout-OMY | oracle | static | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 51.3 | 9.2 |
| heldout-OMY | oracle | static | geometry-B-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 51.6 | 10.6 |
| heldout-OMY | oracle | static | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 40.0 | 11.7 |
| heldout-OMY | oracle | static | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 101.3 | 67.8 |
| heldout-OMY | oracle | static | geometry-C-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 40.4 | 11.4 |
| heldout-OMY | oracle | static | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 39.8 | 8.6 |
| heldout-OMY | oracle | static | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 76.2 | 13.6 |
| heldout-OMY | oracle | static | geometry-C-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 40.5 | 8.4 |
| heldout-OMY | oracle | static | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 175.5 | 89.3 |
| heldout-OMY | oracle | static | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 126.2 | 54.5 |
| heldout-OMY | oracle | static | geometry-C-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 129.3 | 43.3 |
| heldout-OMY | oracle | static | geometry-none-s42 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_weak_diffuse | 51.1 | 11.8 |
| heldout-OMY | oracle | static | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 90.5 | 44.6 |
| heldout-OMY | oracle | static | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 78.6 | 14.9 |
| heldout-OMY | oracle | static | geometry-none-s42 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 70.5 | 74.4 |
| heldout-OMY | oracle | static | geometry-none-s43 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_side | 50.9 | 9.1 |
| heldout-OMY | oracle | static | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 40.4 | 9.3 |
| heldout-OMY | oracle | static | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 58.6 | 11.6 |
| heldout-OMY | oracle | static | geometry-none-s43 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 40.6 | 9.2 |
| heldout-OMY | oracle | static | geometry-none-s44 | omy_box_grasp_transport_00_compact_shelf_backdrop | 66.5 | 32.6 |
| heldout-OMY | oracle | static | geometry-none-s44 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_side | 64.7 | 12.8 |
| heldout-OMY | oracle | static | geometry-none-s44 | omy_box_grasp_transport_00_compact_shelf_backdrop__lighting_weak_diffuse | 51.2 | 12.2 |
| heldout-OMY | oracle | static | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead | 39.7 | 9.8 |
| heldout-OMY | oracle | static | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_side | 40.0 | 10.0 |
| heldout-OMY | oracle | static | geometry-none-s44 | omy_box_grasp_transport_00_compact_workbench_view_overhead__lighting_weak_diffuse | 39.8 | 9.9 |
| val16 | oracle | hide-carry | geometry-B-s42 | box_release_retreat_03 | 82.7 | 48.3 |
| val16 | oracle | hide-carry | geometry-C-s42 | box_grasp_transport_03 | 10.4 | 29.2 |
| val16 | oracle | hide-carry | geometry-C-s42 | box_release_retreat_03 | 33.7 | 102.9 |
| val16 | oracle | hide-carry | geometry-C-s44 | box_release_retreat_03 | 89.6 | 53.3 |
| val16 | oracle | hide-carry | geometry-none-s43 | box_release_retreat_03 | 33.8 | 102.7 |
| val16 | oracle | static | geometry-B-s43 | box_full_occlusion_03 | 35.1 | 76.7 |
| val16 | oracle | static | geometry-B-s43 | cylinder_full_occlusion_03 | 58.7 | 91.9 |
| val16 | oracle | static | geometry-B-s44 | box_full_occlusion_03 | 42.2 | 133.5 |
| val16 | oracle | static | geometry-B-s44 | cylinder_grasp_transport_03 | 15.7 | 6.0 |
| val16 | oracle | static | geometry-C-s42 | box_full_occlusion_03 | 42.6 | 134.7 |
| val16 | oracle | static | geometry-C-s42 | cylinder_full_occlusion_03 | 51.5 | 89.3 |
| val16 | oracle | static | geometry-C-s42 | cylinder_grasp_transport_03 | 15.5 | 7.2 |
| val16 | oracle | static | geometry-C-s43 | cylinder_full_occlusion_03 | 29.0 | 27.7 |
| val16 | oracle | static | geometry-C-s43 | cylinder_grasp_transport_03 | 15.3 | 4.7 |
| val16 | oracle | static | geometry-C-s44 | box_full_occlusion_03 | 34.7 | 73.1 |
| val16 | oracle | static | geometry-none-s42 | cylinder_grasp_transport_03 | 28.2 | 13.2 |
| val16 | oracle | static | geometry-none-s43 | cylinder_grasp_transport_03 | 15.6 | 6.2 |
| val16 | oracle | static | geometry-none-s44 | box_full_occlusion_03 | 44.7 | 133.2 |
| val16 | oracle | static | geometry-none-s44 | cylinder_grasp_transport_03 | 31.0 | 12.6 |
| val16 | registered | hide-carry | geometry-C-s42 | box_grasp_transport_03 | 10.4 | 29.2 |
| val16 | registered | static | geometry-B-s43 | cylinder_grasp_transport_03 | 15.2 | 6.0 |
| val16 | registered | static | geometry-B-s44 | box_full_occlusion_03 | 40.8 | 129.9 |
| val16 | registered | static | geometry-C-s42 | box_full_occlusion_03 | 45.1 | 135.0 |
| val16 | registered | static | geometry-C-s42 | cylinder_full_occlusion_03 | 51.5 | 88.9 |
| val16 | registered | static | geometry-C-s42 | cylinder_grasp_transport_03 | 15.5 | 6.9 |
| val16 | registered | static | geometry-C-s44 | box_full_occlusion_03 | 43.4 | 131.4 |
| val16 | registered | static | geometry-C-s44 | cylinder_grasp_transport_03 | 15.6 | 4.6 |
| val16 | registered | static | geometry-none-s42 | box_full_occlusion_03 | 46.0 | 77.4 |
| val16 | registered | static | geometry-none-s42 | cylinder_grasp_transport_03 | 25.6 | 16.3 |
| val16 | registered | static | geometry-none-s43 | cylinder_grasp_transport_03 | 15.9 | 6.4 |
| val16 | registered | static | geometry-none-s44 | box_full_occlusion_03 | 44.8 | 133.4 |
| val16 | registered | static | geometry-none-s44 | cylinder_grasp_transport_03 | 31.1 | 12.1 |
