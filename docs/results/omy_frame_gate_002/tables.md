# Frame gate: validation 16 tables

Evaluations read: 53; incomplete or missing: none

## Surface error mm (clip macro)

| run | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | lost>50mm | clean/rec/spin/lost | g mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| oracle/delay-15/geometry-frame-s42 | 7.40 | 24.10 | 11.82 | 0.75 | 4.86 | 1.54 | 2/16 | 11/2/1/2 | 0.324 |
| oracle/delay-15/geometry-frame-s43 | 2.36 | 2.10 | 2.28 | 0.79 | 4.77 | 1.92 | 0/16 | 12/3/1/0 | 0.356 |
| oracle/delay-15/geometry-frame-s44 | 3.64 | 1.91 | 9.74 | 0.69 | 1.61 | 2.15 | 1/16 | 13/2/0/1 | 0.329 |
| oracle/delay-15/geometry-none-s42 | 13.48 | 85.28 | 7.52 | 0.65 | 1.75 | 1.97 | 2/16 | 13/1/0/2 |  |
| oracle/delay-15/geometry-none-s43 | 3.53 | 1.96 | 7.69 | 0.75 | 2.16 | 3.29 | 1/16 | 12/3/0/1 |  |
| oracle/delay-15/geometry-none-s44 | 9.74 | 65.96 | 2.55 | 0.70 | 1.60 | 1.70 | 1/16 | 12/3/0/1 |  |
| oracle/g0.0/geometry-frame-s42 | 3.10 | 8.81 | 4.10 | 1.32 | 0.79 | 2.32 | 0/16 | 12/3/1/0 | 0.000 |
| oracle/g0.0/geometry-frame-s43 | 4.20 | 8.53 | 4.47 | 1.27 | 4.78 | 3.54 | 0/16 | 11/1/4/0 | 0.000 |
| oracle/g0.0/geometry-frame-s44 | 10.20 | 62.31 | 5.59 | 1.23 | 0.75 | 2.57 | 1/16 | 11/1/3/1 | 0.000 |
| oracle/g0.5/geometry-frame-s42 | 6.49 | 25.83 | 8.82 | 0.79 | 1.97 | 2.17 | 2/16 | 11/3/0/2 | 0.500 |
| oracle/g0.5/geometry-frame-s43 | 9.40 | 52.59 | 7.55 | 0.93 | 1.90 | 1.61 | 2/16 | 12/2/0/2 | 0.500 |
| oracle/g0.5/geometry-frame-s44 | 2.16 | 3.42 | 2.76 | 0.77 | 1.95 | 2.13 | 0/16 | 12/4/0/0 | 0.500 |
| oracle/gtrainmean/geometry-frame-s42 | 9.52 | 63.99 | 2.31 | 0.78 | 1.89 | 1.78 | 1/16 | 11/4/0/1 | 0.436 |
| oracle/gtrainmean/geometry-frame-s43 | 2.33 | 3.37 | 3.81 | 0.92 | 1.90 | 1.72 | 0/16 | 12/3/1/0 | 0.495 |
| oracle/gtrainmean/geometry-frame-s44 | 2.21 | 3.51 | 2.88 | 0.75 | 1.92 | 2.20 | 0/16 | 12/4/0/0 | 0.470 |
| oracle/joint-noise-0.02/geometry-frame-s42 | 4.46 | 2.89 | 12.69 | 0.75 | 2.01 | 1.63 | 1/16 | 11/3/1/1 | 0.287 |
| oracle/joint-noise-0.02/geometry-frame-s43 | 3.21 | 2.09 | 7.62 | 0.81 | 2.01 | 2.06 | 1/16 | 11/4/0/1 | 0.362 |
| oracle/joint-noise-0.02/geometry-frame-s44 | 5.90 | 1.93 | 18.22 | 0.67 | 1.64 | 2.69 | 1/16 | 13/2/0/1 | 0.330 |
| oracle/joint-noise-0.02/geometry-none-s42 | 6.09 | 25.00 | 8.13 | 0.66 | 1.76 | 1.93 | 2/16 | 11/3/0/2 |  |
| oracle/joint-noise-0.02/geometry-none-s43 | 2.82 | 2.02 | 5.44 | 0.78 | 1.73 | 2.96 | 1/16 | 12/3/0/1 |  |
| oracle/joint-noise-0.02/geometry-none-s44 | 12.20 | 85.86 | 2.22 | 0.68 | 1.63 | 1.93 | 1/16 | 12/3/0/1 |  |
| oracle/learned/geometry-constant-s42 | 1.78 | 1.93 | 1.74 | 0.69 | 1.72 | 2.62 | 0/16 | 12/4/0/0 | 1.000 |
| oracle/learned/geometry-constant-s43 | 3.24 | 1.92 | 7.62 | 0.75 | 1.73 | 2.54 | 1/16 | 13/2/0/1 | 1.000 |
| oracle/learned/geometry-constant-s44 | 6.16 | 23.60 | 8.88 | 0.79 | 1.80 | 2.01 | 2/16 | 11/3/1/1 | 1.000 |
| oracle/learned/geometry-frame-s42 | 14.49 | 23.75 | 42.41 | 0.75 | 2.01 | 1.61 | 2/16 | 11/3/0/2 | 0.322 |
| oracle/learned/geometry-frame-s43 | 3.17 | 1.98 | 7.73 | 0.81 | 2.00 | 1.85 | 1/16 | 12/3/0/1 | 0.361 |
| oracle/learned/geometry-frame-s44 | 4.04 | 1.97 | 10.78 | 0.68 | 1.61 | 2.66 | 1/16 | 13/2/0/1 | 0.331 |
| oracle/learned/geometry-none-s42 | 3.19 | 1.81 | 8.14 | 0.64 | 1.74 | 1.94 | 1/16 | 14/1/0/1 |  |
| oracle/learned/geometry-none-s43 | 2.89 | 2.04 | 5.33 | 0.76 | 2.19 | 3.02 | 1/16 | 12/3/0/1 |  |
| oracle/learned/geometry-none-s44 | 6.15 | 23.15 | 9.59 | 0.70 | 1.61 | 1.72 | 2/16 | 12/2/1/1 |  |
| oracle/swap-sequence/geometry-frame-s42 | 4.65 | 3.19 | 10.46 | 0.78 | 4.89 | 2.29 | 1/16 | 11/3/1/1 | 0.297 |
| oracle/swap-sequence/geometry-frame-s43 | 3.79 | 3.48 | 8.78 | 0.86 | 1.98 | 2.50 | 1/16 | 10/4/1/1 | 0.366 |
| oracle/swap-sequence/geometry-frame-s44 | 15.68 | 92.12 | 9.86 | 0.71 | 4.87 | 2.63 | 2/16 | 11/2/1/2 | 0.365 |
| oracle/swap-sequence/geometry-none-s42 | 6.12 | 22.93 | 8.41 | 0.72 | 1.94 | 2.60 | 2/16 | 11/3/1/1 |  |
| oracle/swap-sequence/geometry-none-s43 | 3.47 | 3.87 | 5.44 | 0.88 | 2.17 | 4.24 | 0/16 | 11/4/1/0 |  |
| oracle/swap-sequence/geometry-none-s44 | 9.71 | 62.58 | 3.20 | 0.76 | 1.61 | 2.59 | 1/16 | 12/3/0/1 |  |
| reference/foundationpose | 11.78 | 60.25 | 5.26 | 4.27 | 5.47 | 4.41 | 1/16 | 9/3/3/1 |  |
| reference/kinematic-refine | 5.21 | 7.08 | 5.35 | 4.28 | 5.47 | 4.62 | 0/16 | 9/4/3/0 |  |
| reference/retrain-geometry-previous-s42 | 9.48 | 63.91 | 1.97 | 0.76 | 1.70 | 2.14 | 1/16 | 12/3/0/1 |  |
| reference/retrain-geometry-previous-s43 | 11.72 | 61.92 | 11.14 | 0.78 | 1.84 | 2.81 | 2/16 | 12/2/0/2 |  |
| reference/retrain-geometry-previous-s44 | 6.15 | 23.15 | 9.59 | 0.70 | 1.61 | 1.72 | 2/16 | 12/2/1/1 |  |
| reference/retrain-visual-ft-s42 | 5.78 | 22.83 | 3.20 | 1.01 | 4.74 | 4.21 | 1/16 | 10/2/4/0 |  |
| reference/retrain-visual-ft-s43 | 5.93 | 23.14 | 2.41 | 1.00 | 4.76 | 5.42 | 1/16 | 10/3/3/0 |  |
| reference/retrain-visual-ft-s44 | 5.88 | 23.54 | 3.04 | 1.13 | 4.81 | 4.25 | 1/16 | 10/2/4/0 |  |
| registered/learned/geometry-constant-s42 | 1.78 | 1.89 | 1.82 | 0.68 | 1.70 | 2.59 | 0/16 | 13/3/0/0 | 1.000 |
| registered/learned/geometry-constant-s43 | 14.56 | 91.72 | 8.00 | 0.75 | 1.72 | 2.53 | 2/16 | 12/2/0/2 | 1.000 |
| registered/learned/geometry-constant-s44 | 4.62 | 24.87 | 2.12 | 0.80 | 1.80 | 1.96 | 1/16 | 12/3/1/0 | 1.000 |
| registered/learned/geometry-frame-s42 | 12.14 | 59.20 | 12.82 | 0.75 | 4.85 | 1.92 | 2/16 | 11/2/1/2 | 0.326 |
| registered/learned/geometry-frame-s43 | 3.97 | 2.06 | 8.71 | 0.81 | 4.77 | 1.94 | 1/16 | 12/2/1/1 | 0.364 |
| registered/learned/geometry-frame-s44 | 5.34 | 1.92 | 16.36 | 0.68 | 1.63 | 2.30 | 2/16 | 13/1/0/2 | 0.335 |
| registered/learned/geometry-none-s42 | 5.80 | 23.94 | 7.49 | 0.65 | 1.73 | 1.95 | 2/16 | 12/2/0/2 |  |
| registered/learned/geometry-none-s43 | 2.91 | 1.94 | 5.49 | 0.76 | 2.16 | 2.99 | 1/16 | 12/3/0/1 |  |
| registered/learned/geometry-none-s44 | 6.38 | 23.15 | 9.30 | 0.68 | 1.63 | 2.92 | 2/16 | 12/2/1/1 |  |

