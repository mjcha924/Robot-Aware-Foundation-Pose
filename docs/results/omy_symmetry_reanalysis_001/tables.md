# Symmetry-aware re-scoring of val16 rollouts

Definitions: see `scripts/analyze_symmetry_errors.py` docstring. Clip mean over frames 1.., macro over clips, mean over seeds. Test16 not opened.

## Reference by clip: hide-hold, oracle

| clip | surface mm | ADD-S mm | rot ° | rot sym ° | cyl tilt ° | cyl twist ° |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.97 | 0.93 | 1.4 | 1.4 |  | |
| asymmetric_partial_occlusion_03 | 0.58 | 0.57 | 0.8 | 0.8 |  | |
| asymmetric_relative_motion_03 | 0.70 | 0.68 | 1.0 | 1.0 |  | |
| asymmetric_release_retreat_03 | 1.08 | 1.03 | 1.5 | 1.5 |  | |
| box_full_occlusion_03 | 0.79 | 0.69 | 0.7 | 0.7 |  | |
| box_grasp_transport_03 | 0.88 | 0.80 | 1.0 | 1.0 |  | |
| box_partial_occlusion_03 | 0.72 | 0.70 | 0.7 | 0.7 |  | |
| box_relative_motion_03 | 0.54 | 0.54 | 0.6 | 0.6 |  | |
| box_release_retreat_03 | 0.90 | 0.78 | 1.1 | 1.1 |  | |
| box_release_retreat_05 | 0.78 | 0.74 | 0.9 | 0.9 |  | |
| cylinder_full_occlusion_03 | 1.12 | 0.87 | 2.1 | 1.1 | 1.1 | 1.4 |
| cylinder_grasp_transport_03 | 3.83 | 2.30 | 4.1 | 1.9 | 1.9 | 3.3 |
| cylinder_grasp_transport_05 | 4.90 | 3.71 | 4.7 | 2.0 | 2.0 | 3.9 |
| cylinder_partial_occlusion_03 | 0.80 | 0.77 | 3.5 | 0.6 | 0.6 | 3.4 |
| cylinder_relative_motion_03 | 4.02 | 1.44 | 29.5 | 1.0 | 1.0 | 29.5 |
| cylinder_release_retreat_03 | 1.26 | 1.06 | 5.2 | 1.0 | 1.0 | 5.0 |

| subset | surface mm | ADD-S mm | rot ° | rot sym ° |
|---|---:|---:|---:|---:|
| all 16 | 1.49 | 1.10 | 3.68 | 1.08 |
| cylinder 6 | 2.65 | 1.69 | 8.19 | 1.26 |
| box 6 | 0.77 | 0.71 | 0.85 | 0.85 |
| asymmetric 4 | 0.83 | 0.80 | 1.17 | 1.17 |
| non-cylinder 10 | 0.79 | 0.75 | 0.97 | 0.97 |

## Reference by clip: hide-hold, registered

| clip | surface mm | ADD-S mm | rot ° | rot sym ° | cyl tilt ° | cyl twist ° |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.97 | 0.93 | 1.4 | 1.4 |  | |
| asymmetric_partial_occlusion_03 | 0.58 | 0.57 | 0.8 | 0.8 |  | |
| asymmetric_relative_motion_03 | 0.69 | 0.67 | 1.0 | 1.0 |  | |
| asymmetric_release_retreat_03 | 1.07 | 1.02 | 1.5 | 1.5 |  | |
| box_full_occlusion_03 | 0.77 | 0.69 | 0.7 | 0.7 |  | |
| box_grasp_transport_03 | 0.91 | 0.82 | 1.1 | 1.1 |  | |
| box_partial_occlusion_03 | 0.71 | 0.69 | 0.7 | 0.7 |  | |
| box_relative_motion_03 | 0.56 | 0.55 | 0.6 | 0.6 |  | |
| box_release_retreat_03 | 1.01 | 0.84 | 1.2 | 1.2 |  | |
| box_release_retreat_05 | 0.82 | 0.76 | 1.0 | 1.0 |  | |
| cylinder_full_occlusion_03 | 1.01 | 0.81 | 2.0 | 1.1 | 1.1 | 1.4 |
| cylinder_grasp_transport_03 | 3.85 | 2.23 | 4.2 | 1.7 | 1.7 | 3.6 |
| cylinder_grasp_transport_05 | 6.18 | 4.82 | 5.1 | 2.3 | 2.3 | 3.9 |
| cylinder_partial_occlusion_03 | 0.81 | 0.77 | 3.5 | 0.6 | 0.6 | 3.4 |
| cylinder_relative_motion_03 | 4.02 | 1.43 | 29.5 | 1.0 | 1.0 | 29.4 |
| cylinder_release_retreat_03 | 1.30 | 1.08 | 5.4 | 1.0 | 1.0 | 5.2 |

