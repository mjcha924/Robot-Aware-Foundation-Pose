# Fusion·학습 방식 ablation 1차 (omy_fusion_ablation_001) — 실행 전 계획

2026-12-02 · 두 번째 RTX 5080 · 브랜치 `feat/omy-fusion-ablation` (`feat/omy-point-transformer` + `feat/omy-hidden-policy` 병합).
설정 파일 `configs/omy_fusion_ablation_001.json`, runner `scripts/run_omy_fusion_ablation.py`, 분석 `scripts/analyze_fusion_ablation.py`.
이 문서와 판정 규칙은 전체 실행 전에 commit한다. 결과를 본 뒤 규칙·arm·hyperparameter를 바꾸지 않는다. Test16은 열지 않는다.

## 질문

지금 데이터(train86 / val16)로, PointNet++ geometry 기준 구조에서 **fusion 방식** 또는 **학습 방식** 하나를 바꿨을 때 추적이 좋아지는가?
가림 실패가 비교를 가리지 않도록, hidden-policy 브랜치의 train 보정 `hide-hold` 정책을 켠 조건을 주 비교로 둔다.

## Arm (기준 구조에서 한 가지만 변경)

| arm | 변경 | 고정한 값 |
|---|---|---|
| reference | PN2 + cross-attention residual (`F = V + α·Attn(LN V, C)`) | 기존 `omy_point_transformer_001/_002` pointnet2 checkpoint 재사용 |
| film | `extra = γ·LN(V) + β`, (γ, β) = MLP(평균 C) | |
| concat | `extra = MLP([LN(V), 평균 C])`, visual token마다 | |
| joint | `[LN(V)+e_v; C+e_c]`에 transformer 1층(pre-norm, 4 head, ff 512, dropout 0) → V 부분의 변화량 | |
| bicross | point가 먼저 visual을 보고(`C2 = LN(C + Attn(C, LN V))`), 그 뒤 기존 cross-attention | |
| late | V는 그대로, `[평균 LN V, 평균 C]` → MLP → trans/rot 출력에 `α·Δ` 더함 | |
| freeze-heads | pretrained trans/rot head 고정, geometry 분기만 학습 | |
| branch-dropout | 학습 중 sample별로 geometry 기여를 끔 | p = 0.25, 별도 generator |
| aux-proximity | 보조 head가 "목표 pose에서 로봇 표면–물체 최소 거리"를 예측(학습 전용) | weight 0.1, smooth L1 β 5 mm, 1 diameter에서 clamp |
| rotation-loss | 학습 loss에 `0.5 × diameter × 회전 각도(rad)` 추가 | 대칭 선언 시 최소값 |

- 모든 fusion은 공통 residual scale α(초기값 0.01)를 그대로 쓴다.
- 새 층은 기존 모듈을 모두 만든 뒤 forked RNG에서 만든다. 그래서 공통 초기값, DataLoader 순서, head dropout RNG가 reference와 같다(테스트 `tests/test_fusion_ablation.py`).
- reference 재사용 근거: 새 코드로 seed 42를 1 epoch 학습했을 때 train 0.004227068004090581 / val 0.0038173516383176614 m로, 저장된 reference의 epoch 0과 완전히 같았다.
- 학습 budget·데이터·초기 heads·optimizer·best.pt 선택(one-step val surface 최소)은 모든 arm이 같다. 추가 loss 항은 선택 기준에 쓰지 않는다.

## 평가

- val16, 2 iteration, 초기화 oracle(주) / registered(보조).
- 정책: `static`과 `hide-hold`(`docs/results/omy_policy_001/calibration.json`, train 전용 기준값; hidden-policy 브랜치 코드 그대로).
- 규모: seed 42–45, 9 arm × 4 seed = 36 학습. 평가 152 job = 36 checkpoint × 2 init × 2 정책 + reference hide-hold 8 job. reference static은 기존 rollout을 그대로 쓴다.
- 지표:
  - clip-macro surface error, 평균 회전 오차
  - 보이는 frame만의 surface·회전(시뮬레이터 가시율 ≥ 0.5, 분석 전용)
  - 장면별 오차, 실패 clip 수(평균 > 10 mm 또는 최종 > 50 mm), lost, outcome, s/frame, one-step val

## 판정 규칙 (선별 단계)

- 주 비교: **hide-hold, oracle init**. surface와 rotation 모두 arm − reference를 seed별로 짝지어 본다.
- **PROMISING**: 4 seed 모두 개선, 그리고 평균 개선이 surface ≥ 0.1 mm 또는 rotation ≥ 0.3°.
- **HARMFUL**: 4 seed 모두 같은 기준만큼 악화.
- 그 외는 **효과 불분명**.
- seed 4개에서는 sign-flip 검정의 최소 p가 0.125다. p는 보고만 하고 판정에는 쓰지 않는다.
- PROMISING arm만 2단계 확인에 들어간다. reference checkpoint가 이미 있는 seed 46–49로 새로 학습하고, 8 seed를 합쳐 sign-flip p로 판정한다(최소 p 0.0078).
- 1단계와 2단계 모두 같은 val16을 쓴다. 독립 평가는 아니며, 이 한계는 결과 문서에 적는다.
- static / registered / 보이는 frame 지표는 보조로 보고하고, 판정을 뒤집는 데 쓰지 않는다.

## 실행

- 학습은 한 번에 하나씩 돌린다(9개 동시 실행 smoke에서 epoch당 24 s → 400 s로 느려짐).
- 평가는 3 worker로 돌리고, checkpoint가 나오는 대로 시작한다.
- subprocess는 OMP/MKL 4 thread로 돌린다(학습은 GPU라 수치에 영향 없음).
- 실패 job은 기록하고 자동 재시도하지 않는다. 중간에 끊긴 출력은 이름을 바꿔 보존한다.
- 예상 시간: 학습 36 × 8 분 ≈ 5 시간. 평가는 학습과 겹쳐 진행되며, 전체 약 7–9 시간.
