# Rollout 후보 학습: 첫 비교 설계 및 Claude 인계

2026-12-01 · 설계안 v0.1 · 기준 코드/결과 `baab4ac`.
현재 실행 중인 분석·후보 생성·학습 job을 종료하거나 변경하지 않는다. 이 문서는 그 작업이 끝난 뒤 이어서 구현/검증할 계획이며, 새 GPU 작업을 시작했다는 뜻이 아니다.

## 1. 이번에 답할 질문

기존 geometry가 실제 추적에서 만드는 누적 오류 상태를 학습에 포함하면, 기존 GT 기반 후보 학습보다 closed-loop 추적이 안정적인가?

우선 PointNet++ geometry, gate=none을 유지한다. Gate, Point Transformer, frozen-head, branch dropout, 새 loss를 동시에 추가하지 않는다. 현재 작업에 gate 결과가 포함되어 있더라도 이것은 새로운 학습 방식 실험이며 결과를 합쳐 gate의 효과라고 부르지 않는다.

## 2. 개념: rollout과 학습은 별개다

현재 previous 학습 후보:

```text
이전 GT pose → 현재 카메라 좌표계 변환 → 위치/회전 perturbation
→ 현재 RGB-D와 후보 렌더 → 한 번 보정 → 현재 GT와 loss
```

새 후보의 출처:

```text
Train clip frame0에 초기 pose 제공
→ 모델이 frame1 추적 → 그 예측으로 frame2 시작 → 계속 반복
→ 각 frame의 refinement 직전 후보를 저장
→ 저장된 후보에 맞는 특징을 다시 만들고 GT 보정을 학습
```

Rollout은 모델을 연속 실행하는 과정이지 그 자체가 학습은 아니다. 첫 실험은 후보를 오프라인으로 수집한 뒤 기존 one-step loss로 학습한다. 전체 영상의 gradient를 이어가는 differentiable unroll도, temporal memory 추가도 아니다.

## 3. 진행 중인 작업과 연결하는 방법

현재 5080의 실제 job 목록과 output을 먼저 확인한다. Git에서 확인한 코드에는 완성된 rollout 후보 bank가 없으므로 존재/완료를 추측하지 않는다.

- 이미 후보를 생성 중이면 아래 규약과 manifest를 대조한다. 일치하는 부분은 재사용하고 차이는 새 버전으로 보존한다.
- 지금 작업이 val16 실패 분석이면 분석 결과만 참고한다. 그 validation 후보를 training bank로 전환하지 않는다.
- 기존 output/cache/checkpoint를 수정하거나 덮어쓰지 않는다. 구현은 현재 실행 코드와 분리한 checkout/worktree에서 하고 새 experiment ID를 쓴다.
- 이 문서의 신규 script 이름과 옵션은 구현 요구사항이며, 이미 실행 가능한 CLI로 제시하지 않는다.

## 4. Candidate bank v1 수집 규칙

### 데이터·producer

- Train pilot36+expansion50=86 clips만 수집. Val16은 기존 검증/평가, test16 미개봉.
- 고정된 재학습 visual-ft seed42와 matched geometry-none seed42를 producer로 사용하는 것을 v1 기본값으로 제안한다. 둘의 정확한 checkpoint SHA/선택 규칙을 수집 전에 고정한다. validation rollout 성능으로 유리한 producer를 고르지 않는다.
- 이 bank를 모든 learner seed 42/43/44와 비교군이 공유한다. producer seed와 learner seed는 다른 역할이다. producer가 train 데이터를 학습한 사실은 정상이며, train에서도 충분한 오류가 생성되는지는 별도 점검한다.
- 두 producer가 만든 후보의 비율을 같게 한다. 후보 pool을 만든 뒤 성능에 따라 좋은 producer만 남기지 않는다.

### 추적 규약

- 최초 주 실험은 frame0 GT 초기화를 명시적으로 사용한다. 이후 GT reset, GT 기반 조기 재초기화, GT 기반 후보 수정 없음. 이것은 oracle-first-frame 조건이며 완전 GT-free 추적이 아니다.
- 기존 oracle 평가와 같은 카메라 보상·렌더·refinement 횟수(현재 2회)·mask 정책으로 모든 프레임을 연속 실행한다.
- 저장할 후보는 각 프레임의 **첫 refinement 직전** pose다. 두 번째 refinement 중간 pose와 최종 예측을 혼동하지 않는다. 중간 후보 추가는 별도 후속 실험.
- 후보는 현재 camera frame의 T_camera_mesh. 기존 평가기의 실제 refine callback 입력을 기록해 propagation/카메라 변환을 이중 적용하지 않는다.
- 연속 실행은 모든 frame에서 하고, cache anchor는 기존 sample_records와 동일한 frame을 사용한다. stride5라고 5프레임 간격으로 추적 자체를 수행하지 않는다.
- 동일 frame에서는 GT label이 같더라도 후보에 따른 렌더·crop·geometry 좌표는 달라진다.