| subset | surface mm | ADD-S mm | rot ° | rot sym ° |
|---|---:|---:|---:|---:|
| all 16 | 1.58 | 1.17 | 3.73 | 1.10 |
| cylinder 6 | 2.86 | 1.86 | 8.28 | 1.27 |
| box 6 | 0.80 | 0.73 | 0.89 | 0.89 |
| asymmetric 4 | 0.83 | 0.80 | 1.16 | 1.16 |
| non-cylinder 10 | 0.81 | 0.75 | 1.00 | 1.00 |

## Reference by clip: static, oracle

| clip | surface mm | ADD-S mm | rot ° | rot sym ° | cyl tilt ° | cyl twist ° |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.97 | 0.93 | 1.4 | 1.4 |  | |
| asymmetric_partial_occlusion_03 | 0.58 | 0.57 | 0.8 | 0.8 |  | |
| asymmetric_relative_motion_03 | 0.70 | 0.68 | 1.0 | 1.0 |  | |
| asymmetric_release_retreat_03 | 1.07 | 1.02 | 1.5 | 1.5 |  | |
| box_full_occlusion_03 | 23.33 | 2.79 | 67.4 | 3.4 |  | |
| box_grasp_transport_03 | 0.77 | 0.75 | 0.9 | 0.9 |  | |
| box_partial_occlusion_03 | 0.72 | 0.70 | 0.7 | 0.7 |  | |
| box_relative_motion_03 | 0.54 | 0.54 | 0.6 | 0.6 |  | |
| box_release_retreat_03 | 0.68 | 0.66 | 0.8 | 0.8 |  | |
| box_release_retreat_05 | 0.76 | 0.72 | 0.9 | 0.9 |  | |
| cylinder_full_occlusion_03 | 1.69 | 1.16 | 3.3 | 1.6 | 1.6 | 2.6 |
| cylinder_grasp_transport_03 | 19.25 | 13.68 | 8.8 | 2.7 | 2.7 | 7.7 |
| cylinder_grasp_transport_05 | 3.73 | 2.29 | 5.0 | 1.6 | 1.6 | 4.5 |
| cylinder_partial_occlusion_03 | 0.80 | 0.77 | 3.5 | 0.6 | 0.6 | 3.4 |
| cylinder_relative_motion_03 | 4.02 | 1.44 | 29.5 | 1.0 | 1.0 | 29.5 |
| cylinder_release_retreat_03 | 5.70 | 2.90 | 9.1 | 1.4 | 1.4 | 8.8 |

| subset | surface mm | ADD-S mm | rot ° | rot sym ° |
|---|---:|---:|---:|---:|
| all 16 | 4.08 | 1.98 | 8.45 | 1.30 |
| cylinder 6 | 5.87 | 3.71 | 9.88 | 1.47 |
| box 6 | 4.47 | 1.03 | 11.89 | 1.22 |
| asymmetric 4 | 0.83 | 0.80 | 1.16 | 1.16 |
| non-cylinder 10 | 3.01 | 0.94 | 7.60 | 1.19 |

## Reference by clip: static, registered

| clip | surface mm | ADD-S mm | rot ° | rot sym ° | cyl tilt ° | cyl twist ° |
|---|---:|---:|---:|---:|---:|---:|
| asymmetric_grasp_transport_03 | 0.98 | 0.93 | 1.4 | 1.4 |  | |
| asymmetric_partial_occlusion_03 | 0.58 | 0.57 | 0.8 | 0.8 |  | |
| asymmetric_relative_motion_03 | 0.69 | 0.67 | 1.0 | 1.0 |  | |
| asymmetric_release_retreat_03 | 1.06 | 1.01 | 1.5 | 1.5 |  | |
| box_full_occlusion_03 | 65.41 | 42.88 | 70.4 | 33.9 |  | |
| box_grasp_transport_03 | 0.78 | 0.75 | 0.9 | 0.9 |  | |
| box_partial_occlusion_03 | 0.71 | 0.69 | 0.7 | 0.7 |  | |
| box_relative_motion_03 | 0.56 | 0.55 | 0.6 | 0.6 |  | |
| box_release_retreat_03 | 0.69 | 0.66 | 0.8 | 0.8 |  | |
| box_release_retreat_05 | 0.76 | 0.73 | 0.9 | 0.9 |  | |
| cylinder_full_occlusion_03 | 1.64 | 1.14 | 3.3 | 1.5 | 1.5 | 2.6 |
| cylinder_grasp_transport_03 | 18.74 | 13.05 | 9.6 | 2.7 | 2.7 | 8.3 |
| cylinder_grasp_transport_05 | 3.42 | 2.19 | 5.0 | 1.6 | 1.6 | 4.4 |
| cylinder_partial_occlusion_03 | 0.81 | 0.77 | 3.5 | 0.6 | 0.6 | 3.4 |
| cylinder_relative_motion_03 | 4.02 | 1.43 | 29.5 | 1.0 | 1.0 | 29.4 |
| cylinder_release_retreat_03 | 6.91 | 3.29 | 10.4 | 1.4 | 1.4 | 10.2 |

