# OMY stage 2b: hidden policies on the frame-gate checkpoints — results (omy_hidden_policy_002)

Plan: `docs/OMY_HIDDEN_GATE_PLAN.md` (committed `02c0d79` before any run). Run 2026-12-02 09:08–10:17, RTX 5080,
evaluation only. 24/24 runs completed, 0 failed. Test 16 withheld. none results reused from `omy_hidden_policy_001`.

## 한눈에 보기 (Korean summary)

- **한 일:** frame gate / constant gate 모델(시드 3개씩)에 hide-hold, hide-carry 규칙을 붙여 평가했어요. 재학습은 없어요.
- **가림 처리 효과:** gate 모델에서도 그대로 나타났어요. frame-s42는 14.49 → 1.66 mm(hide-hold)로 내려갔어요.
- **gate vs none (같은 시드, 같은 규칙):** 차이가 거의 없어요. hide-hold oracle 기준으로 frame − none +0.03 mm, constant − none −0.00 mm예요.
  미리 정한 "gate가 낫다" 기준은 어느 조합에서도 통과하지 못했어요.
- 즉 예전에 보였던 frame/none 차이(+3.15 mm)는 거의 다 완전 가림 클립에서 나온 것이었고, 가림을 따로 처리하면 사라져요.
  보이는 프레임에서 gate가 주는 이득은 이번 val16에서 보이지 않았어요.
- **남은 실패:**
  - hide-carry의 box_release_retreat_03 회전 뒤집힘이 frame-s42에서도 생겼어요(이로써 9개 체크포인트 중 3개).
  - registered 초기화에서 frame s42/s43의 cylinder_relative_motion_03이 보이는 장면에서 회전을 잃어요(static부터 같음, 가림 규칙과 무관).

## Paired gate comparison (A − B, same seed and policy; mm, negative = A better)

| init | A − B | static | hide-hold | hide-carry | gate better? |
|---|---|---|---|---|---|
| oracle | frame − none | +3.15 [+11.30/+0.28/−2.12] | +0.03 [+0.26/−0.18/+0.02] | +0.07 [+2.15/−2.03/+0.08] | no |
| oracle | constant − none | −0.35 [−1.41/+0.35/+0.00] | −0.00 [+0.03/−0.09/+0.06] | −0.63 [−0.01/−2.09/+0.21] | no |
| registered | frame − none | +2.12 [+6.34/+1.06/−1.04] | +0.29 [+0.61/+0.36/−0.10] | +0.41 [+0.68/+0.51/+0.03] | no |
| registered | constant − none | +1.96 [−4.02/+11.65/−1.77] | +0.07 [+0.00/+0.05/+0.16] | +0.03 [−0.03/−0.06/+0.19] | no |

The ±2 mm entries under hide-carry are the release-clip failure (frame-s42 has it, none-s43 has it, frame-s43 does not).
partial_occlusion frame − none is +0.05 [+0.11/+0.05/−0.02] in every policy (no hidden frames there; identical to static).
Registered frame − none rotation +4.4 deg comes from cylinder_relative_motion_03 (spin, 131 deg) in frame s42/s43, a
visible-frame failure already present in static.

## Stage-2 criteria for the gate families (paired with own static)

| init | family | hide-hold c1 / c2 (worst visible) | hide-carry c1 / c2 (worst visible) |
|---|---|---|---|
| oracle | frame | yes / yes (+0.00) | yes / **no** (+7.88, release clip, s42) |
| oracle | constant | yes / **no** (+0.70, grasp_transport) | yes / yes (+0.00) |
| registered | frame | yes / yes | yes / yes |
| registered | constant | yes / **no** (+1.31, grasp_transport) | yes / yes |

Val16 mean, oracle (static → hide-hold / hide-carry): frame 14.49 / 3.17 / 4.04 → 1.66 / 1.51 / 1.54 and 3.38 / 1.32 / 1.24;
constant 1.78 / 3.24 / 6.16 → 1.42 / 1.60 / 1.59 and 1.21 / 1.26 / 1.37 (s42 / s43 / s44). Full tables: `docs/results/omy_hidden_policy_002/tables.md`.

Check: clips with no frame judged hidden are bit-identical to static in all 24 runs (0 mismatches).

## Interpretation

- Once hidden frames are not refined, all 9 geometry checkpoints (none, frame, constant × 3 seeds) land at 1.4–1.7 mm
  (hide-hold) and 1.2–1.4 mm (hide-carry, excluding the release-clip failure). The gate does not separate from none.
- The earlier frame-gate result therefore says little about the gate itself: its differences came from whether a
  checkpoint happened to survive full occlusion, which is now handled outside the network.
- Over 9 geometry checkpoints the hide-carry release failure appears in 3 (none-s43, P-s43 = rollout, frame-s42), and
  never under hide-hold. It is the main remaining failure of hide-carry.

## Limits

- 3 seeds per family; val16 was used in the stage-2 design; test split needed for an unbiased number.
- The gate was trained with every frame refined; it never learned with hidden frames removed.
