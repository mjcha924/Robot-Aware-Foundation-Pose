# 최종 평가 결과: test2 (첫 사용, 유일한 사용) + validation16 확인

계획: `docs/OMY_FINAL_EVAL_PLAN.md` (adfff88, 결과를 보기 전에 커밋). 분석: `scripts/analyze_final.py`.

누락된 평가: 0.

## test2 (oracle) — 전체 표

| 리파이너 | 정책 | 표면 mm (seed 평균) | seed별 | 회전 deg | ADD-S mm | 실패 clip (seed별) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat |
|---|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| FoundationPose | static | **11.88** | 11.88 | 16.91 | 8.12 | 6 | 48.21 | 2.33 | 1.91 | 2.40 | 4.56 |
| FoundationPose | imm-bias-sf-own | **2.27** | 2.27 | 3.43 | 1.85 | 0 | 2.48 | 1.97 | 1.41 | 3.09 | 2.39 |
| C′ | static | **12.19** | 6.98/22.49/7.09 | 6.77 | 9.98 | 3/5/4 | 48.74 | 1.51 | 0.70 | 8.24 | 1.74 |
| C′ | imm-bias-sf-own | **1.57** | 1.57/1.62/1.53 | 2.24 | 1.25 | 0/0/0 | 2.54 | 1.38 | 0.56 | 1.78 | 1.59 |
| C′ | imm-bias-sf-shared | **1.49** | 1.50/1.53/1.43 | 2.25 | 1.22 | 0/0/0 | 2.03 | 1.39 | 0.57 | 1.90 | 1.54 |
| E | static | **1.65** | 1.63/1.72/1.61 | 2.04 | 1.25 | 0/0/0 | 3.20 | 1.24 | 0.81 | 1.48 | 1.54 |
| E | imm-bias-sf-own | **1.09** | 1.03/1.11/1.12 | 1.75 | 0.95 | 0/0/0 | 0.92 | 1.15 | 0.64 | 1.57 | 1.16 |
| E | imm-bias-sf-shared | **1.16** | 1.17/1.19/1.14 | 1.80 | 1.01 | 0/0/0 | 1.13 | 1.16 | 0.64 | 1.57 | 1.33 |
| E-cad | static | **2.82** | 2.03/1.89/4.53 | 6.27 | 1.89 | 1/0/2 | 8.59 | 1.19 | 0.86 | 1.37 | 2.08 |
| E-cad | imm-bias-sf-own | **1.16** | 1.15/1.13/1.19 | 2.57 | 0.94 | 0/0/0 | 1.15 | 1.10 | 0.69 | 1.58 | 1.26 |
| E-cad | imm-bias-sf-shared | **1.22** | 1.24/1.22/1.20 | 2.28 | 1.02 | 0/0/0 | 1.26 | 1.12 | 0.66 | 1.69 | 1.35 |

## test2 (registered) — 전체 표

| 리파이너 | 정책 | 표면 mm (seed 평균) | seed별 | 회전 deg | ADD-S mm | 실패 clip (seed별) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat |
|---|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| FoundationPose | static | **14.23** | 14.23 | 17.15 | 10.07 | 6 | 59.90 | 2.33 | 1.91 | 2.40 | 4.59 |
| FoundationPose | imm-bias-sf-own | **2.47** | 2.47 | 3.27 | 2.03 | 0 | 2.84 | 2.10 | 1.61 | 3.16 | 2.64 |
| C′ | static | **18.91** | 7.28/40.36/9.11 | 8.96 | 16.00 | 3/5/6 | 82.36 | 1.51 | 0.70 | 8.25 | 1.74 |
| C′ | imm-bias-sf-own | **1.61** | 1.58/1.63/1.62 | 2.27 | 1.28 | 0/0/0 | 2.37 | 1.40 | 0.59 | 2.01 | 1.70 |
| E | static | **1.63** | 1.61/1.67/1.60 | 2.02 | 1.24 | 0/0/0 | 3.16 | 1.24 | 0.81 | 1.48 | 1.45 |
| E | imm-bias-sf-own | **1.11** | 1.07/1.14/1.12 | 1.80 | 0.98 | 0/0/0 | 0.97 | 1.15 | 0.66 | 1.49 | 1.27 |
| E-cad | static | **2.80** | 2.02/1.87/4.50 | 6.27 | 1.88 | 1/0/1 | 8.52 | 1.19 | 0.83 | 1.37 | 2.07 |
| E-cad | imm-bias-sf-own | **1.18** | 1.17/1.16/1.22 | 2.57 | 0.97 | 0/0/0 | 1.19 | 1.11 | 0.68 | 1.54 | 1.38 |

