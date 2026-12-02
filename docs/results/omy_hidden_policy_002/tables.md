# Stage 2: hidden policies, validation 16

Missing evaluations: 0. Clips with no hidden frame that differ from static: 0.

## oracle init: clip-macro surface error mm

| model | policy | all | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | trans mm | ADD-S mm | lost_final50 | clean/rec/spin/lost | hidden frames | attached-hold frames |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| geometry-none-s42 | static | 3.19 | 1.81 | 8.14 | 0.64 | 1.74 | 1.94 | 4.36 | 2.79 | 2.38 | 1/16 | 14/1/0/1 |  |  |
| geometry-none-s42 | hide-hold | 1.40 | 1.17 | 2.20 | 0.64 | 1.74 | 1.02 | 3.49 | 1.01 | 1.01 | 0/16 | 14/2/0/0 | 382 | 0 |
| geometry-none-s42 | hide-carry | 1.22 | 1.17 | 1.39 | 0.64 | 1.74 | 1.13 | 3.60 | 0.80 | 0.92 | 0/16 | 15/1/0/0 | 402 | 133 |
| geometry-none-s43 | static | 2.89 | 2.04 | 5.33 | 0.76 | 2.19 | 3.02 | 5.07 | 2.39 | 1.60 | 1/16 | 12/3/0/1 |  |  |
| geometry-none-s43 | hide-hold | 1.69 | 1.09 | 3.00 | 0.76 | 2.19 | 1.02 | 4.45 | 1.23 | 1.23 | 0/16 | 13/3/0/0 | 363 | 0 |
| geometry-none-s43 | hide-carry | 3.35 | 1.09 | 1.44 | 0.76 | 2.19 | 9.22 | 10.74 | 0.91 | 1.06 | 1/16 | 13/2/1/0 | 380 | 125 |
| geometry-none-s44 | static | 6.15 | 23.15 | 9.59 | 0.70 | 1.61 | 1.72 | 12.82 | 3.19 | 2.72 | 2/16 | 12/2/1/1 |  |  |
| geometry-none-s44 | hide-hold | 1.52 | 0.63 | 3.00 | 0.70 | 1.61 | 1.04 | 3.60 | 1.11 | 1.13 | 0/16 | 14/2/0/0 | 380 | 0 |
| geometry-none-s44 | hide-carry | 1.15 | 0.63 | 1.43 | 0.70 | 1.61 | 1.14 | 3.73 | 0.71 | 0.89 | 0/16 | 15/1/0/0 | 393 | 130 |
| geometry-frame-s42 | static | 14.49 | 23.75 | 42.41 | 0.75 | 2.01 | 1.61 | 11.84 | 13.46 | 11.91 | 2/16 | 11/3/0/2 |  |  |
| geometry-frame-s42 | hide-hold | 1.66 | 0.84 | 3.02 | 0.75 | 2.01 | 1.13 | 4.98 | 1.21 | 1.22 | 0/16 | 13/3/0/0 | 400 | 0 |
| geometry-frame-s42 | hide-carry | 3.38 | 0.84 | 1.51 | 0.75 | 2.01 | 9.50 | 7.61 | 2.46 | 1.75 | 1/16 | 13/2/0/1 | 405 | 137 |
| geometry-frame-s43 | static | 3.17 | 1.98 | 7.73 | 0.81 | 2.00 | 1.85 | 5.76 | 2.68 | 2.18 | 1/16 | 12/3/0/1 |  |  |
| geometry-frame-s43 | hide-hold | 1.51 | 1.15 | 2.32 | 0.81 | 2.00 | 1.04 | 4.43 | 1.03 | 1.05 | 0/16 | 13/3/0/0 | 371 | 0 |
| geometry-frame-s43 | hide-carry | 1.32 | 1.15 | 1.57 | 0.81 | 2.00 | 1.02 | 4.50 | 0.83 | 0.94 | 0/16 | 14/2/0/0 | 387 | 129 |
| geometry-frame-s44 | static | 4.04 | 1.97 | 10.78 | 0.68 | 1.61 | 2.66 | 5.79 | 3.57 | 2.58 | 1/16 | 13/2/0/1 |  |  |
| geometry-frame-s44 | hide-hold | 1.54 | 0.94 | 2.83 | 0.68 | 1.61 | 1.16 | 3.97 | 1.12 | 1.14 | 0/16 | 14/2/0/0 | 383 | 0 |
| geometry-frame-s44 | hide-carry | 1.24 | 0.94 | 1.59 | 0.68 | 1.61 | 1.17 | 3.97 | 0.78 | 0.92 | 0/16 | 15/1/0/0 | 396 | 129 |
| geometry-constant-s42 | static | 1.78 | 1.93 | 1.74 | 0.69 | 1.72 | 2.62 | 4.21 | 1.37 | 1.11 | 0/16 | 12/4/0/0 |  |  |
| geometry-constant-s42 | hide-hold | 1.42 | 0.78 | 2.44 | 0.69 | 1.72 | 1.06 | 3.75 | 1.01 | 1.05 | 0/16 | 14/2/0/0 | 390 | 0 |
| geometry-constant-s42 | hide-carry | 1.21 | 0.78 | 1.61 | 0.69 | 1.72 | 1.04 | 3.74 | 0.79 | 0.91 | 0/16 | 14/2/0/0 | 387 | 124 |
| geometry-constant-s43 | static | 3.24 | 1.92 | 7.62 | 0.75 | 1.73 | 2.54 | 4.67 | 2.83 | 2.26 | 1/16 | 13/2/0/1 |  |  |
| geometry-constant-s43 | hide-hold | 1.60 | 0.88 | 3.06 | 0.75 | 1.73 | 1.04 | 3.50 | 1.18 | 1.23 | 0/16 | 14/2/0/0 | 380 | 0 |
| geometry-constant-s43 | hide-carry | 1.26 | 0.88 | 1.54 | 0.75 | 1.73 | 1.22 | 3.60 | 0.81 | 0.94 | 0/16 | 15/1/0/0 | 386 | 124 |
| geometry-constant-s44 | static | 6.16 | 23.60 | 8.88 | 0.79 | 1.80 | 2.01 | 12.77 | 3.47 | 2.89 | 2/16 | 11/3/1/1 |  |  |
| geometry-constant-s44 | hide-hold | 1.59 | 1.59 | 2.52 | 0.79 | 1.80 | 1.09 | 3.67 | 1.19 | 1.16 | 0/16 | 14/2/0/0 | 376 | 0 |
| geometry-constant-s44 | hide-carry | 1.37 | 1.59 | 1.63 | 0.79 | 1.80 | 1.10 | 3.99 | 0.93 | 1.02 | 0/16 | 15/1/0/0 | 385 | 123 |

