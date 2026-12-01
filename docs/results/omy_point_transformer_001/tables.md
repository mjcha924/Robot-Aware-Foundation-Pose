# Point encoder comparison: validation-16 tables (omy_point_transformer_001)

Plan hash `727e9b51281ded0f`, code `bb79b2d`. Evaluations read: 12; missing: none. Test16 not opened.

## oracle init: surface error mm (clip macro, frames 1..)

| arm | seed | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | trans mm | rot deg | ADD-S | bad frac | lost>50mm | clean/rec/spin/lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PN2 | 42 | 3.19 | 1.81 | 8.14 | 0.64 | 1.74 | 1.94 | 2.79 | 4.36 | 2.38 | 0.032 | 1/16 | 14/1/0/1 |
| PN2 | 43 | 2.89 | 2.04 | 5.33 | 0.76 | 2.19 | 3.02 | 2.39 | 5.07 | 1.60 | 0.039 | 1/16 | 12/3/0/1 |
| PN2 | 44 | 6.15 | 23.15 | 9.59 | 0.70 | 1.61 | 1.72 | 3.19 | 12.82 | 2.72 | 0.085 | 2/16 | 12/2/1/1 |
| **PN2 mean** | 3 | 4.08 | 9.00 | 7.69 | 0.70 | 1.85 | 2.23 | 2.79 | 7.42 | 2.23 | 0.052 | 4/48 | |
| PT | 42 | 1.73 | 1.88 | 1.82 | 0.73 | 1.52 | 2.47 | 1.31 | 3.93 | 1.12 | 0.024 | 0/16 | 14/2/0/0 |
| PT | 43 | 8.09 | 51.97 | 2.48 | 0.75 | 1.65 | 2.09 | 7.37 | 8.77 | 6.22 | 0.082 | 1/16 | 11/4/0/1 |
| PT | 44 | 4.32 | 24.22 | 1.77 | 0.65 | 1.60 | 1.73 | 3.37 | 8.59 | 2.21 | 0.066 | 1/16 | 14/1/0/1 |
| **PT mean** | 3 | 4.71 | 26.02 | 2.02 | 0.71 | 1.59 | 2.10 | 4.02 | 7.10 | 3.18 | 0.057 | 2/48 | |

### oracle: paired PT - PN2, same seed (mm; negative = PT better)

| group | mean ± sd | per seed |
|---|---:|---|
| all | +0.63 ± 3.95 | -1.46 / +5.19 / -1.83 |
| scenario=full_occlusion | +17.02 ± 28.50 | +0.07 / +49.93 / +1.07 |
| scenario=grasp_transport | -5.67 ± 2.55 | -6.32 / -2.85 / -7.82 |
| scenario=partial_occlusion | +0.01 ± 0.07 | +0.09 / -0.00 / -0.05 |
| scenario=relative_motion | -0.26 ± 0.26 | -0.22 / -0.54 / -0.02 |
| scenario=release_retreat | -0.13 ± 0.74 | +0.53 / -0.93 / +0.01 |
| object=asymmetric | +0.04 ± 0.01 | +0.05 / +0.04 / +0.03 |
| object=box | +5.49 ± 9.21 | +0.03 / +16.12 / +0.30 |
| object=cylinder | -3.82 ± 1.46 | -3.97 / -2.30 / -5.20 |

| seed | Δ trans mm | Δ rot deg | Δ ADD-S | Δ bad frac | clips PT better | lost>50 PN2→PT | outcome changes |
|---|---:|---:|---:|---:|---:|---|---|
| 42 | -1.48 | -0.42 | -1.25 | -0.008 | 6/16 | 1→0 | cylinder_grasp_transport_03: lost->clean; cylinder_grasp_transport_05: clean->recovered |
| 43 | +4.98 | +3.70 | +4.62 | +0.043 | 7/16 | 1→1 | box_full_occlusion_03: clean->lost; cylinder_full_occlusion_03: clean->recovered; cylinder_grasp_transport_03: lost->recovered; cylinder_relative_motion_03: recovered->clean |
| 44 | +0.19 | -4.23 | -0.51 | -0.019 | 8/16 | 2→1 | box_full_occlusion_03: spin->lost; cylinder_grasp_transport_03: lost->clean; cylinder_grasp_transport_05: recovered->clean |

