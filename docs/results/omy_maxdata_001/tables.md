# Max-data retrain: validation16 and test16 (test16 = SECOND USE, approved 2026-12-06)

Missing evaluations: 0.

## val16 (oracle)

| family | policy | all mm (s42/s43/s44) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | static | 4.08 (3.19/2.89/6.15) | 9.00 | 7.69 | 0.70 | 1.85 | 2.23 | 7.42 | 2.23 | 4 |
| A | hide-carry | 1.91 (1.22/3.35/1.15) | 0.97 | 1.42 | 0.70 | 1.85 | 3.83 | 6.02 | 0.96 | 1 |
| A | imm-corr | 1.40 (1.38/1.41/1.41) | 0.62 | 1.34 | 0.55 | 2.80 | 1.44 | 4.35 | 1.00 | 0 |
| A | imm-bias-sf | 1.17 (1.17/1.23/1.12) | 0.54 | 1.48 | 0.56 | 1.65 | 1.29 | 3.44 | 0.91 | 0 |
| C | static | 5.43 (8.05/4.08/4.17) | 27.68 | 4.45 | 0.69 | 1.72 | 1.65 | 11.04 | 2.63 | 6 |
| C | hide-carry | 3.95 (3.86/1.27/6.71) | 0.83 | 2.32 | 0.69 | 1.72 | 11.24 | 7.49 | 2.26 | 3 |
| C | imm-corr | 1.46 (1.41/1.47/1.50) | 0.86 | 1.52 | 0.53 | 2.76 | 1.42 | 4.04 | 1.05 | 0 |
| C | imm-bias-sf | 1.36 (1.42/1.40/1.25) | 0.73 | 2.15 | 0.55 | 1.71 | 1.21 | 3.89 | 1.02 | 0 |
| D | static | 2.24 (2.32/2.73/1.68) | 2.96 | 3.56 | 0.76 | 1.98 | 1.88 | 4.88 | 1.42 | 1 |
| D | hide-carry | 1.92 (1.35/3.28/1.13) | 0.72 | 1.47 | 0.76 | 1.98 | 3.80 | 6.21 | 0.95 | 1 |
| D | imm-corr | 3.07 (1.53/1.41/6.26) | 13.55 | 1.43 | 0.59 | 2.93 | 1.44 | 4.68 | 2.38 | 1 |
| D | imm-bias-sf | 1.30 (1.42/1.23/1.24) | 0.68 | 1.85 | 0.57 | 1.81 | 1.23 | 3.63 | 0.98 | 0 |

Paired by seed (same policy), mm, negative = better

| policy | D − A | D − C | C − A |
|---|---|---|---|
| static | -1.84 (-0.87/-0.17/-4.48) | -3.19 (-5.73/-1.36/-2.49) | +1.35 (+4.86/+1.19/-1.99) |
| hide-carry | +0.01 (+0.13/-0.07/-0.03) | -2.03 (-2.51/+2.01/-5.58) | +2.04 (+2.64/-2.08/+5.56) |
| imm-corr | +1.67 (+0.15/+0.01/+4.85) | +1.61 (+0.12/-0.06/+4.77) | +0.06 (+0.03/+0.06/+0.08) |
| imm-bias-sf | +0.12 (+0.25/+0.00/+0.12) | -0.06 (+0.00/-0.17/-0.01) | +0.18 (+0.25/+0.17/+0.13) |

| family | policy | c1 (full_occlusion better than own static, every seed) | c2 (worst visible scenario change ≤ 0.5 mm) |
|---|---|---|---|
| A | hide-carry | Y | n (+6.20) |
| A | imm-corr | Y | n (+1.11) |
| A | imm-bias-sf | Y | Y (-0.08) |
| C | hide-carry | Y | n (+21.88) |
| C | imm-corr | Y | n (+1.13) |
| C | imm-bias-sf | Y | Y (+0.09) |
| D | hide-carry | Y | n (+7.35) |
| D | imm-corr | n | n (+1.34) |
| D | imm-bias-sf | Y | Y (+0.04) |

## val16 (registered)

| family | policy | all mm (s42/s43/s44) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | static | 5.03 (5.80/2.91/6.38) | 16.34 | 7.43 | 0.69 | 1.84 | 2.62 | 9.15 | 2.59 | 5 |
| A | hide-carry | 1.23 (1.20/1.28/1.23) | 0.85 | 1.52 | 0.69 | 1.84 | 1.09 | 3.94 | 0.92 | 0 |
| A | imm-corr | 1.41 (1.39/1.41/1.42) | 0.63 | 1.33 | 0.56 | 2.82 | 1.45 | 4.38 | 1.01 | 0 |
| A | imm-bias-sf | 1.28 (1.28/1.32/1.24) | 0.63 | 1.59 | 0.70 | 1.76 | 1.36 | 3.54 | 1.01 | 0 |
| C | static | 5.15 (8.23/1.81/5.41) | 25.28 | 4.47 | 0.69 | 1.71 | 1.69 | 11.76 | 2.00 | 5 |
| C | hide-carry | 1.43 (1.80/1.27/1.21) | 0.86 | 2.34 | 0.69 | 1.71 | 1.13 | 4.30 | 0.95 | 1 |
| C | imm-corr | 1.47 (1.42/1.48/1.51) | 0.87 | 1.53 | 0.54 | 2.76 | 1.43 | 4.04 | 1.06 | 0 |
| C | imm-bias-sf | 1.38 (1.29/1.51/1.33) | 0.70 | 2.04 | 0.67 | 1.83 | 1.25 | 3.53 | 1.09 | 0 |
| D | static | 2.15 (2.07/2.76/1.63) | 2.91 | 3.13 | 0.75 | 1.97 | 1.99 | 5.00 | 1.36 | 1 |
| D | hide-carry | 1.94 (1.37/1.26/3.19) | 0.67 | 1.51 | 0.75 | 1.97 | 3.87 | 6.25 | 0.95 | 1 |
| D | imm-corr | 3.09 (1.54/1.45/6.27) | 13.57 | 1.43 | 0.61 | 2.98 | 1.44 | 4.68 | 2.40 | 1 |
| D | imm-bias-sf | 1.44 (1.65/1.31/1.35) | 0.73 | 2.11 | 0.69 | 1.92 | 1.32 | 4.42 | 1.06 | 0 |

Paired by seed (same policy), mm, negative = better

