# 오늘 밤 실행안: 기존 frame gate부터 검증

2026-12-01 · 구현/실험 지시서 · 아직 실행 결과 없음.
구현 브랜치: `feat/omy-frame-gate`. 시작 지시와 실행 완료 기준은 `OMY_GATE_CLAUDE_START.md`를 먼저 읽는다.
이 문서는 `OMY_FRAME_GATE_HANDOFF.md`의 실행 우선순위를 최신 재학습/실패 분석에 맞춰 구체화한다. 구조 세부사항은 해당 명세를 따른다. `OMY_PRELIMINARY_ARCHITECTURE.html`의 frozen-head·update gate는 이번 주 실험에 섞지 않는다.

## 1. 오늘 정할 구조

기존 geometry + frame scalar gate. 기존 PointNet++, point 수, 시각 CNN, loss, decoder를 유지한다.

```text
현재 RGB-D + 후보 렌더 → frozen CNN → V [B,L,512]
로봇 512 + CAD 256점 → PointNet++ → G [B,32,512]
C = CrossAttention(LN(V), LN(G), LN(G))
z = concat(LN(mean_tokens(V)), LN(mean_tokens(C))) [B,1024]
g = sigmoid(Linear128→1(GELU(Linear1024→128(z)))) [B,1]
F = V + alpha * (2*g)[:,:,None] * C
F → 기존 translation / rotation heads → 기존 decoder → 보정 pose
```

G를 robot_norm한 뒤 또 동일 norm을 반복 적용하지 않는다. 위 수식은 개념 표기이며 기존 forward_tokens의 한 번의 정규화 경로를 보존한다.

- Gate는 한 sample/refinement 호출당 하나. 모든 token과 두 head가 공유한다.
- 마지막 Linear weight/bias=0 → 초기 g=.5 → 2g=1. alpha=.01 유지. 공통 weight가 같으면 기존 geometry와 처음 출력이 같다.
- 2g는 0~2 배율로 감쇠/증폭을 허용한다. g는 calibrated confidence가 아니다.
- 학습: PointNet++, fusion, alpha, gate, 기존 두 heads. CNN은 frozen/eval.
- geometry velocity/validity는 기존처럼 0. GT visibility/contact, 미래 프레임 입력 없음.
- Gate가 0이어도 시각 보정은 계속된다. 원본 FP나 별도 visual-ft로 돌아가는 보장은 없다.

## 2. 질문과 비교군

재학습 geometry의 전체 오차 악화(5.82→9.12 mm)는 gate 필요성의 증명이 아니다. Partial/relative 이득과 드문 큰 실패가 공존하므로, 입력별 기하 강도 조절이 어떤 영향을 주는지 검증한다.

| Arm | 동작 | 역할 |
|---|---|---|
| geometry-none | F=V+alpha*C | 기존 기준선 |
| geometry-frame | 현재 V,C로 g 계산 | 주 실험 |
| geometry-constant | 같은 MLP에 항상 ones 입력 | 전역 scale/추가 모듈 대조 |

각 seed 42/43/44. constant는 동일 파라미터 수지만 유효 표현력까지 같은 대조는 아니다. Head 정책/alpha 초기값을 어느 arm만 바꾸지 않는다.

## 3. 오늘 밤 실행 순서

1. 최신 코드·현재 실행 상태·GPU 여유를 확인한다. 이미 구현한 gate가 있으면 중복 구현 대신 명세 차이를 기록한다. 기존 실행/output은 덮어쓰지 않는다.
2. 기존 인계서의 단위 검사와 2epoch smoke. 초기 출력 동일성, gradient, checkpoint 복원, 실제 rollout 경로를 확인한다. Smoke는 성능표에서 제외한다.
3. `geometry-none` 재학습 checkpoint 3개가 동일 train/val cache, 후보, 설정, pretrained 초기 heads, 선택 규칙을 썼는지 확인한다. 공통 초기화/데이터 순서를 재현하지 못하면 완전히 paired된 비교라고 부르지 말고 matched none을 재실행한다.
4. `geometry-frame` seeds42/43/44 순차 학습. 필요시 none도 먼저/같이 동일 순차 queue에 포함한다.
5. Frame/none의 oracle-init val16 rollout 평가. Best.pt는 기존 one-step validation 최소 기준으로 고정한다. Rollout 결과로 다시 선택하지 않는다.
6. `geometry-constant` seeds42/43/44 학습 및 같은 평가.
7. 추가 학습 없이 frame checkpoint의 g=.5 고정 및 g=0 branch-off rollout. 별도 분포 개입 진단으로 기록한다.
8. Registered-init 평가와 기존 인계서의 train-mean gate/로봇 교란은 후순위. 미완료면 미완료 상태를 표시하고 oracle 결과와 섞지 않는다.

실행시간은 GPU smoke와 실제 학습/rollout 속도로 산출한다. 5080 한 장에서 순차 실행하며 밤 안에 끝난다고 보장하지 않는다. 예산이 부족하면 4~5까지 우선하고 6 이후를 남긴다. Seed42 결과가 좋아야 나머지를 실행하는 식으로 성능 기반 중단하지 않는다. NaN·입출력 오류·예산 소진은 중단 사유와 로그를 남긴다.

## 4. 공통 설정

