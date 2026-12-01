# Point encoder comparison: validation-16 tables (omy_point_transformer_002_seeds)

Plan hash `c2f9ce8ab3700b40`, code `977618f`. Evaluations read: 20; missing: none. Test16 not opened.

## oracle init: surface error mm (clip macro, frames 1..)

| arm | seed | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | trans mm | rot deg | ADD-S | bad frac | lost>50mm | clean/rec/spin/lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PN2 | 45 | 4.09 | 23.04 | 1.67 | 0.71 | 1.48 | 1.52 | 1.22 | 11.56 | 1.20 | 0.066 | 1/16 | 13/2/1/0 |
| PN2 | 46 | 12.09 | 83.48 | 2.90 | 0.70 | 1.55 | 2.04 | 11.56 | 7.96 | 10.07 | 0.072 | 1/16 | 12/3/0/1 |
| PN2 | 47 | 1.44 | 1.72 | 1.74 | 0.70 | 0.98 | 1.92 | 1.15 | 2.59 | 1.00 | 0.022 | 0/16 | 13/3/0/0 |
| PN2 | 48 | 5.04 | 1.50 | 15.78 | 0.70 | 1.78 | 1.75 | 4.57 | 5.66 | 3.58 | 0.047 | 2/16 | 13/1/0/2 |
| PN2 | 49 | 9.59 | 52.61 | 8.57 | 0.80 | 1.23 | 1.96 | 8.98 | 8.55 | 7.68 | 0.080 | 2/16 | 12/2/0/2 |
| **PN2 mean** | 5 | 6.45 | 32.47 | 6.13 | 0.72 | 1.40 | 1.84 | 5.50 | 7.26 | 4.71 | 0.057 | 6/80 | |
| PT | 45 | 11.87 | 84.50 | 1.65 | 0.72 | 1.59 | 1.83 | 11.32 | 8.02 | 10.01 | 0.066 | 1/16 | 13/2/0/1 |
| PT | 46 | 12.17 | 85.76 | 1.80 | 0.64 | 1.47 | 2.41 | 11.62 | 8.11 | 10.20 | 0.069 | 1/16 | 13/2/0/1 |
| PT | 47 | 13.14 | 25.00 | 36.51 | 0.73 | 1.66 | 1.75 | 12.19 | 10.77 | 10.49 | 0.085 | 2/16 | 13/1/0/2 |
| PT | 48 | 1.76 | 2.03 | 1.63 | 0.70 | 1.49 | 2.76 | 1.37 | 3.84 | 1.16 | 0.026 | 0/16 | 14/2/0/0 |
| PT | 49 | 4.19 | 23.72 | 1.84 | 0.74 | 1.22 | 1.59 | 3.28 | 7.79 | 2.17 | 0.069 | 1/16 | 12/3/0/1 |
| **PT mean** | 5 | 8.63 | 44.20 | 8.69 | 0.71 | 1.49 | 2.07 | 7.96 | 7.71 | 6.81 | 0.063 | 5/80 | |

### oracle: paired PT - PN2, same seed (mm; negative = PT better)

| group | mean ± sd | per seed |
|---|---:|---|
| all | +2.18 ± 7.31 | +7.78 / +0.08 / +11.69 / -3.27 / -5.40 |
| scenario=full_occlusion | +11.73 ± 33.44 | +61.46 / +2.28 / +23.28 / +0.53 / -28.89 |
| scenario=grasp_transport | +2.55 ± 18.86 | -0.02 / -1.09 / +34.77 / -14.15 / -6.74 |
| scenario=partial_occlusion | -0.01 ± 0.05 | +0.01 / -0.07 / +0.04 / +0.00 / -0.06 |
| scenario=relative_motion | +0.08 ± 0.36 | +0.11 / -0.08 / +0.68 / -0.29 / -0.01 |
| scenario=release_retreat | +0.23 ± 0.53 | +0.31 / +0.37 / -0.16 / +1.01 / -0.36 |
| object=asymmetric | +0.06 ± 0.11 | +0.14 / +0.10 / +0.11 / +0.06 / -0.13 |
| object=box | +3.90 ± 11.17 | +20.53 / +0.78 / +7.79 / +0.02 / -9.63 |
| object=cylinder | +1.87 ± 12.51 | +0.12 / -0.64 / +23.33 / -8.79 / -4.68 |

