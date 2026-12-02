# OMY stage 2c: gated update on hidden frames — results (omy_hidden_policy_003)

Plan: `docs/OMY_GATED_UPDATE_PLAN.md` (committed `a512d90` before any run). Run 2026-12-02 16:00–18:42, RTX 5080,
evaluation only, 64/64 runs completed, 0 failed. Test 16 withheld. Static and hide-* baselines from `omy_hidden_policy_001/002`.

## 한눈에 보기 (Korean summary)

- **한 일:** 가려짐으로 판단된 프레임에서도 보정을 해보고, 예측과 물체 크기 10% 이내로 가까우면 받아들였어요(gate-hold, gate-carry).
- **목표였던 놓는 순간 실패는 고쳐졌어요:** box_release_retreat_03에서 10 mm를 넘는 경우가 16개 모델 중 0개예요(hide-carry는 3개).
- **하지만 새 실패가 생겼어요:** 가려진 동안 보정이 조금씩(한 번에 10%보다 작게) 가리는 물체 쪽으로 끌려가요.
  - 실패 클립: oracle 기준 gate-hold 7개, gate-carry 6개예요. hide-hold는 1개, hide-carry는 4개였어요.
  - 완전 가림 개선(기준 1)이 P, M, frame에서 통과하지 못했어요.
  - FoundationPose에서는 효과가 거의 사라졌어요(gate-carry 완전 가림 −0.09 mm, hide-carry는 −58.8 mm).
- **결론:** 미리 정한 규칙상 gated update는 기본 방식이 되지 않아요. 계획에 적어 둔 위험(조금씩 끌려가기)이 실제로 일어났어요.

## Failure clips (mean > 10 mm or final > 50 mm), 16 checkpoints

| init | static | hide-hold | hide-carry | gate-hold | gate-carry |
|---|---:|---:|---:|---:|---:|
| oracle | 19 | **1** | 4 | 7 | 6 |
| registered | 24 | **3** | 4 | 9 | 10 |
| box_release_retreat_03 > 10 mm (oracle) | 0/16 | 0/16 | 3/16 | 0/16 | 0/16 |

New gate-* failures are in cylinder_grasp_transport_03/05, cylinder_release_retreat_03 and box_full_occlusion_03:
the accepted refinements creep onto the gripper/arm in steps below τ.

## Criteria (paired with static; c1 full_occlusion better in every seed / c2 no visible scenario worse > 0.5 mm)

| family | oracle gate-hold | oracle gate-carry | registered gate-hold | registered gate-carry |
|---|---|---|---|---|
| none | yes / yes | yes / yes | yes / yes | yes / yes |
| P | **no** / yes | **no** / yes | **no** / yes | **no** / yes |
| M | **no** / yes | **no** / yes | **no** / yes | **no** / yes |
| frame | **no** / yes | **no** / yes | **no** / yes | **no** / yes |
| constant | yes / **no** (+13.60) | yes / **no** (+13.60) | yes / **no** (+0.60) | yes / **no** (+6.57) |
| FoundationPose | yes / yes | yes / yes | yes / **no** (+0.53) | yes / **no** (+0.76) |

For reference, over all 16 checkpoints, no policy (hide-hold, hide-carry, gate-hold, gate-carry) passes c1 and c2 for every
family in both inits. hide-hold fails only c2, by +0.6 to +1.7 mm on grasp_transport (P, M, constant), and has the
fewest failure clips; hide-carry fails c2 through the release clip (none, P, frame).

Runtime hidden flag (all frames, oracle): gate-* accept refinement on many flagged frames, including frames the label calls
hidden; flagged-and-visible counts rise from ~1,400 (hide-*) to ~1,900 (cause not checked; possibly accepted drift keeping the probe mismatched).

Check: clips with no frame judged hidden are bit-identical to static in all 64 runs (0 mismatches).

## Interpretation

- A per-frame consistency gate with τ = 0.1 diameter cannot tell a slowly creeping wrong measurement from a correct
  small correction. The measurement it accepts under occlusion is biased toward the occluder, so the error accumulates.
- Skipping the image entirely while hidden (hide-*) is more robust than accepting "small" updates. The remaining
  trade-off is between hide-hold (robust; small grasp_transport cost) and hide-carry (lower mean; one release-clip failure mode).

## Limits

Validation clips motivated this rule (recorded in the plan); 3 seeds per family; test split not used.
