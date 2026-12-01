# 경량 Point Transformer 기하 encoder: 구현·실험 설계

2026-12-01 · 설계 v1 · 구현·학습·평가 완료(두 번째 5080, `omy_point_transformer_001`): 결과 `OMY_POINT_TRANSFORMER_RESULTS.md`, 실제 실행 기록 `OMY_POINT_TRANSFORMER_MACHINE2.md`.
브랜치 `feat/omy-point-transformer`, 분기 기준 `2336e36`.
시작 문서: `OMY_POINT_TRANSFORMER_RUNBOOK.md`.

## 1. 질문과 범위

같은 관측/후보/로봇·CAD 점에서, 학습 가능한 국소 attention 집계가 기존 PointNet++-style MLP+max 집계보다 pose tracking에 도움이 되는가?

첫 GPU의 rollout 후보 학습과 독립이다. 이번에는 기존 previous-GT+perturbation cache, geometry mode, fusion_gate=none을 사용한다. 새 dropout, pretrained point weights, motion 입력, rollout 혼합, frozen-head, 새 loss를 추가하지 않는다.

명칭은 **PTv1-inspired local vector-attention encoder**로 한다. Point Transformer 논문의 전체 backbone이나 PTv2/PTv3를 재현했다고 쓰지 않는다. 현재 baseline도 독립 구현 PointNet++-style이다. 본 실험은 두 개의 소형 encoder를 비교하며 논문 전체 간 순위를 주장하지 않는다.

## 2. 입출력과 고정할 요소

입력 `[B,768,11]`: robot512 + CAD256. xyz는 후보 pose 좌표계/물체 diameter로 정규화; normal, velocity, robot flag, velocity-validity의 기존 규약 유지. Geometry의 velocity/validity zeroing은 공통 forward 경로에서 수행한다.

출력 `[B,32,512]`: 기존 residual cross-attention과 pose heads가 그대로 받는다.

고정: FPS center selection, 단계당 중심 수128/32, width64/128, 각 중심에서 가까운 최대16개 이웃과 radius .15/.35, 최종 Linear128→512, 중심 좌표 positional MLP3→512→512. 반지름 단위는 정규화 좌표다. PointNet++와 새 encoder는 같은 입력이면 같은 중심·이웃 mask를 사용한다.

## 3. 선택한 구체적인 구조

기존:

```text
xyz + feature8
→ FPS128 / local MLP(상대xyz+feature) / max → width64
→ FPS32 / local MLP / max → width128
→ project512 + position(center) → 32 tokens
```

제안: 두 SetAbstraction의 지역 집계를 local vector attention으로 교체한다.
각 단계의 입력 xyz `[B,N,3]`, feature `[B,N,D]`, 출력 width W에 대해:

```text
centers_idx = 기존 FPS(xyz, count)
centers = gather(xyz, centers_idx)
idx, valid = 기존과 동일한 topk16 + radius mask
h = GELU(LayerNorm(Linear(D,W)(features)))
hc = gather(h, centers_idx)
hj = gather(h, idx)
delta = Linear(W,W)(GELU(Linear(3,W)(centers - neighbor_xyz)))
logits = Linear(W,W)(GELU(Linear(W,W)(Q(hc) - K(hj) + delta)))
logits[invalid] = -inf
attention = softmax(logits, dim=neighbor)  # 채널별 이웃 가중치
aggregate = sum_neighbors(attention * (Value(hj) + delta))
output = GELU(LayerNorm(Linear(W,W)(aggregate) + hc))
```

Q/K/Value는 독립 Linear(W,W). 모든 bias 사용, 새 dropout=0. center는 원래 점의 subset이므로 radius 내 유효 이웃이 적어도 하나 있어야 한다. all-invalid면 조용히 NaN 대신 계약 오류를 낸다. 이웃 softmax 축은 feature 채널이 아니라 이웃 축이다. 첫 단계 D=8,W=64,count128; 둘째 D=64,W=128,count32.

상대 좌표 부호는 위 정의로 고정한다. 새 attention이 기존 positional embedding을 대체하지 않는다. 새 encoder의 radius 이웃 제한은 물리 접촉을 의미하지 않는다.

순수 PyTorch reference 구현을 사용한다. 새 pointops, spconv, FlashAttention, Triton 패키지를 도입하지 않는다. 이것은 계산량/호환성 선택이며 더 최신 PT 구현보다 우수하다는 주장이 아니다.

추가 layer로 baseline보다 parameter 수가 늘 수 있다. encoder/전체 trainable parameter, peak allocated/reserved VRAM, train step·rollout latency를 실측한다. 동일 token 수를 동일 모델 용량으로 표현하지 않는다. 개선이 확인되면 widened MLP baseline 등 용량 대조를 후속으로 고려한다.

## 4. 코드 통합

