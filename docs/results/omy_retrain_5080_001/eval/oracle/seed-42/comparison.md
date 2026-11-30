# Matched validation rollouts

Equal sequence weight; initialization frame excluded. A/B/C are clip categories, not contact labels.

| Method | Group | Sequences | Mean error (mm) | Final error (mm) | Frames > 0.1 diameter (%) | Mean time (ms) |
|---|---|---:|---:|---:|---:|---:|
| visual-ft | all | 16 | 5.784 | 6.782 | 17.48 | 32.13 |
| visual-ft | scenario=full_occlusion | 2 | 22.826 | 27.007 | 47.28 | 31.78 |
| visual-ft | scenario=grasp_transport | 4 | 3.203 | 4.528 | 10.32 | 30.68 |
| visual-ft | scenario=partial_occlusion | 3 | 1.014 | 0.394 | 0.00 | 32.53 |
| visual-ft | scenario=relative_motion | 3 | 4.736 | 5.777 | 25.66 | 33.00 |
| visual-ft | scenario=release_retreat | 4 | 4.208 | 4.468 | 16.72 | 32.79 |
| visual-ft | object_name=asymmetric | 4 | 0.833 | 0.511 | 0.00 | 31.21 |
| visual-ft | object_name=box | 6 | 7.569 | 9.197 | 13.04 | 31.41 |
| visual-ft | object_name=cylinder | 6 | 7.300 | 8.547 | 33.58 | 33.45 |
| visual-ft | data_split=validation | 16 | 5.784 | 6.782 | 17.48 | 32.13 |
| cad-only | all | 16 | 5.407 | 17.256 | 12.39 | 61.43 |
| cad-only | scenario=full_occlusion | 2 | 4.415 | 0.303 | 13.60 | 60.77 |
| cad-only | scenario=grasp_transport | 4 | 10.676 | 59.585 | 10.71 | 59.30 |
| cad-only | scenario=partial_occlusion | 3 | 1.158 | 0.520 | 0.00 | 63.16 |
| cad-only | scenario=relative_motion | 3 | 4.812 | 5.856 | 25.52 | 62.49 |
| cad-only | scenario=release_retreat | 4 | 4.266 | 4.504 | 12.90 | 61.78 |
| cad-only | object_name=asymmetric | 4 | 0.898 | 0.654 | 0.00 | 59.77 |
| cad-only | object_name=box | 6 | 1.075 | 0.383 | 1.19 | 60.14 |
| cad-only | object_name=cylinder | 6 | 12.743 | 45.196 | 31.85 | 63.82 |
| cad-only | data_split=validation | 16 | 5.407 | 17.256 | 12.39 | 61.43 |
| geometry | all | 16 | 9.478 | 11.671 | 6.83 | 59.38 |
| geometry | scenario=full_occlusion | 2 | 63.909 | 89.466 | 39.54 | 59.00 |
| geometry | scenario=grasp_transport | 4 | 1.972 | 0.460 | 2.80 | 58.37 |
| geometry | scenario=partial_occlusion | 3 | 0.761 | 0.595 | 0.00 | 60.56 |
| geometry | scenario=relative_motion | 3 | 1.698 | 0.746 | 1.12 | 59.88 |
| geometry | scenario=release_retreat | 4 | 2.139 | 0.487 | 3.90 | 59.31 |
| geometry | object_name=asymmetric | 4 | 0.831 | 0.519 | 0.00 | 62.00 |
| geometry | object_name=box | 6 | 21.625 | 30.123 | 13.11 | 58.63 |
| geometry | object_name=cylinder | 6 | 3.094 | 0.654 | 5.10 | 58.37 |
| geometry | data_split=validation | 16 | 9.478 | 11.671 | 6.83 | 59.38 |
| cad-only-768 | all | 16 | 9.687 | 31.943 | 15.38 | 60.09 |
| cad-only-768 | scenario=full_occlusion | 2 | 7.451 | 8.618 | 37.87 | 60.41 |
| cad-only-768 | scenario=grasp_transport | 4 | 27.986 | 118.385 | 15.30 | 59.39 |
| cad-only-768 | scenario=partial_occlusion | 3 | 1.089 | 0.437 | 0.00 | 60.33 |
| cad-only-768 | scenario=relative_motion | 3 | 4.722 | 5.798 | 25.66 | 60.62 |
| cad-only-768 | scenario=release_retreat | 4 | 2.678 | 0.402 | 8.04 | 60.05 |
| cad-only-768 | object_name=asymmetric | 4 | 0.821 | 0.517 | 0.00 | 60.00 |
| cad-only-768 | object_name=box | 6 | 0.919 | 0.346 | 1.05 | 60.25 |
| cad-only-768 | object_name=cylinder | 6 | 24.366 | 84.491 | 39.97 | 59.98 |
| cad-only-768 | data_split=validation | 16 | 9.687 | 31.943 | 15.38 | 60.09 |
| geometry-random-robot | all | 16 | 5.876 | 6.856 | 16.83 | 60.48 |
| geometry-random-robot | scenario=full_occlusion | 2 | 22.419 | 27.067 | 43.72 | 59.70 |
| geometry-random-robot | scenario=grasp_transport | 4 | 3.113 | 4.587 | 9.48 | 59.38 |
| geometry-random-robot | scenario=partial_occlusion | 3 | 1.282 | 0.567 | 0.00 | 60.22 |
| geometry-random-robot | scenario=relative_motion | 3 | 4.842 | 5.816 | 25.66 | 60.62 |
| geometry-random-robot | scenario=release_retreat | 4 | 4.587 | 4.516 | 16.72 | 62.06 |
| geometry-random-robot | object_name=asymmetric | 4 | 0.863 | 0.430 | 0.00 | 66.94 |
| geometry-random-robot | object_name=box | 6 | 7.659 | 9.367 | 13.04 | 65.58 |
| geometry-random-robot | object_name=cylinder | 6 | 7.434 | 8.628 | 31.83 | 51.07 |
| geometry-random-robot | data_split=validation | 16 | 5.876 | 6.856 | 16.83 | 60.48 |
| geometry-shuffled-robot | all | 16 | 6.156 | 7.867 | 19.81 | 56.86 |
| geometry-shuffled-robot | scenario=full_occlusion | 2 | 27.942 | 35.422 | 76.99 | 58.89 |
| geometry-shuffled-robot | scenario=grasp_transport | 4 | 3.614 | 8.588 | 13.96 | 55.04 |
| geometry-shuffled-robot | scenario=partial_occlusion | 3 | 1.188 | 0.467 | 0.00 | 54.47 |
| geometry-shuffled-robot | scenario=relative_motion | 3 | 4.818 | 5.929 | 25.52 | 58.33 |
| geometry-shuffled-robot | scenario=release_retreat | 4 | 2.532 | 0.373 | 7.64 | 58.34 |
| geometry-shuffled-robot | object_name=asymmetric | 4 | 0.883 | 0.565 | 0.00 | 52.45 |
| geometry-shuffled-robot | object_name=box | 6 | 7.605 | 9.316 | 13.11 | 58.42 |
| geometry-shuffled-robot | object_name=cylinder | 6 | 8.221 | 11.286 | 39.72 | 58.23 |
| geometry-shuffled-robot | data_split=validation | 16 | 6.156 | 7.867 | 19.81 | 56.86 |
