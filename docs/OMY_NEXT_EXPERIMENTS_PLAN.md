# 다음 실험 설계안: 기준선 넘기기 → 아키텍처 ablation → 로봇·데이터 확장 → 다른 모델

2026-12-01 · 설계안 v0.1 · 기준 결과 `dc73ca0` (`feat/omy-point-transformer`).
이 문서는 계획이며 아직 구현·실행하지 않았다. 아래 스크립트 옵션 중 "신규"로 표시한 것은 구현 요구사항이다.
첫 번째 컴퓨터에서 진행 중인 작업(rollout 후보 학습 계열, `OMY_ROLLOUT_CANDIDATE_TRAINING_PLAN.md`)은 건드리지 않는다. Test16은 Phase 0 종료 시점까지 열지 않는다.

## 0. 원칙

1. **기준 구조가 기준선을 이긴 뒤에 ablation을 한다.** 이기지 못하는 구조를 쪼개면 "무엇이 도움이 되는가"가 아니라 "무엇이 덜 나쁜가"를 재게 된다.
2. 한 번에 한 축만 바꾼다. 학습 budget·데이터·초기화 RNG·평가 설정은 arm 간 동일하게 둔다(PT 실험의 forked RNG 방식).
3. 판정 기준은 실행 전에 `plan.json`에 적는다. seed·실패 결과를 성능에 따라 빼지 않는다. 실패 job은 기록하고 자동 재시도하지 않는다.
4. val16로 고른 설정은 마지막에 held-out에서 **한 번** 확인한다.

## 1. 현재 위치 (val16, clip-macro surface error, mm)

| 방법 | oracle init | registered init | 출처 |
|---|---:|---:|---|
| 원본 FoundationPose | 11.78 | **5.04** | `OMY_EXPANSION_EVAL_RESULTS.md` |
| kinematic-refine (학습 없음) | **5.21** | — | 〃 |
| visual-ft (3 seed) | 5.87 | 5.90 | 〃 |
| geometry PN2 (8 seed) | 5.56 | 6.77 | `OMY_POINT_TRANSFORMER_SEEDS_RESULTS.md` |
| geometry PN2 + hold-attach-depth (8 seed) | 3.59 | 3.58 | `OMY_OCCLUSION_POLICY_RESULTS.md` |
| geometry PN2 + hold-attach-oracle (상한) | 1.16 | 1.15 | 〃 |

- 정책 없이 geometry는 두 기준선을 넘지 못한다. 정책을 켜면 수치상 넘지만 **기준선에는 같은 정책을 적용하지 않았으므로 아직 공정한 비교가 아니다.**
- 같은 설정 재학습만으로도 rollout 결과가 수 mm 흔들린다(`OMY_FRAME_GATE_RESULTS.md` 5절: 재학습 geometry 9.48 / 11.72 / 6.15 vs PT 실험 PN2 s42–44 평균 4.08). 원인은 완전 가림 clip의 확률적 실패다.
- 정책(oracle)을 켜면 PT − PN2 차이의 seed 간 표준편차가 5.97 → 0.08 mm로 줄었다. **아키텍처 비교는 가림 정책을 켠 조건에서 해야 차이가 보인다.**

## Phase 0. 기준 구조가 기준선을 이기게 하기 (최우선)

### 0-A. 하나의 표로 다시 집계 (GPU 없음)
- FP, kinematic-refine, visual-ft, cad-only, geometry PN2(8 seed)를 같은 val16·지표·두 init으로 한 표에 모은다. 기존 출력만 읽는다.
- 첫 번째 컴퓨터의 출력은 읽기만 하고, 경로는 실제 확인 후 사용한다.

### 0-B. 공정한 비교: 기준선에도 같은 가림 정책 적용 (신규 구현)
- `evaluate_robot_tracker.py`의 `--occlusion-policy`는 현재 `--method learned`만 허용한다. `visual`(원본 FP refiner)과 `kinematic-refine`에도 허용하도록 확장하고 테스트를 추가한다.
- 비교 arm: FP+정책, kinematic-refine+정책, visual-ft+정책(3 seed 기존 checkpoint) vs geometry PN2+정책(8 seed).
- 해석:
  - geometry+정책 < FP+정책 → 학습된 로봇 분기의 기여가 정책 위에서도 남는다.
  - 둘이 비슷 → 개선은 정책(로봇 상태로 hold/attach 판단)에서 나온 것이다. 그 경우 논문 주장은 "로봇 상태를 쓰는 가림 처리"와 "부분 가림 회전 안정화" 두 갈래로 정리한다.

### 0-C. lost trap 해결 (신규 구현, 학습 없음)
- 후보:
  1. hold 최대 지속 시간을 넘으면 refine을 강제로 재개.
  2. 장시간 hold 후 재등록. mask 출처는 oracle-assisted 여부를 명시한다.
  3. 가시율을 예측 pose와 kinematic 전파 pose 양쪽에서 계산하고, 높은 쪽으로 판단.