- `model.py`: 기존 RobotEncoder 보존; 별도 LocalVectorAttentionAbstraction / PointTransformerEncoder 도입. 공통 FPS/gather/grouping은 동작 변경 없이 재사용 가능.
- `point_encoder=pointnet2|point_transformer_local` 별도 옵션. mode와 gate에 encoder 이름을 섞지 않는다. 기본은 pointnet2.
- `trainer.py`, `train_robot_refiner.py`, 모든 evaluator/runner/모델 생성 경로에 옵션·metadata를 전달한다.
- Architecture metadata에 encoder 종류/version/width/count/radius/neighbors/상대좌표 convention을 저장한다.
- 기존 gate-only metadata 및 metadata 없는 checkpoint는 정확히 기존 pointnet2로 해석한다. 정규화된 metadata 비교를 사용하되 unknown/mismatch는 실패시킨다. 새 모델을 legacy로 strict=False 로딩하지 않는다.
- 기존 cache는 그대로 재사용하고 encoder model identity와 cache identity를 분리한다.
- 학습 시작 전에 공통 FP heads, fusion normalization/attention, alpha, project/position의 shape가 같은 weight를 공통 seed state에서 복사해 paired 초기화를 만든다. Encoder 고유 layer는 독립 RNG로 초기화한다. 모델 구조가 다르므로 encoder 전체 출력/weight의 초기 동일성은 요구하지 않는다.
- Gate 코드와 기존 checkpoint 재현을 깨뜨리지 않는다.

## 5. 학습 설계

두 번째 5080에서 baseline과 제안 모델을 모두 실행한다. 첫 GPU의 결과는 reference이며 직접적인 paired control 대신 쓰지 않는다.

| 항목 | 고정값 |
|---|---|
| arms | pointnet2 / point_transformer_local |
| seeds | 42,43,44 |
| train | pilot36 + expansion50 = 86 clips, 기존 cache5,523samples |
| validation | expansion16, 기존 cache/원본 데이터 |
| test | 16개 미개봉 |
| epochs/batch | 20 / 4, drop_last=False |
| optimizer | AdamW wd .01, betas(.9,.999), eps1e-8 |
| LR | encoder/fusion1e-4, heads1e-5 |
| grad clip / warmup | norm1 / 0 |
| trainable | point encoder, fusion, alpha, 두 heads |
| frozen | FP encodeA/encodeAB, eval 유지 |
| selection | one-step validation surface loss 최소 best, 동률 첫 epoch |

두 arm 모두 원본 pretrained heads에서 시작한다. 기존 geometry checkpoint를 새 encoder의 warm-start로 쓰지 않는다. 공통 cache/anchor 순서·dropout RNG를 통제하고 RNG state를 checkpoint에 저장한다. 기존 head dropout 유지. 학습 환경의 실제 옵션을 resolved plan에 기록한다.

각 arm 27,620 optimizer step이 기대되나 실제 cache length/drop_last를 검증한 뒤 확정한다. 파라미터/연산량은 다르므로 동일 compute 비교라고 부르지 않는다. Smoke와 speed 측정은 본 성능표에서 제외한다. 한 seed의 결과가 좋을 때만 나머지를 돌리는 선택은 하지 않는다.

## 6. 평가

Oracle-init val16 primary, registered-init 보조. 같은 초기 pose 파일, refinement2, frame0 제외, GT reset 없음, CAD4096/seed2026. 등록에 oracle visible mask를 사용한 조건을 명시한다.

전체 clip macro surface error와 seed별 PT−PN2 paired delta, 조건/물체/clip별 결과를 보고한다. Translation/rotation, bad fraction, final>50mm lost와 실패분석의 15연속bad/recovered/spin/lost를 분리한다. 기존 불안정 clip의 성공·실패가 바뀐 것인지 다수 clip에 이득이 있는지도 본다.

동일 baseline checkpoint를 두 번 평가해 환경 내 반복성을 확인한다. 수치가 변하면 그 사실과 clip별 영향을 기록한다. 첫 GPU와 exact bit 일치를 보장하지 않는다. test16이나 val16에 맞춰 구조/threshold를 계속 고르지 않는다.

## 7. 필수 테스트

1. PN2 default와 legacy checkpoint 출력 회귀, 기존 전체 테스트.
2. 새 encoder shape B1/4, P768 및 이웃 수보다 작은 P, finite 출력·backward, all-invalid 계약.
3. 고정 neighbor tensor의 attention weights가 이웃 축에서 채널별 합1, masked weight0. 작은 명시적 계산 reference와 비교.
4. Duplicate point / 거리 tie에서 동작 기록. 입력 permutation에 대한 무조건적인 bit 불변 테스트는 FPS/topk tie 때문에 요구하지 않음. 비동률 조건 및 동일 indices fixture로 equivariance 점검.
5. Center/neighbor mask가 baseline과 일치, sample별 독립성, radius 단위 검증.
6. Encoder gradient와 weight update, CNN 불변, heads 공통 정책 유지.
7. Save/load/resume 및 평가기 복원, 잘못된 encoder metadata 실패.
8. 실제 데이터 2epoch smoke와 renderer 포함 rollout. 학습-only 성공으로 완료 처리하지 않음.

## 8. 근거 및 한계

- Point Transformer (ICCV 2021): https://arxiv.org/abs/2012.09164 — 상대 위치와 국소 vector attention 원리 참고. 위 소형 집계 블록은 우리 용도의 변형이다.
- PTv2: https://arxiv.org/abs/2210.05666 — grouped attention/partition pooling; 이번 구현에 포함하지 않음.
- PTv3: https://arxiv.org/abs/2312.10035 — serialization과 규모 확장; 이번 구현에 포함하지 않음.
- 최신 공식 PTv3 패키지는 torch>=2.10 요구: https://github.com/Pointcept/PointTransformerV3 . 현재 동작 FP 환경을 업그레이드하며 설치하지 않는다.

공개 연구의 segmentation/classification 개선이 우리 pose tracking 개선을 보장하지 않는다. 완전 가림의 관측 불가능성이나 누적 오류 분포 차이는 encoder 교체만으로 해결되지 않을 수 있다.
