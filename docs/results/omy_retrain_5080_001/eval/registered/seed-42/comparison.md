# Matched validation rollouts

Equal sequence weight; initialization frame excluded. A/B/C are clip categories, not contact labels.

| Method | Group | Sequences | Mean error (mm) | Final error (mm) | Frames > 0.1 diameter (%) | Mean time (ms) |
|---|---|---:|---:|---:|---:|---:|
| visual-ft | all | 16 | 5.849 | 6.788 | 17.60 | 45.65 |
| visual-ft | scenario=full_occlusion | 2 | 23.520 | 27.006 | 47.70 | 45.63 |
| visual-ft | scenario=grasp_transport | 4 | 3.266 | 4.518 | 10.58 | 46.43 |
| visual-ft | scenario=partial_occlusion | 3 | 1.019 | 0.444 | 0.00 | 46.89 |
| visual-ft | scenario=relative_motion | 3 | 4.736 | 5.779 | 25.66 | 45.45 |
| visual-ft | scenario=release_retreat | 4 | 4.054 | 4.464 | 16.72 | 44.11 |
| visual-ft | object_name=asymmetric | 4 | 0.833 | 0.528 | 0.00 | 40.09 |
| visual-ft | object_name=box | 6 | 7.578 | 9.198 | 13.04 | 46.46 |
| visual-ft | object_name=cylinder | 6 | 7.465 | 8.552 | 33.89 | 48.56 |
| visual-ft | data_split=validation | 16 | 5.849 | 6.788 | 17.60 | 45.65 |
| cad-only | all | 16 | 10.756 | 26.767 | 21.01 | 65.81 |
| cad-only | scenario=full_occlusion | 2 | 45.937 | 67.145 | 75.94 | 68.19 |
| cad-only | scenario=grasp_transport | 4 | 11.323 | 64.205 | 13.99 | 64.55 |
| cad-only | scenario=partial_occlusion | 3 | 1.159 | 0.485 | 0.00 | 65.74 |
| cad-only | scenario=relative_motion | 3 | 4.817 | 5.892 | 25.66 | 65.71 |
| cad-only | scenario=release_retreat | 4 | 4.251 | 4.506 | 12.82 | 66.00 |
| cad-only | object_name=asymmetric | 4 | 0.902 | 0.650 | 0.00 | 67.51 |
| cad-only | object_name=box | 6 | 7.859 | 9.930 | 12.90 | 67.78 |
| cad-only | object_name=cylinder | 6 | 20.223 | 61.014 | 43.12 | 62.70 |
| cad-only | data_split=validation | 16 | 10.756 | 26.767 | 21.01 | 65.81 |
| geometry | all | 16 | 9.502 | 11.673 | 6.86 | 59.60 |
| geometry | scenario=full_occlusion | 2 | 63.874 | 89.329 | 39.75 | 59.25 |
| geometry | scenario=grasp_transport | 4 | 1.647 | 0.461 | 2.28 | 58.42 |
| geometry | scenario=partial_occlusion | 3 | 0.761 | 0.647 | 0.00 | 61.25 |
| geometry | scenario=relative_motion | 3 | 1.716 | 0.777 | 1.12 | 60.93 |
| geometry | scenario=release_retreat | 4 | 2.566 | 0.498 | 4.46 | 58.72 |
| geometry | object_name=asymmetric | 4 | 0.829 | 0.558 | 0.00 | 58.83 |
| geometry | object_name=box | 6 | 21.608 | 30.101 | 13.11 | 60.48 |
| geometry | object_name=cylinder | 6 | 3.178 | 0.656 | 5.19 | 59.25 |
| geometry | data_split=validation | 16 | 9.502 | 11.673 | 6.86 | 59.60 |
