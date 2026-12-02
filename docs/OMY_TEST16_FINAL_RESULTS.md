# OMY test16 final evaluation — results (omy_test16_final_001)

Plan: `docs/OMY_TEST16_FINAL_PLAN.md` (committed `b16d44a` before test16 was opened). Run 2026-12-02 18:57–20:53, RTX 5080,
42/42 runs, 0 failed. First and only use of test16 for the hide rules. Initial poses generated for test with the same scripts
as validation (`Robot-Aware-Foundation-Pose` commit in `init_code_commit.txt`). Clips with no hidden frame are bit-identical
to static in all runs (0 mismatches). Full tables: `docs/results/omy_test16_final_001/tables.md`.

## 한눈에 보기 (Korean summary)

- **완전 가림은 test에서도 해결됐어요:** 기하 모델 93 mm → 0.9 mm, FoundationPose 24.9 → 1.5 mm (정답 첫 프레임 초기화).
- **전체 평균 (oracle):**
  - 기하 모델(체크포인트 5개 평균): static 24.1 ± 5.9 → hide-hold 7.8 ± 2.5 → hide-carry **5.7 ± 2.4 mm**
  - FoundationPose: 11.5 → hide-hold **5.6** → hide-carry 7.0 mm
- **val과 다른 점:**
  - test에서는 규칙 없는 기하 모델(24.1 mm)이 FoundationPose(11.5 mm)보다 나빴어요. 완전 가림 클립에서 크게 실패했기 때문이에요.
  - 기하 모델에서는 hide-carry가 hide-hold보다 좋았어요(놓는 클립에서 손을 따라가는 게 도움).
  - 규칙을 붙여도 relative_motion(8–16 mm)과 release_retreat 일부에서 실패가 남아요.
- **새로 드러난 약점:** box_relative_motion_04에서 가림 판단이 239 프레임 중 71 프레임에 켜지고, 규칙 없이 깨끗했던 체크포인트(temporal-geometry-s43, 1.6 mm)가 규칙을 붙이자 45 mm로 나빠졌어요. 상대 운동 중 "가려짐 → 멈춤"이 해가 되는 경우예요.

## Summary (oracle-first-frame, primary)

| rule | FoundationPose all | geometry all (5 ckpt) | FP full_occlusion | geometry full_occlusion | FP rot deg | geometry rot deg | failure clips FP / geometry (sum of 5) |
|---|---:|---:|---:|---:|---:|---:|---|
| static | 11.46 | 24.14 ± 5.86 | 24.86 | 92.94 ± 40.98 | 33.40 | 13.02 ± 2.91 | 6 / 20 |
| hide-hold | 5.60 | 7.78 ± 2.52 | 1.52 | 0.89 ± 0.10 | 16.44 | 10.40 ± 2.59 | 3 / 15 |
| hide-carry | 7.00 | 5.72 ± 2.39 | 1.52 | 0.89 ± 0.10 | 21.02 | 9.80 ± 2.63 | 3 / 9 |

Registered init (auxiliary, oracle-mask-assisted): FP 10.27 / 7.58 / 9.68; geometry 22.98 ± 2.93 / 8.99 ± 1.56 / 7.35 ± 2.24 mm
(static / hide-hold / hide-carry); failure clips FP 6 / 4 / 4, geometry 23 / 14 / 9.

Per scenario, oracle, geometry under hide-carry vs FoundationPose under hide-hold: grasp_transport ~0.9 vs 2.0, partial_occlusion
~0.6 vs 5.3, full_occlusion 0.9 vs 1.5, relative_motion 8.3–15.6 vs 8.8, release_retreat 2.7–24.1 vs 7.4 mm.

## Where it still fails (oracle; count over FP + 5 geometry checkpoints)

| clip | static | hide-hold | hide-carry |
|---|---:|---:|---:|
| box_relative_motion_04 | 3 | 6 | 6 |
| cylinder_release_retreat_04 | 4 | 5 | 1 |
| box_release_retreat_04 | 0 | 3 | 1 |
| cylinder_relative_motion_04 | 5 | 2 | 2 |
| cylinder_full_occlusion_04 / box_full_occlusion_04 | 6 / 4 | 0 / 0 | 0 / 0 |

## Interpretation

- The main claim holds on unseen clips: not updating from the image while hidden, with robot-based prediction, removes the
  full-occlusion failures for every model (FP and geometry), and is the largest single improvement.
- Which rule is better is not settled: hide-carry is better for the geometry checkpoints, hide-hold for FoundationPose.
- The 0/1 hidden flag also hurts: in relative motion, frames judged hidden freeze the pose while the object keeps moving
  (box_relative_motion_04 gets worse with both rules). This supports replacing the rules by a filter (stage 3).
- geometry vs FoundationPose: geometry is much better in partial occlusion and grasp, but has more relative_motion/release
  failures; the val16 picture (geometry clearly better overall) did not fully carry over.

## Limits

- 16 clips, one per scenario/object combination at most; geometry s44 counted once (identical training in both runs).
- Test16 has now been used for this design. Any later evaluation on it (e.g. the stage-3 filter) is a second use.