### oracle: paired policy − static (mm; negative = better) and success criteria

| family | policy | all [per seed] | full_occlusion [per seed] | worst visible-scenario change | rot deg [per seed] | criterion 1 (full_occl better, all seeds) | criterion 2 (no visible scenario worse > 0.5 mm) |
|---|---|---|---|---:|---|---|---|
| none | hide-hold | -2.54 [-1.80/-1.20/-4.63] | -8.04 [-0.63/-0.95/-22.52] | +0.00 | -3.57 [-0.86/-0.62/-9.22] | yes | yes |
| none | hide-carry | -2.17 [-1.97/+0.46/-5.00] | -8.04 [-0.63/-0.95/-22.52] | +6.20 | -1.39 [-0.76/+5.67/-9.09] | yes | no |
| frame | hide-hold | -5.66 [-12.83/-1.66/-2.49] | -8.26 [-22.91/-0.83/-1.03] | +0.00 | -3.34 [-6.86/-1.32/-1.82] | yes | yes |
| frame | hide-carry | -5.26 [-11.12/-1.85/-2.80] | -8.26 [-22.91/-0.83/-1.03] | +7.88 | -2.44 [-4.23/-1.26/-1.82] | yes | no |
| constant | hide-hold | -2.19 [-0.36/-1.64/-4.57] | -8.07 [-1.15/-1.05/-22.01] | +0.70 | -3.58 [-0.46/-1.17/-9.10] | yes | no |
| constant | hide-carry | -2.45 [-0.57/-1.98/-4.79] | -8.07 [-1.15/-1.05/-22.01] | +0.00 | -3.44 [-0.47/-1.07/-8.78] | yes | yes |

