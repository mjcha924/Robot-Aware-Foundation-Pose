# Robot-Aware FoundationPose: 프로젝트 최종 정리 (2026-12-13)

로봇이 잡거나 옮기는 물체의 6D 자세를 추적하는 프로젝트다. 로봇 자신의 정보(관절 FK, 그리퍼 상태)를 이용해
가림(occlusion)에 강한 추적기를 만드는 것이 목표다. 모든 결과는 Isaac Sim 시뮬레이션 데이터에서 나왔다.

## 1. 한 줄 답

**가림을 해결하려고 로봇 정보를 넣은 것은 잘된 선택이었다.** 다만 효과의 대부분은 **로봇 운동학을 쓰는 필터**에서 나왔다.
리파이너 입력에 넣은 로봇 점은 보조 역할이다. 가림이나 대칭 물체에서 자세가 무너지는 것을 막지만, 보이는 상황의 정확도는 높이지 않는다.

| test2 (처음 쓴 테스트셋, 30 clip) | 표면 mm | 회전 ° | 실패 clip |
|---|---:|---:|---:|
| FoundationPose 원본 | 11.88 | 16.9 | 6 |
| FoundationPose + 로봇 필터 | 2.27 | 3.4 | 0 |
| **최종 모델 E + 로봇 필터** | **1.09** | **1.75** | **0** |

## 2. 아키텍처

```
RGB-D + 이전 자세 ─► FoundationPose refiner (visual encoder 고정)
                         │ visual tokens (query)
로봇 FK 표면점 512 ─┐    ▼
물체 CAD 점 256  ───┴► PointNet++ (2층) ─► residual cross-attention (α 초기 0.01) ─► 원래 trans/rot head
                     점당 11채널: xyz, normal, 속도, is_robot, 속도 유효
                                              │ 매 프레임 측정 자세
                                              ▼
깊이 영상 SurfaceProbe(가림 판정) + 그리퍼 닫힘 + 손 FK ─► IMM 필터 (정지 / 손에 잡힘 두 모드,
                                                             bias 상태, 가려진 동안 모드 고정 = imm-bias-sf) ─► 출력 자세
```

- **리파이너:** 원본 FoundationPose refiner에 로봇·물체 점 브랜치를 cross-attention으로 붙였다. 처음에는 원래 출력을 그대로 내도록 α를 0.01로 시작한다.
- **필터:** 가려진 프레임에서는 리파이너 출력을 쓰지 않는다. 물체가 손에 잡혀 있으면 손 FK를 따라가고, 아니면 제자리를 유지한다.
  가림 판정은 깊이 영상과 예측 자세의 CAD 표면을 비교해서 하고, 정답 mask는 쓰지 않는다. 필터 파라미터는 학습 데이터 측정값으로 맞췄다.

## 3. 개발 흐름과 각 단계에서 알게 된 것

| 시기 | 단계 | 결과 |
|---|---|---|
| 11월 말 | 로봇 점 리파이너 첫 학습, CAD-only·로봇 오입력 대조 | 부분 가림 cylinder에서 로봇 점의 기여가 3/3 seed에서 분명했다. 보이는 clip에서는 차이 ±0.04 mm였다. 완전 가림은 seed마다 순위가 바뀌었다. |
| 12-01 | **Point Transformer encoder** (다른 컴퓨터, `feat/omy-point-transformer`) | PTv1식 local vector attention을 PointNet++와 비교했다. 8 seed에서 PT − PN2 = +1.60 ± 5.97 mm (p = 0.48), **향상 없음**. 비용은 encoder 파라미터 +34%였다. 차이는 완전 가림 clip 3개에서만 생겼다. 결론: 큰 오차의 원인은 encoder가 아니라 가림 처리다. |
| 12-01 | 학습 없는 가림 정책 (같은 브랜치) | 가려지면 자세를 유지하는 규칙만으로 val 오차가 57–58% 줄었고, lost는 17 → 6이었다. |
| 12-02 | **Fusion ablation** (`feat/omy-fusion-ablation`) | concat, FiLM, bi-cross, late, joint self-attention과 학습 방식 변경 4종을 비교했다. 8 seed 확인 단계에서 개선은 하나도 없었다. late와 joint는 분명히 나빴다. |
| 12-02 | 로봇 표현 ablation (같은 브랜치) | cad-only는 분명히 나빴다(회전 3.7° → 15.6°, spin 9/64). link 토큰과 전역 벡터는 이득이 없었다. **로봇 점은 필요하다.** |
| 12-03 | 대칭 고려 재채점 | 기존 회전 오차의 상당 부분은 cylinder 축 둘레 회전(관측 불가)이었다. |
| 12-03~05 | 가림 정책 → IMM 필터 → bias 필터 | hide-hold → hide-carry → imm-corr → imm-bias-sf. 가림 실패를 없앴고, 필터는 FoundationPose에도 그대로 작동했다. |
| 12-05~07 | 데이터 확대 (B, C, D), test16 두 번째 사용 | C + 필터 4.97 mm / 5.8°, FoundationPose + 필터 5.54 / 15.4°. 데이터를 더 넣은 D는 오히려 나빴다. |
| 12-08~11 | 12-08 시나리오 데이터 (slip, twist, regrasp, 완전 가림 등), AI Worker SG2 데이터 | 물리적 원인으로 만든 시나리오와 미리 정한 판정 기준을 썼다. OMY, Franka, SG2 세 로봇. |
| 12-12~13 | **최종 실험** (C′, E, E-cad × 3 seed, test2 첫 사용) | 아래 4절 |