| seed | Δ trans mm | Δ rot deg | Δ ADD-S | Δ bad frac | clips PT better | lost>50 PN2→PT | outcome changes |
|---|---:|---:|---:|---:|---:|---|---|
| 45 | +10.09 | -3.54 | +8.81 | +0.001 | 7/16 | 1→1 | box_full_occlusion_03: spin->lost |
| 46 | +0.06 | +0.15 | +0.13 | -0.003 | 8/16 | 1→1 | cylinder_grasp_transport_05: recovered->clean |
| 47 | +11.04 | +8.17 | +9.49 | +0.063 | 4/16 | 0→2 | box_full_occlusion_03: clean->lost; cylinder_grasp_transport_03: recovered->clean; cylinder_grasp_transport_05: recovered->lost |
| 48 | -3.20 | -1.82 | -2.42 | -0.021 | 8/16 | 2→0 | cylinder_grasp_transport_03: lost->clean; cylinder_grasp_transport_05: lost->recovered |
| 49 | -5.70 | -0.76 | -5.51 | -0.011 | 13/16 | 2→1 | cylinder_grasp_transport_05: lost->recovered |

#### oracle: per clip (mm; PN2 / PT per seed, Δ = PT − PN2)

| clip | s45 PN2 / PT (Δ) | s46 PN2 / PT (Δ) | s47 PN2 / PT (Δ) | s48 PN2 / PT (Δ) | s49 PN2 / PT (Δ) | mean Δ |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 1.0 [c] / 1.0 [c] (-0.0) | 1.0 [c] / 1.0 [c] (+0.0) | 1.0 [c] / 0.9 [c] (-0.0) | 1.0 [c] / 1.0 [c] (+0.1) | 1.1 [c] / 1.0 [c] (-0.1) | -0.00 |
| asymmetric_partial_occlusion_03 | 0.6 [c] / 0.6 [c] (+0.1) | 0.5 [c] / 0.5 [c] (+0.0) | 0.6 [c] / 0.7 [c] (+0.0) | 0.5 [c] / 0.6 [c] (+0.1) | 0.6 [c] / 0.5 [c] (-0.0) | +0.03 |
| asymmetric_relative_motion_03 | 0.7 [c] / 1.1 [c] (+0.4) | 0.6 [c] / 0.8 [c] (+0.2) | 0.7 [c] / 1.0 [c] (+0.3) | 0.8 [c] / 0.7 [c] (-0.1) | 1.0 [c] / 0.7 [c] (-0.3) | +0.12 |
| asymmetric_release_retreat_03 | 1.0 [c] / 1.1 [c] (+0.1) | 1.0 [c] / 1.1 [c] (+0.1) | 1.2 [c] / 1.2 [c] (+0.1) | 1.0 [c] / 1.1 [c] (+0.2) | 1.3 [c] / 1.1 [c] (-0.1) | +0.08 |
| box_full_occlusion_03 | 44.5 [s] / 167.6 [l] (+123.1) | 165.4 [l] / 170.1 [l] (+4.7) | 1.8 [c] / 47.9 [l] (+46.1) | 1.6 [c] / 1.9 [c] (+0.2) | 102.9 [l] / 45.1 [l] (-57.8) | +23.29 |
| box_grasp_transport_03 | 0.8 [c] / 0.8 [c] (+0.0) | 0.8 [c] / 0.8 [c] (+0.0) | 0.7 [c] / 0.8 [c] (+0.1) | 0.8 [c] / 0.8 [c] (-0.0) | 0.8 [c] / 0.8 [c] (+0.0) | +0.02 |
| box_partial_occlusion_03 | 0.8 [c] / 0.8 [c] (+0.0) | 0.7 [c] / 0.7 [c] (-0.0) | 0.6 [c] / 0.8 [c] (+0.2) | 0.8 [c] / 0.6 [c] (-0.1) | 0.8 [c] / 1.0 [c] (+0.2) | +0.05 |
| box_relative_motion_03 | 0.5 [c] / 0.6 [c] (+0.1) | 0.5 [c] / 0.5 [c] (-0.0) | 0.5 [c] / 0.6 [c] (+0.0) | 0.6 [c] / 0.5 [c] (-0.1) | 0.6 [c] / 0.6 [c] (-0.0) | -0.01 |
| box_release_retreat_03 | 0.7 [c] / 0.6 [c] (-0.0) | 0.8 [c] / 0.8 [c] (-0.0) | 0.6 [c] / 0.7 [c] (+0.1) | 0.7 [c] / 0.7 [c] (-0.0) | 0.7 [c] / 0.7 [c] (-0.1) | +0.00 |
| box_release_retreat_05 | 0.7 [c] / 0.7 [c] (-0.0) | 0.8 [c] / 0.8 [c] (+0.0) | 0.7 [c] / 0.9 [c] (+0.2) | 0.7 [c] / 0.9 [c] (+0.1) | 0.9 [c] / 0.7 [c] (-0.1) | +0.05 |
| cylinder_full_occlusion_03 | 1.6 [c] / 1.4 [c] (-0.2) | 1.6 [c] / 1.4 [c] (-0.2) | 1.7 [c] / 2.1 [c] (+0.4) | 1.4 [c] / 2.2 [c] (+0.8) | 2.4 [c] / 2.3 [c] (-0.0) | +0.18 |
| cylinder_grasp_transport_03 | 2.2 [c] / 2.3 [c] (+0.0) | 5.8 [r] / 2.7 [r] (-3.2) | 2.8 [r] / 2.6 [c] (-0.2) | 25.1 [l] / 2.2 [c] (-22.9) | 2.7 [r] / 2.5 [r] (-0.2) | -5.28 |
| cylinder_grasp_transport_05 | 2.6 [r] / 2.6 [r] (-0.1) | 4.0 [r] / 2.7 [c] (-1.3) | 2.5 [r] / 141.7 [l] (+139.2) | 36.2 [l] / 2.5 [r] (-33.7) | 29.7 [l] / 3.0 [r] (-26.7) | +15.48 |
| cylinder_partial_occlusion_03 | 0.8 [c] / 0.7 [c] (-0.0) | 0.9 [c] / 0.7 [c] (-0.2) | 0.9 [c] / 0.8 [c] (-0.1) | 0.8 [c] / 0.9 [c] (+0.1) | 1.0 [c] / 0.7 [c] (-0.3) | -0.12 |
| cylinder_relative_motion_03 | 3.3 [c] / 3.1 [c] (-0.2) | 3.5 [c] / 3.1 [c] (-0.4) | 1.7 [c] / 3.4 [c] (+1.7) | 3.9 [c] / 3.2 [c] (-0.7) | 2.1 [c] / 2.4 [c] (+0.3) | +0.13 |
| cylinder_release_retreat_03 | 3.7 [r] / 4.9 [r] (+1.2) | 5.6 [r] / 7.0 [r] (+1.4) | 5.2 [r] / 4.2 [r] (-1.0) | 4.6 [r] / 8.3 [r] (+3.7) | 5.0 [r] / 3.8 [r] (-1.1) | +0.81 |