| subset | surface mm | ADD-S mm | rot ° | rot sym ° |
|---|---:|---:|---:|---:|
| all 16 | 6.74 | 4.46 | 8.77 | 3.21 |
| cylinder 6 | 5.92 | 3.64 | 10.20 | 1.46 |
| box 6 | 11.48 | 7.71 | 12.41 | 6.33 |
| asymmetric 4 | 0.83 | 0.80 | 1.16 | 1.16 |
| non-cylinder 10 | 7.22 | 4.95 | 7.91 | 4.26 |

## Screening re-scored: hide-hold, oracle (PRIMARY)

Δ = arm − reference per seed. Rule unchanged: all seeds same sign and |mean| ≥ 0.1 mm / 0.3°.

| root | arm | Δ surface (existing) | Δ ADD-S [per seed] | Δ rot (existing) | Δ rot sym [per seed] | verdict existing (surf/rot) | verdict sym (ADD-S/rot sym) |
|---|---|---:|---|---:|---|---|---|
| omy_fusion_ablation_001 | film | -0.07 | -0.03 [+0.09 -0.17 -0.09 +0.06] | -0.44 | +0.07 [+0.18 +0.03 +0.06 -0.01] | - / PROMISING | - / - |
| omy_fusion_ablation_001 | concat | -0.17 | -0.09 [-0.03 -0.12 -0.19 -0.02] | -0.51 | -0.03 [-0.02 -0.03 +0.01 -0.08] | PROMISING / PROMISING | - / - |
| omy_fusion_ablation_001 | joint | +0.86 | +0.12 [+0.05 +0.28 +0.05 +0.09] | +5.14 | +0.78 [+0.07 +3.03 +0.10 -0.09] | HARMFUL / HARMFUL | HARMFUL / - |
| omy_fusion_ablation_001 | bicross | -0.03 | +0.02 [+0.13 -0.15 +0.08 +0.03] | -0.51 | +0.01 [+0.16 +0.03 +0.01 -0.18] | - / PROMISING | - / - |
| omy_fusion_ablation_001 | late | +0.79 | -0.02 [+0.06 -0.20 +0.04 +0.03] | +10.51 | +0.12 [+0.15 +0.06 +0.17 +0.10] | HARMFUL / HARMFUL | - / - |
| omy_fusion_ablation_001 | freeze-heads | +0.22 | +0.12 [+0.14 -0.06 +0.23 +0.15] | +0.74 | +0.26 [+0.20 +0.06 +0.49 +0.31] | - / - | - / - |
| omy_fusion_ablation_001 | branch-dropout | +0.16 | +0.14 [+0.22 +0.04 +0.12 +0.18] | +0.29 | +0.12 [+0.26 +0.01 +0.12 +0.11] | - / - | HARMFUL / - |
| omy_fusion_ablation_001 | aux-proximity | +0.20 | +0.19 [+0.23 +0.23 +0.15 +0.13] | +0.49 | +0.18 [+0.25 +0.09 +0.19 +0.19] | HARMFUL / - | HARMFUL / - |
| omy_fusion_ablation_001 | rotation-loss | +0.01 | +0.04 [+0.13 -0.05 -0.00 +0.07] | -0.58 | +0.09 [+0.08 -0.02 +0.27 +0.04] | - / - | - / - |
| omy_robot_repr_001 | cad-only | +1.26 | +0.30 [+0.53 +0.11 +0.32 +0.23] | +11.87 | +0.17 [+0.17 +0.12 +0.20 +0.18] | HARMFUL / HARMFUL | HARMFUL / - |
| omy_robot_repr_001 | robot-only | -0.03 | +0.00 [+0.10 -0.03 -0.07 +0.01] | -0.18 | +0.01 [+0.19 -0.05 +0.02 -0.11] | - / - | - / - |
| omy_robot_repr_001 | link-tokens | +0.59 | +0.28 [+0.01 +0.80 +0.30 +0.01] | +0.86 | +0.77 [+0.14 +2.92 +0.06 -0.04] | - / HARMFUL | HARMFUL / - |
| omy_robot_repr_001 | pointnet-global | +0.07 | +0.11 [+0.14 -0.03 +0.12 +0.21] | -0.23 | -0.08 [-0.07 -0.15 +0.02 -0.12] | - / - | - / - |