## 4. 최종 실험 (test2, 미리 정한 판정)

계획 `docs/OMY_FINAL_EVAL_PLAN.md`(결과 전 커밋), 결과 `docs/OMY_FINAL_EVAL_RESULTS.md`.
test2 30 clip 중 11개가 학습 clip과 궤적이 같다는 것을 실험 전에 발견했다. 그래서 그 group을 학습에서 빼고 C를 C′로 다시 학습했다.

| 질문 | mm 차이 [95% CI] | 회전 차이 | 판정 |
|---|---|---|---|
| Q1 필터만의 이득 (FP+필터 − FP) | −9.61 [−20.0, −1.9] | −13.5° | 개선 확인 |
| Q2 필터를 같게 둔 뒤 리파이너 이득 (E+필터 − FP+필터) | −1.18 [−1.55, −0.87] | −1.7° | 개선 확인 |
| Q3 로봇 점의 효과, 필터 있음 (E − E-cad) | −0.07 [−0.18, +0.03] | −0.8° | 위치 확인 못함, 회전 개선 확인 |
| Q3 로봇 점의 효과, 필터 없음 | −1.16 [−3.27, +0.03] | −4.2° | 위치 확인 못함, 회전 개선 확인 |
| Q4 12-08 데이터의 효과 (E − C′, 필터 있음) | −0.48 [−0.87, −0.20] | −0.5° | 개선 확인 |

사후 분석(결과를 본 뒤 추가): 로봇 점의 이득은 cylinder 9 clip(필터 없음 −4.1 mm, −13.9°)과 완전 가림 6 clip에 몰려 있다.
나머지 21 clip에서는 차이가 0이다. 필터 없이 돌렸을 때 실패 clip은 E 0개, E-cad seed별 1/0/2개, C′ 3–5개였다.

## 5. 증명한 것과 증명하지 못한 것

**증명한 것**
1. **로봇 운동학 필터가 가림을 해결한다.** 처음 쓴 테스트셋에서 실패 clip이 6개에서 0개가 됐고, 오차는 11.9에서 2.3 mm로 줄었다. 어떤 리파이너에도 붙일 수 있다.
2. **필터를 같게 둬도 우리 리파이너가 FoundationPose보다 낫다** (Q2, 1.2 mm / 1.7°).
3. **리파이너 입력의 로봇 점은 가림과 대칭 물체에서 자세 붕괴를 막는다.**
   - 필터 없이도 완전 가림을 견딘다(실패 0 vs 3).
   - 회전 개선은 확인됐다. 로봇 표현 ablation(cad-only가 분명히 나쁨)과도 같은 방향이다.
4. **시나리오 데이터가 효과가 있다** (Q4). 필터 없는 조건에서 12.2 → 1.65 mm.
5. **평가 방식:** 계획을 먼저 커밋했고, 실패한 시도도 기록했다. 테스트셋이 학습 데이터와 겹친 것을 실험 전에 찾아 고쳤다.

**증명하지 못한 것**
1. 로봇 점이 **보이는 상황에서도** 정확도를 높인다는 것. 21 clip에서 차이가 0이었다.
2. 구조 변경(Point Transformer, fusion 방식, 로봇 표현)의 이득. 모두 seed 편차 안에 있었다.
3. 12-08 데이터가 relative_motion(slip, twist)을 고쳤다는 것. test2의 relative_motion은 모든 방법에게 쉬웠다(1.5–3 mm).
4. 새 로봇으로의 zero-shot 전이. AI Worker SG2에서는 E가 FoundationPose보다 나빴다(아래 6절).

## 6. AI Worker (ROBOTIS FFW-SG2) 데모