Outcome letters: c=clean, r=recovered, s=spin, l=lost (scripts/analyze_tracking_failures.py).

## registered init: surface error mm (clip macro, frames 1..)

| arm | seed | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | trans mm | rot deg | ADD-S | bad frac | lost>50mm | clean/rec/spin/lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PN2 | 45 | 11.85 | 85.07 | 1.64 | 0.71 | 1.50 | 1.56 | 11.33 | 7.61 | 10.07 | 0.065 | 1/16 | 14/1/0/1 |
| PN2 | 46 | 4.54 | 22.89 | 3.02 | 0.71 | 1.54 | 1.99 | 1.62 | 12.15 | 1.37 | 0.071 | 1/16 | 12/3/1/0 |
| PN2 | 47 | 7.55 | 50.81 | 1.63 | 0.71 | 0.98 | 1.91 | 7.03 | 7.09 | 5.99 | 0.066 | 1/16 | 12/3/0/1 |
| PN2 | 48 | 3.91 | 1.60 | 11.58 | 0.70 | 1.79 | 1.40 | 3.43 | 5.21 | 2.78 | 0.037 | 1/16 | 13/2/0/1 |
| PN2 | 49 | 11.25 | 53.04 | 15.09 | 0.79 | 1.24 | 1.87 | 10.66 | 8.83 | 9.06 | 0.090 | 3/16 | 12/1/0/3 |
| **PN2 mean** | 5 | 7.82 | 42.68 | 6.59 | 0.72 | 1.41 | 1.75 | 6.81 | 8.18 | 5.85 | 0.066 | 7/80 | |
| PT | 45 | 11.89 | 84.62 | 1.63 | 0.71 | 1.60 | 1.89 | 11.35 | 8.01 | 10.02 | 0.067 | 1/16 | 13/2/0/1 |
| PT | 46 | 12.08 | 86.58 | 1.79 | 0.64 | 1.51 | 1.62 | 11.48 | 8.13 | 10.19 | 0.069 | 1/16 | 12/3/0/1 |
| PT | 47 | 4.45 | 24.87 | 1.83 | 0.73 | 1.70 | 1.71 | 3.53 | 9.04 | 2.25 | 0.066 | 1/16 | 14/1/0/1 |
| PT | 48 | 1.77 | 2.05 | 1.63 | 0.73 | 1.49 | 2.74 | 1.38 | 3.84 | 1.16 | 0.026 | 0/16 | 14/2/0/0 |
| PT | 49 | 4.15 | 23.46 | 1.69 | 0.74 | 1.37 | 1.59 | 1.26 | 11.47 | 1.24 | 0.070 | 1/16 | 13/2/1/0 |
| **PT mean** | 5 | 6.87 | 44.32 | 1.71 | 0.71 | 1.53 | 1.91 | 5.80 | 8.10 | 4.97 | 0.059 | 4/80 | |