### oracle: paired family comparison A − B (same seed, same policy; mm, negative = A better)

| A − B | policy | all [per seed] | partial_occlusion [per seed] | full_occlusion [per seed] | worst visible-scenario change | rot deg [per seed] | A better (all seeds lower, no visible scenario worse > 0.5) |
|---|---|---|---|---|---:|---|---|
| frame − none | static | +3.15 [+11.30/+0.28/-2.12] | +0.05 [+0.11/+0.05/-0.02] | +0.24 [+21.95/-0.06/-21.18] | +34.27 | +0.38 [+7.48/+0.68/-7.03] | no |
| frame − none | hide-hold | +0.03 [+0.26/-0.18/+0.02] | +0.05 [+0.11/+0.05/-0.02] | +0.01 [-0.33/+0.06/+0.31] | +0.82 | +0.61 [+1.49/-0.02/+0.37] | no |
| frame − none | hide-carry | +0.07 [+2.15/-2.03/+0.08] | +0.05 [+0.11/+0.05/-0.02] | +0.01 [-0.33/+0.06/+0.31] | +8.37 | -0.67 [+4.01/-6.24/+0.24] | no |
| constant − none | static | -0.35 [-1.41/+0.35/+0.00] | +0.04 [+0.04/-0.01/+0.09] | +0.15 [+0.12/-0.12/+0.45] | +2.28 | -0.20 [-0.15/-0.40/-0.04] | no |
| constant − none | hide-hold | -0.00 [+0.03/-0.09/+0.06] | +0.04 [+0.04/-0.01/+0.09] | +0.12 [-0.39/-0.22/+0.96] | +0.24 | -0.21 [+0.25/-0.94/+0.07] | no |
| constant − none | hide-carry | -0.63 [-0.01/-2.09/+0.21] | +0.04 [+0.04/-0.01/+0.09] | +0.12 [-0.39/-0.22/+0.96] | +0.21 | -2.25 [+0.14/-7.14/+0.26] | no |

## registered init: clip-macro surface error mm