| policy | D − A | D − C | C − A |
|---|---|---|---|
| static | -2.88 (-3.73/-0.15/-4.75) | -3.00 (-6.16/+0.95/-3.77) | +0.12 (+2.43/-1.10/-0.98) |
| hide-carry | +0.70 (+0.18/-0.02/+1.96) | +0.51 (-0.43/-0.01/+1.98) | +0.19 (+0.60/-0.01/-0.02) |
| imm-corr | +1.68 (+0.15/+0.04/+4.85) | +1.62 (+0.12/-0.03/+4.77) | +0.06 (+0.03/+0.07/+0.08) |
| imm-bias-sf | +0.16 (+0.38/-0.01/+0.12) | +0.06 (+0.36/-0.20/+0.02) | +0.10 (+0.01/+0.19/+0.10) |

| family | policy | c1 (full_occlusion better than own static, every seed) | c2 (worst visible scenario change ≤ 0.5 mm) |
|---|---|---|---|
| A | hide-carry | Y | Y (+0.00) |
| A | imm-corr | Y | n (+1.12) |
| A | imm-bias-sf | Y | Y (+0.06) |
| C | hide-carry | Y | Y (+0.00) |
| C | imm-corr | Y | n (+1.15) |
| C | imm-bias-sf | Y | Y (+0.27) |
| D | hide-carry | Y | n (+7.48) |
| D | imm-corr | n | n (+1.35) |
| D | imm-bias-sf | Y | Y (+0.24) |

## test16 (oracle) — SECOND USE of test16

| family | policy | all mm (s42/s43/s44) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | static | 24.76 (29.48/15.07/29.74) | 108.04 | 0.91 | 0.64 | 21.39 | 22.49 | 11.87 | 20.40 | 11 |
| A | hide-carry | 6.61 (4.97/4.59/10.27) | 0.90 | 0.92 | 0.64 | 14.95 | 9.86 | 10.99 | 3.52 | 6 |
| A | imm-corr | 13.40 (9.06/11.26/19.89) | 46.61 | 1.03 | 0.48 | 23.72 | 5.44 | 10.63 | 10.24 | 11 |
| A | imm-bias-sf | 7.47 (6.43/6.69/9.28) | 0.54 | 1.24 | 0.58 | 18.28 | 9.94 | 9.51 | 4.69 | 7 |
| C | static | 7.33 (5.67/8.32/7.99) | 27.00 | 0.96 | 0.69 | 9.28 | 5.29 | 12.85 | 3.90 | 9 |
| C | hide-carry | 8.67 (8.45/8.64/8.92) | 0.87 | 0.96 | 0.69 | 8.37 | 24.64 | 9.92 | 5.68 | 9 |
| C | imm-corr | 9.62 (6.57/9.51/12.76) | 22.77 | 1.08 | 0.55 | 22.73 | 3.13 | 12.84 | 6.38 | 10 |
| C | imm-bias-sf | 4.97 (3.81/7.15/3.95) | 0.67 | 1.27 | 0.59 | 10.43 | 7.71 | 5.82 | 3.33 | 7 |
| D | static | 7.48 (10.83/5.21/6.39) | 23.66 | 0.96 | 0.68 | 11.66 | 5.19 | 7.06 | 5.36 | 9 |
| D | hide-carry | 10.02 (8.68/9.93/11.46) | 0.83 | 0.96 | 0.68 | 14.40 | 24.06 | 11.26 | 6.38 | 6 |
| D | imm-corr | 11.68 (12.32/9.50/13.23) | 15.96 | 1.07 | 0.49 | 30.04 | 7.54 | 11.86 | 7.70 | 10 |
| D | imm-bias-sf | 6.97 (6.92/6.87/7.10) | 0.60 | 1.23 | 0.56 | 22.32 | 3.90 | 8.80 | 4.28 | 6 |
| FoundationPose | static | 11.46 | 24.86 | 2.01 | 5.28 | 19.45 | 8.50 | 33.40 | 4.52 | 6 |
| FoundationPose | hide-carry | 7.00 | 1.52 | 2.01 | 5.28 | 15.45 | 6.32 | 21.02 | 3.27 | 3 |
| FoundationPose | imm-corr | 9.25 | 1.74 | 1.94 | 1.83 | 28.09 | 5.22 | 16.55 | 5.03 | 4 |
| FoundationPose | imm-bias-sf | 5.54 | 1.42 | 2.13 | 1.70 | 10.76 | 7.82 | 15.35 | 3.37 | 3 |

Paired by seed (same policy), mm, negative = better

| policy | D − A | D − C | C − A |
|---|---|---|---|
| static | -17.29 (-18.65/-9.86/-23.36) | +0.15 (+5.16/-3.11/-1.60) | -17.44 (-23.81/-6.75/-21.75) |
| hide-carry | +3.42 (+3.71/+5.35/+1.19) | +1.35 (+0.23/+1.29/+2.54) | +2.06 (+3.48/+4.06/-1.34) |
| imm-corr | -1.72 (+3.27/-1.75/-6.66) | +2.07 (+5.75/-0.01/+0.46) | -3.78 (-2.48/-1.74/-7.13) |
| imm-bias-sf | -0.50 (+0.49/+0.18/-2.17) | +2.00 (+3.12/-0.28/+3.16) | -2.50 (-2.63/+0.46/-5.33) |

| family | policy | c1 (full_occlusion better than own static, every seed) | c2 (worst visible scenario change ≤ 0.5 mm) |
|---|---|---|---|
| A | hide-carry | Y | n (+11.60) |
| A | imm-corr | Y | n (+31.38) |
| A | imm-bias-sf | Y | n (+19.53) |
| C | hide-carry | Y | n (+20.35) |
| C | imm-corr | n | n (+19.22) |
| C | imm-bias-sf | Y | n (+9.72) |
| D | hide-carry | Y | n (+20.77) |
| D | imm-corr | n | n (+20.16) |
| D | imm-bias-sf | Y | n (+13.02) |
| FoundationPose | hide-carry | Y | Y (+0.00) |
| FoundationPose | imm-corr | Y | n (+8.64) |
| FoundationPose | imm-bias-sf | Y | Y (+0.12) |

## test16 (registered) — SECOND USE of test16