### registered: paired PT - PN2, same seed (mm; negative = PT better)

| group | mean ± sd | per seed |
|---|---:|---|
| all | -0.95 ± 5.41 | +0.04 / +7.54 / -3.10 / -2.15 / -7.10 |
| scenario=full_occlusion | +1.63 ± 37.39 | -0.45 / +63.69 / -25.93 / +0.45 / -29.58 |
| scenario=grasp_transport | -4.88 ± 6.35 | -0.01 / -1.23 / +0.20 / -9.95 / -13.40 |
| scenario=partial_occlusion | -0.01 ± 0.04 | -0.00 / -0.06 / +0.01 / +0.03 / -0.05 |
| scenario=relative_motion | +0.12 ± 0.37 | +0.10 / -0.03 / +0.72 / -0.30 / +0.13 |
| scenario=release_retreat | +0.16 ± 0.71 | +0.33 / -0.37 / -0.20 / +1.34 / -0.28 |
| object=asymmetric | +0.06 ± 0.10 | +0.15 / +0.09 / +0.11 / +0.05 / -0.12 |
| object=box | +0.51 ± 12.37 | -0.16 / +21.06 / -8.59 / +0.01 / -9.79 |
| object=cylinder | -3.09 ± 4.16 | +0.17 / -1.01 / +0.24 / -5.77 / -9.08 |

| seed | Δ trans mm | Δ rot deg | Δ ADD-S | Δ bad frac | clips PT better | lost>50 PN2→PT | outcome changes |
|---|---:|---:|---:|---:|---:|---|---|
| 45 | +0.02 | +0.39 | -0.05 | +0.002 | 8/16 | 1→1 | cylinder_grasp_transport_05: clean->recovered |
| 46 | +9.86 | -4.02 | +8.82 | -0.002 | 7/16 | 1→1 | box_full_occlusion_03: spin->lost |
| 47 | -3.50 | +1.95 | -3.74 | -0.000 | 4/16 | 1→1 | cylinder_grasp_transport_03: recovered->clean; cylinder_grasp_transport_05: recovered->clean |
| 48 | -2.05 | -1.37 | -1.62 | -0.011 | 8/16 | 1→0 | cylinder_grasp_transport_03: recovered->clean; cylinder_grasp_transport_05: lost->recovered |
| 49 | -9.39 | +2.64 | -7.82 | -0.021 | 13/16 | 3→1 | box_full_occlusion_03: lost->spin; cylinder_grasp_transport_03: lost->recovered; cylinder_grasp_transport_05: lost->clean |