#### oracle: per clip (mm; PN2 / PT per seed, Δ = PT − PN2)

| clip | s42 PN2 / PT (Δ) | s43 PN2 / PT (Δ) | s44 PN2 / PT (Δ) | mean Δ |
|---|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.9 [c] / 1.0 [c] (+0.1) | 1.0 [c] / 1.0 [c] (+0.0) | 1.0 [c] / 1.0 [c] (-0.0) | +0.06 |
| asymmetric_partial_occlusion_03 | 0.6 [c] / 0.7 [c] (+0.1) | 0.7 [c] / 0.5 [c] (-0.1) | 0.5 [c] / 0.6 [c] (+0.1) | +0.00 |
| asymmetric_relative_motion_03 | 0.8 [c] / 0.6 [c] (-0.2) | 0.7 [c] / 0.7 [c] (+0.1) | 0.7 [c] / 0.7 [c] (+0.1) | -0.02 |
| asymmetric_release_retreat_03 | 1.1 [c] / 1.2 [c] (+0.2) | 1.0 [c] / 1.2 [c] (+0.2) | 1.2 [c] / 1.1 [c] (-0.0) | +0.12 |
| box_full_occlusion_03 | 1.7 [c] / 1.8 [c] (+0.1) | 2.4 [c] / 99.1 [l] (+96.7) | 44.7 [s] / 46.5 [l] (+1.8) | +32.85 |
| box_grasp_transport_03 | 0.7 [c] / 0.8 [c] (+0.1) | 0.8 [c] / 0.8 [c] (-0.0) | 0.8 [c] / 0.8 [c] (+0.0) | +0.02 |
| box_partial_occlusion_03 | 0.6 [c] / 0.7 [c] (+0.1) | 0.8 [c] / 0.8 [c] (-0.0) | 0.8 [c] / 0.6 [c] (-0.1) | -0.00 |
| box_relative_motion_03 | 0.5 [c] / 0.5 [c] (-0.1) | 0.6 [c] / 0.6 [c] (+0.0) | 0.6 [c] / 0.6 [c] (+0.0) | -0.01 |
| box_release_retreat_03 | 0.7 [c] / 0.7 [c] (-0.0) | 0.7 [c] / 0.8 [c] (+0.0) | 0.6 [c] / 0.7 [c] (+0.1) | +0.05 |
| box_release_retreat_05 | 0.8 [c] / 0.7 [c] (-0.0) | 0.8 [c] / 0.8 [c] (+0.1) | 0.8 [c] / 0.8 [c] (+0.0) | +0.01 |
| cylinder_full_occlusion_03 | 1.9 [c] / 1.9 [c] (+0.0) | 1.7 [c] / 4.9 [r] (+3.2) | 1.6 [c] / 2.0 [c] (+0.4) | +1.19 |
| cylinder_grasp_transport_03 | 28.2 [l] / 2.5 [c] (-25.7) | 15.6 [l] / 4.8 [r] (-10.8) | 31.0 [l] / 2.5 [c] (-28.5) | -21.69 |
| cylinder_grasp_transport_05 | 2.8 [c] / 3.0 [r] (+0.3) | 3.9 [r] / 3.3 [r] (-0.6) | 5.6 [r] / 2.9 [c] (-2.8) | -1.05 |
| cylinder_partial_occlusion_03 | 0.8 [c] / 0.8 [c] (+0.1) | 0.8 [c] / 1.0 [c] (+0.1) | 0.9 [c] / 0.7 [c] (-0.1) | +0.04 |
| cylinder_relative_motion_03 | 3.9 [c] / 3.5 [c] (-0.4) | 5.3 [r] / 3.6 [c] (-1.7) | 3.6 [c] / 3.5 [c] (-0.1) | -0.75 |
| cylinder_release_retreat_03 | 5.2 [r] / 7.2 [r] (+2.0) | 9.5 [r] / 5.5 [r] (-4.0) | 4.3 [r] / 4.3 [r] (-0.0) | -0.68 |

Outcome letters: c=clean, r=recovered, s=spin, l=lost (scripts/analyze_tracking_failures.py).

## registered init: surface error mm (clip macro, frames 1..)