| model | policy | all | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | trans mm | ADD-S mm | lost_final50 | clean/rec/spin/lost | hidden frames | attached-hold frames |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| geometry-none-s42 | static | 5.80 | 23.94 | 7.49 | 0.65 | 1.73 | 1.95 | 9.35 | 4.84 | 3.37 | 2/16 | 12/2/0/2 |  |  |
| geometry-none-s42 | hide-hold | 1.57 | 1.17 | 2.76 | 0.65 | 1.73 | 1.15 | 3.60 | 1.17 | 1.12 | 0/16 | 14/2/0/0 | 393 | 0 |
| geometry-none-s42 | hide-carry | 1.20 | 1.17 | 1.39 | 0.65 | 1.73 | 1.03 | 3.58 | 0.78 | 0.91 | 0/16 | 15/1/0/0 | 389 | 128 |
| geometry-none-s43 | static | 2.91 | 1.94 | 5.49 | 0.76 | 2.16 | 2.99 | 5.06 | 2.41 | 1.60 | 1/16 | 12/3/0/1 |  |  |
| geometry-none-s43 | hide-hold | 1.60 | 0.62 | 2.81 | 0.76 | 2.16 | 1.07 | 4.51 | 1.15 | 1.15 | 0/16 | 13/3/0/0 | 376 | 0 |
| geometry-none-s43 | hide-carry | 1.28 | 0.62 | 1.51 | 0.76 | 2.16 | 1.11 | 4.46 | 0.80 | 0.92 | 0/16 | 14/2/0/0 | 389 | 127 |
| geometry-none-s44 | static | 6.38 | 23.15 | 9.30 | 0.68 | 1.63 | 2.92 | 13.05 | 3.41 | 2.79 | 2/16 | 12/2/1/1 |  |  |
| geometry-none-s44 | hide-hold | 1.62 | 0.77 | 3.33 | 0.68 | 1.63 | 1.02 | 3.64 | 1.20 | 1.21 | 0/16 | 14/2/0/0 | 386 | 0 |
| geometry-none-s44 | hide-carry | 1.23 | 0.77 | 1.65 | 0.68 | 1.63 | 1.13 | 3.78 | 0.77 | 0.92 | 0/16 | 14/2/0/0 | 393 | 131 |
| geometry-frame-s42 | static | 12.14 | 59.20 | 12.82 | 0.75 | 4.85 | 1.92 | 17.36 | 10.95 | 9.46 | 2/16 | 11/2/1/2 |  |  |
| geometry-frame-s42 | hide-hold | 2.18 | 0.97 | 2.90 | 0.75 | 4.85 | 1.16 | 10.92 | 1.16 | 1.21 | 0/16 | 13/2/1/0 | 400 | 0 |
| geometry-frame-s42 | hide-carry | 1.88 | 0.97 | 1.68 | 0.75 | 4.85 | 1.14 | 11.09 | 0.80 | 0.96 | 0/16 | 14/1/1/0 | 396 | 126 |
| geometry-frame-s43 | static | 3.97 | 2.06 | 8.71 | 0.81 | 4.77 | 1.94 | 11.72 | 2.94 | 2.36 | 1/16 | 12/2/1/1 |  |  |
| geometry-frame-s43 | hide-hold | 1.95 | 0.65 | 2.27 | 0.81 | 4.77 | 1.02 | 10.17 | 0.96 | 1.04 | 0/16 | 13/2/1/0 | 372 | 0 |
| geometry-frame-s43 | hide-carry | 1.79 | 0.65 | 1.63 | 0.81 | 4.77 | 1.02 | 10.13 | 0.79 | 0.95 | 0/16 | 14/1/1/0 | 370 | 116 |
| geometry-frame-s44 | static | 5.34 | 1.92 | 16.36 | 0.68 | 1.63 | 2.30 | 5.92 | 4.90 | 4.23 | 2/16 | 13/1/0/2 |  |  |
| geometry-frame-s44 | hide-hold | 1.51 | 0.80 | 2.74 | 0.68 | 1.63 | 1.18 | 3.98 | 1.09 | 1.12 | 0/16 | 14/2/0/0 | 377 | 0 |
| geometry-frame-s44 | hide-carry | 1.26 | 0.80 | 1.71 | 0.68 | 1.63 | 1.17 | 3.96 | 0.80 | 0.93 | 0/16 | 14/2/0/0 | 390 | 126 |
| geometry-constant-s42 | static | 1.78 | 1.89 | 1.82 | 0.68 | 1.70 | 2.59 | 4.15 | 1.38 | 1.12 | 0/16 | 13/3/0/0 |  |  |
| geometry-constant-s42 | hide-hold | 1.58 | 0.68 | 3.13 | 0.68 | 1.70 | 1.05 | 3.70 | 1.20 | 1.21 | 0/16 | 14/2/0/0 | 384 | 0 |
| geometry-constant-s42 | hide-carry | 1.17 | 0.68 | 1.59 | 0.68 | 1.70 | 0.98 | 3.72 | 0.77 | 0.89 | 0/16 | 14/2/0/0 | 376 | 122 |
| geometry-constant-s43 | static | 14.56 | 91.72 | 8.00 | 0.75 | 1.72 | 2.53 | 8.54 | 14.03 | 12.37 | 2/16 | 12/2/0/2 |  |  |
| geometry-constant-s43 | hide-hold | 1.64 | 0.89 | 3.15 | 0.75 | 1.72 | 1.12 | 3.53 | 1.23 | 1.25 | 0/16 | 14/2/0/0 | 382 | 0 |
| geometry-constant-s43 | hide-carry | 1.22 | 0.89 | 1.57 | 0.75 | 1.72 | 1.03 | 3.54 | 0.78 | 0.93 | 0/16 | 15/1/0/0 | 385 | 123 |
| geometry-constant-s44 | static | 4.62 | 24.87 | 2.12 | 0.80 | 1.80 | 1.96 | 12.69 | 1.61 | 1.46 | 1/16 | 12/3/1/0 |  |  |
| geometry-constant-s44 | hide-hold | 1.78 | 1.72 | 3.26 | 0.80 | 1.80 | 1.06 | 3.96 | 1.36 | 1.35 | 0/16 | 13/3/0/0 | 378 | 0 |
| geometry-constant-s44 | hide-carry | 1.41 | 1.72 | 1.76 | 0.80 | 1.80 | 1.08 | 4.00 | 0.97 | 1.06 | 0/16 | 13/3/0/0 | 386 | 125 |