| family | policy | all mm (s42/s43/s44) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | ADD-S mm | failure clips |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | static | 21.94 (25.32/18.92/21.57) | 93.42 | 0.91 | 0.65 | 16.95 | 22.93 | 19.06 | 16.26 | 14 |
| A | hide-carry | 8.12 (5.58/10.20/8.59) | 0.91 | 0.92 | 0.65 | 12.95 | 17.91 | 13.97 | 4.51 | 5 |
| A | imm-corr | 13.92 (9.90/10.57/21.29) | 47.31 | 1.03 | 0.49 | 23.91 | 6.98 | 19.51 | 10.27 | 13 |
| A | imm-bias-sf | 6.65 (8.14/7.12/4.70) | 0.64 | 1.29 | 0.68 | 17.87 | 6.94 | 18.23 | 3.53 | 9 |
| C | static | 10.31 (10.41/10.40/10.12) | 48.74 | 0.96 | 0.69 | 9.43 | 6.21 | 13.44 | 7.15 | 8 |
| C | hide-carry | 9.96 (8.58/11.20/10.09) | 0.86 | 0.96 | 0.69 | 11.94 | 26.21 | 14.43 | 6.33 | 10 |
| C | imm-corr | 10.07 (7.54/10.47/12.19) | 22.68 | 1.08 | 0.55 | 20.35 | 7.36 | 21.79 | 6.32 | 13 |
| C | imm-bias-sf | 5.20 (4.85/5.63/5.12) | 0.65 | 1.32 | 0.69 | 10.99 | 7.97 | 16.67 | 2.85 | 10 |
| D | static | 7.55 (10.98/5.49/6.18) | 17.58 | 0.96 | 0.68 | 13.92 | 6.26 | 9.99 | 5.07 | 9 |
| D | hide-carry | 8.08 (8.78/3.81/11.63) | 0.85 | 0.96 | 0.68 | 11.98 | 18.67 | 11.52 | 5.04 | 5 |
| D | imm-corr | 12.03 (9.52/12.76/13.81) | 26.38 | 1.07 | 0.50 | 28.15 | 5.61 | 18.31 | 7.74 | 12 |
| D | imm-bias-sf | 6.87 (7.96/7.43/5.20) | 0.65 | 1.29 | 0.69 | 18.48 | 7.17 | 17.40 | 3.85 | 9 |
| FoundationPose | static | 10.27 | 9.74 | 2.02 | 5.24 | 21.47 | 9.30 | 33.52 | 4.97 | 6 |
| FoundationPose | hide-carry | 9.68 | 1.53 | 2.01 | 5.24 | 16.03 | 16.48 | 31.04 | 4.64 | 4 |
| FoundationPose | imm-corr | 9.93 | 1.75 | 1.94 | 1.84 | 28.10 | 7.92 | 25.80 | 5.06 | 4 |
| FoundationPose | imm-bias-sf | 5.47 | 1.58 | 2.25 | 1.88 | 10.69 | 7.29 | 16.79 | 3.32 | 3 |

Paired by seed (same policy), mm, negative = better

| policy | D − A | D − C | C − A |
|---|---|---|---|
| static | -14.39 (-14.34/-13.44/-15.39) | -2.76 (+0.57/-4.91/-3.95) | -11.63 (-14.91/-8.53/-11.45) |
| hide-carry | -0.05 (+3.20/-6.39/+3.04) | -1.88 (+0.21/-7.38/+1.54) | +1.83 (+3.00/+1.00/+1.51) |
| imm-corr | -1.89 (-0.38/+2.19/-7.48) | +1.96 (+1.98/+2.29/+1.62) | -3.86 (-2.36/-0.10/-9.10) |
| imm-bias-sf | +0.21 (-0.17/+0.31/+0.50) | +1.67 (+3.12/+1.80/+0.09) | -1.45 (-3.29/-1.49/+0.42) |

| family | policy | c1 (full_occlusion better than own static, every seed) | c2 (worst visible scenario change ≤ 0.5 mm) |
|---|---|---|---|
| A | hide-carry | Y | n (+8.10) |
| A | imm-corr | n | n (+26.95) |
| A | imm-bias-sf | Y | n (+11.79) |
| C | hide-carry | Y | n (+23.03) |
| C | imm-corr | n | n (+18.91) |
| C | imm-bias-sf | Y | n (+7.54) |
| D | hide-carry | Y | n (+20.19) |
| D | imm-corr | n | n (+19.76) |
| D | imm-bias-sf | Y | n (+10.56) |
| FoundationPose | hide-carry | Y | n (+7.17) |
| FoundationPose | imm-corr | Y | n (+6.63) |
| FoundationPose | imm-bias-sf | Y | Y (+0.23) |

## Failure clips (mean > 10 mm or lost in final 50 frames)