| arm | seed | all | scenario=full_occlusion | scenario=grasp_transport | scenario=partial_occlusion | scenario=relative_motion | scenario=release_retreat | trans mm | rot deg | ADD-S | bad frac | lost>50mm | clean/rec/spin/lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PN2 | 42 | 5.80 | 23.94 | 7.49 | 0.65 | 1.73 | 1.95 | 4.84 | 9.35 | 3.37 | 0.078 | 2/16 | 12/2/0/2 |
| PN2 | 43 | 2.91 | 1.94 | 5.49 | 0.76 | 2.16 | 2.99 | 2.41 | 5.06 | 1.60 | 0.038 | 1/16 | 12/3/0/1 |
| PN2 | 44 | 6.38 | 23.15 | 9.30 | 0.68 | 1.63 | 2.92 | 3.41 | 13.05 | 2.79 | 0.088 | 2/16 | 12/2/1/1 |
| **PN2 mean** | 3 | 5.03 | 16.34 | 7.43 | 0.69 | 1.84 | 2.62 | 3.55 | 9.15 | 2.59 | 0.068 | 5/48 | |
| PT | 42 | 6.26 | 23.12 | 8.64 | 0.73 | 1.54 | 3.15 | 3.62 | 12.63 | 2.97 | 0.090 | 2/16 | 11/3/1/1 |
| PT | 43 | 9.64 | 52.13 | 8.60 | 0.75 | 1.62 | 2.10 | 8.91 | 9.73 | 7.50 | 0.091 | 2/16 | 11/3/0/2 |
| PT | 44 | 4.38 | 24.67 | 1.82 | 0.65 | 1.57 | 1.72 | 1.43 | 12.19 | 1.37 | 0.074 | 1/16 | 13/2/1/0 |
| **PT mean** | 3 | 6.76 | 33.31 | 6.35 | 0.71 | 1.58 | 2.32 | 4.65 | 11.52 | 3.95 | 0.085 | 5/48 | |

### registered: paired PT - PN2, same seed (mm; negative = PT better)

| group | mean ± sd | per seed |
|---|---:|---|
| all | +1.73 ± 4.50 | +0.46 / +6.73 / -2.00 |
| scenario=full_occlusion | +16.96 ± 28.80 | -0.82 / +50.19 / +1.52 |
| scenario=grasp_transport | -1.07 ± 5.63 | +1.15 / +3.11 / -7.48 |
| scenario=partial_occlusion | +0.01 ± 0.06 | +0.08 / -0.00 / -0.03 |
| scenario=relative_motion | -0.27 ± 0.25 | -0.19 / -0.54 / -0.07 |
| scenario=release_retreat | -0.30 ± 1.30 | +1.20 / -0.88 / -1.20 |
| object=asymmetric | +0.04 ± 0.02 | +0.06 / +0.05 / +0.02 |
| object=box | +5.15 ± 9.58 | -0.73 / +16.20 / -0.03 |
| object=cylinder | -0.56 ± 4.12 | +1.92 / +1.71 / -5.31 |

| seed | Δ trans mm | Δ rot deg | Δ ADD-S | Δ bad frac | clips PT better | lost>50 PN2→PT | outcome changes |
|---|---:|---:|---:|---:|---:|---|---|
| 42 | -1.22 | +3.28 | -0.40 | +0.012 | 6/16 | 2→2 | box_full_occlusion_03: lost->spin; cylinder_full_occlusion_03: clean->recovered |
| 43 | +6.50 | +4.67 | +5.89 | +0.053 | 6/16 | 1→2 | box_full_occlusion_03: clean->lost; cylinder_full_occlusion_03: clean->recovered; cylinder_relative_motion_03: recovered->clean |
| 44 | -1.98 | -0.86 | -1.42 | -0.013 | 11/16 | 2→1 | cylinder_full_occlusion_03: clean->recovered; cylinder_grasp_transport_03: lost->clean; cylinder_grasp_transport_05: recovered->clean |

#### registered: per clip (mm; PN2 / PT per seed, Δ = PT − PN2)

