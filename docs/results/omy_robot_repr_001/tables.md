# Fusion / training ablation: validation-16 tables

Output root `/run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/outputs/omy_robot_repr_001`; code `4d16ce58`. Seeds [42, 43, 44, 45]; reference = existing pointnet2 checkpoints. Test16 not opened.
Missing runs: none.

Screening rule (fixed before the run): PROMISING = every seed improves and mean improvement >= 0.1 mm / 0.3 deg; HARMFUL = every seed worse by the same margins; p = two-sided sign-flip over seeds (minimum 0.125 with 4 seeds, not used for decisions).

## hide-hold, oracle init (PRIMARY)

| arm | surface mm | rot deg | visible surface | visible rot | failure clips | lost>50 | clean/rec/spin/lost | s/frame | Δ surface [per seed] | Δ rot [per seed] | Δ visible surface | Δ visible rot | verdict (surface / rot) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|---|
| reference | 1.49 | 3.68 | 0.68 | 2.34 | 0 | 0 | 55/9/0/0 | 0.067 |  |  |  |  |  |
| cad-only | 2.75 | 15.55 | 1.96 | 15.09 | 6 | 0 | 51/4/9/0 | 0.066 | +1.26 [+1.37 +1.42 +1.18 +1.08] | +11.87 [+10.84 +15.33 +10.89 +10.43] | +1.28 [+1.08 +1.78 +1.08 +1.19] | +12.75 [+10.93 +17.77 +10.58 +11.73] | HARMFUL / HARMFUL |
| robot-only | 1.46 | 3.50 | 0.67 | 2.19 | 0 | 0 | 56/8/0/0 | 0.062 | -0.03 [+0.11 -0.12 -0.12 +0.02] | -0.18 [+0.01 -1.05 +0.00 +0.32] | -0.01 [-0.00 -0.10 +0.01 +0.03] | -0.15 [+0.07 -0.71 -0.08 +0.12] | no clear effect / no clear effect |
| link-tokens | 2.08 | 4.54 | 1.32 | 3.07 | 1 | 1 | 55/8/0/1 | 0.074 | +0.59 [-0.04 +2.00 +0.31 +0.07] | +0.86 [+0.16 +2.15 +0.04 +1.09] | +0.64 [+0.03 +2.48 +0.00 +0.07] | +0.74 [+0.10 +2.57 -0.09 +0.37] | no clear effect / HARMFUL |
| pointnet-global | 1.56 | 3.45 | 0.67 | 2.28 | 0 | 0 | 56/8/0/0 | 0.047 | +0.07 [+0.07 -0.14 +0.08 +0.26] | -0.23 [-0.29 -0.98 -0.24 +0.58] | -0.01 [-0.03 -0.10 +0.01 +0.10] | -0.06 [+0.08 -0.79 -0.18 +0.65] | no clear effect / no clear effect |

### hide-hold, oracle: per scenario surface mm / rotation deg (mean over seeds)

| arm | full_occlusion | grasp_transport | release_retreat | relative_motion | partial_occlusion |
|---|---:|---:|---:|---:|---:|
| reference | 0.95 / 1.4 | 2.64 / 2.8 | 1.00 / 2.2 | 1.75 / 10.4 | 0.70 / 1.7 |
| cad-only | 1.33 / 2.0 | 4.32 / 17.2 | 2.38 / 15.7 | 3.79 / 33.6 | 1.07 / 4.2 |
| robot-only | 0.97 / 1.5 | 2.57 / 2.8 | 1.10 / 2.5 | 1.61 / 9.2 | 0.66 / 1.4 |
| link-tokens | 1.13 / 1.6 | 2.71 / 3.3 | 3.23 / 5.4 | 1.74 / 9.9 | 0.67 / 1.6 |
| pointnet-global | 0.80 / 1.4 | 3.00 / 2.3 | 1.16 / 3.0 | 1.63 / 9.1 | 0.61 / 1.3 |

