# TRAIN measurement noise vs probe hidden fraction (prediction pose)

9193 frames, 86 train sequences, producer geometry-none-s42, stride 3.

| hidden fraction h | frames | meas trans mm p50 / p90 / p99 | pred trans mm p50 | meas sym-surface mm p50 / p90 | meas rot deg p50 / p90 (asymmetric) | meas worse than pred (trans) | Student-t dof (per-axis residual) | t vs Gaussian loglik gain / frame |
|---|---:|---|---:|---|---|---:|---:|---:|
| 0.00-0.20 | 3164 | 0.3 / 0.6 / 1.0 | 0.3 | 0.5 / 0.8 | 0.6 / 1.3 | 0.50 | 5.6 | 0.13 |
| 0.20-0.40 | 1711 | 0.5 / 1.0 / 1.6 | 0.8 | 0.7 / 1.2 | 0.9 / 1.9 | 0.27 | 6.2 | 0.08 |
| 0.40-0.60 | 1767 | 0.7 / 1.4 / 2.2 | 1.1 | 1.0 / 1.9 | 1.4 / 2.9 | 0.33 | 7.2 | 0.60 |
| 0.60-0.70 | 988 | 1.0 / 1.7 / 2.8 | 1.1 | 1.2 / 2.2 | 1.0 / 5.2 | 0.38 | 7.2 | 0.63 |
| 0.70-0.80 | 361 | 1.1 / 2.6 / 62.1 | 1.3 | 1.7 / 4.6 | 2.2 / 4.9 | 0.40 | 1.4 | 6.31 |
| 0.80-0.85 | 136 | 1.7 / 56.1 / 201.4 | 1.8 | 2.3 / 63.9 | 2.4 / 5.5 | 0.57 | 0.7 | 6.61 |
| 0.85-0.90 | 153 | 2.0 / 39.0 / 201.0 | 1.8 | 3.6 / 58.1 | 2.4 / 6.6 | 0.55 | 0.7 | 6.31 |
| 0.90-0.95 | 92 | 6.6 / 181.9 / 202.6 | 7.2 | 11.1 / 184.4 | 2.3 / 4.5 | 0.48 | 0.5 | 2.64 |
| 0.95-1.00 | 821 | 120.3 / 266.1 / 313.5 | 120.5 | 129.9 / 269.3 | nan / nan | 0.59 | 714703722677.4 | 0.01 |

GT visibility check (expansion train clips with labels, 9193 frames): corr(h, visible) = -0.75