| set | init | policy | model | sequence | mean mm | rot deg |
|---|---|---|---|---|---:|---:|
| test16 | oracle | hide-carry | foundationpose | box_relative_motion_04 | 48.5 | 107.7 |
| test16 | oracle | hide-carry | foundationpose | cylinder_partial_occlusion_04 | 12.1 | 115.2 |
| test16 | oracle | hide-carry | foundationpose | cylinder_release_retreat_04 | 11.8 | 15.3 |
| test16 | oracle | hide-carry | geometry-C-s42 | box_relative_motion_04 | 20.5 | 26.7 |
| test16 | oracle | hide-carry | geometry-C-s42 | box_release_retreat_04 | 83.8 | 49.1 |
| test16 | oracle | hide-carry | geometry-C-s42 | cylinder_relative_motion_04 | 10.2 | 34.2 |
| test16 | oracle | hide-carry | geometry-C-s43 | box_relative_motion_04 | 21.4 | 27.1 |
| test16 | oracle | hide-carry | geometry-C-s43 | box_release_retreat_04 | 82.5 | 46.4 |
| test16 | oracle | hide-carry | geometry-C-s43 | cylinder_relative_motion_04 | 10.9 | 31.9 |
| test16 | oracle | hide-carry | geometry-C-s44 | box_relative_motion_04 | 21.4 | 26.3 |
| test16 | oracle | hide-carry | geometry-C-s44 | box_release_retreat_04 | 84.3 | 46.0 |
| test16 | oracle | hide-carry | geometry-C-s44 | cylinder_relative_motion_04 | 10.1 | 33.8 |
| test16 | oracle | hide-carry | geometry-D-s42 | box_relative_motion_04 | 21.6 | 26.8 |
| test16 | oracle | hide-carry | geometry-D-s42 | box_release_retreat_04 | 83.7 | 47.2 |
| test16 | oracle | hide-carry | geometry-D-s43 | box_relative_motion_04 | 48.5 | 72.9 |
| test16 | oracle | hide-carry | geometry-D-s43 | box_release_retreat_04 | 83.2 | 45.3 |
| test16 | oracle | hide-carry | geometry-D-s44 | box_relative_motion_04 | 67.9 | 73.0 |
| test16 | oracle | hide-carry | geometry-D-s44 | box_release_retreat_04 | 84.0 | 48.5 |
| test16 | oracle | hide-carry | geometry-none-s42 | box_relative_motion_04 | 49.8 | 72.5 |
| test16 | oracle | hide-carry | geometry-none-s42 | cylinder_relative_motion_04 | 10.1 | 34.5 |
| test16 | oracle | hide-carry | geometry-none-s43 | box_relative_motion_04 | 45.5 | 68.5 |
| test16 | oracle | hide-carry | geometry-none-s44 | box_relative_motion_04 | 48.5 | 108.5 |
| test16 | oracle | hide-carry | geometry-none-s44 | box_release_retreat_04 | 82.2 | 46.8 |
| test16 | oracle | hide-carry | geometry-none-s44 | cylinder_relative_motion_04 | 10.3 | 35.2 |
| test16 | oracle | imm-bias-sf | foundationpose | box_relative_motion_04 | 24.2 | 29.7 |
| test16 | oracle | imm-bias-sf | foundationpose | cylinder_relative_motion_04 | 13.9 | 27.4 |
| test16 | oracle | imm-bias-sf | foundationpose | cylinder_release_retreat_04 | 15.1 | 62.5 |
| test16 | oracle | imm-bias-sf | geometry-C-s42 | box_relative_motion_04 | 23.0 | 24.4 |
| test16 | oracle | imm-bias-sf | geometry-C-s42 | cylinder_relative_motion_04 | 14.7 | 23.7 |
| test16 | oracle | imm-bias-sf | geometry-C-s43 | box_relative_motion_04 | 22.8 | 28.5 |
| test16 | oracle | imm-bias-sf | geometry-C-s43 | cylinder_relative_motion_04 | 16.1 | 24.4 |
| test16 | oracle | imm-bias-sf | geometry-C-s43 | cylinder_release_retreat_05 | 53.9 | 14.0 |
| test16 | oracle | imm-bias-sf | geometry-C-s44 | box_relative_motion_04 | 22.2 | 25.9 |
| test16 | oracle | imm-bias-sf | geometry-C-s44 | cylinder_relative_motion_04 | 14.2 | 22.1 |
| test16 | oracle | imm-bias-sf | geometry-D-s42 | box_relative_motion_04 | 69.2 | 71.5 |
| test16 | oracle | imm-bias-sf | geometry-D-s42 | cylinder_relative_motion_04 | 14.3 | 26.4 |
| test16 | oracle | imm-bias-sf | geometry-D-s43 | box_relative_motion_04 | 65.8 | 74.2 |
| test16 | oracle | imm-bias-sf | geometry-D-s43 | cylinder_relative_motion_04 | 14.6 | 24.0 |
| test16 | oracle | imm-bias-sf | geometry-D-s44 | box_relative_motion_04 | 69.8 | 73.3 |
| test16 | oracle | imm-bias-sf | geometry-D-s44 | cylinder_relative_motion_04 | 20.4 | 24.3 |
| test16 | oracle | imm-bias-sf | geometry-none-s42 | box_relative_motion_04 | 65.8 | 70.5 |
| test16 | oracle | imm-bias-sf | geometry-none-s42 | cylinder_relative_motion_04 | 14.4 | 23.4 |
| test16 | oracle | imm-bias-sf | geometry-none-s43 | box_relative_motion_04 | 69.4 | 74.9 |
| test16 | oracle | imm-bias-sf | geometry-none-s43 | cylinder_relative_motion_04 | 13.7 | 23.1 |
| test16 | oracle | imm-bias-sf | geometry-none-s44 | box_relative_motion_04 | 24.0 | 27.5 |
| test16 | oracle | imm-bias-sf | geometry-none-s44 | box_release_retreat_04 | 85.1 | 51.8 |
| test16 | oracle | imm-bias-sf | geometry-none-s44 | cylinder_relative_motion_04 | 19.9 | 58.1 |
| test16 | oracle | imm-corr | foundationpose | box_relative_motion_04 | 49.6 | 109.4 |
| test16 | oracle | imm-corr | foundationpose | box_relative_motion_05 | 39.0 | 64.6 |
| test16 | oracle | imm-corr | foundationpose | cylinder_relative_motion_04 | 21.5 | 31.0 |
| test16 | oracle | imm-corr | foundationpose | cylinder_release_retreat_04 | 11.3 | 15.6 |
| test16 | oracle | imm-corr | geometry-C-s42 | box_relative_motion_04 | 21.4 | 20.6 |
| test16 | oracle | imm-corr | geometry-C-s42 | box_relative_motion_05 | 38.1 | 67.4 |
| test16 | oracle | imm-corr | geometry-C-s42 | cylinder_relative_motion_04 | 26.4 | 63.6 |
| test16 | oracle | imm-corr | geometry-C-s43 | box_relative_motion_04 | 47.8 | 73.9 |
| test16 | oracle | imm-corr | geometry-C-s43 | cylinder_full_occlusion_04 | 65.9 | 8.1 |
| test16 | oracle | imm-corr | geometry-C-s43 | cylinder_relative_motion_04 | 16.6 | 61.2 |
| test16 | oracle | imm-corr | geometry-C-s44 | box_relative_motion_04 | 50.4 | 71.3 |
| test16 | oracle | imm-corr | geometry-C-s44 | box_relative_motion_05 | 38.9 | 68.9 |
| test16 | oracle | imm-corr | geometry-C-s44 | cylinder_full_occlusion_04 | 68.0 | 11.2 |
| test16 | oracle | imm-corr | geometry-C-s44 | cylinder_relative_motion_04 | 25.2 | 59.2 |
| test16 | oracle | imm-corr | geometry-D-s42 | box_relative_motion_04 | 71.1 | 69.0 |
| test16 | oracle | imm-corr | geometry-D-s42 | box_relative_motion_05 | 38.3 | 68.0 |
| test16 | oracle | imm-corr | geometry-D-s42 | cylinder_relative_motion_04 | 13.6 | 26.4 |
| test16 | oracle | imm-corr | geometry-D-s42 | cylinder_release_retreat_05 | 54.1 | 12.3 |
| test16 | oracle | imm-corr | geometry-D-s43 | box_relative_motion_04 | 71.5 | 75.4 |
| test16 | oracle | imm-corr | geometry-D-s43 | box_relative_motion_05 | 39.4 | 67.5 |
| test16 | oracle | imm-corr | geometry-D-s43 | cylinder_relative_motion_04 | 20.3 | 26.0 |
| test16 | oracle | imm-corr | geometry-D-s44 | box_full_occlusion_04 | 92.0 | 11.0 |
| test16 | oracle | imm-corr | geometry-D-s44 | box_relative_motion_04 | 76.4 | 72.2 |
| test16 | oracle | imm-corr | geometry-D-s44 | cylinder_relative_motion_04 | 22.1 | 28.0 |
| test16 | oracle | imm-corr | geometry-none-s42 | box_relative_motion_04 | 22.7 | 23.0 |
| test16 | oracle | imm-corr | geometry-none-s42 | cylinder_full_occlusion_04 | 75.2 | 14.0 |
| test16 | oracle | imm-corr | geometry-none-s42 | cylinder_relative_motion_04 | 25.6 | 61.3 |
| test16 | oracle | imm-corr | geometry-none-s43 | box_relative_motion_04 | 67.9 | 71.7 |
| test16 | oracle | imm-corr | geometry-none-s43 | box_relative_motion_05 | 39.0 | 66.6 |
| test16 | oracle | imm-corr | geometry-none-s43 | cylinder_relative_motion_04 | 26.2 | 60.0 |
| test16 | oracle | imm-corr | geometry-none-s43 | cylinder_release_retreat_05 | 29.8 | 4.8 |
| test16 | oracle | imm-corr | geometry-none-s44 | box_full_occlusion_04 | 126.6 | 11.6 |
| test16 | oracle | imm-corr | geometry-none-s44 | box_relative_motion_04 | 13.6 | 18.3 |
| test16 | oracle | imm-corr | geometry-none-s44 | cylinder_full_occlusion_04 | 75.7 | 16.0 |
| test16 | oracle | imm-corr | geometry-none-s44 | cylinder_relative_motion_04 | 80.4 | 41.4 |
| test16 | oracle | static | foundationpose | box_relative_motion_04 | 57.6 | 128.1 |
| test16 | oracle | static | foundationpose | cylinder_full_occlusion_04 | 45.8 | 111.2 |
| test16 | oracle | static | foundationpose | cylinder_partial_occlusion_04 | 12.1 | 115.2 |
| test16 | oracle | static | foundationpose | cylinder_relative_motion_04 | 16.6 | 36.4 |
| test16 | oracle | static | foundationpose | cylinder_release_retreat_04 | 15.6 | 17.2 |
| test16 | oracle | static | foundationpose | cylinder_release_retreat_05 | 12.7 | 99.9 |
| test16 | oracle | static | geometry-C-s42 | box_full_occlusion_04 | 49.5 | 147.1 |
| test16 | oracle | static | geometry-C-s43 | box_relative_motion_04 | 31.6 | 26.7 |
| test16 | oracle | static | geometry-C-s43 | cylinder_full_occlusion_04 | 42.5 | 16.2 |
| test16 | oracle | static | geometry-C-s43 | cylinder_relative_motion_04 | 25.0 | 74.1 |
| test16 | oracle | static | geometry-C-s43 | cylinder_release_retreat_04 | 12.5 | 11.3 |
| test16 | oracle | static | geometry-C-s44 | box_relative_motion_04 | 26.0 | 27.9 |
| test16 | oracle | static | geometry-C-s44 | cylinder_full_occlusion_04 | 58.1 | 114.1 |
| test16 | oracle | static | geometry-C-s44 | cylinder_relative_motion_04 | 11.4 | 57.2 |
| test16 | oracle | static | geometry-C-s44 | cylinder_release_retreat_04 | 11.1 | 16.2 |
| test16 | oracle | static | geometry-D-s42 | box_relative_motion_04 | 21.6 | 27.4 |
| test16 | oracle | static | geometry-D-s42 | cylinder_full_occlusion_04 | 93.6 | 33.8 |
| test16 | oracle | static | geometry-D-s42 | cylinder_relative_motion_04 | 21.8 | 25.2 |
| test16 | oracle | static | geometry-D-s42 | cylinder_release_retreat_04 | 13.8 | 12.4 |
| test16 | oracle | static | geometry-D-s43 | box_relative_motion_04 | 32.1 | 30.5 |
| test16 | oracle | static | geometry-D-s43 | cylinder_relative_motion_04 | 18.3 | 32.9 |
| test16 | oracle | static | geometry-D-s44 | box_relative_motion_04 | 21.3 | 26.9 |
| test16 | oracle | static | geometry-D-s44 | cylinder_full_occlusion_04 | 37.5 | 18.1 |
| test16 | oracle | static | geometry-D-s44 | cylinder_relative_motion_04 | 19.6 | 25.6 |
| test16 | oracle | static | geometry-none-s42 | box_full_occlusion_04 | 187.5 | 78.7 |
| test16 | oracle | static | geometry-none-s42 | box_relative_motion_04 | 76.5 | 15.0 |
| test16 | oracle | static | geometry-none-s42 | cylinder_full_occlusion_04 | 100.1 | 40.3 |
| test16 | oracle | static | geometry-none-s42 | cylinder_relative_motion_04 | 82.5 | 53.7 |
| test16 | oracle | static | geometry-none-s43 | cylinder_full_occlusion_04 | 79.6 | 16.9 |
| test16 | oracle | static | geometry-none-s43 | cylinder_release_retreat_04 | 107.6 | 56.3 |
| test16 | oracle | static | geometry-none-s43 | cylinder_release_retreat_05 | 33.3 | 7.7 |
| test16 | oracle | static | geometry-none-s44 | box_full_occlusion_04 | 185.2 | 77.7 |
| test16 | oracle | static | geometry-none-s44 | cylinder_full_occlusion_04 | 92.6 | 23.2 |
| test16 | oracle | static | geometry-none-s44 | cylinder_relative_motion_04 | 82.5 | 32.5 |
| test16 | oracle | static | geometry-none-s44 | cylinder_release_retreat_04 | 94.9 | 55.4 |
| test16 | registered | hide-carry | foundationpose | box_relative_motion_04 | 50.9 | 87.7 |
| test16 | registered | hide-carry | foundationpose | box_release_retreat_04 | 34.4 | 35.0 |
| test16 | registered | hide-carry | foundationpose | cylinder_partial_occlusion_04 | 12.0 | 113.7 |
| test16 | registered | hide-carry | foundationpose | cylinder_release_retreat_04 | 21.1 | 166.2 |
| test16 | registered | hide-carry | geometry-C-s42 | box_relative_motion_04 | 21.2 | 25.9 |
| test16 | registered | hide-carry | geometry-C-s42 | box_release_retreat_04 | 83.8 | 49.4 |
| test16 | registered | hide-carry | geometry-C-s42 | cylinder_relative_motion_04 | 10.1 | 34.2 |
| test16 | registered | hide-carry | geometry-C-s43 | box_relative_motion_04 | 63.1 | 76.2 |
| test16 | registered | hide-carry | geometry-C-s43 | box_release_retreat_04 | 83.7 | 47.7 |
| test16 | registered | hide-carry | geometry-C-s43 | cylinder_relative_motion_04 | 11.1 | 32.6 |
| test16 | registered | hide-carry | geometry-C-s44 | box_relative_motion_04 | 21.5 | 26.6 |
| test16 | registered | hide-carry | geometry-C-s44 | box_release_retreat_04 | 89.5 | 43.9 |
| test16 | registered | hide-carry | geometry-C-s44 | cylinder_relative_motion_04 | 10.4 | 34.3 |
| test16 | registered | hide-carry | geometry-C-s44 | cylinder_release_retreat_04 | 20.8 | 149.4 |
| test16 | registered | hide-carry | geometry-D-s42 | box_relative_motion_04 | 19.9 | 26.9 |
| test16 | registered | hide-carry | geometry-D-s42 | box_release_retreat_04 | 83.7 | 46.1 |
| test16 | registered | hide-carry | geometry-D-s43 | box_relative_motion_04 | 20.6 | 27.7 |
| test16 | registered | hide-carry | geometry-D-s44 | box_relative_motion_04 | 67.7 | 74.4 |
| test16 | registered | hide-carry | geometry-D-s44 | box_release_retreat_04 | 84.2 | 47.7 |
| test16 | registered | hide-carry | geometry-none-s42 | box_relative_motion_04 | 48.6 | 107.9 |
| test16 | registered | hide-carry | geometry-none-s43 | box_relative_motion_04 | 48.6 | 107.5 |
| test16 | registered | hide-carry | geometry-none-s43 | box_release_retreat_04 | 82.9 | 44.9 |
| test16 | registered | hide-carry | geometry-none-s44 | box_relative_motion_04 | 21.9 | 26.8 |
| test16 | registered | hide-carry | geometry-none-s44 | box_release_retreat_04 | 79.9 | 47.2 |
| test16 | registered | imm-bias-sf | foundationpose | box_relative_motion_04 | 22.8 | 28.1 |
| test16 | registered | imm-bias-sf | foundationpose | cylinder_relative_motion_04 | 14.0 | 27.5 |
| test16 | registered | imm-bias-sf | foundationpose | cylinder_release_retreat_04 | 19.5 | 155.2 |
| test16 | registered | imm-bias-sf | geometry-C-s42 | box_relative_motion_04 | 22.6 | 23.7 |
| test16 | registered | imm-bias-sf | geometry-C-s42 | cylinder_relative_motion_04 | 14.9 | 24.9 |
| test16 | registered | imm-bias-sf | geometry-C-s42 | cylinder_release_retreat_04 | 19.9 | 165.6 |
| test16 | registered | imm-bias-sf | geometry-C-s43 | box_relative_motion_04 | 23.7 | 30.9 |
| test16 | registered | imm-bias-sf | geometry-C-s43 | cylinder_relative_motion_04 | 19.9 | 59.0 |
| test16 | registered | imm-bias-sf | geometry-C-s43 | cylinder_release_retreat_04 | 17.7 | 164.9 |
| test16 | registered | imm-bias-sf | geometry-C-s43 | cylinder_release_retreat_05 | 11.0 | 33.5 |
| test16 | registered | imm-bias-sf | geometry-C-s44 | box_relative_motion_04 | 23.5 | 27.9 |
| test16 | registered | imm-bias-sf | geometry-C-s44 | cylinder_relative_motion_04 | 14.0 | 22.9 |
| test16 | registered | imm-bias-sf | geometry-C-s44 | cylinder_release_retreat_04 | 18.6 | 162.3 |
| test16 | registered | imm-bias-sf | geometry-D-s42 | box_relative_motion_04 | 69.4 | 73.3 |
| test16 | registered | imm-bias-sf | geometry-D-s42 | cylinder_relative_motion_04 | 14.3 | 25.0 |
| test16 | registered | imm-bias-sf | geometry-D-s42 | cylinder_release_retreat_04 | 18.9 | 169.2 |
| test16 | registered | imm-bias-sf | geometry-D-s43 | box_relative_motion_04 | 63.5 | 75.6 |
| test16 | registered | imm-bias-sf | geometry-D-s43 | cylinder_relative_motion_04 | 14.3 | 25.7 |
| test16 | registered | imm-bias-sf | geometry-D-s43 | cylinder_release_retreat_04 | 17.3 | 164.8 |
| test16 | registered | imm-bias-sf | geometry-D-s44 | box_relative_motion_04 | 25.2 | 30.8 |
| test16 | registered | imm-bias-sf | geometry-D-s44 | cylinder_relative_motion_04 | 20.5 | 24.7 |
| test16 | registered | imm-bias-sf | geometry-D-s44 | cylinder_release_retreat_04 | 18.1 | 155.4 |
| test16 | registered | imm-bias-sf | geometry-none-s42 | box_relative_motion_04 | 67.5 | 77.1 |
| test16 | registered | imm-bias-sf | geometry-none-s42 | cylinder_relative_motion_04 | 19.5 | 60.1 |
| test16 | registered | imm-bias-sf | geometry-none-s42 | cylinder_release_retreat_04 | 22.9 | 156.2 |
| test16 | registered | imm-bias-sf | geometry-none-s43 | box_relative_motion_04 | 50.0 | 108.7 |
| test16 | registered | imm-bias-sf | geometry-none-s43 | cylinder_relative_motion_04 | 21.0 | 24.0 |
| test16 | registered | imm-bias-sf | geometry-none-s43 | cylinder_release_retreat_04 | 19.6 | 165.8 |
| test16 | registered | imm-bias-sf | geometry-none-s44 | box_relative_motion_04 | 24.0 | 27.4 |
| test16 | registered | imm-bias-sf | geometry-none-s44 | cylinder_relative_motion_04 | 20.1 | 61.1 |
| test16 | registered | imm-bias-sf | geometry-none-s44 | cylinder_release_retreat_04 | 11.1 | 104.3 |
| test16 | registered | imm-corr | foundationpose | box_relative_motion_04 | 49.6 | 109.7 |
| test16 | registered | imm-corr | foundationpose | box_relative_motion_05 | 39.0 | 64.6 |
| test16 | registered | imm-corr | foundationpose | cylinder_relative_motion_04 | 21.5 | 31.1 |
| test16 | registered | imm-corr | foundationpose | cylinder_release_retreat_04 | 21.9 | 162.8 |
| test16 | registered | imm-corr | geometry-C-s42 | box_relative_motion_04 | 21.3 | 20.0 |
| test16 | registered | imm-corr | geometry-C-s42 | box_relative_motion_05 | 38.0 | 67.1 |
| test16 | registered | imm-corr | geometry-C-s42 | cylinder_relative_motion_04 | 26.6 | 64.2 |
| test16 | registered | imm-corr | geometry-C-s42 | cylinder_release_retreat_04 | 19.9 | 164.2 |
| test16 | registered | imm-corr | geometry-C-s43 | box_relative_motion_04 | 47.4 | 73.7 |
| test16 | registered | imm-corr | geometry-C-s43 | cylinder_full_occlusion_04 | 65.9 | 8.4 |
| test16 | registered | imm-corr | geometry-C-s43 | cylinder_relative_motion_04 | 16.1 | 61.1 |
| test16 | registered | imm-corr | geometry-C-s43 | cylinder_release_retreat_04 | 20.9 | 168.3 |
| test16 | registered | imm-corr | geometry-C-s44 | box_relative_motion_04 | 23.3 | 26.0 |
| test16 | registered | imm-corr | geometry-C-s44 | box_relative_motion_05 | 38.8 | 68.8 |
| test16 | registered | imm-corr | geometry-C-s44 | cylinder_full_occlusion_04 | 67.5 | 19.0 |
| test16 | registered | imm-corr | geometry-C-s44 | cylinder_relative_motion_04 | 25.2 | 59.3 |
| test16 | registered | imm-corr | geometry-C-s44 | cylinder_release_retreat_04 | 23.1 | 165.4 |
| test16 | registered | imm-corr | geometry-D-s42 | box_relative_motion_04 | 71.0 | 69.3 |
| test16 | registered | imm-corr | geometry-D-s42 | box_relative_motion_05 | 38.3 | 67.9 |
| test16 | registered | imm-corr | geometry-D-s42 | cylinder_relative_motion_04 | 13.6 | 26.5 |
| test16 | registered | imm-corr | geometry-D-s43 | box_relative_motion_04 | 49.3 | 74.0 |
| test16 | registered | imm-corr | geometry-D-s43 | box_relative_motion_05 | 39.5 | 67.7 |
| test16 | registered | imm-corr | geometry-D-s43 | cylinder_full_occlusion_04 | 63.0 | 4.5 |
| test16 | registered | imm-corr | geometry-D-s43 | cylinder_relative_motion_04 | 20.4 | 25.9 |
| test16 | registered | imm-corr | geometry-D-s43 | cylinder_release_retreat_04 | 17.9 | 168.0 |
| test16 | registered | imm-corr | geometry-D-s44 | box_full_occlusion_04 | 92.1 | 10.9 |
| test16 | registered | imm-corr | geometry-D-s44 | box_relative_motion_04 | 76.0 | 71.9 |
| test16 | registered | imm-corr | geometry-D-s44 | cylinder_relative_motion_04 | 22.2 | 28.0 |
| test16 | registered | imm-corr | geometry-D-s44 | cylinder_release_retreat_04 | 13.1 | 101.9 |
| test16 | registered | imm-corr | geometry-none-s42 | box_relative_motion_04 | 22.6 | 22.7 |
| test16 | registered | imm-corr | geometry-none-s42 | cylinder_full_occlusion_04 | 75.5 | 14.0 |
| test16 | registered | imm-corr | geometry-none-s42 | cylinder_relative_motion_04 | 25.5 | 60.9 |
| test16 | registered | imm-corr | geometry-none-s42 | cylinder_release_retreat_04 | 17.6 | 153.7 |
| test16 | registered | imm-corr | geometry-none-s43 | box_relative_motion_04 | 69.0 | 72.6 |
| test16 | registered | imm-corr | geometry-none-s43 | box_relative_motion_05 | 39.0 | 67.0 |
| test16 | registered | imm-corr | geometry-none-s43 | cylinder_relative_motion_04 | 26.3 | 59.8 |
| test16 | registered | imm-corr | geometry-none-s43 | cylinder_release_retreat_04 | 13.5 | 107.0 |
| test16 | registered | imm-corr | geometry-none-s44 | box_full_occlusion_04 | 130.4 | 51.0 |
| test16 | registered | imm-corr | geometry-none-s44 | box_relative_motion_04 | 15.0 | 20.1 |
| test16 | registered | imm-corr | geometry-none-s44 | cylinder_full_occlusion_04 | 75.7 | 16.1 |
| test16 | registered | imm-corr | geometry-none-s44 | cylinder_relative_motion_04 | 80.4 | 41.0 |
| test16 | registered | imm-corr | geometry-none-s44 | cylinder_release_retreat_04 | 20.5 | 169.6 |
| test16 | registered | static | foundationpose | box_relative_motion_04 | 55.3 | 79.0 |
| test16 | registered | static | foundationpose | cylinder_full_occlusion_04 | 15.4 | 5.6 |
| test16 | registered | static | foundationpose | cylinder_partial_occlusion_04 | 12.0 | 113.7 |
| test16 | registered | static | foundationpose | cylinder_relative_motion_04 | 27.0 | 126.5 |
| test16 | registered | static | foundationpose | cylinder_release_retreat_04 | 18.9 | 85.6 |
| test16 | registered | static | foundationpose | cylinder_release_retreat_05 | 12.6 | 99.5 |
| test16 | registered | static | geometry-C-s42 | box_full_occlusion_04 | 47.1 | 147.7 |
| test16 | registered | static | geometry-C-s42 | cylinder_full_occlusion_04 | 86.0 | 19.6 |
| test16 | registered | static | geometry-C-s43 | box_relative_motion_04 | 20.9 | 25.6 |
| test16 | registered | static | geometry-C-s43 | cylinder_full_occlusion_04 | 42.5 | 15.8 |
| test16 | registered | static | geometry-C-s43 | cylinder_relative_motion_04 | 64.6 | 84.1 |
| test16 | registered | static | geometry-C-s43 | cylinder_release_retreat_04 | 15.7 | 46.3 |
| test16 | registered | static | geometry-C-s44 | cylinder_full_occlusion_04 | 112.4 | 78.4 |
| test16 | registered | static | geometry-C-s44 | cylinder_release_retreat_04 | 16.2 | 51.1 |
| test16 | registered | static | geometry-D-s42 | box_relative_motion_04 | 21.8 | 27.2 |
| test16 | registered | static | geometry-D-s42 | cylinder_full_occlusion_04 | 92.4 | 35.6 |
| test16 | registered | static | geometry-D-s42 | cylinder_relative_motion_04 | 21.9 | 25.1 |
| test16 | registered | static | geometry-D-s42 | cylinder_release_retreat_04 | 16.9 | 47.8 |
| test16 | registered | static | geometry-D-s43 | box_relative_motion_04 | 31.2 | 29.9 |
| test16 | registered | static | geometry-D-s43 | cylinder_relative_motion_04 | 19.1 | 33.6 |
| test16 | registered | static | geometry-D-s43 | cylinder_release_retreat_04 | 13.9 | 50.5 |
| test16 | registered | static | geometry-D-s44 | box_relative_motion_04 | 46.8 | 72.8 |
| test16 | registered | static | geometry-D-s44 | cylinder_relative_motion_04 | 20.9 | 26.5 |
| test16 | registered | static | geometry-none-s42 | box_full_occlusion_04 | 188.9 | 79.6 |
| test16 | registered | static | geometry-none-s42 | cylinder_full_occlusion_04 | 100.4 | 41.0 |
| test16 | registered | static | geometry-none-s42 | cylinder_relative_motion_04 | 82.2 | 55.4 |
| test16 | registered | static | geometry-none-s42 | cylinder_release_retreat_05 | 12.2 | 7.8 |
| test16 | registered | static | geometry-none-s43 | box_full_occlusion_04 | 49.2 | 146.8 |
| test16 | registered | static | geometry-none-s43 | box_relative_motion_04 | 13.7 | 10.0 |
| test16 | registered | static | geometry-none-s43 | cylinder_full_occlusion_04 | 78.7 | 17.0 |
| test16 | registered | static | geometry-none-s43 | cylinder_relative_motion_04 | 12.5 | 56.7 |
| test16 | registered | static | geometry-none-s43 | cylinder_release_retreat_04 | 105.3 | 89.9 |
| test16 | registered | static | geometry-none-s43 | cylinder_release_retreat_05 | 33.4 | 7.6 |
| test16 | registered | static | geometry-none-s44 | box_full_occlusion_04 | 50.1 | 146.3 |
| test16 | registered | static | geometry-none-s44 | cylinder_full_occlusion_04 | 93.3 | 23.1 |
| test16 | registered | static | geometry-none-s44 | cylinder_relative_motion_04 | 85.9 | 34.9 |
| test16 | registered | static | geometry-none-s44 | cylinder_release_retreat_04 | 98.4 | 88.9 |
| val16 | oracle | hide-carry | geometry-C-s42 | box_grasp_transport_03 | 10.4 | 29.2 |
| val16 | oracle | hide-carry | geometry-C-s42 | box_release_retreat_03 | 33.7 | 102.9 |
| val16 | oracle | hide-carry | geometry-C-s44 | box_release_retreat_03 | 89.6 | 53.3 |
| val16 | oracle | hide-carry | geometry-D-s43 | box_release_retreat_03 | 33.6 | 102.3 |
| val16 | oracle | hide-carry | geometry-none-s43 | box_release_retreat_03 | 33.8 | 102.7 |
| val16 | oracle | imm-corr | geometry-D-s44 | box_full_occlusion_03 | 76.9 | 13.7 |
| val16 | oracle | static | geometry-C-s42 | box_full_occlusion_03 | 42.6 | 134.7 |
| val16 | oracle | static | geometry-C-s42 | cylinder_full_occlusion_03 | 51.5 | 89.3 |
| val16 | oracle | static | geometry-C-s42 | cylinder_grasp_transport_03 | 15.5 | 7.2 |
| val16 | oracle | static | geometry-C-s43 | cylinder_full_occlusion_03 | 29.0 | 27.7 |
| val16 | oracle | static | geometry-C-s43 | cylinder_grasp_transport_03 | 15.3 | 4.7 |
| val16 | oracle | static | geometry-C-s44 | box_full_occlusion_03 | 34.7 | 73.1 |
| val16 | oracle | static | geometry-D-s43 | cylinder_grasp_transport_03 | 15.8 | 14.3 |
| val16 | oracle | static | geometry-none-s42 | cylinder_grasp_transport_03 | 28.2 | 13.2 |
| val16 | oracle | static | geometry-none-s43 | cylinder_grasp_transport_03 | 15.6 | 6.2 |
| val16 | oracle | static | geometry-none-s44 | box_full_occlusion_03 | 44.7 | 133.2 |
| val16 | oracle | static | geometry-none-s44 | cylinder_grasp_transport_03 | 31.0 | 12.6 |
| val16 | registered | hide-carry | geometry-C-s42 | box_grasp_transport_03 | 10.4 | 29.2 |
| val16 | registered | hide-carry | geometry-D-s44 | box_release_retreat_03 | 33.7 | 103.0 |
| val16 | registered | imm-corr | geometry-D-s44 | box_full_occlusion_03 | 77.0 | 13.4 |
| val16 | registered | static | geometry-C-s42 | box_full_occlusion_03 | 45.1 | 135.0 |
| val16 | registered | static | geometry-C-s42 | cylinder_full_occlusion_03 | 51.5 | 88.9 |
| val16 | registered | static | geometry-C-s42 | cylinder_grasp_transport_03 | 15.5 | 6.9 |
| val16 | registered | static | geometry-C-s44 | box_full_occlusion_03 | 43.4 | 131.4 |
| val16 | registered | static | geometry-C-s44 | cylinder_grasp_transport_03 | 15.6 | 4.6 |
| val16 | registered | static | geometry-D-s43 | cylinder_grasp_transport_03 | 16.1 | 14.8 |
| val16 | registered | static | geometry-none-s42 | box_full_occlusion_03 | 46.0 | 77.4 |
| val16 | registered | static | geometry-none-s42 | cylinder_grasp_transport_03 | 25.6 | 16.3 |
| val16 | registered | static | geometry-none-s43 | cylinder_grasp_transport_03 | 15.9 | 6.4 |
| val16 | registered | static | geometry-none-s44 | box_full_occlusion_03 | 44.8 | 133.4 |
| val16 | registered | static | geometry-none-s44 | cylinder_grasp_transport_03 | 31.1 | 12.1 |