| clip | s42 PN2 / PT (Δ) | s43 PN2 / PT (Δ) | s44 PN2 / PT (Δ) | mean Δ |
|---|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.9 [c] / 1.0 [c] (+0.2) | 1.0 [c] / 1.0 [c] (+0.1) | 1.0 [c] / 1.0 [c] (-0.0) | +0.06 |
| asymmetric_partial_occlusion_03 | 0.6 [c] / 0.7 [c] (+0.1) | 0.7 [c] / 0.5 [c] (-0.1) | 0.5 [c] / 0.6 [c] (+0.1) | +0.00 |
| asymmetric_relative_motion_03 | 0.8 [c] / 0.6 [c] (-0.2) | 0.6 [c] / 0.7 [c] (+0.1) | 0.7 [c] / 0.7 [c] (+0.1) | -0.01 |
| asymmetric_release_retreat_03 | 1.0 [c] / 1.2 [c] (+0.2) | 1.0 [c] / 1.3 [c] (+0.2) | 1.1 [c] / 1.1 [c] (-0.0) | +0.13 |
| box_full_occlusion_03 | 46.0 [l] / 41.6 [s] (-4.4) | 2.3 [c] / 99.5 [l] (+97.2) | 44.8 [s] / 44.6 [s] (-0.2) | +30.86 |
| box_grasp_transport_03 | 0.7 [c] / 0.8 [c] (+0.0) | 0.9 [c] / 0.8 [c] (-0.0) | 0.8 [c] / 0.8 [c] (+0.0) | +0.01 |
| box_partial_occlusion_03 | 0.6 [c] / 0.7 [c] (+0.1) | 0.8 [c] / 0.8 [c] (-0.0) | 0.7 [c] / 0.6 [c] (-0.1) | +0.01 |
| box_relative_motion_03 | 0.5 [c] / 0.5 [c] (-0.0) | 0.6 [c] / 0.6 [c] (+0.0) | 0.6 [c] / 0.6 [c] (-0.0) | -0.02 |
| box_release_retreat_03 | 0.7 [c] / 0.7 [c] (-0.1) | 0.7 [c] / 0.8 [c] (+0.0) | 0.6 [c] / 0.7 [c] (+0.1) | +0.01 |
| box_release_retreat_05 | 0.8 [c] / 0.7 [c] (-0.0) | 0.8 [c] / 0.8 [c] (+0.0) | 0.8 [c] / 0.8 [c] (-0.0) | -0.00 |
| cylinder_full_occlusion_03 | 1.9 [c] / 4.7 [r] (+2.7) | 1.6 [c] / 4.8 [r] (+3.2) | 1.5 [c] / 4.8 [r] (+3.3) | +3.07 |
| cylinder_grasp_transport_03 | 25.6 [l] / 29.8 [l] (+4.2) | 15.9 [l] / 29.2 [l] (+13.4) | 31.1 [l] / 2.6 [c] (-28.5) | -3.65 |
| cylinder_grasp_transport_05 | 2.8 [r] / 3.0 [r] (+0.2) | 4.2 [r] / 3.3 [r] (-1.0) | 4.3 [r] / 2.9 [c] (-1.4) | -0.72 |
| cylinder_partial_occlusion_03 | 0.8 [c] / 0.8 [c] (+0.1) | 0.8 [c] / 1.0 [c] (+0.1) | 0.8 [c] / 0.7 [c] (-0.1) | +0.03 |
| cylinder_relative_motion_03 | 3.9 [c] / 3.5 [c] (-0.4) | 5.3 [r] / 3.6 [c] (-1.7) | 3.6 [c] / 3.4 [c] (-0.2) | -0.77 |
| cylinder_release_retreat_03 | 5.3 [r] / 10.0 [r] (+4.7) | 9.4 [r] / 5.6 [r] (-3.8) | 9.1 [r] / 4.3 [r] (-4.9) | -1.32 |

Outcome letters: c=clean, r=recovered, s=spin, l=lost (scripts/analyze_tracking_failures.py).

## Cost

