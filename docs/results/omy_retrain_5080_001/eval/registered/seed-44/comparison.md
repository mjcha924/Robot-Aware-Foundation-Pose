# Matched validation rollouts

Equal sequence weight; initialization frame excluded. A/B/C are clip categories, not contact labels.

| Method | Group | Sequences | Mean error (mm) | Final error (mm) | Frames > 0.1 diameter (%) | Mean time (ms) |
|---|---|---:|---:|---:|---:|---:|
| visual-ft | all | 16 | 6.061 | 7.089 | 16.65 | 44.80 |
| visual-ft | scenario=full_occlusion | 2 | 24.703 | 28.941 | 48.12 | 43.98 |
| visual-ft | scenario=grasp_transport | 4 | 2.970 | 4.571 | 10.42 | 44.97 |
| visual-ft | scenario=partial_occlusion | 3 | 1.130 | 0.510 | 0.00 | 45.56 |
| visual-ft | scenario=relative_motion | 3 | 4.814 | 5.905 | 25.52 | 51.68 |
| visual-ft | scenario=release_retreat | 4 | 4.465 | 4.505 | 12.98 | 39.30 |
| visual-ft | object_name=asymmetric | 4 | 0.881 | 0.665 | 0.00 | 43.69 |
| visual-ft | object_name=box | 6 | 7.984 | 9.888 | 12.90 | 39.68 |
| visual-ft | object_name=cylinder | 6 | 7.591 | 8.574 | 31.50 | 50.65 |
| visual-ft | data_split=validation | 16 | 6.061 | 7.089 | 16.65 | 44.80 |
| cad-only | all | 16 | 13.699 | 31.212 | 16.79 | 65.35 |
| cad-only | scenario=full_occlusion | 2 | 52.641 | 73.279 | 48.54 | 65.54 |
| cad-only | scenario=grasp_transport | 4 | 19.487 | 78.885 | 10.78 | 67.91 |
| cad-only | scenario=partial_occlusion | 3 | 1.070 | 0.583 | 0.00 | 63.85 |
| cad-only | scenario=relative_motion | 3 | 4.810 | 5.891 | 25.52 | 63.87 |
| cad-only | scenario=release_retreat | 4 | 4.578 | 4.468 | 12.98 | 64.92 |
| cad-only | object_name=asymmetric | 4 | 0.910 | 0.656 | 0.00 | 65.05 |
| cad-only | object_name=box | 6 | 17.282 | 24.645 | 13.11 | 62.71 |
| cad-only | object_name=cylinder | 6 | 18.642 | 58.151 | 31.67 | 68.19 |
| cad-only | data_split=validation | 16 | 13.699 | 31.212 | 16.79 | 65.35 |
| geometry | all | 16 | 6.383 | 16.052 | 8.78 | 67.85 |
| geometry | scenario=full_occlusion | 2 | 23.150 | 28.951 | 39.54 | 67.65 |
| geometry | scenario=grasp_transport | 4 | 9.299 | 48.436 | 9.81 | 67.00 |
| geometry | scenario=partial_occlusion | 3 | 0.682 | 0.458 | 0.00 | 68.03 |
| geometry | scenario=relative_motion | 3 | 1.633 | 0.668 | 1.12 | 68.21 |
| geometry | scenario=release_retreat | 4 | 2.923 | 0.452 | 4.70 | 68.38 |
| geometry | object_name=asymmetric | 4 | 0.823 | 0.518 | 0.00 | 64.48 |
| geometry | object_name=box | 6 | 8.048 | 9.902 | 13.11 | 68.72 |
| geometry | object_name=cylinder | 6 | 8.426 | 32.558 | 10.30 | 69.22 |
| geometry | data_split=validation | 16 | 6.383 | 16.052 | 8.78 | 67.85 |