## Screening re-scored: hide-hold, registered

Δ = arm − reference per seed. Rule unchanged: all seeds same sign and |mean| ≥ 0.1 mm / 0.3°.

| root | arm | Δ surface (existing) | Δ ADD-S [per seed] | Δ rot (existing) | Δ rot sym [per seed] | verdict existing (surf/rot) | verdict sym (ADD-S/rot sym) |
|---|---|---:|---|---:|---|---|---|
| omy_fusion_ablation_001 | film | -0.13 | -0.09 [-0.11 -0.10 -0.12 -0.04] | -0.43 | +0.11 [+0.29 -0.01 +0.06 +0.08] | PROMISING / PROMISING | - / - |
| omy_fusion_ablation_001 | concat | -0.10 | -0.03 [-0.05 +0.11 -0.03 -0.16] | -0.56 | -0.03 [+0.06 -0.19 -0.13 +0.15] | - / - | - / - |
| omy_fusion_ablation_001 | joint | +0.28 | -0.04 [+0.03 -0.11 -0.04 -0.04] | +4.23 | -0.02 [+0.03 -0.11 +0.01 +0.00] | - / - | - / - |
| omy_fusion_ablation_001 | bicross | -0.07 | -0.01 [+0.05 -0.04 -0.00 -0.06] | -0.51 | +0.01 [+0.12 +0.02 -0.08 -0.04] | - / PROMISING | - / - |
| omy_fusion_ablation_001 | late | +0.76 | -0.01 [-0.03 +0.02 +0.01 -0.04] | +9.84 | +0.13 [+0.21 +0.01 +0.16 +0.14] | HARMFUL / HARMFUL | - / - |
| omy_fusion_ablation_001 | freeze-heads | +0.21 | +0.07 [+0.08 -0.07 +0.03 +0.24] | +0.95 | +0.43 [+0.30 +0.02 +0.25 +1.17] | - / - | - / HARMFUL |
| omy_fusion_ablation_001 | branch-dropout | -0.07 | -0.03 [+0.09 -0.01 -0.08 -0.13] | +0.20 | +0.06 [+0.06 -0.00 -0.02 +0.21] | - / - | - / - |
| omy_fusion_ablation_001 | aux-proximity | +0.08 | +0.08 [+0.17 +0.25 -0.02 -0.08] | +0.50 | +0.14 [+0.20 +0.08 +0.02 +0.28] | - / - | - / - |
| omy_fusion_ablation_001 | rotation-loss | +0.01 | +0.05 [+0.05 +0.06 +0.11 -0.02] | -0.67 | +0.04 [+0.07 -0.05 +0.01 +0.13] | - / - | - / - |
| omy_robot_repr_001 | cad-only | +1.00 | +0.20 [+0.35 +0.27 +0.14 +0.03] | +10.02 | +0.17 [+0.29 -0.02 +0.32 +0.12] | HARMFUL / HARMFUL | HARMFUL / - |
| omy_robot_repr_001 | robot-only | -0.02 | +0.01 [+0.12 +0.05 +0.04 -0.16] | -0.22 | -0.01 [+0.14 -0.13 -0.09 +0.05] | - / - | - / - |
| omy_robot_repr_001 | link-tokens | +0.04 | +0.06 [+0.05 +0.09 +0.13 -0.03] | -0.01 | +0.02 [+0.16 -0.03 -0.06 -0.00] | - / - | - / - |
| omy_robot_repr_001 | pointnet-global | -0.10 | -0.03 [-0.16 +0.02 -0.02 +0.04] | -0.29 | -0.11 [-0.08 -0.20 -0.07 -0.08] | - / - | - / - |

## Stage-2 arms, 8 seeds (hide-hold, oracle)

| arm | metric | Δ mean | improved | sign-flip p |
|---|---|---:|---:|---:|
| concat | surface (existing) | +0.581 | 5/8 | 0.8438 |
| concat | ADD-S | +0.418 | 5/8 | 0.8125 |
| concat | rot (existing) | +0.099 | 6/8 | 0.8594 |
| concat | rot sym | +0.262 | 5/8 | 0.8438 |
| film | surface (existing) | -0.116 | 4/8 | 0.2734 |
| film | ADD-S | -0.070 | 4/8 | 0.2969 |
| film | rot (existing) | -0.242 | 6/8 | 0.2422 |
| film | rot sym | -0.085 | 4/8 | 0.4609 |
| bicross | surface (existing) | +0.045 | 3/8 | 0.7031 |
| bicross | ADD-S | +0.064 | 3/8 | 0.3906 |
| bicross | rot (existing) | -0.037 | 6/8 | 0.9375 |
| bicross | rot sym | -0.095 | 4/8 | 0.4453 |