## Paired difference vs none, same seed (mm; negative = better)

| comparison | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | seeds |
|---|---:|---:|---:|---:|---:|---:|---:|
| oracle/delay-15/geometry-frame | -4.45 ±2.83 [-6.1/-1.2/-6.1] | -41.70 ±36.26 [-61.2/+0.1/-64.0] | +2.03 ±6.60 [+4.3/-5.4/+7.2] | +0.04 ±0.06 [+0.1/+0.0/-0.0] | +1.91 ±1.66 [+3.1/+2.6/+0.0] | -0.45 ±0.91 [-0.4/-1.4/+0.5] | 42,43,44 |
| oracle/g0.0/geometry-frame | +1.75 ±2.10 [-0.1/+1.3/+4.0] | +17.55 ±18.72 [+7.0/+6.5/+39.2] | -2.97 ±1.82 [-4.0/-0.9/-4.0] | +0.57 ±0.09 [+0.7/+0.5/+0.5] | +0.26 ±2.02 [-0.9/+2.6/-0.9] | +0.58 ±0.24 [+0.4/+0.5/+0.8] | 42,43,44 |
| oracle/g0.5/geometry-frame | +1.94 ±5.38 [+3.3/+6.5/-4.0] | +18.28 ±35.49 [+24.0/+50.5/-19.7] | -1.31 ±4.84 [+0.7/+2.2/-6.8] | +0.13 ±0.05 [+0.1/+0.2/+0.1] | +0.09 ±0.33 [+0.2/-0.3/+0.3] | -0.26 ±1.00 [+0.2/-1.4/+0.4] | 42,43,44 |
| oracle/gtrainmean/geometry-frame | +0.61 ±5.23 [+6.3/-0.6/-3.9] | +14.63 ±42.50 [+62.2/+1.3/-19.6] | -4.69 ±2.78 [-5.8/-1.5/-6.7] | +0.12 ±0.06 [+0.1/+0.2/+0.0] | +0.06 ±0.30 [+0.1/-0.3/+0.3] | -0.33 ±0.90 [-0.2/-1.3/+0.5] | 42,43,44 |
| oracle/joint-noise-0.02/geometry-frame | -2.52 ±3.43 [-1.6/+0.4/-6.3] | -35.32 ±43.53 [-22.1/+0.1/-83.9] | +7.58 ±7.39 [+4.6/+2.2/+16.0] | +0.04 ±0.05 [+0.1/+0.0/-0.0] | +0.18 ±0.15 [+0.3/+0.3/+0.0] | -0.15 ±0.84 [-0.3/-0.9/+0.8] | 42,43,44 |
| oracle/learned/geometry-constant | -0.35 ±0.93 [-1.4/+0.3/+0.0] | +0.15 ±0.29 [+0.1/-0.1/+0.4] | -1.61 ±4.41 [-6.4/+2.3/-0.7] | +0.04 ±0.05 [+0.0/-0.0/+0.1] | -0.09 ±0.33 [-0.0/-0.5/+0.2] | +0.16 ±0.59 [+0.7/-0.5/+0.3] | 42,43,44 |
| oracle/learned/geometry-frame | +3.15 ±7.16 [+11.3/+0.3/-2.1] | +0.24 ±21.56 [+21.9/-0.1/-21.2] | +12.62 ±18.76 [+34.3/+2.4/+1.2] | +0.05 ±0.06 [+0.1/+0.1/-0.0] | +0.03 ±0.23 [+0.3/-0.2/-0.0] | -0.19 ±1.06 [-0.3/-1.2/+0.9] | 42,43,44 |
| oracle/swap-sequence/geometry-frame | +1.60 ±3.88 [-1.5/+0.3/+6.0] | +3.13 ±24.83 [-19.7/-0.4/+29.5] | +4.02 ±2.38 [+2.0/+3.3/+6.7] | -0.00 ±0.06 [+0.1/-0.0/-0.1] | +2.01 ±1.91 [+2.9/-0.2/+3.3] | -0.67 ±0.94 [-0.3/-1.7/+0.0] | 42,43,44 |
| registered/learned/geometry-constant | +1.96 ±8.47 [-4.0/+11.7/-1.8] | +23.15 ±58.92 [-22.1/+89.8/+1.7] | -3.45 ±5.21 [-5.7/+2.5/-7.2] | +0.05 ±0.06 [+0.0/-0.0/+0.1] | -0.10 ±0.31 [-0.0/-0.4/+0.2] | -0.26 ±0.82 [+0.6/-0.5/-1.0] | 42,43,44 |
| registered/learned/geometry-frame | +2.12 ±3.80 [+6.3/+1.1/-1.0] | +4.72 ±28.52 [+35.3/+0.1/-21.2] | +5.21 ±1.92 [+5.3/+3.2/+7.1] | +0.06 ±0.05 [+0.1/+0.1/+0.0] | +1.91 ±1.67 [+3.1/+2.6/+0.0] | -0.57 ±0.51 [-0.0/-1.0/-0.6] | 42,43,44 |

