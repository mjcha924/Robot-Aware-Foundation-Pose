# 로봇 표현 ablation (omy_robot_repr_001) — 실행 전 계획

2026-12-02 · 두 번째 RTX 5080 · 브랜치 `feat/omy-fusion-ablation`.
설정 `configs/omy_robot_repr_001.json`, runner `scripts/run_omy_fusion_ablation.py`(fusion ablation과 같은 runner), 분석 `scripts/analyze_fusion_ablation.py`.
이 문서와 판정 규칙은 실행 전에 commit한다. 결과를 본 뒤 규칙·arm·hyperparameter를 바꾸지 않는다. Test16은 열지 않는다.

## 질문

point 입력에서 로봇과 물체 CAD를 어떤 형태로 넣어야 하는가? 로봇 점구름(PointNet++)이 필요한가, 아니면 더 단순한 표현으로 충분한가?
fusion ablation과 같은 조건(train86 / val16, hide-hold 주 비교)에서 기준 구조와 한 가지만 바꿔 비교한다.

## Arm

| arm | point 입력과 encoder | 질문 |
|---|---|---|
| reference | 로봇 512 + CAD 256 점 → PointNet++ → 32 token | 기존 checkpoint 재사용(fusion ablation과 같은 seed 42–45) |
| cad-only | CAD 256 점만 → PointNet++ (기존 mode) | 로봇 정보를 빼면? |
| robot-only | 로봇 512 점만 → PointNet++ (신규 mode) | 물체 CAD 점을 빼면? |
| link-tokens | 로봇 → link 11개 각각 [중심, 2차 moment 6개, 평균 normal] → MLP + link embedding = 11 token; CAD → PointNet++ (reference 초기값) | 로봇을 점 대신 link 단위 요약(자세 정보)으로 주면? |
| pointnet-global | 768 점 전체 → 공유 MLP → max pool → 1 token(vanilla PointNet) | 지역 구조·다수 token 없이 전역 벡터 하나면? |

- 모든 arm은 geometry 채널 규칙(속도 채널 0)과 cross-attention 융합, heads, optimizer, budget, best.pt 선택 규칙(one-step val 최소)이 같다.
- 새 층은 기존 PointNet++ 모듈을 만든 뒤 forked RNG에서 만든다. 공통 초기값, DataLoader 순서, head dropout RNG가 reference와 같다(`tests/test_robot_repr.py`).
- link 구분은 `omy_sequence`의 규칙(정렬된 link 이름, 512 점을 link 11개에 47×6 + 46×5)을 그대로 쓴다. real cache sample에서 배치를 확인했다.
- 관절값 MLP는 넣지 않았다. cache에 관절값이 없고, link-tokens가 같은 정보를 hypothesis 좌표계에서 더 직접 준다.
- smoke(seed 42, 1 epoch, real cache): 세 신규 arm 모두 학습·hide-hold 평가가 정상 종료했다. epoch당 15–25 s.

## 평가와 판정

fusion ablation 계획(`OMY_FUSION_ABLATION_PLAN.md`)과 같다.
- val16, 2 iteration, oracle(주) / registered(보조), 정책 static과 hide-hold.
- reference의 static rollout은 `combined_8seeds`, hide-hold rollout은 `omy_fusion_ablation_001`에서 재사용한다(같은 checkpoint, 같은 코드 경로).
- 주 비교: hide-hold, oracle. seed 42–45 짝 비교.
  - **PROMISING**: 4 seed 모두 개선, 그리고 평균 개선 ≥ 0.1 mm 또는 0.3°
  - **HARMFUL**: 4 seed 모두 같은 크기 이상 악화
  - 그 외 불분명
- PROMISING arm만 seed 46–49로 2단계 확인을 한다. 8 seed sign-flip p < 0.05와 Holm 보정을 함께 보고한다.
  - fusion ablation에서는 유의수준을 미리 정하지 않았다. 이번에는 미리 정한다.
- cad-only와 robot-only는 "빼면 나빠지는가"를 보는 대조군이다. HARMFUL이면 그 입력이 필요하다는 근거로 읽는다.

## 규모

학습 16개(4 arm × 4 seed, 순차). 평가 64 job(3 worker). 예상 약 3–4 시간.

## 학습 perturbation 분포 변경(요청 항목 3): 보류

- 새 perturbation으로 학습하려면 visual token cache를 다시 렌더링해야 한다.
- 이 컴퓨터에는 train 86 clip 중 pilot 36개(`asymmetric_A_00` 등)의 원본 sequence가 없다. expansion 50개와 val만 있다.
- 기존 train cache와 같은 데이터로 비교하려면 pilot 36 sequence를 옮겨 와야 한다.
- 준비된 내용:
  - arm 후보: narrow 0.5 cm / 5°, wide 2 cm / 20°, 기존 cache와 wide를 50%씩 섞는 mix(기존 `--mix-bank` 사용)
  - seed 0과 같은 noise 방향을 쓰고 크기만 바꾼다.
  - 먼저 1 cm / 10°로 첫 sequence를 재생성해 기존 cache와 bit 단위로 같은지 확인한다.