- **임계값은 val16이 아닌 train86 일부 clip의 rollout에서 정한다**(val 튜닝 방지). 지금 쓰는 0.2 / 0.5 / 0.35 m도 train clip에서 다시 확인한다.
- 처리 시간도 줄인다(현재 +56%). 점 투영을 GPU로 옮기는 것이 후보.

### 0-D. 학습 쪽 개선 (진행 중인 작업과 합류)
- rollout 후보 학습(첫 번째 컴퓨터, 별도 계획서)이 끝나면 그 checkpoint에 0-C 정책을 얹어 평가한다. 두 효과는 따로 보고한다.

### Phase 0 종료 기준 (plan.json에 고정)
- 기준 구조 R = geometry PN2 + (선택된 정책) [+ rollout 학습]이 **같은 정책을 쓴 최강 기준선**보다 다음을 모두 만족:
  - oracle·registered init 모두 val16 평균이 낮다.
  - seed paired sign-flip p < 0.05.
  - 장면 그룹(완전 가림 / grasp / release / relative / partial) 중 1 mm 이상 나빠지는 그룹이 없다.
- 만족하면 R을 고정하고 Phase 1로 간다. Test16은 R과 기준선으로 이 시점에 한 번 평가할지 결정한다(사용자 결정).

## Phase 1. 아키텍처 ablation (R 고정 후)

### 공통 프로토콜
- 데이터: train86 / val16, 기존 cache. 학습: 기존과 동일(20 epoch, batch 4, 27,620 step, lr branch 1e-4 / head 1e-5, AdamW wd 0.01, clip 1). 원본 pretrained heads에서 시작. 새 모듈은 forked RNG로 초기화한다. 각 arm의 파라미터 수를 보고한다.
- Seed: 42–49 (8개). 잡음 바닥 측정을 위해 R 한 arm을 같은 seed로 2회 반복 학습한다.
- 평가: oracle + registered init. **주 지표는 Phase 0에서 고른 정책을 켠 상태**, 보조 지표는 정책을 끈 상태.
  - 보고 항목: clip-macro, 구간별(보이는 frame / 부분 가림 / 완전 가림 후 30 frame), 위치·회전 분리, lost, outcome, s/frame, 학습 시간.
- 통계: R 대비 seed paired, sign-flip. 같은 family 안에서는 Holm 보정을 적용한다. "효과 있음"은 보정 후 p < 0.05이면서 6/8 seed 이상 같은 방향일 때만 쓴다.

### Family A. 로봇 표현 (CAD 표현은 고정, 로봇 쪽만 교체)
지금은 로봇과 CAD 점이 하나의 encoder에 섞여 들어간다. 로봇 표현만 비교하려면 먼저 둘을 분리한 기준을 만든다.

| arm | 로봇 입력 | 묻는 질문 |
|---|---|---|
| A0 | 현재(로봇+CAD 혼합 PN2) | 기준 |
| A1 | CAD-PN2 + 로봇-PN2 분리, key/value에서 concat | 분리 자체의 효과 |
| A2 | **로봇 상태 MLP**: 관절각(10) + hypothesis 좌표계의 link6 pose → MLP → token 1–4개 | 점 형상 없이 상태만으로 충분한가 |
| A3 | **링크별 pose token**: 각 링크의 hypothesis 좌표계 pose + 링크 ID → 공유 MLP → 링크당 token 1개 | 구조화된 상태 표현 |
| A4 | **로봇 렌더링 CNN**: 로봇 표면점을 FP crop에 z-buffer splat한 mask / 상대 depth 이미지 → 작은 CNN → V와 같은 격자의 token | 이미지와 공간 정렬된 표현이 나은가 |
| A5 | 로봇 없음(cad-only, 기존) | 하한 |

- A4는 새 렌더러 없이 기존 로봇 표면점으로 만들 수 있다(신규 cache 필요, 생성 시간 측정).
  - V와 격자가 맞으므로 cross-attention 외에 token별 concat+MLP fusion도 함께 검토한다. 이 경우 fusion이 함께 바뀌므로 Family B와 구분해 표시한다.
- A2와 A3는 로봇 고유 입력이라 Phase 2의 다른 로봇으로 옮길 수 없다. 점·렌더 표현(A1, A4)과의 차이를 Phase 2에서 측정한다.

### Family B. Point encoder (전체 점 집합)

| arm | encoder | 비고 |
|---|---|---|
| B1 | **PointNet** (계층 없음, shared MLP + max pool → global + per-point token 일부) | 계층 구조가 필요한가 |
| B2 | PN2 | = R |
| B3 | PT (기존 구현 재사용) | 정책 켠 조건에서 재평가 |
| B4 | DGCNN 또는 Point-MLP 계열 1개 (선택) | 시간이 남으면 |

