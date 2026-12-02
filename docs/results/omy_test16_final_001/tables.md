# test16 final: static vs hide-hold vs hide-carry

Test clips: 16. Missing: 0. Clips with no hidden frame that differ from static: 0.

## oracle init: clip-macro surface error mm

| model | rule | all | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | trans mm | ADD-S mm | lost_final50 | clean/rec/spin/lost | failure clips |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| foundationpose | static | 11.46 | 24.86 | 2.01 | 5.28 | 19.45 | 8.50 | 33.40 | 5.82 | 4.52 | 2/16 | 9/3/4/0 | 6 |
| foundationpose | hide-hold | 5.60 | 1.52 | 2.01 | 5.28 | 8.79 | 7.36 | 16.44 | 4.08 | 3.08 | 0/16 | 10/5/1/0 | 3 |
| foundationpose | hide-carry | 7.00 | 1.52 | 2.01 | 5.28 | 15.45 | 6.32 | 21.02 | 3.97 | 3.27 | 1/16 | 11/3/2/0 | 3 |
| geometry-none-s42 | static | 29.48 | 143.78 | 0.87 | 0.67 | 40.24 | 4.64 | 14.21 | 28.94 | 24.93 | 4/16 | 10/2/0/4 | 4 |
| geometry-none-s42 | hide-hold | 6.00 | 0.72 | 0.87 | 0.67 | 15.63 | 6.87 | 9.66 | 5.01 | 3.42 | 1/16 | 11/4/0/1 | 3 |
| geometry-none-s42 | hide-carry | 4.97 | 0.72 | 0.87 | 0.67 | 15.63 | 2.73 | 9.37 | 3.99 | 2.77 | 1/16 | 12/3/0/1 | 2 |
| geometry-none-s43 | static | 15.07 | 41.40 | 0.97 | 0.69 | 2.27 | 36.07 | 7.82 | 14.57 | 11.30 | 3/16 | 11/2/0/3 | 3 |
| geometry-none-s43 | hide-hold | 10.25 | 1.02 | 0.98 | 0.69 | 13.86 | 25.36 | 11.48 | 8.25 | 6.03 | 2/16 | 11/3/1/1 | 3 |
| geometry-none-s43 | hide-carry | 4.59 | 1.02 | 0.98 | 0.69 | 13.86 | 2.71 | 8.96 | 2.68 | 2.06 | 1/16 | 12/3/1/0 | 1 |
| geometry-none-s44 | static | 29.74 | 138.93 | 0.90 | 0.56 | 21.65 | 26.77 | 13.58 | 29.24 | 24.98 | 4/16 | 11/1/0/4 | 4 |
| geometry-none-s44 | hide-hold | 11.24 | 0.97 | 0.92 | 0.56 | 15.35 | 28.01 | 14.67 | 9.07 | 6.53 | 2/16 | 10/4/1/1 | 4 |
| geometry-none-s44 | hide-carry | 10.27 | 0.97 | 0.92 | 0.56 | 15.35 | 24.13 | 14.64 | 8.07 | 5.74 | 2/16 | 10/4/1/1 | 3 |
| temporal-geometry-s42 | static | 19.49 | 67.72 | 0.88 | 0.71 | 39.47 | 3.43 | 12.82 | 18.54 | 14.89 | 4/16 | 10/2/0/4 | 4 |
| temporal-geometry-s42 | hide-hold | 4.71 | 0.88 | 0.89 | 0.71 | 8.28 | 8.91 | 6.84 | 4.24 | 3.19 | 0/16 | 11/5/0/0 | 2 |
| temporal-geometry-s42 | hide-carry | 3.26 | 0.88 | 0.89 | 0.71 | 8.28 | 3.12 | 6.62 | 2.75 | 2.06 | 0/16 | 11/5/0/0 | 1 |
| temporal-geometry-s43 | static | 26.91 | 72.88 | 0.92 | 0.59 | 20.98 | 49.08 | 16.69 | 23.77 | 21.52 | 4/16 | 11/1/1/3 | 5 |
| temporal-geometry-s43 | hide-hold | 6.69 | 0.88 | 0.94 | 0.59 | 14.27 | 10.89 | 9.37 | 4.86 | 3.45 | 1/16 | 10/5/1/0 | 3 |
| temporal-geometry-s43 | hide-carry | 5.54 | 0.88 | 0.94 | 0.59 | 14.27 | 6.31 | 9.40 | 3.58 | 2.48 | 1/16 | 10/5/1/0 | 2 |
| temporal-geometry-s44 | static | 29.74 | 138.93 | 0.90 | 0.56 | 21.65 | 26.77 | 13.58 | 29.24 | 24.98 | 4/16 | 11/1/0/4 | 4 |
| temporal-geometry-s44 | hide-hold | 11.24 | 0.97 | 0.92 | 0.56 | 15.35 | 28.01 | 14.67 | 9.07 | 6.53 | 2/16 | 10/4/1/1 | 4 |
| temporal-geometry-s44 | hide-carry | 10.27 | 0.97 | 0.92 | 0.56 | 15.35 | 24.13 | 14.64 | 8.07 | 5.74 | 2/16 | 10/4/1/1 | 3 |