- Train pilot36+expansion50=86 clips, validation expansion16, test16 미개봉.
- 기존 재학습 temporal cache(5,523 train samples)를 재사용. Gate만 추가하므로 렌더 cache 재생성 불필요.
- 20epochs, batch4, branch/gate LR1e-4, heads LR1e-5, warmup0, AdamW weight_decay .01, clip norm1. 실제 재학습 run.json과 대조한다.
- 모든 arm 동일 pretrained 출발점. 이미 학습한 geometry에 gate를 붙여 추가20epoch하는 warm-start 실험이 아니다.
- Seed마다 공통 tensor 초기값 일치, gate 생성의 RNG 소비와 loader generator 분리, 데이터 순서 확인. GPU 완전 결정성 여부 기록.
- 주 평가 동일 초기 pose/stride/refinement 설정, frame0 제외, GT reset 없음, 동일 CAD surface 평가.
- 기존 visual-ft, FP, kinematic-refine과 비교하되 서로 다른 학습량/구조의 reference임을 명시한다.

## 5. 반드시 저장할 것

Loss와 checkpoint만 남기지 않는다. Per-frame/iteration g, alpha, ||alpha*2g*C||/(||V||+eps), 적용 전 후보와 적용 후 pose, translation error, rotation error, surface error를 남긴다. GT 오차는 평가 필드이며 gate 입력과 분리한다. 현재 RGB-D·CAD·관절 관측은 사용하되 GT pose/visibility/contact 없이 추론 가능한지도 확인한다.

네 미회복 실행은 box_full_occlusion_03(s42,s43), cylinder_grasp_transport_03(s44), cylinder_grasp_transport_05(s43). 같은 clip의 성공 seed와 함께 다음을 저장한다.

- 최초 지속 오류 이전 30frame부터 이후 60frame 및 재등장 구간의 GT/추정 위치·회전 시계열.
- 동일 hypothesis에 geometry/branch-off/visual-ft를 적용하는 one-step 진단. 모델마다 다른 후보로 비교하지 않는다.
- Render/observation crop, valid depth, crop 이탈, camera 보상한 실제/예측 motion.
- 기존 표의 final>50mm lost와 새 failure-analysis의 15연속 bad / recovered / spin / lost를 별도 열로 기록.

기존 네 validation 사례는 분석용이다. 해당 실패 pose를 학습 cache로 넣지 않는다. primary는 val16 전체 결과이며 사례만 골라 개선을 보고하지 않는다.

## 6. 오늘 추가로 학습할 우선순위

최우선 추가 학습은 constant gate 대조다. 새로운 기능은 늘리지 않아도 frame별 적응이 필요한지 확인할 수 있다.

그다음은 **rollout 후보 학습 준비**다. 아래 bank 생성/검증이 끝나기 전 무작정 학습 queue에 넣지 않는다.

1. Train86에서 고정 visual-ft와 geometry checkpoint로 자연스러운 closed-loop rollout을 수행한다.
2. 다음 프레임의 실제 시작 hypothesis를 기록한다. 현재 GT로 후보를 교정하지 않는다. GT는 supervision에만 사용한다.
3. 각 후보에 대해 render/crop/visual token/geometry points를 다시 생성한다. 이전 cache의 V에 새로운 pose만 붙이는 것은 오류다.
4. 모든 arm에 공유하는 versioned candidate bank를 만든다. 후보 producer checkpoint와 sampling seed를 기록한다.
5. 정상, 누적 drift, 가림, 재등장 사례를 포함하고, 극단 이탈의 제외/복구 규칙과 빈도를 공개한다. Invalid sample을 GT로 reset한 뒤 자연 회복으로 취급하지 않는다.

후속 2×2: geometry none/frame × 기존 후보/mixed 후보. Mixed의 초기 제안은 기존50%+rollout50%, train 내부에서만 조정. 각 cell은 같은 출발 checkpoint와 동일 추가 optimizer update 수를 사용한다. 기존 후보-only도 같은 횟수만큼 추가 학습한다. 이 단계에서 frozen-head/새 loss/temporal memory까지 동시에 바꾸지 않는다.

이는 오프라인 후보 재수집+one-step 학습이며 differentiable unroll이 아니다. 첫 비교 후 새 checkpoint로 train 후보를 다시 모으는 round를 검토한다. 계산 비용에는 candidate 수집·cache 생성도 별도 포함한다.

## 7. 오늘 보류할 구조

- Frozen visual-ft head: head 변화 원인 검증을 위한 별도 실험. 초기 alpha0/warm-start 등 현재 계획과 다르다.
- Update gate / prior routing / 재등록: pose 변화만으로 49% 오경보가 있어 신호 정제와 train-only label 설계가 필요하다.
- PointNet++ 교체, translation/rotation gate 분리, 큰 temporal model: 네 실패의 오류 순서를 확인한 뒤 결정한다.

## 8. Claude에 맡길 범위와 완료 보고

`OMY_FRAME_GATE_HANDOFF.md`를 구현 명세로, 이 파일을 오늘의 실행 순서로 사용한다. 명세의 신규 CLI/runner는 현재 문서에 제안된 인터페이스이며, 구현 전 실행 가능한 명령으로 가장하지 않는다. 구현한 뒤 정확한 명령·resolved plan·코드 SHA를 기록하고 dry-run을 확인한다.

보고서에는 구현/테스트 상태, 재사용 baseline 근거, 완료/미완료 run, seed별·조건별 평가, gate 개입, 기존 네 실패의 변화와 새로운 실패를 포함한다. Gate가 성공했다는 결론은 측정 전 쓰지 않는다. 이 인계 문서 작성 자체는 로컬 GPU 실행을 시작하지 않는다.