## val16 (oracle) — 전체 표

| 리파이너 | 정책 | 표면 mm (seed 평균) | seed별 | 회전 deg | ADD-S mm | 실패 clip (seed별) | full_occlusion | grasp_transport | partial_occlusion | relative_motion | release_retreat |
|---|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| C′ | static | **5.11** | 5.74/3.29/6.31 | 12.04 | 2.46 | 2/1/2 | 20.93 | 6.38 | 0.72 | 1.64 | 1.84 |
| C′ | imm-bias-sf-own | **1.19** | 1.17/1.21/1.20 | 3.43 | 0.92 | 0/0/0 | 0.62 | 1.74 | 0.57 | 1.57 | 1.11 |
| E | static | **1.85** | 2.04/1.72/1.81 | 5.15 | 1.19 | 0/0/0 | 2.02 | 2.82 | 0.79 | 1.56 | 1.83 |
| E | imm-bias-sf-own | **2.60** | 1.20/1.09/5.52 | 3.72 | 2.05 | 0/0/1 | 11.94 | 1.66 | 0.66 | 1.50 | 1.16 |
| E-cad | static | **3.34** | 3.33/3.85/2.84 | 20.85 | 1.30 | 2/3/1 | 4.56 | 2.72 | 1.18 | 4.80 | 3.87 |
| E-cad | imm-bias-sf-own | **2.38** | 2.60/1.99/2.54 | 16.79 | 0.94 | 2/1/2 | 0.90 | 2.00 | 0.87 | 4.82 | 2.79 |

## test2 (oracle) — 미리 정한 비교 (차이 = 앞 − 뒤, 음수면 앞이 더 좋음)

| 비교 | 지표 | 평균 차이 | 95% CI | seed 쌍 부호 (−/전체) | 판정 |
|---|---|---:|---|---|---|
| Q1 FP+filter − FP static | mm | -9.61 | [-20.03, -1.87] | 1/1 | 개선 확인 |
| Q1 FP+filter − FP static | deg | -13.48 | [-24.63, -4.47] | 1/1 | 개선 확인 |
| Q2 E+filter − FP+filter | mm | -1.18 | [-1.55, -0.87] | 3/3 | 개선 확인 |
| Q2 E+filter − FP+filter | deg | -1.68 | [-2.52, -0.96] | 3/3 | 개선 확인 |
| Q3 E − E-cad (static) | mm | -1.16 | [-3.27, +0.03] | 3/3 | 차이를 확인하지 못함 |
| Q3 E − E-cad (static) | deg | -4.23 | [-8.89, -0.45] | 3/3 | 개선 확인 |
| Q3 E − E-cad (filter) | mm | -0.07 | [-0.18, +0.03] | 3/3 | 차이를 확인하지 못함 |
| Q3 E − E-cad (filter) | deg | -0.82 | [-1.73, -0.12] | 3/3 | 개선 확인 |
| Q4 E − C′ (filter) | mm | -0.48 | [-0.87, -0.20] | 3/3 | 개선 확인 |
| Q4 E − C′ (filter) | deg | -0.49 | [-0.80, -0.23] | 3/3 | 개선 확인 |
| Q4 E − C′ (static) | mm | -10.53 | [-21.46, -2.44] | 3/3 | 개선 확인 |
| Q4 E − C′ (static) | deg | -4.73 | [-9.15, -1.28] | 3/3 | 개선 확인 |