### registered: paired policy − static (mm; negative = better) and success criteria

| family | policy | all [per seed] | full_occlusion [per seed] | worst visible-scenario change | rot deg [per seed] | criterion 1 (full_occl better, all seeds) | criterion 2 (no visible scenario worse > 0.5 mm) |
|---|---|---|---|---:|---|---|---|
| none | hide-hold | -3.44 [-4.23/-1.31/-4.76] | -15.49 [-22.77/-1.32/-22.38] | +0.00 | -5.23 [-5.74/-0.55/-9.41] | yes | yes |
| none | hide-carry | -3.80 [-4.60/-1.63/-5.16] | -15.49 [-22.77/-1.32/-22.38] | +0.00 | -5.21 [-5.77/-0.60/-9.27] | yes | yes |
| frame | hide-hold | -5.26 [-9.95/-2.02/-3.82] | -20.26 [-58.24/-1.42/-1.12] | +0.00 | -3.31 [-6.44/-1.55/-1.94] | yes | yes |
| frame | hide-carry | -5.51 [-10.26/-2.18/-4.08] | -20.26 [-58.24/-1.42/-1.12] | +0.00 | -3.27 [-6.27/-1.59/-1.96] | yes | yes |
| constant | hide-hold | -5.32 [-0.21/-12.92/-2.83] | -38.40 [-1.21/-90.83/-23.15] | +1.31 | -4.73 [-0.45/-5.01/-8.73] | yes | no |
| constant | hide-carry | -5.72 [-0.61/-13.34/-3.21] | -38.40 [-1.21/-90.83/-23.15] | +0.00 | -4.70 [-0.43/-4.99/-8.69] | yes | yes |

### registered: paired family comparison A − B (same seed, same policy; mm, negative = A better)

| A − B | policy | all [per seed] | partial_occlusion [per seed] | full_occlusion [per seed] | worst visible-scenario change | rot deg [per seed] | A better (all seeds lower, no visible scenario worse > 0.5) |
|---|---|---|---|---|---:|---|---|
| frame − none | static | +2.12 [+6.34/+1.06/-1.04] | +0.06 [+0.11/+0.06/+0.00] | +4.72 [+35.26/+0.12/-21.23] | +7.06 | +2.51 [+8.02/+6.66/-7.13] | no |
| frame − none | hide-hold | +0.29 [+0.61/+0.36/-0.10] | +0.06 [+0.11/+0.06/+0.00] | -0.05 [-0.20/+0.03/+0.03] | +3.11 | +4.44 [+7.32/+5.66/+0.33] | no |
| frame − none | hide-carry | +0.41 [+0.68/+0.51/+0.03] | +0.06 [+0.11/+0.06/+0.00] | -0.05 [-0.20/+0.03/+0.03] | +3.11 | +4.46 [+7.51/+5.68/+0.18] | no |
| constant − none | static | +1.96 [-4.02/+11.65/-1.77] | +0.05 [+0.03/-0.01/+0.12] | +23.15 [-22.05/+89.78/+1.72] | +2.51 | -0.69 [-5.20/+3.48/-0.36] | no |
| constant − none | hide-hold | +0.07 [+0.00/+0.05/+0.16] | +0.05 [+0.03/-0.01/+0.12] | +0.24 [-0.50/+0.28/+0.94] | +0.37 | -0.19 [+0.09/-0.98/+0.31] | no |
| constant − none | hide-carry | +0.03 [-0.03/-0.06/+0.19] | +0.05 [+0.03/-0.01/+0.12] | +0.24 [-0.50/+0.28/+0.94] | +0.20 | -0.18 [+0.14/-0.91/+0.22] | no |

## Runtime hidden flag vs GT label (visible/amodal < 0.1), all frames of all runs

| init | policy | flagged & hidden | flagged & visible | missed hidden | visible & not flagged |
|---|---|---:|---:|---:|---:|
| oracle | hide-carry | 2738 | 783 | 16 | 52011 |
| oracle | hide-hold | 2699 | 726 | 55 | 52068 |
| registered | hide-carry | 2730 | 744 | 24 | 52050 |
| registered | hide-hold | 2697 | 751 | 57 | 52043 |
