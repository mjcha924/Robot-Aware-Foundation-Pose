# Frame gate: validation 16 tables

Evaluations read: 18; incomplete or missing: none

## Surface error mm (clip macro)

| run | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | lost>50mm | clean/rec/spin/lost | g mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| oracle/learned/geometry-M-s42 | 1.45 | 1.98 | 1.53 | 0.63 | 1.76 | 1.48 | 0/16 | 14/2/0/0 |  |
| oracle/learned/geometry-M-s43 | 6.10 | 39.46 | 1.71 | 0.67 | 1.50 | 1.32 | 1/16 | 12/3/0/1 |  |
| oracle/learned/geometry-M-s44 | 11.51 | 82.12 | 2.06 | 0.73 | 1.06 | 1.55 | 1/16 | 12/3/0/1 |  |
| oracle/learned/geometry-P-s42 | 1.77 | 1.72 | 1.86 | 0.65 | 1.64 | 2.63 | 0/16 | 13/3/0/0 |  |
| oracle/learned/geometry-P-s43 | 6.04 | 1.91 | 18.59 | 0.69 | 1.71 | 2.82 | 1/16 | 13/2/0/1 |  |
| oracle/learned/geometry-P-s44 | 6.15 | 23.15 | 9.59 | 0.70 | 1.61 | 1.72 | 2/16 | 12/2/1/1 |  |
| oracle/repeat/geometry-M-s42 | 1.45 | 1.98 | 1.53 | 0.63 | 1.76 | 1.48 | 0/16 | 14/2/0/0 |  |
| oracle/repeat/geometry-M-s43 | 6.10 | 39.46 | 1.71 | 0.67 | 1.50 | 1.32 | 1/16 | 12/3/0/1 |  |
| oracle/repeat/geometry-M-s44 | 11.51 | 82.12 | 2.06 | 0.73 | 1.06 | 1.55 | 1/16 | 12/3/0/1 |  |
| oracle/repeat/geometry-P-s42 | 1.77 | 1.72 | 1.86 | 0.65 | 1.64 | 2.63 | 0/16 | 13/3/0/0 |  |
| oracle/repeat/geometry-P-s43 | 6.04 | 1.91 | 18.59 | 0.69 | 1.71 | 2.82 | 1/16 | 13/2/0/1 |  |
| oracle/repeat/geometry-P-s44 | 6.15 | 23.15 | 9.59 | 0.70 | 1.61 | 1.72 | 2/16 | 12/2/1/1 |  |
| registered/learned/geometry-M-s42 | 1.39 | 1.49 | 1.54 | 0.63 | 1.77 | 1.49 | 0/16 | 14/2/0/0 |  |
| registered/learned/geometry-M-s43 | 1.45 | 2.16 | 1.78 | 0.67 | 1.52 | 1.30 | 0/16 | 12/4/0/0 |  |
| registered/learned/geometry-M-s44 | 235.16 | 1871.62 | 1.98 | 0.72 | 1.07 | 1.51 | 1/16 | 12/3/0/1 |  |
| registered/learned/geometry-P-s42 | 4.22 | 20.82 | 1.90 | 0.65 | 1.66 | 2.85 | 1/16 | 12/3/1/0 |  |
| registered/learned/geometry-P-s43 | 4.18 | 1.87 | 11.31 | 0.69 | 1.71 | 2.70 | 1/16 | 13/2/0/1 |  |
| registered/learned/geometry-P-s44 | 6.38 | 23.15 | 9.30 | 0.68 | 1.63 | 2.92 | 2/16 | 12/2/1/1 |  |

## Paired difference vs none, same seed (mm; negative = better)

| comparison | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | seeds |
|---|---:|---:|---:|---:|---:|---:|---:|
| oracle/learned/geometry-M | +1.70 ±3.17 [-0.3/+0.1/+5.4] | +32.26 ±29.71 [+0.3/+37.6/+59.0] | -8.24 ±8.29 [-0.3/-16.9/-7.5] | -0.00 ±0.03 [-0.0/-0.0/+0.0] | -0.21 ±0.33 [+0.1/-0.2/-0.5] | -0.94 ±0.69 [-1.1/-1.5/-0.2] | 42,43,44 |
| oracle/repeat/geometry-M | +1.70 ±3.17 [-0.3/+0.1/+5.4] | +32.26 ±29.71 [+0.3/+37.6/+59.0] | -8.24 ±8.29 [-0.3/-16.9/-7.5] | -0.00 ±0.03 [-0.0/-0.0/+0.0] | -0.21 ±0.33 [+0.1/-0.2/-0.5] | -0.94 ±0.69 [-1.1/-1.5/-0.2] | 42,43,44 |
| registered/learned/geometry-M | +74.40 ±133.69 [-2.8/-2.7/+228.8] | +609.81 ±1072.75 [-19.3/+0.3/+1848.5] | -5.74 ±4.79 [-0.4/-9.5/-7.3] | +0.00 ±0.03 [-0.0/-0.0/+0.0] | -0.21 ±0.34 [+0.1/-0.2/-0.6] | -1.39 ±0.02 [-1.4/-1.4/-1.4] | 42,43,44 |

