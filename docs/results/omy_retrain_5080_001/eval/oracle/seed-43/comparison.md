# Matched validation rollouts

Equal sequence weight; initialization frame excluded. A/B/C are clip categories, not contact labels.

| Method | Group | Sequences | Mean error (mm) | Final error (mm) | Frames > 0.1 diameter (%) | Mean time (ms) |
|---|---|---:|---:|---:|---:|---:|
| visual-ft | all | 16 | 5.933 | 5.784 | 16.45 | 43.82 |
| visual-ft | scenario=full_occlusion | 2 | 23.144 | 27.045 | 48.12 | 43.80 |
| visual-ft | scenario=grasp_transport | 4 | 2.412 | 0.464 | 5.71 | 43.27 |
| visual-ft | scenario=partial_occlusion | 3 | 1.004 | 0.425 | 0.00 | 44.85 |
| visual-ft | scenario=relative_motion | 3 | 4.762 | 5.812 | 25.66 | 44.80 |
| visual-ft | scenario=release_retreat | 4 | 5.422 | 4.469 | 16.80 | 42.89 |
| visual-ft | object_name=asymmetric | 4 | 0.834 | 0.490 | 0.00 | 42.70 |
| visual-ft | object_name=box | 6 | 7.595 | 9.226 | 13.04 | 45.64 |
| visual-ft | object_name=cylinder | 6 | 7.670 | 5.870 | 30.84 | 42.75 |
| visual-ft | data_split=validation | 16 | 5.933 | 5.784 | 16.45 | 43.82 |
| cad-only | all | 16 | 9.165 | 35.327 | 14.66 | 47.52 |
| cad-only | scenario=full_occlusion | 2 | 23.879 | 28.933 | 46.65 | 46.60 |
| cad-only | scenario=grasp_transport | 4 | 18.410 | 121.726 | 12.98 | 48.94 |
| cad-only | scenario=partial_occlusion | 3 | 1.087 | 0.491 | 0.00 | 48.95 |
| cad-only | scenario=relative_motion | 3 | 4.753 | 5.734 | 25.52 | 46.67 |
| cad-only | scenario=release_retreat | 4 | 1.928 | 0.447 | 3.18 | 46.12 |
| cad-only | object_name=asymmetric | 4 | 0.932 | 0.609 | 0.00 | 51.39 |
| cad-only | object_name=box | 6 | 7.882 | 9.896 | 12.83 | 46.40 |
| cad-only | object_name=cylinder | 6 | 15.935 | 83.904 | 26.26 | 46.06 |
| cad-only | data_split=validation | 16 | 9.165 | 35.327 | 14.66 | 47.52 |
| geometry | all | 16 | 11.720 | 20.273 | 9.22 | 45.57 |
| geometry | scenario=full_occlusion | 2 | 61.924 | 85.461 | 39.54 | 45.87 |
| geometry | scenario=grasp_transport | 4 | 11.136 | 37.084 | 10.12 | 45.04 |
| geometry | scenario=partial_occlusion | 3 | 0.782 | 0.551 | 0.00 | 45.90 |
| geometry | scenario=relative_motion | 3 | 1.844 | 0.622 | 3.07 | 46.01 |
| geometry | scenario=release_retreat | 4 | 2.812 | 0.397 | 4.70 | 45.35 |
| geometry | object_name=asymmetric | 4 | 0.873 | 0.630 | 0.00 | 45.47 |
| geometry | object_name=box | 6 | 20.848 | 28.666 | 13.04 | 45.74 |
| geometry | object_name=cylinder | 6 | 9.824 | 24.975 | 11.55 | 45.46 |
| geometry | data_split=validation | 16 | 11.720 | 20.273 | 9.22 | 45.57 |
| cad-only-768 | all | 16 | 5.433 | 5.822 | 15.21 | 45.87 |
| cad-only-768 | scenario=full_occlusion | 2 | 23.521 | 27.077 | 47.91 | 46.42 |
| cad-only-768 | scenario=grasp_transport | 4 | 2.884 | 4.590 | 9.54 | 45.15 |
| cad-only-768 | scenario=partial_occlusion | 3 | 0.852 | 0.511 | 0.00 | 46.34 |
| cad-only-768 | scenario=relative_motion | 3 | 4.751 | 5.812 | 25.52 | 46.17 |
| cad-only-768 | scenario=release_retreat | 4 | 2.886 | 0.417 | 8.20 | 45.76 |
| cad-only-768 | object_name=asymmetric | 4 | 0.918 | 0.666 | 0.00 | 45.85 |
| cad-only-768 | object_name=box | 6 | 7.575 | 9.210 | 13.04 | 45.96 |
| cad-only-768 | object_name=cylinder | 6 | 6.302 | 5.872 | 27.51 | 45.80 |
| cad-only-768 | data_split=validation | 16 | 5.433 | 5.822 | 15.21 | 45.87 |
| geometry-random-robot | all | 16 | 9.696 | 37.607 | 19.79 | 48.28 |
| geometry-random-robot | scenario=full_occlusion | 2 | 28.303 | 35.385 | 76.57 | 48.23 |
| geometry-random-robot | scenario=grasp_transport | 4 | 17.591 | 127.454 | 13.89 | 47.26 |
| geometry-random-robot | scenario=partial_occlusion | 3 | 1.361 | 0.533 | 0.00 | 48.80 |
| geometry-random-robot | scenario=relative_motion | 3 | 4.810 | 5.833 | 25.66 | 48.85 |
| geometry-random-robot | scenario=release_retreat | 4 | 2.415 | 0.509 | 7.72 | 48.52 |
| geometry-random-robot | object_name=asymmetric | 4 | 0.924 | 0.590 | 0.00 | 48.04 |
| geometry-random-robot | object_name=box | 6 | 7.575 | 9.375 | 13.04 | 48.70 |
| geometry-random-robot | object_name=cylinder | 6 | 17.665 | 90.518 | 39.72 | 48.03 |
| geometry-random-robot | data_split=validation | 16 | 9.696 | 37.607 | 19.79 | 48.28 |
| geometry-shuffled-robot | all | 16 | 7.111 | 20.162 | 14.70 | 45.44 |
| geometry-shuffled-robot | scenario=full_occlusion | 2 | 23.606 | 27.083 | 47.91 | 45.82 |
| geometry-shuffled-robot | scenario=grasp_transport | 4 | 10.141 | 61.816 | 12.82 | 44.72 |
| geometry-shuffled-robot | scenario=partial_occlusion | 3 | 1.211 | 0.538 | 0.00 | 46.05 |
| geometry-shuffled-robot | scenario=relative_motion | 3 | 4.839 | 5.853 | 25.66 | 45.64 |
| geometry-shuffled-robot | scenario=release_retreat | 4 | 1.963 | 0.498 | 2.79 | 45.36 |
| geometry-shuffled-robot | object_name=asymmetric | 4 | 1.046 | 0.719 | 0.00 | 45.41 |
| geometry-shuffled-robot | object_name=box | 6 | 7.583 | 9.253 | 13.11 | 45.58 |
| geometry-shuffled-robot | object_name=cylinder | 6 | 10.682 | 44.034 | 26.09 | 45.32 |
| geometry-shuffled-robot | data_split=validation | 16 | 7.111 | 20.162 | 14.70 | 45.44 |
