# hide-carry vs hide-hold, reference checkpoints

Seeds [42, 43, 44, 45, 46, 47, 48, 49]. Δ = hide-carry − hide-hold (negative = better). p = exact two-sided sign-flip over 8 seeds. Metric definitions: scripts/analyze_symmetry_errors.py. Test16 not opened.

## oracle init (PRIMARY)

| metric | hide-hold | hide-carry | Δ mean | improved | p | Δ per seed |
|---|---:|---:|---:|---:|---:|---|
| surface (existing) | 1.530 | 1.612 | +0.083 | 6/8 | 0.7969 | -0.17 +1.66 -0.37 +1.13 -0.17 -0.11 -0.67 -0.64 |
| ADD-S | 1.135 | 1.045 | -0.090 | 7/8 | 0.5156 | -0.09 -0.17 -0.24 +0.74 -0.16 -0.08 -0.38 -0.35 |
| rot (existing) | 3.455 | 4.284 | +0.829 | 2/8 | 0.3906 | +0.11 +6.29 +0.13 +0.79 +0.18 +0.03 -0.40 -0.50 |
| rot sym | 1.197 | 1.211 | +0.014 | 3/8 | 0.8828 | -0.00 +0.11 +0.03 +0.74 +0.05 +0.03 -0.41 -0.43 |

| clip | ADD-S hold | ADD-S carry | Δ ADD-S | rot sym hold | rot sym carry | worse seeds (ADD-S) |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.93 | 0.93 | +0.00 | 1.43 | 1.43 | 0 |
| asymmetric_partial_occlusion_03 | 0.56 | 0.56 | +0.00 | 0.77 | 0.77 | 0 |
| asymmetric_relative_motion_03 | 0.72 | 0.72 | +0.00 | 1.07 | 1.07 | 0 |
| asymmetric_release_retreat_03 | 1.03 | 1.03 | +0.00 | 1.56 | 1.56 | 0 |
| box_full_occlusion_03 | 0.64 | 0.64 | +0.00 | 0.70 | 0.70 | 0 |
| box_grasp_transport_03 | 0.81 | 2.58 | +1.76 | 1.02 | 2.78 | 4 |
| box_partial_occlusion_03 | 0.69 | 0.69 | +0.00 | 0.72 | 0.72 | 0 |
| box_relative_motion_03 | 0.55 | 0.55 | +0.00 | 0.59 | 0.59 | 0 |
| box_release_retreat_03 | 0.82 | 1.12 | +0.30 | 1.20 | 1.82 | 6 |
| box_release_retreat_05 | 1.50 | 0.78 | -0.73 | 2.68 | 1.10 | 4 |
| cylinder_full_occlusion_03 | 0.87 | 0.87 | +0.00 | 1.11 | 1.11 | 0 |
| cylinder_grasp_transport_03 | 2.19 | 1.22 | -0.97 | 1.70 | 1.34 | 0 |
| cylinder_grasp_transport_05 | 3.59 | 1.78 | -1.81 | 1.97 | 1.75 | 0 |
| cylinder_partial_occlusion_03 | 0.81 | 0.81 | +0.00 | 0.62 | 0.62 | 0 |
| cylinder_relative_motion_03 | 1.35 | 1.35 | +0.00 | 1.03 | 1.03 | 0 |
| cylinder_release_retreat_03 | 1.09 | 1.09 | +0.00 | 0.99 | 0.99 | 0 |

## registered init

| metric | hide-hold | hide-carry | Δ mean | improved | p | Δ per seed |
|---|---:|---:|---:|---:|---:|---|
| surface (existing) | 1.536 | 1.251 | -0.285 | 6/8 | 0.0312 | -0.37 -0.32 -0.39 -0.37 +0.05 +0.12 -0.38 -0.62 |
| ADD-S | 1.152 | 0.951 | -0.202 | 7/8 | 0.0234 | -0.21 -0.23 -0.29 -0.29 -0.01 +0.07 -0.29 -0.37 |
| rot (existing) | 3.455 | 3.489 | +0.034 | 4/8 | 0.7266 | -0.02 -0.05 +0.13 -0.02 +0.41 +0.23 +0.00 -0.41 |
| rot sym | 1.179 | 1.174 | -0.005 | 4/8 | 0.9531 | -0.04 -0.09 +0.01 -0.01 +0.25 +0.23 +0.01 -0.40 |

| clip | ADD-S hold | ADD-S carry | Δ ADD-S | rot sym hold | rot sym carry | worse seeds (ADD-S) |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.94 | 0.94 | +0.00 | 1.43 | 1.43 | 0 |
| asymmetric_partial_occlusion_03 | 0.56 | 0.56 | +0.00 | 0.77 | 0.77 | 0 |
| asymmetric_relative_motion_03 | 0.72 | 0.72 | +0.00 | 1.06 | 1.06 | 0 |
| asymmetric_release_retreat_03 | 1.03 | 1.03 | +0.00 | 1.57 | 1.57 | 0 |
| box_full_occlusion_03 | 0.67 | 0.67 | +0.00 | 0.72 | 0.72 | 0 |
| box_grasp_transport_03 | 0.81 | 0.91 | +0.09 | 1.00 | 1.41 | 3 |
| box_partial_occlusion_03 | 0.69 | 0.69 | +0.00 | 0.72 | 0.72 | 0 |
| box_relative_motion_03 | 0.55 | 0.55 | +0.00 | 0.60 | 0.60 | 0 |
| box_release_retreat_03 | 0.85 | 1.19 | +0.34 | 1.25 | 2.42 | 7 |
| box_release_retreat_05 | 1.18 | 0.80 | -0.38 | 1.90 | 1.18 | 3 |
| cylinder_full_occlusion_03 | 0.81 | 0.81 | +0.00 | 1.08 | 1.08 | 0 |
| cylinder_grasp_transport_03 | 2.25 | 1.34 | -0.91 | 1.87 | 1.41 | 1 |
| cylinder_grasp_transport_05 | 4.10 | 1.75 | -2.36 | 2.26 | 1.76 | 1 |
| cylinder_partial_occlusion_03 | 0.81 | 0.81 | +0.00 | 0.62 | 0.62 | 0 |
| cylinder_relative_motion_03 | 1.35 | 1.35 | +0.00 | 1.02 | 1.02 | 0 |
| cylinder_release_retreat_03 | 1.11 | 1.10 | -0.00 | 1.00 | 1.01 | 0 |

## Primary decision (oracle)

| metric | Δ mean | p | Holm p | improvement (Δ<0, p<0.05) |
|---|---:|---:|---:|---|
| adds_mm | -0.090 | 0.5156 | 1.0000 | no |
| rot_sym_deg | +0.014 | 0.8828 | 1.0000 | no |

## Failure clips (mean > 10 mm or final > 50 mm, existing metric)

- hide-carry/oracle: box_release_retreat_03 s43 (33.8 / 57.7 mm), box_grasp_transport_03 s45 (22.8 / 196.2 mm)