## Translation mm / rotation deg (no symmetry) / ADD-S mm (supplementary), all 16

| run | trans | rot | ADD-S | bad-frame fraction | re-appearance rec/not/insufficient | median recovery s |
|---|---:|---:|---:|---:|---|---:|
| oracle/delay-15/geometry-frame-s42 | 5.82 | 16.02 | 3.95 | 0.132 | 32/3/0 | 0.0 |
| oracle/delay-15/geometry-frame-s43 | 1.34 | 10.52 | 1.20 | 0.071 | 34/1/0 | 0.0 |
| oracle/delay-15/geometry-frame-s44 | 3.22 | 5.05 | 2.83 | 0.036 | 34/1/0 | 0.0 |
| oracle/delay-15/geometry-none-s42 | 12.90 | 8.95 | 11.25 | 0.079 | 33/2/0 | 0.0 |
| oracle/delay-15/geometry-none-s43 | 3.00 | 5.40 | 1.93 | 0.046 | 34/1/0 | 0.0 |
| oracle/delay-15/geometry-none-s44 | 9.17 | 8.55 | 8.00 | 0.072 | 34/1/0 | 0.0 |
| oracle/g0.0/geometry-frame-s42 | 1.87 | 13.98 | 1.63 | 0.085 | 34/1/0 | 0.0 |
| oracle/g0.0/geometry-frame-s43 | 1.74 | 27.30 | 1.64 | 0.161 | 31/4/0 | 0.0 |
| oracle/g0.0/geometry-frame-s44 | 8.58 | 19.99 | 7.48 | 0.149 | 31/4/0 | 0.0 |
| oracle/g0.5/geometry-frame-s42 | 5.51 | 9.28 | 3.89 | 0.089 | 33/2/0 | 0.0 |
| oracle/g0.5/geometry-frame-s43 | 8.64 | 10.45 | 7.35 | 0.086 | 33/2/0 | 0.0 |
| oracle/g0.5/geometry-frame-s44 | 1.65 | 5.62 | 1.42 | 0.036 | 35/0/0 | 0.0 |
| oracle/gtrainmean/geometry-frame-s42 | 8.94 | 8.68 | 7.98 | 0.078 | 34/1/0 | 0.0 |
| oracle/gtrainmean/geometry-frame-s43 | 1.65 | 7.43 | 1.46 | 0.048 | 34/1/0 | 0.0 |
| oracle/gtrainmean/geometry-frame-s44 | 1.71 | 5.56 | 1.43 | 0.039 | 35/0/0 | 0.0 |
| oracle/joint-noise-0.02/geometry-frame-s42 | 3.83 | 8.04 | 2.99 | 0.058 | 33/2/0 | 0.0 |
| oracle/joint-noise-0.02/geometry-frame-s43 | 2.71 | 5.92 | 2.19 | 0.038 | 34/1/0 | 0.0 |
| oracle/joint-noise-0.02/geometry-frame-s44 | 5.48 | 4.79 | 4.96 | 0.039 | 34/1/0 | 0.0 |
| oracle/joint-noise-0.02/geometry-none-s42 | 5.13 | 9.19 | 3.66 | 0.087 | 33/2/0 | 0.0 |
| oracle/joint-noise-0.02/geometry-none-s43 | 2.39 | 4.22 | 1.60 | 0.034 | 34/1/0 | 0.0 |
| oracle/joint-noise-0.02/geometry-none-s44 | 11.62 | 8.83 | 10.21 | 0.069 | 34/1/0 | 0.0 |
| oracle/learned/geometry-constant-s42 | 1.37 | 4.21 | 1.11 | 0.024 | 35/0/0 | 0.0 |
| oracle/learned/geometry-constant-s43 | 2.83 | 4.67 | 2.26 | 0.036 | 34/1/0 | 0.0 |
| oracle/learned/geometry-constant-s44 | 3.47 | 12.77 | 2.89 | 0.091 | 33/2/0 | 0.0 |
| oracle/learned/geometry-frame-s42 | 13.46 | 11.84 | 11.91 | 0.092 | 33/2/0 | 0.0 |
| oracle/learned/geometry-frame-s43 | 2.68 | 5.76 | 2.18 | 0.036 | 34/1/0 | 0.0 |
| oracle/learned/geometry-frame-s44 | 3.57 | 5.79 | 2.58 | 0.044 | 34/1/0 | 0.0 |
| oracle/learned/geometry-none-s42 | 2.79 | 4.36 | 2.38 | 0.032 | 34/1/0 | 0.0 |
| oracle/learned/geometry-none-s43 | 2.39 | 5.07 | 1.60 | 0.039 | 34/1/0 | 0.0 |
| oracle/learned/geometry-none-s44 | 3.19 | 12.82 | 2.72 | 0.085 | 33/2/0 | 0.0 |
| oracle/swap-sequence/geometry-frame-s42 | 3.41 | 13.35 | 2.71 | 0.091 | 33/2/0 | 0.0 |
| oracle/swap-sequence/geometry-frame-s43 | 2.94 | 9.18 | 2.48 | 0.069 | 33/2/0 | 0.0 |
| oracle/swap-sequence/geometry-frame-s44 | 14.30 | 17.69 | 12.67 | 0.137 | 32/3/0 | 0.0 |
| oracle/swap-sequence/geometry-none-s42 | 3.28 | 14.04 | 2.80 | 0.092 | 33/2/0 | 0.0 |
| oracle/swap-sequence/geometry-none-s43 | 2.75 | 7.15 | 1.93 | 0.061 | 35/0/0 | 0.0 |
| oracle/swap-sequence/geometry-none-s44 | 9.15 | 8.24 | 8.11 | 0.083 | 34/1/0 | 0.0 |
| reference/foundationpose | 9.44 | 26.77 | 8.37 | 0.198 | 31/4/0 | 0.0 |
| reference/kinematic-refine | 2.71 | 25.87 | 2.44 | 0.160 | 32/3/0 | 0.0 |
| reference/retrain-geometry-previous-s42 | 8.86 | 8.42 | 7.70 | 0.068 | 34/1/0 | 0.0 |
| reference/retrain-geometry-previous-s43 | 11.12 | 9.71 | 9.14 | 0.092 | 33/2/0 | 0.0 |
| reference/retrain-geometry-previous-s44 | 3.19 | 12.82 | 2.72 | 0.085 | 33/2/0 | 0.0 |
| reference/retrain-visual-ft-s42 | 1.65 | 28.68 | 1.47 | 0.175 | 31/4/0 | 0.0 |
| reference/retrain-visual-ft-s43 | 2.04 | 26.56 | 1.64 | 0.165 | 32/3/0 | 0.0 |
| reference/retrain-visual-ft-s44 | 1.91 | 27.71 | 1.63 | 0.166 | 31/4/0 | 0.0 |
| registered/learned/geometry-constant-s42 | 1.38 | 4.15 | 1.12 | 0.024 | 35/0/0 | 0.0 |
| registered/learned/geometry-constant-s43 | 14.03 | 8.54 | 12.37 | 0.079 | 33/2/0 | 0.0 |
| registered/learned/geometry-constant-s44 | 1.61 | 12.69 | 1.46 | 0.080 | 34/1/0 | 0.0 |
| registered/learned/geometry-frame-s42 | 10.95 | 17.36 | 9.46 | 0.138 | 32/3/0 | 0.0 |
| registered/learned/geometry-frame-s43 | 2.94 | 11.72 | 2.36 | 0.080 | 33/2/0 | 0.0 |
| registered/learned/geometry-frame-s44 | 4.90 | 5.92 | 4.23 | 0.044 | 33/2/0 | 0.0 |
| registered/learned/geometry-none-s42 | 4.84 | 9.35 | 3.37 | 0.078 | 33/2/0 | 0.0 |
| registered/learned/geometry-none-s43 | 2.41 | 5.06 | 1.60 | 0.038 | 34/1/0 | 0.0 |
| registered/learned/geometry-none-s44 | 3.41 | 13.05 | 2.79 | 0.088 | 33/2/0 | 0.0 |

Clip counts: all 16, scenario=full_occlusion 2, scenario=grasp_transport 4, scenario=partial_occlusion 3, scenario=relative_motion 3, scenario=release_retreat 4, object=asymmetric 4, object=box 6, object=cylinder 6