## hide-hold, registered init

| arm | surface mm | rot deg | visible surface | visible rot | failure clips | lost>50 | clean/rec/spin/lost | s/frame | Δ surface [per seed] | Δ rot [per seed] | Δ visible surface | Δ visible rot | verdict (surface / rot) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|---|
| reference | 1.58 | 3.73 | 0.68 | 2.34 | 0 | 0 | 55/9/0/0 | 0.066 |  |  |  |  |  |
| cad-only | 2.58 | 13.75 | 1.80 | 13.38 | 5 | 0 | 51/5/8/0 | 0.064 | +1.00 [+1.10 +1.66 +0.37 +0.87] | +10.02 [+10.33 +15.80 +3.36 +10.57] | +1.12 [+1.08 +1.80 +0.43 +1.19] | +11.05 [+10.91 +17.98 +3.57 +11.74] | HARMFUL / HARMFUL |
| robot-only | 1.56 | 3.51 | 0.67 | 2.19 | 0 | 0 | 55/9/0/0 | 0.063 | -0.02 [+0.08 -0.05 +0.03 -0.15] | -0.22 [-0.10 -1.11 -0.02 +0.35] | -0.01 [+0.00 -0.09 +0.01 +0.03] | -0.15 [+0.06 -0.69 -0.08 +0.11] | no clear effect / no clear effect |
| link-tokens | 1.62 | 3.72 | 0.68 | 2.19 | 0 | 0 | 56/8/0/0 | 0.071 | +0.04 [-0.04 +0.09 +0.12 +0.01] | -0.01 [+0.08 -0.81 -0.02 +0.71] | +0.00 [+0.05 -0.10 +0.00 +0.06] | -0.14 [+0.11 -0.96 -0.08 +0.36] | no clear effect / no clear effect |
| pointnet-global | 1.48 | 3.44 | 0.67 | 2.27 | 0 | 0 | 56/8/0/0 | 0.046 | -0.10 [-0.31 -0.07 -0.08 +0.08] | -0.29 [-0.40 -1.06 -0.26 +0.56] | -0.00 [-0.02 -0.10 +0.01 +0.09] | -0.06 [+0.06 -0.77 -0.17 +0.64] | no clear effect / no clear effect |

### hide-hold, registered: per scenario surface mm / rotation deg (mean over seeds)

| arm | full_occlusion | grasp_transport | release_retreat | relative_motion | partial_occlusion |
|---|---:|---:|---:|---:|---:|
| reference | 0.89 / 1.4 | 2.98 / 2.9 | 1.05 / 2.3 | 1.76 / 10.4 | 0.70 / 1.7 |
| cad-only | 1.29 / 2.1 | 4.33 / 17.6 | 2.41 / 15.8 | 2.80 / 22.9 | 1.10 / 4.4 |
| robot-only | 0.93 / 1.3 | 2.98 / 3.0 | 1.09 / 2.5 | 1.61 / 9.2 | 0.65 / 1.4 |
| link-tokens | 1.10 / 1.6 | 2.99 / 2.9 | 1.13 / 2.5 | 1.74 / 9.9 | 0.68 / 1.6 |
| pointnet-global | 0.80 / 1.4 | 2.69 / 2.3 | 1.15 / 3.0 | 1.63 / 9.1 | 0.62 / 1.3 |

## static, oracle init