#### registered: per clip (mm; PN2 / PT per seed, Δ = PT − PN2)

| clip | s45 PN2 / PT (Δ) | s46 PN2 / PT (Δ) | s47 PN2 / PT (Δ) | s48 PN2 / PT (Δ) | s49 PN2 / PT (Δ) | mean Δ |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 1.1 [c] / 1.0 [c] (-0.0) | 1.0 [c] / 1.0 [c] (+0.0) | 1.0 [c] / 0.9 [c] (-0.0) | 1.0 [c] / 1.0 [c] (+0.1) | 1.1 [c] / 1.0 [c] (-0.1) | -0.01 |
| asymmetric_partial_occlusion_03 | 0.6 [c] / 0.6 [c] (+0.1) | 0.5 [c] / 0.5 [c] (+0.0) | 0.6 [c] / 0.6 [c] (+0.0) | 0.5 [c] / 0.6 [c] (+0.1) | 0.6 [c] / 0.5 [c] (-0.0) | +0.03 |
| asymmetric_relative_motion_03 | 0.7 [c] / 1.1 [c] (+0.5) | 0.6 [c] / 0.8 [c] (+0.2) | 0.7 [c] / 1.0 [c] (+0.4) | 0.8 [c] / 0.7 [c] (-0.1) | 1.0 [c] / 0.7 [c] (-0.3) | +0.12 |
| asymmetric_release_retreat_03 | 1.0 [c] / 1.1 [c] (+0.1) | 1.0 [c] / 1.1 [c] (+0.1) | 1.2 [c] / 1.2 [c] (+0.1) | 1.0 [c] / 1.1 [c] (+0.2) | 1.2 [c] / 1.2 [c] (-0.1) | +0.08 |
| box_full_occlusion_03 | 168.6 [l] / 167.7 [l] (-1.0) | 44.2 [s] / 170.6 [l] (+126.3) | 100.0 [l] / 47.8 [l] (-52.2) | 1.8 [c] / 1.9 [c] (+0.1) | 102.9 [l] / 44.2 [s] (-58.7) | +2.92 |
| box_grasp_transport_03 | 0.8 [c] / 0.8 [c] (+0.0) | 0.8 [c] / 0.8 [c] (+0.0) | 0.7 [c] / 0.8 [c] (+0.1) | 0.8 [c] / 0.8 [c] (-0.0) | 0.8 [c] / 0.8 [c] (-0.0) | +0.02 |
| box_partial_occlusion_03 | 0.8 [c] / 0.8 [c] (-0.0) | 0.7 [c] / 0.7 [c] (-0.0) | 0.6 [c] / 0.8 [c] (+0.2) | 0.8 [c] / 0.6 [c] (-0.1) | 0.8 [c] / 1.0 [c] (+0.2) | +0.04 |
| box_relative_motion_03 | 0.5 [c] / 0.6 [c] (+0.0) | 0.5 [c] / 0.5 [c] (+0.0) | 0.5 [c] / 0.6 [c] (+0.1) | 0.6 [c] / 0.5 [c] (-0.1) | 0.6 [c] / 0.6 [c] (+0.0) | +0.01 |
| box_release_retreat_03 | 0.7 [c] / 0.7 [c] (-0.0) | 0.8 [c] / 0.8 [c] (-0.0) | 0.6 [c] / 0.8 [c] (+0.1) | 0.7 [c] / 0.7 [c] (-0.0) | 0.7 [c] / 0.7 [c] (-0.1) | +0.00 |
| box_release_retreat_05 | 0.7 [c] / 0.7 [c] (-0.0) | 0.8 [c] / 0.8 [c] (+0.0) | 0.7 [c] / 0.9 [c] (+0.2) | 0.7 [c] / 0.9 [c] (+0.2) | 0.9 [c] / 0.7 [c] (-0.1) | +0.05 |
| cylinder_full_occlusion_03 | 1.5 [c] / 1.6 [c] (+0.1) | 1.6 [c] / 2.6 [c] (+1.0) | 1.6 [c] / 1.9 [c] (+0.3) | 1.4 [c] / 2.2 [c] (+0.8) | 3.2 [c] / 2.7 [c] (-0.5) | +0.34 |
| cylinder_grasp_transport_03 | 2.4 [c] / 2.1 [c] (-0.3) | 6.3 [r] / 2.7 [r] (-3.6) | 2.3 [r] / 2.6 [c] (+0.3) | 4.8 [r] / 2.2 [c] (-2.6) | 28.2 [l] / 2.6 [r] (-25.6) | -6.37 |
| cylinder_grasp_transport_05 | 2.3 [c] / 2.6 [r] (+0.3) | 4.0 [r] / 2.7 [r] (-1.3) | 2.5 [r] / 3.0 [c] (+0.4) | 39.7 [l] / 2.5 [r] (-37.2) | 30.3 [l] / 2.3 [c] (-27.9) | -13.15 |
| cylinder_partial_occlusion_03 | 0.8 [c] / 0.7 [c] (-0.0) | 0.9 [c] / 0.7 [c] (-0.2) | 0.9 [c] / 0.8 [c] (-0.2) | 0.8 [c] / 0.9 [c] (+0.1) | 1.0 [c] / 0.7 [c] (-0.3) | -0.11 |
| cylinder_relative_motion_03 | 3.3 [c] / 3.1 [c] (-0.2) | 3.5 [c] / 3.2 [c] (-0.3) | 1.8 [c] / 3.5 [c] (+1.7) | 3.9 [c] / 3.2 [c] (-0.7) | 2.1 [c] / 2.8 [c] (+0.7) | +0.24 |
| cylinder_release_retreat_03 | 3.9 [r] / 5.1 [r] (+1.2) | 5.4 [r] / 3.8 [r] (-1.6) | 5.2 [r] / 4.0 [r] (-1.2) | 3.2 [r] / 8.2 [r] (+5.0) | 4.7 [r] / 3.8 [r] (-0.8) | +0.52 |