## test2 (registered) — 미리 정한 비교 (차이 = 앞 − 뒤, 음수면 앞이 더 좋음)

| 비교 | 지표 | 평균 차이 | 95% CI | seed 쌍 부호 (−/전체) | 판정 |
|---|---|---:|---|---|---|
| Q1 FP+filter − FP static | mm | -11.76 | [-26.33, -1.69] | 1/1 | 개선 확인 |
| Q1 FP+filter − FP static | deg | -13.89 | [-25.27, -4.79] | 1/1 | 개선 확인 |
| Q2 E+filter − FP+filter | mm | -1.36 | [-1.78, -1.02] | 3/3 | 개선 확인 |
| Q2 E+filter − FP+filter | deg | -1.46 | [-2.19, -0.85] | 3/3 | 개선 확인 |
| Q3 E − E-cad (static) | mm | -1.17 | [-3.25, +0.03] | 3/3 | 차이를 확인하지 못함 |
| Q3 E − E-cad (static) | deg | -4.25 | [-9.02, -0.38] | 3/3 | 개선 확인 |
| Q3 E − E-cad (filter) | mm | -0.07 | [-0.17, +0.02] | 3/3 | 차이를 확인하지 못함 |
| Q3 E − E-cad (filter) | deg | -0.76 | [-1.63, -0.10] | 3/3 | 개선 확인 |
| Q4 E − C′ (filter) | mm | -0.50 | [-0.83, -0.25] | 3/3 | 개선 확인 |
| Q4 E − C′ (filter) | deg | -0.46 | [-0.77, -0.21] | 3/3 | 개선 확인 |
| Q4 E − C′ (static) | mm | -17.29 | [-39.95, -3.24] | 3/3 | 개선 확인 |
| Q4 E − C′ (static) | deg | -6.93 | [-13.95, -1.50] | 3/3 | 개선 확인 |

## test2 (oracle) — 장면별·로봇별 (서술만, 판정 없음; 표면 mm / 회전 deg)

| 묶음 | n | FoundationPose static | FoundationPose filter | C′ static | C′ filter | E-cad static | E-cad filter | E static | E filter |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| partial_occlusion | 6 | 1.9 / 3.6 | 1.4 / 3.0 | 0.7 / 1.0 | 0.6 / 0.8 | 0.9 / 2.3 | 0.7 / 1.6 | 0.8 / 1.3 | 0.6 / 1.0 |
| relative_motion | 6 | 2.4 / 3.0 | 3.1 / 3.6 | 8.2 / 3.6 | 1.8 / 2.7 | 1.4 / 2.8 | 1.6 / 2.7 | 1.5 / 2.4 | 1.6 / 2.3 |
| release_retreat | 6 | 4.6 / 20.4 | 2.4 / 3.9 | 1.7 / 3.0 | 1.6 / 2.4 | 2.1 / 9.7 | 1.3 / 3.5 | 1.5 / 2.2 | 1.2 / 1.8 |
| full_occlusion | 6 | 48.2 / 54.8 | 2.5 / 4.4 | 48.7 / 23.8 | 2.5 / 3.0 | 8.6 / 14.7 | 1.2 / 3.3 | 3.2 / 2.1 | 0.9 / 1.6 |
| grasp_transport | 6 | 2.3 / 2.7 | 2.0 / 2.3 | 1.5 / 2.4 | 1.4 / 2.3 | 1.2 / 1.9 | 1.1 / 1.7 | 1.2 / 2.2 | 1.2 / 2.0 |
|   relative_motion_regrasp | 1 | 2.4 / 2.8 | 3.2 / 3.7 | 1.6 / 2.1 | 1.7 / 1.9 | 1.3 / 1.8 | 1.2 / 1.9 | 1.2 / 1.5 | 1.2 / 1.5 |
|   relative_motion_slip | 1 | 3.4 / 2.3 | 3.0 / 2.1 | 2.4 / 2.0 | 2.2 / 1.6 | 2.1 / 1.9 | 2.1 / 1.3 | 2.1 / 1.9 | 1.9 / 1.5 |
|   relative_motion_twist | 2 | 2.2 / 1.2 | 2.6 / 2.2 | 21.4 / 4.0 | 1.9 / 1.7 | 1.2 / 1.1 | 1.5 / 1.4 | 1.6 / 1.5 | 1.7 / 1.4 |
|   relative_motion_push | 2 | 2.1 / 5.3 | 3.6 / 5.8 | 1.4 / 4.8 | 1.4 / 4.6 | 1.3 / 5.3 | 1.5 / 5.0 | 1.2 / 3.9 | 1.4 / 3.9 |
| robot=omy | 20 | 14.8 / 18.6 | 2.3 / 4.0 | 7.8 / 7.1 | 1.5 / 2.4 | 2.0 / 6.7 | 1.2 / 3.0 | 1.7 / 2.2 | 1.1 / 1.9 |
| robot=franka | 10 | 6.1 / 13.5 | 2.2 / 2.2 | 20.9 / 6.1 | 1.6 / 2.0 | 4.4 / 5.3 | 1.0 / 1.8 | 1.6 / 1.7 | 1.0 / 1.4 |