- 대상: 시뮬 12 clip × (이상적 depth, ZED Mini 노이즈 depth). 추가 학습 없이 OMY/Franka로 학습한 E-s43을 그대로 적용했다.
- **실행 경로는 확인됐다.** SG2의 FK, 그리퍼, 로봇 점이 트래커에 들어가고, 필터가 운반 구간을 "손에 잡힘"으로 인식했다. 96회 모두 실패 없음.
- **정확도는 FoundationPose가 더 좋았다:** FP + 필터 0.43 mm, E + 필터 1.08 mm(이상적 depth) / 1.19 mm(ZED).
  이 clip들은 박스가 거의 계속 보이는 쉬운 장면이라 가림 이득이 드러날 자리가 없다.
  E는 모든 clip에서 약 0.7 mm 더 나빴다. 원인은 아직 확인하지 않았다(다른 로봇의 점 분포, 카메라 차이로 추정).
  **학습된 리파이너는 로봇마다 데이터가 필요하고, 필터는 로봇이 바뀌어도 그대로 쓸 수 있다**고 정리하는 것이 정직하다.
- 영상: `presentation/rafp/media_sg2/` (FoundationPose | 우리 | ZED depth, 상태 표시줄).

## 7. 한계

- 시뮬레이션만 사용했다. 이상적인 FK를 썼고, 엔코더 노이즈와 캘리브레이션 오차는 없다(관절 노이즈 0.02 rad 실험 한 번만 있음).
- 물체 3종(box, cylinder, asymmetric).
- 첫 프레임은 oracle 자세, 또는 oracle mask를 써서 등록했다.
- 테스트셋이 작다(test2 30 clip, 장면당 6개). test2가 test16보다 쉽다.
- 학습 seed 간 편차가 크다. 그래서 seed 3개와 부호 일치를 함께 판정했다.

## 8. 후속 연구

| 우선순위 | 과제 | 이유와 첫 단계 |
|---|---|---|
| 1 | **실 로봇 통합 (AI Worker + ZED Mini)** | ROS 2에서 관절 상태와 ZED RGB-D를 받아 실시간으로 돌린다. 필요한 것: 손-카메라 extrinsic 캘리브레이션, 관절-영상 시간 동기화, 첫 프레임 등록(실제 segmentation, 예: SAM). 필터는 학습 없이 바로 쓸 수 있으므로 **FoundationPose + 로봇 필터로 먼저 시연**하고, 리파이너는 그다음에 붙인다. 지금은 0.06 s/frame이다. |
| 2 | 실제 데이터 정답 | AprilTag나 모션캡처로 물체 자세 정답을 얻는다. 실제 환경에서 필터 이득(가림 실패 감소)을 재현하는 것이 첫 목표다. |
| 3 | 로봇 오차에 대한 강건성 | FK 노이즈, extrinsic 오차, 시간 지연을 넣고 필터와 리파이너를 평가한다. 학습할 때도 노이즈를 넣는다. |
| 4 | 로봇 간 전이 | 로봇 점을 로봇 종류와 무관하게 만든다(그리퍼 주변 점만 쓰기, 정규화). SG2 데이터를 소량 넣고 파인튜닝해서 6절의 치우침을 없앤다. |
| 5 | 어려운 새 테스트셋 | 가림이 길고, 대칭 물체와 실제 slip/twist가 많은 셋. 로봇 점 효과(Q3)를 한 번 더, 더 큰 표본으로 확인한다. 궤적 단위 중복 검사를 생성 단계에 넣는다. |
| 6 | 물체 다양화와 대칭 처리 | 물체 종류를 늘리고, 학습 loss와 지표에 대칭을 선언한다(cylinder 축 회전). |
| 7 | 필터와 리파이너 결합의 안정성 | validation16에서 E-s44 + 필터가 박스 완전 가림 clip 하나를 놓쳤다. 재등장 시 재등록, hold 시간 상한 같은 장치가 필요하다. |
| 8 | 슬립 감지 | 필터는 "잡힌 물체는 손과 같이 움직인다"고 가정한다. 시각 측정과 손 FK의 차이로 슬립을 감지해 모드를 바꾼다. |

## 9. 문서 위치

- 최종 실험: `docs/OMY_FINAL_EVAL_PLAN.md`, `docs/OMY_FINAL_EVAL_RESULTS.md`, `docs/results/omy_final_001/`
- 다른 컴퓨터 실험: `origin/feat/omy-point-transformer` (`docs/OMY_POINT_TRANSFORMER_*`, `OMY_OCCLUSION_POLICY_RESULTS.md`),
  `origin/feat/omy-fusion-ablation` (`OMY_FUSION_ABLATION_RESULTS.md`, `OMY_ROBOT_REPR_RESULTS.md`, `OMY_SYMMETRY_REANALYSIS.md`, `OMY_HIDE_CARRY_REF_RESULTS.md`)
- 필터 단계: `OMY_HIDDEN_POLICY_*`, `OMY_IMM_FILTER_*`, `OMY_BIAS_FILTER*_*`. 데이터 확대: `OMY_NEWDATA_*`, `OMY_SCALEUP_*`, `OMY_MAXDATA_*`
- 데이터: `omy-tracking-dataset` (`docs/generation/request-20261208/`, SG2는 `.worktrees/sg2`)