| arm | seed | encoder params | trainable params | peak alloc MiB (train) | train s | s/epoch | best epoch | best val mm | oracle rollout s | s/frame |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PN2 | 42 | 361,280 | 4,572,999 | 193 | 461 | 23.0 | 13 | 3.081 | 368 | 0.059 |
| PN2 | 43 | 361,280 | 4,572,999 | 193 | 462 | 23.1 | 13 | 2.991 | 369 | 0.060 |
| PN2 | 44 | 361,280 | 4,572,999 | 193 | 460 | 23.0 | 19 | 3.116 | 368 | 0.059 |
| PT | 42 | 485,888 | 4,697,607 | 211 | 496 | 24.8 | 12 | 3.169 | 373 | 0.060 |
| PT | 43 | 485,888 | 4,697,607 | 211 | 494 | 24.7 | 12 | 3.166 | 373 | 0.060 |
| PT | 44 | 485,888 | 4,697,607 | 211 | 490 | 24.5 | 16 | 3.080 | 372 | 0.060 |

### Isolated encoder benchmark (real cached samples, fresh weights; scripts/benchmark_point_encoder.py)

```json
{
 "gpu": "NVIDIA GeForce RTX 5080",
 "torch": "2.8.0+cu128",
 "cache": "/run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/data/transfer/train_cache",
 "visual_tokens": [
  4,
  400,
  512
 ],
 "points": [
  4,
  768,
  11
 ],
 "arms": {
  "pointnet2": {
   "parameters": {
    "point_encoder": 361280,
    "trainable": 4572999,
    "total": 4572999
   },
   "train_step_batch4": {
    "ms_per_step": 10.896544940769672,
    "peak_allocated_MiB": 193.8876953125,
    "peak_reserved_MiB": 224.0
   },
   "inference_batch1": {
    "ms_per_forward": 6.06513159815222,
    "peak_allocated_MiB": 97.5966796875,
    "peak_reserved_MiB": 224.0,
    "note": "robot-conditioned tokens->heads only; rendering and the frozen CNN are identical across arms"
   }
  },
  "point_transformer_local": {
   "parameters": {
    "point_encoder": 485888,
    "trainable": 4697607,
    "total": 4697607
   },
   "train_step_batch4": {
    "ms_per_step": 11.667017820291221,
    "peak_allocated_MiB": 210.09716796875,
    "peak_reserved_MiB": 234.0
   },
   "inference_batch1": {
    "ms_per_forward": 6.415781462565064,
    "peak_allocated_MiB": 99.6318359375,
    "peak_reserved_MiB": 234.0,
    "note": "robot-conditioned tokens->heads only; rendering and the frozen CNN are identical across arms"
   }
  }
 }
}
```

## Repeatability (same reference checkpoint evaluated twice)

- box_full_occlusion_03 (240 frames): bit-identical poses True, max |Δpose| 0, clip mean symmetry surface error mm, frames 1..: 1.7119 vs 1.7119
- box_release_retreat_05 (302 frames): bit-identical poses True, max |Δpose| 0, clip mean symmetry surface error mm, frames 1..: 0.7615 vs 0.7615

## Smoke / overfit diagnostics (excluded from the result tables)

```json
{
 "training/pointnet2": {
  "epochs": 2,
  "first_train_mm": 6.37158275640104,
  "final_train_mm": 5.951365426881239,
  "best_val_mm": 5.526748689590022,
  "peak_allocated_MiB": 193.3193359375,
  "epoch_seconds_mean": 0.5417275184299797
 },
 "training/point_transformer_local": {
  "epochs": 2,
  "first_train_mm": 6.374020493240096,
  "final_train_mm": 5.965632182778791,
  "best_val_mm": 5.527525543584488,
  "peak_allocated_MiB": 210.40380859375,
  "epoch_seconds_mean": 0.5806907179066911
 },
 "overfit/pointnet2": {
  "epochs": 20,
  "first_train_mm": 6.37158275640104,
  "final_train_mm": 2.1768230944871902,
  "best_val_mm": 2.2927495883777738,
  "peak_allocated_MiB": 193.3193359375,
  "epoch_seconds_mean": 0.4212982387514785
 },
 "overfit/point_transformer_local": {
  "epochs": 20,
  "first_train_mm": 6.374020493240096,
  "final_train_mm": 2.2235886463022325,
  "best_val_mm": 2.4468946357956156,
  "peak_allocated_MiB": 210.40380859375,
  "epoch_seconds_mean": 0.4329568569548428
 }
}
```

Clip counts: all 16, scenario=full_occlusion 2, scenario=grasp_transport 4, scenario=partial_occlusion 3, scenario=relative_motion 3, scenario=release_retreat 4, object=asymmetric 4, object=box 6, object=cylinder 6
