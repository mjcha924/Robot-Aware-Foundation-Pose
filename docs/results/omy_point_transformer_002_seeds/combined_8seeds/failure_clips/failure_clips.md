# Failure clip frame analysis

## box_full_occlusion_03

240 frames @ 30 Hz. Phases (frame range, mean visible, mean GT speed mm/s · deg/s):

- `noncontact_sweep` 0–239: visible 0.91 (min 0.00), speed 0 mm/s · 0 deg/s

### oracle init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 1.71 | 0.2 | — | | | | |
| PT s42 | 1.83 | 0.4 | — | | | | |
| PN2 s43 | 2.40 | 0.5 | — | | | | |
| PT s43 | 99.08 | 139.0 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s44 | 44.69 | 57.7 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s44 | 46.46 | 60.5 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s45 | 44.52 | 57.7 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s45 | 167.60 | 236.8 | 52 | `noncontact_sweep` | 0.02 (0.02) | 0 · 0 | 0.801 |
| PN2 s46 | 165.38 | 234.6 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s46 | 170.13 | 240.7 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s47 | 1.78 | 0.2 | — | | | | |
| PT s47 | 47.90 | 62.1 | 52 | `noncontact_sweep` | 0.02 (0.02) | 0 · 0 | 0.801 |
| PN2 s48 | 1.63 | 0.3 | — | | | | |
| PT s48 | 1.87 | 0.6 | — | | | | |
| PN2 s49 | 102.86 | 146.8 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s49 | 45.10 | 57.8 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `noncontact_sweep` 0–239 | 45.6 | 72.5 |

### registered init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 45.95 | 60.3 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s42 | 41.56 | 53.9 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s43 | 2.27 | 0.5 | — | | | | |
| PT s43 | 99.45 | 139.5 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s44 | 44.78 | 57.7 | 52 | `noncontact_sweep` | 0.02 (0.02) | 0 · 0 | 0.801 |
| PT s44 | 44.57 | 57.7 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s45 | 168.64 | 237.6 | 56 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s45 | 167.69 | 236.5 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s46 | 44.21 | 57.7 | 55 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s46 | 170.56 | 239.8 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s47 | 100.01 | 141.4 | 55 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s47 | 47.82 | 62.0 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s48 | 1.79 | 0.3 | — | | | | |
| PT s48 | 1.88 | 0.6 | — | | | | |
| PN2 s49 | 102.89 | 145.5 | 52 | `noncontact_sweep` | 0.02 (0.02) | 0 · 0 | 0.801 |
| PT s49 | 44.21 | 57.7 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `noncontact_sweep` 0–239 | 63.8 | 77.2 |

![box_full_occlusion_03](box_full_occlusion_03.png)

## cylinder_grasp_transport_03

764 frames @ 30 Hz. Phases (frame range, mean visible, mean GT speed mm/s · deg/s):

- `approach` 0–59: visible 1.00 (min 1.00), speed 0 mm/s · 0 deg/s
- `descend` 60–136: visible 0.69 (min 0.41), speed 0 mm/s · 0 deg/s
- `close` 137–211: visible 0.44 (min 0.40), speed 3 mm/s · 5 deg/s
- `lift` 212–286: visible 0.44 (min 0.43), speed 49 mm/s · 3 deg/s
- `carry` 287–481: visible 0.48 (min 0.42), speed 16 mm/s · 10 deg/s
- `place` 482–567: visible 0.25 (min 0.00), speed 64 mm/s · 12 deg/s
- `release` 568–612: visible 0.00 (min 0.00), speed 7 mm/s · 11 deg/s
- `retreat` 613–763: visible 0.77 (min 0.00), speed 0 mm/s · 0 deg/s

