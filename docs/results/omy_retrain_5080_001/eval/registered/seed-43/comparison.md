# Matched validation rollouts

Equal sequence weight; initialization frame excluded. A/B/C are clip categories, not contact labels.

| Method | Group | Sequences | Mean error (mm) | Final error (mm) | Frames > 0.1 diameter (%) | Mean time (ms) |
|---|---|---:|---:|---:|---:|---:|
| visual-ft | all | 16 | 5.787 | 6.794 | 17.50 | 43.73 |
| visual-ft | scenario=full_occlusion | 2 | 23.208 | 27.049 | 47.70 | 44.09 |
| visual-ft | scenario=grasp_transport | 4 | 3.079 | 4.515 | 10.16 | 43.18 |
| visual-ft | scenario=partial_occlusion | 3 | 1.007 | 0.410 | 0.00 | 44.12 |
| visual-ft | scenario=relative_motion | 3 | 4.761 | 5.804 | 25.66 | 43.98 |
| visual-ft | scenario=release_retreat | 4 | 4.139 | 4.474 | 16.72 | 43.63 |
| visual-ft | object_name=asymmetric | 4 | 0.839 | 0.518 | 0.00 | 43.76 |
| visual-ft | object_name=box | 6 | 7.616 | 9.229 | 13.04 | 43.72 |
| visual-ft | object_name=cylinder | 6 | 7.257 | 8.542 | 33.61 | 43.73 |
| visual-ft | data_split=validation | 16 | 5.787 | 6.794 | 17.50 | 43.73 |
| cad-only | all | 16 | 7.697 | 25.451 | 14.56 | 61.05 |
| cad-only | scenario=full_occlusion | 2 | 23.836 | 28.934 | 46.23 | 61.46 |
| cad-only | scenario=grasp_transport | 4 | 12.530 | 82.244 | 12.79 | 60.29 |
| cad-only | scenario=partial_occlusion | 3 | 1.076 | 0.481 | 0.00 | 61.53 |
| cad-only | scenario=relative_motion | 3 | 4.754 | 5.726 | 25.52 | 61.42 |
| cad-only | scenario=release_retreat | 4 | 1.966 | 0.437 | 3.18 | 60.96 |
| cad-only | object_name=asymmetric | 4 | 0.932 | 0.604 | 0.00 | 60.97 |
| cad-only | object_name=box | 6 | 7.863 | 9.900 | 12.90 | 61.15 |
| cad-only | object_name=cylinder | 6 | 12.040 | 57.567 | 25.92 | 61.00 |
| cad-only | data_split=validation | 16 | 7.697 | 25.451 | 14.56 | 61.05 |
| geometry | all | 16 | 6.922 | 13.213 | 9.11 | 59.38 |
| geometry | scenario=full_occlusion | 2 | 22.845 | 28.990 | 39.33 | 59.56 |
| geometry | scenario=grasp_transport | 4 | 11.880 | 37.069 | 10.64 | 58.72 |
| geometry | scenario=partial_occlusion | 3 | 0.777 | 0.554 | 0.00 | 59.87 |
| geometry | scenario=relative_motion | 3 | 1.819 | 0.628 | 2.65 | 59.48 |
| geometry | scenario=release_retreat | 4 | 2.437 | 0.403 | 4.14 | 59.51 |
| geometry | object_name=asymmetric | 4 | 0.862 | 0.629 | 0.00 | 59.29 |
| geometry | object_name=box | 6 | 7.851 | 9.841 | 13.04 | 59.53 |
| geometry | object_name=cylinder | 6 | 10.032 | 24.974 | 11.25 | 59.30 |
| geometry | data_split=validation | 16 | 6.922 | 13.213 | 9.11 | 59.38 |
