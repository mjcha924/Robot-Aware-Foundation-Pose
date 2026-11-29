# cad-only-768 point-count control

gap closed = (cad-only − cad-only-768) / (cad-only − geometry), seed-matched; 1 = reaches geometry, 0 = no change. mm, frame 0 excluded.

cad-only rerun vs 004 (max |Δ mean| over sequences, m): s42 0.00e+00, s43 0.00e+00, s44 0.00e+00

## oracle initialization

| seed | group | geometry | cad-only | cad-only-768 | gap closed |
|---|---|---|---|---|---|
| 42 | all9 | 2.34 | 3.27 | 6.55 | -3.51 |
| 43 | all9 | 2.66 | 2.85 | 2.72 | +0.70 |
| 44 | all9 | 2.01 | 6.69 | 7.19 | -0.11 |
| **mean** | **all9** | 2.34 | 4.27 | 5.49 | -0.97 [-3.51–+0.70] |
| 42 | easy7 | 1.02 | 0.98 | 1.03 | +1.06 |
| 43 | easy7 | 1.02 | 0.99 | 1.02 | +0.91 |
| 44 | easy7 | 1.00 | 1.03 | 1.01 | +0.66 |
| **mean** | **easy7** | 1.02 | 1.00 | 1.02 | +0.87 [+0.66–+1.06] |
| 42 | cylinder_A_04 | 1.45 | 4.70 | 5.16 | -0.14 |
| 43 | cylinder_A_04 | 1.27 | 10.07 | 9.55 | +0.06 |
| 44 | cylinder_A_04 | 1.63 | 4.99 | 9.53 | -1.35 |
| **mean** | **cylinder_A_04** | 1.45 | 6.59 | 8.08 | -0.48 [-1.35–+0.06] |
| 42 | cylinder_C_04 | 12.45 | 17.89 | 46.56 | -5.28 |
| 43 | cylinder_C_04 | 15.50 | 8.63 | 7.76 | -0.13 |
| 44 | cylinder_C_04 | 9.41 | 47.93 | 48.13 | -0.01 |
| **mean** | **cylinder_C_04** | 12.45 | 24.81 | 34.15 | -1.80 [-5.28–-0.01] |

Lost (final > 50 mm), sum over seeds: geometry 0/27, cad_only 1/27, cad_only_768 2/27
cylinder_C_04 final, cad-only-768: s42 197.5, s43 0.5, s44 198.6

## registered initialization

| seed | group | geometry | cad-only | cad-only-768 | gap closed |
|---|---|---|---|---|---|
| 42 | all9 | 1.98 | 6.01 | 6.74 | -0.18 |
| 43 | all9 | 2.70 | 2.85 | 7.12 | -29.30 |
| 44 | all9 | 1.99 | 7.17 | 6.71 | +0.09 |
| **mean** | **all9** | 2.22 | 5.34 | 6.86 | -9.80 [-29.30–+0.09] |
| 42 | easy7 | 1.02 | 0.99 | 1.03 | +1.35 |
| 43 | easy7 | 1.02 | 0.99 | 1.02 | +0.78 |
| 44 | easy7 | 1.01 | 1.04 | 1.01 | +0.81 |
| **mean** | **easy7** | 1.02 | 1.00 | 1.02 | +0.98 [+0.78–+1.35] |
| 42 | cylinder_A_04 | 1.41 | 4.82 | 6.86 | -0.60 |
| 43 | cylinder_A_04 | 1.24 | 10.17 | 9.53 | +0.07 |
| 44 | cylinder_A_04 | 1.62 | 9.93 | 5.14 | +0.58 |
| **mean** | **cylinder_A_04** | 1.43 | 8.31 | 7.18 | +0.02 [-0.60–+0.58] |
| 42 | cylinder_C_04 | 9.28 | 42.38 | 46.64 | -0.13 |
| 43 | cylinder_C_04 | 15.92 | 8.59 | 47.46 | +5.30 |
| 44 | cylinder_C_04 | 9.24 | 47.34 | 48.15 | -0.02 |
| **mean** | **cylinder_C_04** | 11.48 | 32.77 | 47.42 | +1.72 [-0.13–+5.30] |

Lost (final > 50 mm), sum over seeds: geometry 0/27, cad_only 2/27, cad_only_768 3/27
cylinder_C_04 final, cad-only-768: s42 197.1, s43 198.9, s44 199.7

## Training (measured)

| seed | model | best val one-step mm | train s (20 epochs) | peak CUDA MiB |
|---|---|---|---|---|
| 42 | cad_only_768 | 3.642 | 187 | 193 |
| 42 | cad_only | 3.596 | 199 | 193 |
| 42 | geometry | 3.519 | 169 | 193 |
| 43 | cad_only_768 | 3.641 | 184 | 193 |
| 43 | cad_only | 3.649 | 168 | 193 |
| 43 | geometry | 3.612 | 167 | 193 |
| 44 | cad_only_768 | 3.686 | 180 | 193 |
| 44 | cad_only | 3.695 | 169 | 193 |
| 44 | geometry | 3.608 | 166 | 193 |
