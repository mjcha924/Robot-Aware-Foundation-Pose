# Matched validation rollouts

Equal sequence weight; initialization frame excluded. A/B/C are clip categories, not contact labels.

| Method | Group | Sequences | Mean error (mm) | Final error (mm) | Frames > 0.1 diameter (%) | Mean time (ms) |
|---|---|---:|---:|---:|---:|---:|
| visual-ft | all | 16 | 5.879 | 6.846 | 16.64 | 31.20 |
| visual-ft | scenario=full_occlusion | 2 | 23.543 | 27.064 | 47.70 | 31.42 |
| visual-ft | scenario=grasp_transport | 4 | 3.042 | 4.553 | 10.49 | 30.64 |
| visual-ft | scenario=partial_occlusion | 3 | 1.130 | 0.508 | 0.00 | 31.57 |
| visual-ft | scenario=relative_motion | 3 | 4.807 | 5.895 | 25.66 | 31.45 |
| visual-ft | scenario=release_retreat | 4 | 4.249 | 4.498 | 12.98 | 31.19 |
| visual-ft | object_name=asymmetric | 4 | 0.879 | 0.637 | 0.00 | 31.20 |
| visual-ft | object_name=box | 6 | 7.625 | 9.254 | 13.04 | 31.28 |
| visual-ft | object_name=cylinder | 6 | 7.466 | 8.578 | 31.33 | 31.12 |
| visual-ft | data_split=validation | 16 | 5.879 | 6.846 | 16.64 | 31.20 |
| cad-only | all | 16 | 9.419 | 11.613 | 15.62 | 45.97 |
| cad-only | scenario=full_occlusion | 2 | 52.647 | 73.255 | 48.12 | 46.11 |
| cad-only | scenario=grasp_transport | 4 | 2.367 | 0.524 | 6.53 | 45.44 |
| cad-only | scenario=partial_occlusion | 3 | 1.075 | 0.574 | 0.00 | 46.38 |
| cad-only | scenario=relative_motion | 3 | 4.815 | 5.891 | 25.52 | 46.00 |
| cad-only | scenario=release_retreat | 4 | 4.569 | 4.451 | 12.74 | 46.10 |
| cad-only | object_name=asymmetric | 4 | 0.908 | 0.655 | 0.00 | 45.82 |
| cad-only | object_name=box | 6 | 17.311 | 24.638 | 13.11 | 46.09 |
| cad-only | object_name=cylinder | 6 | 7.202 | 5.892 | 28.53 | 45.96 |
| cad-only | data_split=validation | 16 | 9.419 | 11.613 | 15.62 | 45.97 |
| geometry | all | 16 | 6.155 | 16.135 | 8.46 | 47.97 |
| geometry | scenario=full_occlusion | 2 | 23.150 | 28.948 | 39.33 | 51.04 |
| geometry | scenario=grasp_transport | 4 | 9.587 | 48.737 | 10.16 | 50.99 |
| geometry | scenario=partial_occlusion | 3 | 0.701 | 0.467 | 0.00 | 46.28 |
| geometry | scenario=relative_motion | 3 | 1.613 | 0.692 | 1.12 | 46.60 |
| geometry | scenario=release_retreat | 4 | 1.722 | 0.458 | 3.18 | 45.72 |
| geometry | object_name=asymmetric | 4 | 0.822 | 0.541 | 0.00 | 47.20 |
| geometry | object_name=box | 6 | 8.033 | 9.918 | 13.04 | 49.05 |
| geometry | object_name=cylinder | 6 | 7.831 | 32.747 | 9.52 | 47.41 |
| geometry | data_split=validation | 16 | 6.155 | 16.135 | 8.46 | 47.97 |
| cad-only-768 | all | 16 | 4.905 | 5.822 | 10.92 | 46.03 |
| cad-only-768 | scenario=full_occlusion | 2 | 22.951 | 27.052 | 45.61 | 46.19 |
| cad-only-768 | scenario=grasp_transport | 4 | 4.184 | 8.599 | 13.47 | 45.59 |
| cad-only-768 | scenario=partial_occlusion | 3 | 1.101 | 0.535 | 0.00 | 46.23 |
| cad-only-768 | scenario=relative_motion | 3 | 0.774 | 0.506 | 0.00 | 46.42 |
| cad-only-768 | scenario=release_retreat | 4 | 2.555 | 0.383 | 7.40 | 45.92 |
| cad-only-768 | object_name=asymmetric | 4 | 0.893 | 0.662 | 0.00 | 46.19 |
| cad-only-768 | object_name=box | 6 | 7.568 | 9.170 | 13.04 | 46.16 |
| cad-only-768 | object_name=cylinder | 6 | 4.917 | 5.915 | 16.08 | 45.78 |
| cad-only-768 | data_split=validation | 16 | 4.905 | 5.822 | 10.92 | 46.03 |
| geometry-random-robot | all | 16 | 5.777 | 5.887 | 16.70 | 48.32 |
| geometry-random-robot | scenario=full_occlusion | 2 | 27.425 | 35.359 | 75.31 | 48.56 |
| geometry-random-robot | scenario=grasp_transport | 4 | 2.337 | 0.556 | 5.64 | 47.57 |
| geometry-random-robot | scenario=partial_occlusion | 3 | 1.323 | 0.528 | 0.00 | 48.87 |
| geometry-random-robot | scenario=relative_motion | 3 | 4.837 | 5.934 | 25.52 | 48.80 |
| geometry-random-robot | scenario=release_retreat | 4 | 2.438 | 0.466 | 4.38 | 48.19 |
| geometry-random-robot | object_name=asymmetric | 4 | 0.887 | 0.622 | 0.00 | 48.11 |
| geometry-random-robot | object_name=box | 6 | 7.508 | 9.352 | 13.04 | 48.30 |
| geometry-random-robot | object_name=cylinder | 6 | 7.307 | 5.931 | 31.51 | 48.49 |
| geometry-random-robot | data_split=validation | 16 | 5.777 | 5.887 | 16.70 | 48.32 |
| geometry-shuffled-robot | all | 16 | 6.961 | 17.383 | 14.36 | 58.69 |
| geometry-shuffled-robot | scenario=full_occlusion | 2 | 23.923 | 27.148 | 48.33 | 56.57 |
| geometry-shuffled-robot | scenario=grasp_transport | 4 | 9.258 | 50.920 | 10.06 | 57.00 |
| geometry-shuffled-robot | scenario=partial_occlusion | 3 | 1.184 | 0.402 | 0.00 | 57.26 |
| geometry-shuffled-robot | scenario=relative_motion | 3 | 4.812 | 5.796 | 25.66 | 59.55 |
| geometry-shuffled-robot | scenario=release_retreat | 4 | 2.128 | 0.388 | 3.98 | 61.85 |
| geometry-shuffled-robot | object_name=asymmetric | 4 | 0.870 | 0.469 | 0.00 | 49.17 |
| geometry-shuffled-robot | object_name=box | 6 | 7.693 | 9.290 | 13.18 | 59.53 |
| geometry-shuffled-robot | object_name=cylinder | 6 | 10.291 | 36.750 | 25.12 | 64.18 |
| geometry-shuffled-robot | data_split=validation | 16 | 6.961 | 17.383 | 14.36 | 58.69 |