### oracle: summary (geometry = mean ± sd over 5 unique checkpoints)

| rule | FoundationPose all | geometry all | FoundationPose full_occlusion | geometry full_occlusion | FP rot deg | geometry rot deg | failure clips FP / geometry (sum of 5) |
|---|---:|---:|---:|---:|---:|---:|---|
| static | 11.46 | 24.14 ± 5.86 | 24.86 | 92.94 ± 40.98 | 33.40 | 13.02 ± 2.91 | 6 / 20 |
| hide-hold | 5.60 | 7.78 ± 2.52 | 1.52 | 0.89 ± 0.10 | 16.44 | 10.40 ± 2.59 | 3 / 15 |
| hide-carry | 7.00 | 5.72 ± 2.39 | 1.52 | 0.89 ± 0.10 | 21.02 | 9.80 ± 2.63 | 3 / 9 |

### oracle: paired rule − static per checkpoint (mm; negative = better)

| model | rule | all | full_occlusion | worst visible-scenario change | rot deg |
|---|---|---:|---:|---:|---:|
| foundationpose | hide-hold | -5.86 | -23.34 | +0.00 | -16.96 |
| foundationpose | hide-carry | -4.46 | -23.34 | +0.00 | -12.38 |
| geometry-none-s42 | hide-hold | -23.48 | -143.07 | +2.23 | -4.55 |
| geometry-none-s42 | hide-carry | -24.51 | -143.07 | +0.00 | -4.84 |
| geometry-none-s43 | hide-hold | -4.82 | -40.37 | +11.60 | +3.67 |
| geometry-none-s43 | hide-carry | -10.48 | -40.37 | +11.60 | +1.15 |
| geometry-none-s44 | hide-hold | -18.51 | -137.96 | +1.24 | +1.08 |
| geometry-none-s44 | hide-carry | -19.48 | -137.96 | +0.02 | +1.05 |
| temporal-geometry-s42 | hide-hold | -14.78 | -66.84 | +5.49 | -5.99 |
| temporal-geometry-s42 | hide-carry | -16.23 | -66.84 | +0.01 | -6.20 |
| temporal-geometry-s43 | hide-hold | -20.22 | -72.00 | +0.01 | -7.32 |
| temporal-geometry-s43 | hide-carry | -21.37 | -72.00 | +0.01 | -7.29 |
| temporal-geometry-s44 | hide-hold | -18.51 | -137.96 | +1.24 | +1.08 |
| temporal-geometry-s44 | hide-carry | -19.48 | -137.96 | +0.02 | +1.05 |

## registered init: clip-macro surface error mm

