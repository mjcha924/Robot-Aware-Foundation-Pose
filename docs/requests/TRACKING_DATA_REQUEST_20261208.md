# 추적 실험 팀 → 데이터 생성 팀: 추가 데이터 요청서 (2026-12-08)

- 요청하는 쪽: 추적 실험 (`Robot-Aware-Foundation-Pose`, 브랜치 `feat/omy-hidden-policy`)
- 받는 쪽: 데이터 생성 (`omy-tracking-dataset`, 브랜치 `feat/data-generation-pipeline-v1`)
- 근거 문서 (추적 쪽 저장소): `docs/OMY_NEWDATA_EVAL_RESULTS.md`, `docs/OMY_SCALEUP_RESULTS.md`,
  `docs/OMY_MAXDATA_RESULTS.md`, `docs/PROJECT_REPORT_20261208.html`

## 왜 필요한가 (요약)

- 지금까지 받은 새 데이터(OMY 31 + 조명 변형 62, Franka 11)로 다시 학습하니, **새 장면에서는 확실히 좋아졌어요**.
  - 학습에 안 쓴 OMY 장면: 1.17 → 0.95 mm
  - Franka 장면: 0.97 → 0.57 mm
- 하지만 새 데이터에는 **그리퍼 안에서 물체가 움직이는 장면(relative_motion)과 완전 가림 장면(full_occlusion)이 하나도
  없어요**. 그래서 데이터를 늘릴수록 학습 데이터에서 이 장면의 비중이 줄어요. relative_motion은 처음 86개 중 11개였는데,
  지금은 약 230개 중 11개예요.
- 그 결과 test16에서 가장 큰 실패가 relative_motion이에요. 모든 방법이 14–70 mm로 실패했어요. 완전 가림이 있는 예전
  검증 세트에서는 필터 없는 성능이 9 → 25 mm로 나빠졌어요.
- 위에서 보는 카메라로 **가려진 채로 잡는 장면**은 데이터를 3배로 늘려도 모든 모델이 실패했어요. 판단 로직을 개선하려면
  이런 장면이 더 있어야 시험할 수 있어요.
- test16은 이미 두 번 썼어요. 그래서 **새 테스트 세트**가 필요해요.

## 요청 1. 학습용 장면 (우선순위 순, 개수는 조명 변형 전 원본 장면 기준)

| 순위 | 장면 | OMY | Franka | 변형 |
|---|---|---:|---:|---|
| 1 | relative_motion: 잡은 상태에서 물체가 그리퍼에 대해 움직임 | 24 | 12 | 손가락 방향으로 미끄러짐, 잡은 채 회전, 다시 잡기(regrasp), 움직이는 도중 부분 가림 |
| 2 | full_occlusion: 물체가 완전히 가려짐 | 16 | 8 | 가만히 있는 물체 앞을 팔이 지나감(그리퍼 닫은 채 포함), 옮기는 도중 완전 가림, 짧은 가림(≤ 1 s)과 긴 가림(≥ 3 s) |
| 3 | 가려진 채로 잡기 (위 / 비스듬한 위 카메라) | 8 | 4 | 그리퍼가 물체를 덮은 채로 잡기 → 옮기기 → 놓기 → 물러나기 |
| 4 | Franka 다양화 | — | 위 개수에 포함 | 마커펜(cylinder)과 비대칭 물체 추가, 장면 5종 모두 |

- 물체: 상자, 마커펜, 비대칭 물체를 장면마다 고르게 섞어 주세요.
- 카메라와 배경: 지금처럼 다양하게 해 주세요(desk / workbench / shelf, 여러 시점).
- 합계: 학습용 원본 장면 약 72개예요.

## 요청 2. 새 테스트 세트 (학습에 절대 쓰지 않음)

- 장면 5종(grasp_transport, partial_occlusion, full_occlusion, relative_motion, release_retreat) × 6 = **30개 클립**
  - OMY 20, Franka 10
  - 물체 3종을 고르게
- 장면 그룹(`parent_group`)은 학습용 어떤 데이터와도 겹치지 않게 해 주세요(양방향).
- manifest의 `split`을 학습용과 구분되는 값(예: `test2`)으로 해 주세요. 추적 쪽은 이 split 필드만 보고 이 세트를 열지 않고
  보관해요.
- 이미 따로 빼 둔 Franka / box / pause_reverse 검증 묶음을 이 세트에 포함해도 좋아요(그 묶음의 기존 규칙 유지).

## 공통 조건

- 조명 변형: 원본 장면마다 2종(side, weak_diffuse)을 학습용과 테스트용 모두 만들어 주세요.
- 형식: 지금 데이터와 같게 해 주세요(추적 쪽 코드가 그대로 읽어요).
  - `manifest.json`의 `split`, `parent_group`, `omy_tracking` / `robot_tracking` 블록
  - `validation/expansion_acceptance.json` (물리 합격 여부, `passed`)
  - `validation/geometry_replay.json` (프레임별 `visible_fraction`)
  - rgb / depth / masks / frames.jsonl, robot joint 상태와 link 형상
- relative_motion 장면에는 가능하면 물체가 그리퍼에 대해 언제, 얼마나 움직였는지(접촉 정보나 상대 이동)를 남겨 주세요.
  분석용이에요. 학습 입력에는 쓰지 않아요.
- 합격하지 못한 시도는 지금처럼 따로 보관하고, 합격본만 데이터셋 폴더로 배포해 주세요. 그러면 추적 쪽이 중복 없이 고를 수
  있어요.

## 규모와 저장 공간

- 원본 장면 약 102개(학습 72 + 테스트 30), 조명 변형을 포함하면 약 300개 시퀀스예요.
- 이 컴퓨터의 디스크 여유가 매우 적어요(2026-12-08 기준 약 3 GB, 99% 사용). 생성 전에 공간 확보가 필요해요.

## 받은 뒤 추적 쪽이 할 일 (참고)

- 학습용으로 모델을 다시 학습하고 판단 로직(그리퍼 개폐 판단, 손 안 움직임 상태)을 개선해요.
- 새 테스트 세트는 최종 비교에 한 번만 써요.