| arm | surface mm | rot deg | visible surface | visible rot | failure clips | lost>50 | clean/rec/spin/lost | s/frame | Δ surface [per seed] | Δ rot [per seed] | Δ visible surface | Δ visible rot | verdict (surface / rot) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|---|
| reference | 4.08 | 8.45 | 5.11 | 7.46 | 5 | 5 | 51/8/2/3 | 0.042 |  |  |  |  |  |
| cad-only | 9.24 | 23.51 | 13.32 | 24.21 | 13 | 7 | 41/8/11/4 | 0.068 | +5.16 [+11.86 +4.26 +3.91 +0.62] | +15.06 [+24.11 +14.09 +15.82 +6.20] | +8.21 [+18.95 +7.80 +5.65 +0.43] | +16.75 [+27.78 +14.05 +21.21 +3.95] | HARMFUL / HARMFUL |
| robot-only | 5.48 | 7.37 | 6.17 | 6.38 | 4 | 4 | 51/9/1/3 | 0.066 | +1.40 [+9.87 -1.22 -1.76 -1.29] | -1.08 [+4.07 -1.25 -0.05 -7.11] | +1.06 [+10.48 -2.55 -4.61 +0.93] | -1.09 [+4.39 -1.25 -0.59 -6.89] | no clear effect / no clear effect |
| link-tokens | 10.92 | 8.37 | 18.69 | 7.95 | 4 | 4 | 51/8/2/3 | 0.076 | +6.84 [+8.11 +1.53 +20.24 -2.55] | -0.08 [+2.83 +9.28 -5.64 -6.80] | +13.58 [+6.26 +0.36 +50.44 -2.72] | +0.49 [+2.33 +11.60 -3.69 -8.29] | no clear effect / no clear effect |
| pointnet-global | 5.02 | 5.33 | 4.74 | 4.35 | 2 | 2 | 58/4/0/2 | 0.047 | +0.93 [-1.97 +5.78 +2.66 -2.74] | -3.12 [-1.17 +2.12 -5.72 -7.72] | -0.37 [-4.51 +5.22 +0.51 -2.70] | -3.12 [-1.41 +2.66 -5.59 -8.12] | no clear effect / no clear effect |

### static, oracle: per scenario surface mm / rotation deg (mean over seeds)

| arm | full_occlusion | grasp_transport | release_retreat | relative_motion | partial_occlusion |
|---|---:|---:|---:|---:|---:|
| reference | 12.51 / 35.4 | 6.18 / 4.0 | 2.05 / 3.1 | 1.75 / 10.4 | 0.70 / 1.7 |
| cad-only | 19.82 / 55.3 | 19.88 / 17.9 | 3.54 / 20.1 | 3.79 / 33.6 | 1.07 / 4.2 |
| robot-only | 27.74 / 27.4 | 4.59 / 4.4 | 1.76 / 3.4 | 1.61 / 9.2 | 0.66 / 1.4 |
| link-tokens | 26.84 / 25.6 | 26.80 / 8.8 | 1.64 / 3.3 | 1.74 / 9.9 | 0.67 / 1.6 |
| pointnet-global | 31.39 / 17.1 | 1.27 / 2.2 | 1.41 / 2.9 | 1.63 / 9.1 | 0.61 / 1.3 |

## static, registered init