### 유효성·극단 실패

Nonfinite, 잘못된 homogeneous pose, 렌더 불가능/비양수 depth, crop 생성 실패는 reason code와 함께 보존한다. 조용히 GT pose로 대체하지 않는다. 화면 밖 후보와 극단 drift는 관측만으로 복구 불가능할 수 있다. renderer가 지원하지 않으면 invalid로 기록하고 재등록 과제로 남긴다.

GT 오류가 크다는 이유만으로 임의 삭제하지 않는다. 오류 크기는 bank 분포 진단에만 사용한다. GT로 필터링/난이도 sampling을 추가하려면 별도 설정과 대조군으로 기록한다.

## 5. 특징 cache와 provenance

저장한 후보별로 현재 RGB-D, 해당 후보 CAD 렌더, crop, visual token V, 해당 hypothesis 좌표계의 robot/CAD point features를 모두 다시 생성한다. 기존 V에 pose만 바꿔 붙이는 것은 금지한다.

Frozen visual encoder는 동일 FP weight를 사용한다. Producer의 학습된 heads를 learner의 초기 heads.pt로 잘못 저장하지 않는다. Learner는 동일 원본 pretrained heads에서 출발한다.

Manifest에는 sequence/parent/split/frame/timestamp, producer/checkpoint SHA, input hypothesis, camera transform, inference settings, cache semantic version, CAD/encoder/data hashes, invalid reason, file checksum을 남긴다. producer 최종 pose는 진단용 별도 필드로 저장한다.

작은 표본에 대해 producer의 실제 첫 refine 입력과 cache 생성에 쓴 pose가 같은지 확인하고, 재생성 token/geometry feature가 동일 조건에서 일치하는지 검사한다. GT label을 제거해도 후보 생성과 입력 구성은 동작해야 한다(frame0 초기화 파일은 별도).

## 6. 첫 학습 비교: 기존 perturbation을 대체하지 않고 섞는다

| Arm | Architecture | 후보 |
|---|---|---|
| P | PointNet++ geometry, gate none | 기존 previous-GT + perturbation 100% |
| M | 완전히 동일 | 기존 50% + 실제 rollout 후보 50% (목표 비율) |

모든 arm은 같은 원본 pretrained heads 및 seed별 동일 branch 초기 weight에서 처음부터 학습한다. 추가 학습/warm-start를 섞지 않는다. 이미 학습된 모델에 이어서 하는 방식으로 바꾸려면 두 arm 모두 동일 checkpoint와 동일 추가 budget으로 별도 실험을 정의한다.

### 샘플 순서·budget 통제

- 원래 train manifest anchor(frame) 목록을 sampling 기준으로 유지한다. 같은 seed/step에서는 P와 M이 같은 frame 목록을 받는다.
- Batch4에서 M의 두 slot만 해당 frame의 rollout 후보로 바꾼다. Producer는 사전 고정 RNG로 균형 선택한다. 나머지 두 slot은 기존 후보. P는 네 slot 모두 기존 후보.
- 어떤 anchor에 유효한 rollout 후보가 없으면 해당 slot의 기존 후보를 유지하고 fallback을 로그한다. 따라서 실제 혼합 비율은 50% 이하일 수 있다. frame/condition별 유효율과 실제 비율을 보고하고 50%라고 가장하지 않는다.
- Invalid가 많으면 본 학습 전에 bank 품질을 검토한다. 차이를 숨기려고 val 결과를 보면서 sampling을 바꾸지 않는다.
- 기존 5,523 samples, batch4, 20epochs의 default drop_last=False 기준 **27,620 optimizer steps**를 두 arm에 동일하게 사용한다. 샘플을 두 배로 만들어 동일20epoch를 돌리지 않는다.
- LR branch1e-4/head1e-5, AdamW wd .01, gradient clip1, warmup0, loss·decoder·기존 dropout 유지. 기존 run과 실제 옵션을 대조해 plan에 확정한다.
- 동일 sample 순서, 공통 parameter initialization, learner dropout RNG를 통제한다. Bank 선택 RNG는 learner global RNG와 분리한다.

최소 본 실험은 2arms×3seeds=6회. 기존 geometry checkpoint는 reference일 뿐, sampling/초기화까지 동일성 확인 없이 paired baseline으로 대체하지 않는다.

## 7. Dropout은 이번에 바꾸지 않는다