### Family C. Fusion (encoder는 PN2로 고정)

| arm | fusion | 초기화 |
|---|---|---|
| C1 | cross-attention residual (현재) | α = 0.01 |
| C2 | **concat**: pooled C를 각 V token에 붙여 MLP → residual | 마지막 층 0 |
| C3 | **FiLM**: pooled C → (γ, β)로 V 조절 | γ = 1, β = 0 |
| C4 | joint self-attention: [V; C] 위에 transformer 1층 | residual 0 |
| C5 | frame / constant gate (기존 결과 재사용, 정책 켠 조건에서 재평가) | g0 = 0.5 |

모든 arm은 초기 출력이 visual 경로와 같도록(identity 시작) 맞춰 공정성을 확보한다.

### 계산량 (두 번째 5080 실측 기준)
- 학습 1 run ≈ 8 분.
- 평가 1 job(16 clip) ≈ 7 분, 4개 병렬로 실효 ≈ 2 분.
- arm 하나(8 seed × 학습 + 2 init × 평가) ≈ 1.5 시간. 정책 on/off 둘 다 평가하면 ≈ 2 시간.
- A1–A4 + B1 + C2–C4 = 8 arm ≈ **16 시간**. A4는 cache 생성 시간이 추가된다.

### 실행 순서
1. A1(분리), C2, C3, B1: 구현이 가장 가볍다.
2. A2, A3.
3. A4: cache 필요.
4. 결과를 보고 C4, B4.

## Phase 2. 다른 로봇 팔과 데이터 확장

### 2-A. 로봇 일반화
- **선행 작업:**
  - OMY 고정값(effector link `link6`, 그리퍼 관절 `rh_l1`, 관절 이름, 링크 mesh)을 robot config로 분리한다.
  - 로봇마다 FK 감사(`OMY_FK_AUDIT_RESULTS.md` 방식)를 하고 export contract 버전을 올린다.
- 후보 로봇:
  - Franka Panda/FR3(평행 그리퍼, 가장 널리 쓰임)
  - UR5e + Robotiq 2F-85(기구학·그리퍼가 다름)
  - 여유가 있으면 Kinova Gen3 또는 xArm
  - 설치된 Isaac Sim 버전에서 asset을 실제로 확인한 뒤 확정한다.
- 실험:
  1. 로봇별 in-domain 학습·평가.
  2. **cross-robot zero-shot**: OMY로 학습 → Franka로 평가.
  3. 다로봇 학습 → 빠진 한 로봇에서 평가(leave-one-robot-out).
- 이 단계는 Phase 1 표현 비교의 핵심 시험대다. 점/렌더 표현은 로봇에 무관하게 옮길 수 있지만, 상태 MLP는 옮길 수 없다.
- 가림 정책의 gripper/effector 기준값도 로봇별로 다시 정해야 한다(train clip에서).

### 2-B. 데이터 확장
- **데이터 scaling curve:** train clip 25 / 50 / 100 %와 새로 생성한 200 %를 비교한다. 같은 step budget과 같은 epoch 두 조건에서 본다. split은 물리 parent 단위로 나눈다.
- **다양성 축:**
  - 물체 수: 대칭을 선언한 물체 포함. 현재 spin 실패는 대칭 정보가 없어서 생긴다.
  - 접촉 전환 짝(같은 가림, 다른 움직임 / slip / release; `OMY_RESEARCH_ROADMAP.html` 3절)
  - 카메라 시점과 조명
- 모델 크기 scaling(dim 256 / 512 / 1024)은 데이터 scaling 결과를 본 뒤에 한다.

## Phase 3. 다른 모델에 적용

- 가장 먼저 옮길 것은 **가림 정책**이다. 학습이 없고 모델에 무관하다.
- 후보 backbone: se(3)-TrackNet, DeepIM(로드맵 6절).
- 각 backbone 안에서 다음 세 가지를 같은 데이터·budget으로 비교한다.
  - 같은 데이터로 fine-tune
  - + 로봇 분기
  - + 정책
- 주장은 "각 backbone에서 따로 학습해도 이득이 난다"까지로 한정한다. weight를 그대로 옮길 수 있다는 주장은 하지 않는다.

## 일정 메모

- IPIU 2027 논문 마감은 2026-12-18이다(로드맵, 11-30 확인 기준).
- 그때까지 현실적인 범위는 Phase 0과 Phase 1 일부(가벼운 arm 4개)다. Phase 2–3은 ICROS 이후 범위로 둔다.
- 결과가 충분하지 않으면 마감에 맞춰 성공 주장을 만들지 않는다.