| arm | surface mm | rot deg | visible surface | visible rot | failure clips | lost>50 | clean/rec/spin/lost | s/frame | Δ surface [per seed] | Δ rot [per seed] | Δ visible surface | Δ visible rot | verdict (surface / rot) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|---|
| reference | 6.74 | 8.77 | 7.94 | 7.87 | 6 | 6 | 50/8/1/5 | 0.042 |  |  |  |  |  |
| cad-only | 5.88 | 22.80 | 6.94 | 23.90 | 12 | 6 | 43/7/12/2 | 0.068 | -0.86 [+0.19 +4.32 -1.27 -6.68] | +14.03 [+10.41 +22.77 +6.58 +16.35] | -1.00 [+1.40 +6.05 -3.94 -7.53] | +16.03 [+13.67 +24.24 +10.35 +15.85] | no clear effect / HARMFUL |
| robot-only | 3.23 | 7.28 | 3.08 | 6.05 | 3 | 3 | 51/10/1/2 | 0.065 | -3.50 [-1.67 +1.36 -4.62 -9.07] | -1.49 [+2.50 +3.28 -8.53 -3.20] | -4.86 [-4.15 -0.06 -7.67 -7.57] | -1.82 [+1.68 +3.35 -9.67 -2.65] | no clear effect / no clear effect |
| link-tokens | 4.76 | 7.33 | 5.30 | 6.01 | 3 | 2 | 51/9/1/3 | 0.077 | -1.98 [-4.31 +5.14 -0.55 -8.19] | -1.44 [-5.56 +5.66 -8.00 +2.13] | -2.64 [-6.90 +4.21 +1.18 -9.07] | -1.86 [-6.99 +7.46 -8.75 +0.83] | no clear effect / no clear effect |
| pointnet-global | 4.76 | 5.57 | 4.43 | 4.52 | 2 | 2 | 59/3/0/2 | 0.047 | -1.98 [-4.57 +4.72 +2.41 -10.48] | -3.20 [-6.16 +3.13 -5.99 -3.78] | -3.52 [-6.96 +3.90 +0.20 -11.21] | -3.36 [-7.04 +3.32 -5.94 -3.77] | no clear effect / no clear effect |

### static, registered: per scenario surface mm / rotation deg (mean over seeds)

| arm | full_occlusion | grasp_transport | release_retreat | relative_motion | partial_occlusion |
|---|---:|---:|---:|---:|---:|
| reference | 33.53 / 36.8 | 5.98 / 4.2 | 2.36 / 3.4 | 1.76 / 10.4 | 0.70 / 1.7 |
| cad-only | 19.38 / 67.8 | 7.33 / 16.4 | 3.57 / 20.3 | 2.80 / 22.9 | 1.10 / 4.4 |
| robot-only | 12.54 / 27.8 | 3.17 / 3.9 | 1.79 / 3.4 | 1.61 / 9.2 | 0.65 / 1.4 |
| link-tokens | 18.64 / 21.5 | 6.25 / 6.6 | 1.64 / 3.3 | 1.74 / 9.9 | 0.68 / 1.6 |
| pointnet-global | 29.29 / 18.9 | 1.28 / 2.2 | 1.41 / 2.9 | 1.63 / 9.1 | 0.62 / 1.3 |

## Training (one-step validation; best.pt = minimum, unchanged rule)

| arm | seed | best epoch | best val mm | trainable params | minutes |
|---|---:|---:|---:|---:|---:|
| cad-only | 42 | 18 | 3.105 | 4,572,999 | 7.6 |
| cad-only | 43 | 19 | 3.096 | 4,572,999 | 10.7 |
| cad-only | 44 | 16 | 3.078 | 4,572,999 | 11.0 |
| cad-only | 45 | 16 | 3.140 | 4,572,999 | 10.9 |
| robot-only | 42 | 12 | 2.974 | 4,572,999 | 10.6 |
| robot-only | 43 | 12 | 3.050 | 4,572,999 | 10.4 |
| robot-only | 44 | 19 | 3.035 | 4,572,999 | 10.4 |
| robot-only | 45 | 16 | 3.062 | 4,572,999 | 10.8 |
| link-tokens | 42 | 16 | 2.998 | 4,646,343 | 12.9 |
| link-tokens | 43 | 13 | 3.003 | 4,646,343 | 13.5 |
| link-tokens | 44 | 15 | 2.984 | 4,646,343 | 13.2 |
| link-tokens | 45 | 18 | 3.011 | 4,646,343 | 12.6 |
| pointnet-global | 42 | 19 | 2.771 | 4,286,983 | 6.8 |
| pointnet-global | 43 | 16 | 2.804 | 4,286,983 | 6.8 |
| pointnet-global | 44 | 18 | 2.770 | 4,286,983 | 6.8 |
| pointnet-global | 45 | 16 | 2.776 | 4,286,983 | 6.8 |

Visible-frame columns use the simulator visible fraction for analysis only (never an input).

