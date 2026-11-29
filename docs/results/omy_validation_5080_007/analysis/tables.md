# Random / shuffled robot training controls

gain retained = (cad-only − X) / (cad-only − geometry), seed-matched; 1 = as good as geometry, 0 = no better than cad-only. mm, frame 0 excluded.

geometry rerun vs 004 (max |Δ mean| over sequences, m): s42 0.00e+00, s43 0.00e+00, s44 0.00e+00

## oracle initialization

| seed | group | geometry | cad-only | random-robot | retained | shuffled-robot | retained |
|---|---|---|---|---|---|---|---|
| 42 | all9 | 2.34 | 3.27 | 3.35 | -0.09 | 2.71 | +0.60 |
| 43 | all9 | 2.66 | 2.85 | 2.50 | +1.86 | 2.86 | -0.06 |
| 44 | all9 | 2.01 | 6.69 | 6.64 | +0.01 | 6.94 | -0.05 |
| **mean** | **all9** | 2.34 | 4.27 | 4.16 | +0.59 [-0.09–+1.86] | 4.17 | +0.16 [-0.06–+0.60] |
| 42 | easy7 | 1.02 | 0.98 | 1.04 | +1.35 | 1.32 | +7.98 |
| 43 | easy7 | 1.02 | 0.99 | 1.11 | +3.64 | 1.28 | +8.74 |
| 44 | easy7 | 1.00 | 1.03 | 1.07 | -0.97 | 1.32 | -8.73 |
| **mean** | **easy7** | 1.02 | 1.00 | 1.07 | +1.34 [-0.97–+3.64] | 1.30 | +2.66 [-8.73–+8.74] |
| 42 | cylinder_A_04 | 1.45 | 4.70 | 10.35 | -1.73 | 3.74 | +0.30 |
| 43 | cylinder_A_04 | 1.27 | 10.07 | 4.69 | +0.61 | 3.10 | +0.79 |
| 44 | cylinder_A_04 | 1.63 | 4.99 | 2.50 | +0.74 | 4.94 | +0.02 |
| **mean** | **cylinder_A_04** | 1.45 | 6.59 | 5.85 | -0.13 [-1.73–+0.74] | 3.92 | +0.37 [+0.02–+0.79] |
| 42 | cylinder_C_04 | 12.45 | 17.89 | 12.56 | +0.98 | 11.46 | +1.18 |
| 43 | cylinder_C_04 | 15.50 | 8.63 | 10.03 | +0.20 | 13.68 | +0.74 |
| 44 | cylinder_C_04 | 9.41 | 47.93 | 49.76 | -0.05 | 48.25 | -0.01 |
| **mean** | **cylinder_C_04** | 12.45 | 24.81 | 24.12 | +0.38 [-0.05–+0.98] | 24.47 | +0.64 [-0.01–+1.18] |

Lost (final > 50 mm), sum over seeds: geometry 0/27, cad_only 1/27, random_robot 1/27, shuffled_robot 1/27
cylinder_C_04 final (s42/s43/s44): geometry 16.8/16.7/11.7; cad_only 16.8/0.3/198.7; random_robot 16.8/0.6/204.2; shuffled_robot 16.8/0.6/199.1

## registered initialization

| seed | group | geometry | cad-only | random-robot | retained | shuffled-robot | retained |
|---|---|---|---|---|---|---|---|
| 42 | all9 | 1.98 | 6.01 | 7.29 | -0.32 | 2.71 | +0.82 |
| 43 | all9 | 2.70 | 2.85 | 2.49 | +2.50 | 2.43 | +2.87 |
| 44 | all9 | 1.99 | 7.17 | 6.58 | +0.11 | 6.85 | +0.06 |
| **mean** | **all9** | 2.22 | 5.34 | 5.45 | +0.76 [-0.32–+2.50] | 4.00 | +1.25 [+0.06–+2.87] |
| 42 | easy7 | 1.02 | 0.99 | 1.04 | +1.72 | 1.32 | +11.23 |
| 43 | easy7 | 1.02 | 0.99 | 1.11 | +3.10 | 1.28 | +7.34 |
| 44 | easy7 | 1.01 | 1.04 | 1.06 | -0.88 | 1.31 | -9.57 |
| **mean** | **easy7** | 1.02 | 1.00 | 1.07 | +1.31 [-0.88–+3.10] | 1.30 | +3.00 [-9.57–+11.23] |
| 42 | cylinder_A_04 | 1.41 | 4.82 | 10.36 | -1.62 | 3.62 | +0.35 |
| 43 | cylinder_A_04 | 1.24 | 10.17 | 4.69 | +0.61 | 2.44 | +0.87 |
| 44 | cylinder_A_04 | 1.62 | 9.93 | 2.39 | +0.91 | 4.85 | +0.61 |
| **mean** | **cylinder_A_04** | 1.43 | 8.31 | 5.81 | -0.03 [-1.62–+0.91] | 3.64 | +0.61 [+0.35–+0.87] |
| 42 | cylinder_C_04 | 9.28 | 42.38 | 48.01 | -0.17 | 11.49 | +0.93 |
| 43 | cylinder_C_04 | 15.92 | 8.59 | 9.93 | +0.18 | 10.51 | +0.26 |
| 44 | cylinder_C_04 | 9.24 | 47.34 | 49.41 | -0.05 | 47.65 | -0.01 |
| **mean** | **cylinder_C_04** | 11.48 | 32.77 | 35.78 | -0.01 [-0.17–+0.18] | 23.22 | +0.40 [-0.01–+0.93] |

Lost (final > 50 mm), sum over seeds: geometry 0/27, cad_only 2/27, random_robot 2/27, shuffled_robot 1/27
cylinder_C_04 final (s42/s43/s44): geometry 11.4/16.7/11.7; cad_only 194.6/0.3/195.7; random_robot 201.1/0.6/204.6; shuffled_robot 16.8/16.8/198.0

## Training (measured)

| seed | model | best val one-step mm | train s (20 epochs) | peak CUDA MiB |
|---|---|---|---|---|
| 42 | random_robot | 3.675 | 182 | 193 |
| 42 | shuffled_robot | 3.744 | 198 | 193 |
| 43 | random_robot | 3.787 | 180 | 193 |
| 43 | shuffled_robot | 3.772 | 198 | 193 |
| 44 | random_robot | 3.751 | 180 | 193 |
| 44 | shuffled_robot | 3.672 | 199 | 193 |