### oracle init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 28.21 | 179.8 | 627 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s42 | 2.46 | 0.6 | — | | | | |
| PN2 s43 | 15.60 | 76.8 | 628 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s43 | 4.77 | 0.4 | 596 | `release` | 0.00 (0.00) | 0 · 0 | 0.051 |
| PN2 s44 | 30.97 | 193.4 | 550 | `place` | 0.00 (0.00) | 39 · 3 | 1.012 |
| PT s44 | 2.46 | 0.8 | — | | | | |
| PN2 s45 | 2.23 | 0.6 | — | | | | |
| PT s45 | 2.26 | 0.5 | — | | | | |
| PN2 s46 | 5.84 | 0.8 | 625 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s46 | 2.69 | 0.5 | 594 | `release` | 0.00 (0.00) | 0 · 0 | 0.097 |
| PN2 s47 | 2.81 | 0.7 | 597 | `release` | 0.00 (0.00) | 0 · 0 | 0.036 |
| PT s47 | 2.61 | 0.4 | — | | | | |
| PN2 s48 | 25.13 | 162.4 | 628 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s48 | 2.22 | 0.7 | — | | | | |
| PN2 s49 | 2.71 | 0.8 | 592 | `release` | 0.00 (0.00) | 0 · 0 | 0.164 |
| PT s49 | 2.55 | 0.3 | 586 | `release` | 0.00 (0.00) | 0 · 1 | 0.443 |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `approach` 0–59 | 0.5 | 0.5 |
| `descend` 60–136 | 0.8 | 0.8 |
| `close` 137–211 | 1.0 | 1.2 |
| `lift` 212–286 | 1.1 | 1.2 |
| `carry` 287–481 | 1.5 | 1.5 |
| `place` 482–567 | 5.0 | 4.4 |
| `release` 568–612 | 14.2 | 12.2 |
| `retreat` 613–763 | 61.1 | 4.0 |

### registered init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 25.59 | 160.5 | 592 | `release` | 0.00 (0.00) | 0 · 0 | 0.164 |
| PT s42 | 29.80 | 197.8 | 628 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PN2 s43 | 15.88 | 80.3 | 618 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s43 | 29.24 | 205.8 | 594 | `release` | 0.00 (0.00) | 0 · 0 | 0.097 |
| PN2 s44 | 31.11 | 192.1 | 548 | `place` | 0.00 (0.00) | 49 · 5 | 1.012 |
| PT s44 | 2.58 | 0.8 | — | | | | |
| PN2 s45 | 2.40 | 0.6 | — | | | | |
| PT s45 | 2.12 | 0.5 | — | | | | |
| PN2 s46 | 6.34 | 0.8 | 623 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s46 | 2.70 | 0.5 | 593 | `release` | 0.00 (0.00) | 0 · 0 | 0.128 |
| PN2 s47 | 2.32 | 0.7 | 597 | `release` | 0.00 (0.00) | 0 · 0 | 0.036 |
| PT s47 | 2.62 | 0.4 | — | | | | |
| PN2 s48 | 4.83 | 0.5 | 624 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s48 | 2.22 | 0.7 | — | | | | |
| PN2 s49 | 28.21 | 180.9 | 592 | `release` | 0.00 (0.00) | 0 · 0 | 0.164 |
| PT s49 | 2.58 | 0.3 | 590 | `release` | 0.00 (0.00) | 0 · 0 | 0.246 |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `approach` 0–59 | 0.5 | 0.5 |
| `descend` 60–136 | 0.8 | 0.8 |
| `close` 137–211 | 1.0 | 1.2 |
| `lift` 212–286 | 1.1 | 1.2 |
| `carry` 287–481 | 1.5 | 1.5 |
| `place` 482–567 | 5.0 | 4.4 |
| `release` 568–612 | 14.1 | 12.3 |
| `retreat` 613–763 | 63.1 | 36.8 |

![cylinder_grasp_transport_03](cylinder_grasp_transport_03.png)

## cylinder_grasp_transport_05

771 frames @ 30 Hz. Phases (frame range, mean visible, mean GT speed mm/s · deg/s):

- `approach` 0–59: visible 1.00 (min 1.00), speed 0 mm/s · 0 deg/s
- `descend` 60–137: visible 0.69 (min 0.40), speed 0 mm/s · 0 deg/s
- `close` 138–212: visible 0.44 (min 0.40), speed 3 mm/s · 5 deg/s
- `lift` 213–287: visible 0.44 (min 0.42), speed 50 mm/s · 3 deg/s
- `carry` 288–482: visible 0.46 (min 0.39), speed 21 mm/s · 11 deg/s
- `place` 483–574: visible 0.22 (min 0.00), speed 63 mm/s · 11 deg/s
- `release` 575–619: visible 0.03 (min 0.00), speed 5 mm/s · 18 deg/s
- `retreat` 620–770: visible 0.79 (min 0.00), speed 0 mm/s · 0 deg/s