현재 CachedHeads의 TransformerEncoderLayer는 별도 dropout 인자 없이 PyTorch 기본 dropout(0.1)을 사용하며, fusion MultiheadAttention dropout은 0이다. 구현 환경의 실제 module 값을 기록한다. 기존 train/eval 동작은 유지한다.

- Perturbation: 입력 pose에 오류를 만듦.
- Dropout: 학습 중 내부 activation 일부를 끔.
- Rollout 후보: 모델이 실제로 만든 오류 분포를 입력으로 사용함.

서로 대체하는 기능이 아니다. 이번에 dropout 확률·branch dropout까지 바꾸면 개선 원인을 구분할 수 없다. Rollout 학습의 효과를 확인한 다음 기존 dropout 대 변경 dropout을 독립 대조한다. Branch dropout은 모달리티 의존성 완화 가설이며, 완전 가림에서 시각 업데이트를 멈추는 기능이 아니다.

## 8. 평가·성공 해석

- One-step validation은 기존 val16 cache로 유지하고 최소 loss best.pt를 선택한다. 이 기준 자체의 한계는 기록하지만 이번에 동시에 바꾸지 않는다. 마지막 checkpoint 평가는 보조 진단이며 좋은 epoch 사후 선택 금지.
- Oracle-init val16, same saved poses, 동일 refinement/crop/mask, frame0 제외, GT reset 없는 rollout을 primary로 사용한다. Registered-init은 보조.
- 전체 clip macro surface error, seed별 paired M−P, 조건/물체/clip별 error, translation/rotation, bad-frame fraction을 보고한다.
- final surface>50mm lost와 failure-analysis의 15연속 bad/recovered/spin/lost는 별도 열로 유지한다. 실패 4사례뿐 아니라 새로운 실패도 보고한다.
- 동일 checkpoint 두 번 평가해 반복성 확인. 비결정성이 남으면 같은 seed 재학습 변동을 구조 효과와 구분한다. 세 seed의 작은 차이를 곧바로 일반적인 개선으로 주장하지 않는다.
- 목표는 partial의 기존 이득을 유지하며 큰 실패 또는 오류 지속시간을 줄이는 것. One-step loss가 좋아진 것만으로 성공이라 하지 않는다.

다음 단계는 동일 후보 학습을 visual-ft에도 적용하는 비교다. 일반적인 학습 분포 개선인지 로봇 기하가 추가로 도움이 되는지 분리한다. 그 뒤에 gate 또는 Point Transformer와 결합한다.

## 9. 구현·검증·실행 순서

1. 현재 job 완료 후 실제 산출물과 provenance 검사.
2. Train clip 2개에서 후보 추출 smoke: 이전 예측→현재 시작 pose 연결, camera 규약, no-GT reset 검사.
3. 작은 bank 재생성 smoke: hypotheses/V/points/target 대응, dropout eval 여부, invalid 기록 검사.
4. 동일 anchor sampler와 50% 목표 mixing 검사, optimizer step/학습 재개 RNG 검증.
5. P/M 각각 짧은 학습과 실제 rollout smoke. baseline 코드 동작 유지 확인.
6. Train86 bank를 고정하고 통계·생성 실패율·크기·시간 기록. plan 확정 및 commit.
7. 6개 run 순차 학습·oracle 평가. 의미 있는 오류는 로그 보존 후 수정·재검증; 성공 output 덮어쓰기 금지.
8. 보고서 `OMY_ROLLOUT_CANDIDATE_RESULTS.md`에 결과·실제 명령·미완료 항목 기록. 대용량 bank/checkpoint는 Git에 넣지 않는다.

구현 script 이름은 기존 코드 구조를 검토해 정하고 dry-run/execute, 단계별 상태, 재시작 skip 검증을 제공한다. 이 설계안에는 아직 존재하지 않는 명령을 실행 가능하다고 적지 않는다.

## 10. 남겨둘 후속 질문

- Train에서도 누적 오류가 충분히 생기는가? 부족하면 독립적인 train 초기 pose perturbation rollout을 추가하는 별도 bank를 설계한다.
- 고정 producer bank로 새 learner의 실패를 커버하는가? 첫 round 후 필요시 train-only 재수집 round를 추가한다.
- one-step 회복 학습으로 부족한가? 그때 short unroll이나 update/recovery controller를 검토한다.
- 시각적으로 관측 불가능한 상태를 loss만으로 맞추도록 요구하고 있지 않은가? 완전 가림은 기구학/시간 정보와 관측 가능성의 별도 한계가 있다.

출발점: 모델이 유도하는 입력 분포를 학습에 반영한다는 관점은 DAgger(AISTATS 2011, https://arxiv.org/abs/1011.0686)와 관련된다. 본 제안은 오프라인 후보 수집이며 DAgger 자체의 구현 또는 이론 보장을 주장하지 않는다.