## test2 (oracle) — clip별 표면 mm (seed 평균)

| clip | 장면 | FoundationPose S | FoundationPose F | C′ S | C′ F | E-cad S | E-cad F | E S | E F |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| omy_asymmetric_partial_occlusion_00_pause_reverse_workbench_view_baseline | partial_occlusion | 1.6 | 1.2 | 0.5 | 0.4 | 0.5 | 0.4 | 0.7 | 0.6 |
| omy_asymmetric_relative_motion_regrasp_00_compact_desk_view_baseline | relative_motion_regrasp | 2.4 | 3.2 | 1.6 | 1.7 | 1.3 | 1.2 | 1.2 | 1.2 |
| omy_asymmetric_release_retreat_00_compact_workbench_view_baseline | release_retreat | 3.8 | 2.7 | 2.3 | 2.1 | 1.9 | 1.7 | 1.8 | 1.5 |
| omy_asymmetric_release_retreat_01_pause_reverse_desk_view_oblique_mid | release_retreat | 2.0 | 1.9 | 1.8 | 1.6 | 1.3 | 1.2 | 1.5 | 1.3 |
| omy_box_full_occlusion_short_00_compact_shelf_backdrop_view_overhead | full_occlusion_short | 105.5 | 1.2 | 23.9 | 1.4 | 1.3 | 0.9 | 1.4 | 0.9 |
| omy_box_grasp_transport_00_compact_desk_view_baseline | grasp_transport | 3.1 | 2.3 | 1.7 | 1.2 | 1.2 | 1.0 | 1.3 | 1.1 |
| omy_box_partial_occlusion_00_wide_arc_shelf_backdrop_view_baseline | partial_occlusion | 2.1 | 1.2 | 0.7 | 0.6 | 0.7 | 0.7 | 0.8 | 0.6 |
| omy_box_relative_motion_slip_00_compact_workbench_view_baseline | relative_motion_slip | 3.4 | 3.0 | 2.4 | 2.2 | 2.1 | 2.1 | 2.1 | 1.9 |
| omy_box_relative_motion_twist_00_pause_reverse_workbench_view_baseline | relative_motion_twist | 2.0 | 2.4 | 41.5 | 2.5 | 1.5 | 2.2 | 2.2 | 2.4 |
| omy_box_release_retreat_00_wide_arc_desk_view_baseline | release_retreat | 1.5 | 1.5 | 0.6 | 0.6 | 0.6 | 0.6 | 0.7 | 0.7 |
| omy_cylinder_full_occlusion_long_00_compact_workbench_view_overhead | full_occlusion_long | 99.5 | 1.9 | 8.3 | 2.2 | 5.7 | 1.6 | 2.1 | 1.0 |
| omy_cylinder_full_occlusion_short_00_wide_arc_desk_view_overhead | full_occlusion_short | 1.6 | 1.2 | 0.7 | 0.6 | 0.5 | 0.4 | 0.7 | 0.5 |
| omy_cylinder_grasp_transport_00_wide_arc_workbench_view_baseline | grasp_transport | 1.9 | 1.8 | 1.1 | 1.1 | 1.0 | 0.9 | 1.1 | 1.0 |
| omy_cylinder_grasp_transport_01_pause_reverse_desk_view_oblique_right | grasp_transport | 1.3 | 1.1 | 1.6 | 1.6 | 1.6 | 1.6 | 1.5 | 1.5 |
| omy_cylinder_partial_occlusion_00_compact_desk_view_baseline | partial_occlusion | 2.8 | 2.4 | 0.6 | 0.5 | 1.6 | 1.2 | 0.9 | 0.6 |
| omy_cylinder_relative_motion_push_00_compact_desk_view_baseline | relative_motion_push | 2.2 | 4.9 | 1.2 | 1.4 | 1.4 | 1.9 | 1.1 | 1.6 |
| omy_cylinder_release_retreat_00_compact_shelf_backdrop_view_baseline | release_retreat | 14.8 | 3.6 | 3.6 | 3.2 | 7.1 | 2.6 | 3.5 | 1.6 |
| omy_asymmetric_grasp_transport_00_compact_shelf_backdrop_view_baseline | grasp_transport | 2.6 | 2.1 | 1.7 | 1.6 | 1.4 | 1.2 | 1.3 | 1.1 |
| omy_asymmetric_partial_occlusion_01_compact_desk_view_baseline | partial_occlusion | 1.4 | 1.1 | 0.5 | 0.4 | 0.6 | 0.5 | 0.7 | 0.5 |
| omy_box_full_occlusion_long_00_wide_arc_desk_view_overhead | full_occlusion_long | 39.5 | 5.8 | 60.2 | 4.0 | 7.0 | 1.3 | 6.9 | 1.1 |
| franka_panda_asymmetric_grasp_transport_01_compact_workbench_view_baseline | grasp_transport | 3.1 | 2.7 | 2.3 | 2.2 | 1.4 | 1.3 | 1.7 | 1.6 |
| franka_panda_asymmetric_relative_motion_push_00_compact_workbench_view_baseline | relative_motion_push | 2.0 | 2.3 | 1.5 | 1.5 | 1.2 | 1.2 | 1.2 | 1.2 |
| franka_panda_box_full_occlusion_long_00_compact_desk_view_overhead | full_occlusion_long | 29.3 | 2.7 | 74.0 | 5.4 | 4.7 | 1.4 | 4.5 | 1.1 |
| franka_panda_box_grasp_transport_00_compact_workbench_view_baseline | grasp_transport | 2.0 | 1.8 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |
| franka_panda_box_release_retreat_01_compact_desk_view_baseline | release_retreat | 2.4 | 2.2 | 0.7 | 0.7 | 0.6 | 0.6 | 0.7 | 0.7 |
| franka_panda_cylinder_full_occlusion_long_00_compact_shelf_backdrop_view_overhead | full_occlusion_long | 13.9 | 2.1 | 125.3 | 1.6 | 32.3 | 1.4 | 3.6 | 0.9 |
| franka_panda_cylinder_release_retreat_00_compact_workbench_view_baseline | release_retreat | 2.9 | 2.5 | 1.4 | 1.3 | 0.9 | 1.0 | 1.0 | 1.1 |
| franka_panda_box_relative_motion_twist_01_compact_desk_view_baseline | relative_motion_twist | 2.3 | 2.8 | 1.2 | 1.4 | 0.8 | 0.9 | 1.0 | 1.0 |
| franka_panda_box_partial_occlusion_00_compact_workbench_view_baseline | partial_occlusion | 1.9 | 1.4 | 0.4 | 0.4 | 0.4 | 0.3 | 0.4 | 0.4 |
| franka_panda_asymmetric_partial_occlusion_00_pause_reverse_shelf_backdrop_view_baseline | partial_occlusion | 1.7 | 1.2 | 1.5 | 1.1 | 1.4 | 1.0 | 1.5 | 1.2 |