### oracle init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 2.75 | 0.4 | — | | | | |
| PT s42 | 3.00 | 0.4 | 536 | `place` | 0.08 (0.08) | 73 · 8 | 1.011 |
| PN2 s43 | 3.89 | 0.5 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PT s43 | 3.29 | 0.6 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PN2 s44 | 5.63 | 0.5 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PT s44 | 2.85 | 0.7 | — | | | | |
| PN2 s45 | 2.65 | 0.6 | 634 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s45 | 2.57 | 0.4 | 539 | `place` | 0.02 (0.02) | 72 · 8 | 1.011 |
| PN2 s46 | 3.99 | 0.4 | 633 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s46 | 2.70 | 0.3 | — | | | | |
| PN2 s47 | 2.50 | 0.4 | 538 | `place` | 0.03 (0.03) | 72 · 8 | 1.011 |
| PT s47 | 141.73 | 1346.3 | 543 | `place` | 0.00 (0.00) | 58 · 6 | 1.011 |
| PN2 s48 | 36.21 | 165.2 | 547 | `place` | 0.00 (0.00) | 54 · 6 | 1.011 |
| PT s48 | 2.49 | 0.4 | 541 | `place` | 0.01 (0.01) | 63 · 6 | 1.011 |
| PN2 s49 | 29.69 | 227.4 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PT s49 | 2.96 | 0.5 | 543 | `place` | 0.00 (0.00) | 58 · 6 | 1.011 |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `approach` 0–59 | 0.4 | 0.4 |
| `descend` 60–137 | 0.8 | 0.7 |
| `close` 138–212 | 1.3 | 1.3 |
| `lift` 213–287 | 1.2 | 1.3 |
| `carry` 288–482 | 1.5 | 1.6 |
| `place` 483–574 | 10.5 | 9.8 |
| `release` 575–619 | 18.4 | 23.3 |
| `retreat` 620–770 | 40.0 | 86.3 |

### registered init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 2.77 | 0.4 | 594 | `release` | 0.00 (0.00) | 0 · 1 | 0.418 |
| PT s42 | 2.97 | 0.4 | 536 | `place` | 0.08 (0.08) | 73 · 8 | 1.011 |
| PN2 s43 | 4.24 | 0.5 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PT s43 | 3.28 | 0.7 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PN2 s44 | 4.34 | 0.5 | 539 | `place` | 0.02 (0.02) | 72 · 8 | 1.011 |
| PT s44 | 2.94 | 0.7 | — | | | | |
| PN2 s45 | 2.35 | 0.6 | — | | | | |
| PT s45 | 2.62 | 0.4 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PN2 s46 | 3.99 | 0.4 | 632 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s46 | 2.65 | 0.3 | 543 | `place` | 0.00 (0.00) | 58 · 6 | 1.011 |
| PN2 s47 | 2.53 | 0.4 | 536 | `place` | 0.08 (0.08) | 73 · 8 | 1.011 |
| PT s47 | 2.97 | 0.5 | — | | | | |
| PN2 s48 | 39.73 | 166.1 | 544 | `place` | 0.00 (0.00) | 57 · 6 | 1.011 |
| PT s48 | 2.49 | 0.4 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PN2 s49 | 30.25 | 227.4 | 540 | `place` | 0.01 (0.01) | 67 · 7 | 1.011 |
| PT s49 | 2.34 | 0.5 | — | | | | |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `approach` 0–59 | 0.4 | 0.4 |
| `descend` 60–137 | 0.8 | 0.7 |
| `close` 138–212 | 1.3 | 1.3 |
| `lift` 213–287 | 1.2 | 1.3 |
| `carry` 288–482 | 1.6 | 1.6 |
| `place` 483–574 | 10.7 | 7.0 |
| `release` 575–619 | 25.0 | 11.2 |
| `retreat` 620–770 | 39.7 | 2.8 |

![cylinder_grasp_transport_05](cylinder_grasp_transport_05.png)