| model | rule | all | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat | rot deg | trans mm | ADD-S mm | lost_final50 | clean/rec/spin/lost | failure clips |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| foundationpose | static | 10.27 | 9.74 | 2.02 | 5.24 | 21.47 | 9.30 | 33.52 | 6.27 | 4.97 | 1/16 | 8/4/4/0 | 6 |
| foundationpose | hide-hold | 7.58 | 1.53 | 2.01 | 5.24 | 8.74 | 15.37 | 26.92 | 5.22 | 3.72 | 1/16 | 10/3/2/1 | 4 |
| foundationpose | hide-carry | 9.68 | 1.53 | 2.01 | 5.24 | 16.03 | 16.48 | 31.04 | 6.55 | 4.64 | 2/16 | 10/2/2/2 | 4 |
| geometry-none-s42 | static | 25.32 | 144.63 | 0.86 | 0.68 | 21.45 | 6.37 | 15.72 | 24.60 | 21.76 | 3/16 | 11/2/0/3 | 4 |
| geometry-none-s42 | hide-hold | 6.20 | 0.80 | 0.87 | 0.68 | 15.25 | 7.97 | 13.93 | 3.96 | 2.92 | 1/16 | 11/4/1/0 | 2 |
| geometry-none-s42 | hide-carry | 5.58 | 0.80 | 0.87 | 0.68 | 15.25 | 5.51 | 13.97 | 3.31 | 2.41 | 1/16 | 11/4/1/0 | 1 |
| geometry-none-s43 | static | 18.92 | 63.95 | 0.97 | 0.70 | 6.98 | 35.49 | 21.43 | 15.23 | 11.62 | 4/16 | 10/2/1/3 | 6 |
| geometry-none-s43 | hide-hold | 10.87 | 1.00 | 0.98 | 0.70 | 15.07 | 26.67 | 16.40 | 8.56 | 6.24 | 2/16 | 11/3/1/1 | 3 |
| geometry-none-s43 | hide-carry | 10.20 | 1.00 | 0.98 | 0.70 | 15.07 | 23.97 | 16.40 | 7.83 | 5.66 | 2/16 | 11/3/1/1 | 2 |
| geometry-none-s44 | static | 21.57 | 71.69 | 0.90 | 0.57 | 22.41 | 26.93 | 20.03 | 18.23 | 15.39 | 4/16 | 11/1/1/3 | 4 |
| geometry-none-s44 | hide-hold | 9.75 | 0.94 | 0.91 | 0.57 | 8.51 | 28.90 | 11.50 | 8.94 | 6.37 | 1/16 | 10/5/0/1 | 3 |
| geometry-none-s44 | hide-carry | 8.59 | 0.94 | 0.91 | 0.57 | 8.51 | 24.26 | 11.53 | 7.74 | 5.45 | 1/16 | 10/5/0/1 | 2 |
| temporal-geometry-s42 | static | 27.20 | 128.22 | 0.88 | 0.72 | 39.50 | 4.01 | 13.45 | 26.54 | 22.97 | 4/16 | 10/2/0/4 | 4 |
| temporal-geometry-s42 | hide-hold | 8.69 | 0.85 | 0.88 | 0.72 | 8.35 | 24.77 | 10.06 | 8.00 | 5.74 | 1/16 | 11/4/0/1 | 3 |
| temporal-geometry-s42 | hide-carry | 8.39 | 0.85 | 0.88 | 0.72 | 8.35 | 23.58 | 10.31 | 7.68 | 5.52 | 1/16 | 11/4/0/1 | 2 |
| temporal-geometry-s43 | static | 21.85 | 73.01 | 0.92 | 0.59 | 19.14 | 30.65 | 20.88 | 18.48 | 15.18 | 4/16 | 11/1/1/3 | 5 |
| temporal-geometry-s43 | hide-hold | 9.47 | 0.98 | 0.93 | 0.59 | 8.44 | 27.80 | 11.19 | 8.67 | 6.32 | 1/16 | 11/4/0/1 | 3 |
| temporal-geometry-s43 | hide-carry | 4.00 | 0.98 | 0.93 | 0.59 | 8.44 | 5.95 | 9.07 | 3.29 | 2.32 | 0/16 | 11/5/0/0 | 2 |
| temporal-geometry-s44 | static | 21.57 | 71.69 | 0.90 | 0.57 | 22.41 | 26.93 | 20.03 | 18.23 | 15.39 | 4/16 | 11/1/1/3 | 4 |
| temporal-geometry-s44 | hide-hold | 9.75 | 0.94 | 0.91 | 0.57 | 8.51 | 28.90 | 11.50 | 8.94 | 6.37 | 1/16 | 10/5/0/1 | 3 |
| temporal-geometry-s44 | hide-carry | 8.59 | 0.94 | 0.91 | 0.57 | 8.51 | 24.26 | 11.53 | 7.74 | 5.45 | 1/16 | 10/5/0/1 | 2 |

### registered: summary (geometry = mean ± sd over 5 unique checkpoints)

| rule | FoundationPose all | geometry all | FoundationPose full_occlusion | geometry full_occlusion | FP rot deg | geometry rot deg | failure clips FP / geometry (sum of 5) |
|---|---:|---:|---:|---:|---:|---:|---|
| static | 10.27 | 22.98 ± 2.93 | 9.74 | 96.30 ± 33.32 | 33.52 | 18.30 ± 3.15 | 6 / 23 |
| hide-hold | 7.58 | 8.99 ± 1.56 | 1.53 | 0.91 ± 0.08 | 26.92 | 12.61 ± 2.27 | 4 / 14 |
| hide-carry | 9.68 | 7.35 ± 2.24 | 1.53 | 0.91 ± 0.08 | 31.04 | 12.25 ± 2.63 | 4 / 9 |

### registered: paired rule − static per checkpoint (mm; negative = better)

| model | rule | all | full_occlusion | worst visible-scenario change | rot deg |
|---|---|---:|---:|---:|---:|
| foundationpose | hide-hold | -2.69 | -8.21 | +6.06 | -6.60 |
| foundationpose | hide-carry | -0.59 | -8.21 | +7.17 | -2.48 |
| geometry-none-s42 | hide-hold | -19.13 | -143.83 | +1.60 | -1.79 |
| geometry-none-s42 | hide-carry | -19.74 | -143.83 | +0.00 | -1.75 |
| geometry-none-s43 | hide-hold | -8.05 | -62.95 | +8.09 | -5.04 |
| geometry-none-s43 | hide-carry | -8.72 | -62.95 | +8.10 | -5.03 |
| geometry-none-s44 | hide-hold | -11.82 | -70.75 | +1.97 | -8.54 |
| geometry-none-s44 | hide-carry | -12.98 | -70.75 | +0.02 | -8.51 |
| temporal-geometry-s42 | hide-hold | -18.52 | -127.37 | +20.77 | -3.39 |
| temporal-geometry-s42 | hide-carry | -18.81 | -127.37 | +19.58 | -3.14 |
| temporal-geometry-s43 | hide-hold | -12.39 | -72.03 | +0.01 | -9.70 |
| temporal-geometry-s43 | hide-carry | -17.85 | -72.03 | +0.01 | -11.81 |
| temporal-geometry-s44 | hide-hold | -11.82 | -70.75 | +1.97 | -8.54 |
| temporal-geometry-s44 | hide-carry | -12.98 | -70.75 | +0.02 | -8.51 |

