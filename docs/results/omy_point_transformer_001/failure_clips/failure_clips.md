# Failure clip frame analysis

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

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `approach` 0–59 | 0.5 | 0.5 |
| `descend` 60–136 | 0.7 | 0.8 |
| `close` 137–211 | 1.1 | 1.2 |
| `lift` 212–286 | 1.2 | 1.3 |
| `carry` 287–481 | 1.5 | 1.5 |
| `place` 482–567 | 5.5 | 4.4 |
| `release` 568–612 | 18.3 | 12.6 |
| `retreat` 613–763 | 113.7 | 6.3 |

### registered init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 25.59 | 160.5 | 592 | `release` | 0.00 (0.00) | 0 · 0 | 0.164 |
| PT s42 | 29.80 | 197.8 | 628 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PN2 s43 | 15.88 | 80.3 | 618 | `retreat` | 0.00 (0.00) | 0 · 0 | 0.021 |
| PT s43 | 29.24 | 205.8 | 594 | `release` | 0.00 (0.00) | 0 · 0 | 0.097 |
| PN2 s44 | 31.11 | 192.1 | 548 | `place` | 0.00 (0.00) | 49 · 5 | 1.012 |
| PT s44 | 2.58 | 0.8 | — | | | | |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `approach` 0–59 | 0.5 | 0.5 |
| `descend` 60–136 | 0.7 | 0.8 |
| `close` 137–211 | 1.1 | 1.2 |
| `lift` 212–286 | 1.2 | 1.3 |
| `carry` 287–481 | 1.5 | 1.5 |
| `place` 482–567 | 5.7 | 4.4 |
| `release` 568–612 | 18.7 | 13.2 |
| `retreat` 613–763 | 109.8 | 93.6 |

![cylinder_grasp_transport_03](cylinder_grasp_transport_03.png)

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

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `noncontact_sweep` 0–239 | 16.3 | 49.1 |

### registered init

| run | mean mm | final mm | failure onset frame | phase at onset | visible at onset (min over prev 30) | GT speed at onset mm/s · deg/s | gripper |
|---|---:|---:|---:|---|---|---|---:|
| PN2 s42 | 45.95 | 60.3 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PT s42 | 41.56 | 53.9 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s43 | 2.27 | 0.5 | — | | | | |
| PT s43 | 99.45 | 139.5 | 53 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |
| PN2 s44 | 44.78 | 57.7 | 52 | `noncontact_sweep` | 0.02 (0.02) | 0 · 0 | 0.801 |
| PT s44 | 44.57 | 57.7 | 54 | `noncontact_sweep` | 0.00 (0.00) | 0 · 0 | 0.801 |

Per-phase mean error (mm), mean over seeds:

| phase | PN2 | PT |
|---|---:|---:|
| `noncontact_sweep` 0–239 | 31.0 | 61.9 |

![box_full_occlusion_03](box_full_occlusion_03.png)