Outcome letters: c=clean, r=recovered, s=spin, l=lost (scripts/analyze_tracking_failures.py).

## Cost

| arm | seed | encoder params | trainable params | peak alloc MiB (train) | train s | s/epoch | best epoch | best val mm | oracle rollout s | s/frame |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PN2 | 45 | 361,280 | 4,572,999 | 193 | 465 | 23.3 | 16 | 3.024 | 367 | 0.059 |
| PN2 | 46 | 361,280 | 4,572,999 | 193 | 457 | 22.9 | 18 | 3.013 | 368 | 0.059 |
| PN2 | 47 | 361,280 | 4,572,999 | 193 | 459 | 22.9 | 14 | 3.094 | 368 | 0.060 |
| PN2 | 48 | 361,280 | 4,572,999 | 193 | 460 | 23.0 | 16 | 3.048 | 368 | 0.060 |
| PN2 | 49 | 361,280 | 4,572,999 | 193 | 459 | 22.9 | 15 | 3.138 | 368 | 0.059 |
| PT | 45 | 485,888 | 4,697,607 | 211 | 487 | 24.3 | 16 | 3.151 | 372 | 0.060 |
| PT | 46 | 485,888 | 4,697,607 | 211 | 490 | 24.5 | 16 | 3.084 | 372 | 0.060 |
| PT | 47 | 485,888 | 4,697,607 | 211 | 486 | 24.3 | 18 | 3.101 | 373 | 0.060 |
| PT | 48 | 485,888 | 4,697,607 | 211 | 486 | 24.3 | 16 | 3.028 | 372 | 0.060 |
| PT | 49 | 485,888 | 4,697,607 | 211 | 486 | 24.3 | 18 | 3.101 | 372 | 0.060 |

## Repeatability (same reference checkpoint evaluated twice)

not available

## Smoke / overfit diagnostics (excluded from the result tables)

```json
{}
```

Clip counts: all 16, scenario=full_occlusion 2, scenario=grasp_transport 4, scenario=partial_occlusion 3, scenario=relative_motion 3, scenario=release_retreat 4, object=asymmetric 4, object=box 6, object=cylinder 6