## Translation mm / rotation deg (no symmetry) / ADD-S mm (supplementary), all 16

| run | trans | rot | ADD-S | bad-frame fraction | re-appearance rec/not/insufficient | median recovery s |
|---|---:|---:|---:|---:|---|---:|
| oracle/learned/geometry-M-s42 | 1.05 | 3.80 | 0.98 | 0.021 | 35/0/0 | 0.0 |
| oracle/learned/geometry-M-s43 | 5.70 | 5.48 | 4.71 | 0.070 | 34/1/0 | 0.0 |
| oracle/learned/geometry-M-s44 | 11.07 | 7.06 | 9.04 | 0.071 | 34/1/0 | 0.0 |
| oracle/learned/geometry-P-s42 | 1.35 | 4.08 | 1.11 | 0.023 | 35/0/0 | 0.0 |
| oracle/learned/geometry-P-s43 | 5.63 | 4.67 | 5.05 | 0.041 | 34/1/0 | 0.0 |
| oracle/learned/geometry-P-s44 | 3.19 | 12.82 | 2.72 | 0.085 | 33/2/0 | 0.0 |
| oracle/repeat/geometry-M-s42 | 1.05 | 3.80 | 0.98 | 0.021 | 35/0/0 | 0.0 |
| oracle/repeat/geometry-M-s43 | 5.70 | 5.48 | 4.71 | 0.070 | 34/1/0 | 0.0 |
| oracle/repeat/geometry-M-s44 | 11.07 | 7.06 | 9.04 | 0.071 | 34/1/0 | 0.0 |
| oracle/repeat/geometry-P-s42 | 1.35 | 4.08 | 1.11 | 0.023 | 35/0/0 | 0.0 |
| oracle/repeat/geometry-P-s43 | 5.63 | 4.67 | 5.05 | 0.041 | 34/1/0 | 0.0 |
| oracle/repeat/geometry-P-s44 | 3.19 | 12.82 | 2.72 | 0.085 | 33/2/0 | 0.0 |
| registered/learned/geometry-M-s42 | 1.01 | 3.70 | 0.96 | 0.020 | 35/0/0 | 0.0 |
| registered/learned/geometry-M-s43 | 1.07 | 3.75 | 0.96 | 0.023 | 35/0/0 | 0.0 |
| registered/learned/geometry-M-s44 | 234.88 | 9.56 | 232.69 | 0.070 | 34/1/0 | 0.0 |
| registered/learned/geometry-P-s42 | 1.76 | 8.23 | 1.41 | 0.070 | 34/1/0 | 0.0 |
| registered/learned/geometry-P-s43 | 3.73 | 5.00 | 2.92 | 0.040 | 34/1/0 | 0.0 |
| registered/learned/geometry-P-s44 | 3.41 | 13.05 | 2.79 | 0.088 | 33/2/0 | 0.0 |

## Re-evaluation of the same checkpoint (repeat vs learned)

| run | max clip diff mm | identical clips | all-mean diff mm |
|---|---:|---:|---:|
| oracle/repeat/geometry-M-s42 | 0.0000 | 16/16 | +0.0000 |
| oracle/repeat/geometry-M-s43 | 0.0000 | 16/16 | +0.0000 |
| oracle/repeat/geometry-M-s44 | 0.0000 | 16/16 | +0.0000 |
| oracle/repeat/geometry-P-s42 | 0.0000 | 16/16 | +0.0000 |
| oracle/repeat/geometry-P-s43 | 0.0000 | 16/16 | +0.0000 |
| oracle/repeat/geometry-P-s44 | 0.0000 | 16/16 | +0.0000 |

Clip counts: all 16, scenario=full_occlusion 2, scenario=grasp_transport 4, scenario=partial_occlusion 3, scenario=relative_motion 3, scenario=release_retreat 4, object=asymmetric 4, object=box 6, object=cylinder 6
