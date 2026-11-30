# Claude 실행 지시: frame gate 구현부터 학습·평가까지

2026-12-01. 사용자가 기존 frame gate 방향을 선택하고 구현, 테스트, 이어지는 학습·평가를 요청했다. 준비 설명에서 끝내지 말고 5080 환경에서 아래 순서대로 진행한다. 이 파일은 구현 코드가 아닌 실행 인계서다.

## 1. 브랜치와 읽을 문서

작업 브랜치는 `feat/omy-frame-gate`, 분기 기준은 `feat/omy-training-ready`의 `a0ab1ac`이다. 기존 결과 브랜치에 모델 변경을 직접 넣지 않는다.

기존 checkout에 다른 작업이나 실행 중인 job이 있으면 건드리지 말고 별도 checkout/worktree를 사용한다. 데이터/cache/pretrained weights는 기존 경로를 참조하고 중복 복사하지 않는다. 자기 checkout의 변경 사항과 충돌 여부를 먼저 확인한다.

읽는 순서:

1. `docs/OMY_GATE_CLAUDE_START.md` — 실행 범위와 이번 리뷰 보완.
2. `docs/OMY_GATE_OVERNIGHT_PLAN.md` — 오늘의 우선순위, 데이터, 평가.
3. `docs/OMY_FRAME_GATE_HANDOFF.md` — 정확한 모델 및 CLI 구현 명세.
4. `docs/OMY_EXPANSION_EVAL_RESULTS.md`, `docs/OMY_FAILURE_ANALYSIS.md` — 기존 결과와 지표 정의.

충돌 시 본 파일의 최신 운영 지침과 overnight 계획을 우선한다. 예비 HTML에 있는 frozen-head, alpha=0, update gate는 별개 연구안이며 이번 구현에 포함하지 않는다.

## 2. 고정할 모델

- 기존 geometry 모드 유지; CNN frozen/eval, PointNet++/fusion/alpha/heads 학습.
- `fusion_gate=none|frame|constant`; frame은 pooled V,C의 LN → concat1024 → Linear128 → GELU → Linear1 → sigmoid.
- gate 마지막 Linear weight/bias=0. alpha=.01. `F = V + alpha * (2*g) * C`, g=.5에서 기존 none 출력과 일치.
- constant는 동일 gate MLP에 ones 입력. 기존 baseline은 gate 없는 none.
- GT visibility/contact/pose 및 미래 정보는 gate 입력 금지. RGB-D 관측은 당연히 필요하다.
- 학습 시작점은 동일 pretrained FP heads, geometry checkpoint에 이어서 학습하는 warm-start가 아니다.

## 3. 리뷰에서 보완한 구현 요구사항

### RNG와 baseline 재사용

Gate 생성은 독립 RNG scope로 처리하고 공통 layer tensor 초기값을 검증한다. DataLoader generator와 학습 dropout RNG를 구분하고 재현 정보를 남긴다. loader 순서를 새 방식으로 바꾸면 과거 baseline과 동일한 실험이라고 가정하지 않는다. 동일성을 입증하기 어렵다면 matched none 3개를 새로 학습한다. 구 baseline은 reference로 남긴다.

Resume checkpoint에는 새 DataLoader generator 상태도 저장/복원한다. 실제 사용하는 CPU/CUDA 및 Python/NumPy RNG를 모두 검토한다. 중단 후 이어가기와 연속 실행이 일치하는지 작은 deterministic CPU fixture로 검사한다. 기존 resume 코드에 필드가 없다면 legacy 동작을 명확히 구분한다.

### Checkpoint와 gate 진단

모든 학습/평가 로딩 경로를 검색해 architecture metadata로 모델을 복원한다. 신규 frame weight를 none 모델에 `strict=False`로 억지 로딩하지 않는다. 기존 checkpoint에 metadata가 없는 경우만 legacy none으로 처리한다. 캐시 identity는 gate 유무와 무관하므로 동일 캐시를 사용한다.

기존 forward 출력의 trans/rot 계약을 유지하고 diagnostics는 선택 옵션으로 제공한다. Gate 통계는 detach해서 저장하며 batch graph를 누적하지 않는다. 고정 gate override는 raw g(0..1)인지 effective multiplier(0..2)인지 명확하게 한다. 이번 진단은 raw g=.5와 0이다. 로그와 checkpoint에 override를 학습 구조와 구분해 기록한다.

### 비교 조건

Oracle/registered 초기 pose는 모든 arm이 같은 저장 파일을 사용한다. source/hash, refinement 횟수, camera와 mask 조건, frame0 제외 규칙을 plan에 기록한다. 등록에 oracle visible mask를 쓰는 경우 표시한다. Best.pt 선택은 기존 one-step validation loss. 롤아웃을 보고 epoch를 바꾸지 않는다.

선택한 seed의 좋은 결과만 보고하지 않는다. 실패 분석의 lost와 기존 final>50mm lost를 다른 필드로 쓴다. 새로운 threshold를 val16에 맞춰 최적화하지 않는다. Test16은 미개봉.

## 4. 구현 → 테스트 → 실행

1. 현재 환경·데이터·weights·cache·실행 중인 GPU job을 확인한다. 유료 AWS 자원은 생성하지 않는다.
2. 모델/CLI/metadata/로깅/runner를 구현한다. 기존 테스트와 신규 meaningful tests를 실행한다. 신규 테스트는 초기 none/frame/constant 출력 일치, gate broadcast, 2회 이상 update gradient, legacy load, save/load/resume, rollout 복원, GT 없는 입력을 포함한다.
3. 실제 렌더링을 포함한 소규모 GPU smoke 및 짧은 rollout을 수행한다. 학습-only 성공으로 통과시키지 않는다.
4. resolved plan.json과 실제 실행 명령을 저장한다. cache/weights/initial poses hash 및 코드 commit을 기록하고 구현을 commit한다. 코드가 바뀌면 해당 실행의 provenance를 보존한다.
5. 재사용 적격 baseline을 판정한다. 필요시 none 3seeds → frame 3seeds → oracle 평가 → constant 3seeds와 평가 순으로 순차 queue를 실행한다. 모든 run은 20epochs/batch4, LR branch1e-4/head1e-5, 공통 AdamW·clip 규칙이다.
6. 추가 학습 없는 gate=.5/0 rollout 진단을 진행한다. 이후 registered 평가를 수행한다. 기존 4개 실패 clip과 성공 seed의 원자료를 함께 분석한다.
7. 결과 보고서와 guide 28절을 갱신하고 같은 브랜치에 push한다. 모델/대용량 cache는 Git에 올리지 않고 checkpoint 위치·hash를 기록한다.

일반적인 버그 수정과 재검증 때문에 매 단계 사용자에게 승인을 다시 요청하지 않는다. 환경 blocker, 데이터 손상, 범위 밖 자원 요청 또는 사전 규칙을 바꿔야 하는 경우에는 정확한 blocker와 미완료 범위를 알린다. 성능이 나쁘다는 이유로 실험을 조용히 중단하거나 설정을 몰래 바꾸지 않는다.

## 5. 밤 사이 실행의 안정성

Runner는 dry-run/execute를 구분하고 완료된 동일 plan 작업만 skip한다. 실험 output 디렉터리는 새 ID를 사용한다. 실행 단계별 pending/running/completed/failed 상태, stdout/stderr, exit code, checkpoint·평가 파일 확인 결과를 기록한다. 프로세스가 살아 있다는 이유만으로 완료라고 기록하지 않는다.

5080에서 이미 사용하는 tmux 등의 세션 관리가 있으면 활용하고 exact attach 명령 및 로그 경로를 남긴다. 네트워크 세션이 끊겨도 queue가 유지되게 하되 다른 사용자의 GPU job을 종료하지 않는다. 오류는 무한 재시도하지 않는다. 수정 전 실패 로그를 보존하고 영향을 받은 단계부터 재검증한다.

남은 시간은 측정한 실제 속도로 추정한다. 밤 안에 완료를 보장하지 않는다. 자원이 부족하면 주 실험과 oracle 평가를 우선하고 나머지 pending을 명확히 기록한다. 임의의 조기 종료 성능 기준은 추가하지 않는다.

## 6. 이번 범위 밖의 추가 학습

Rollout 후보 학습은 candidate bank 생성 비용과 별도 2×2 대조가 필요하다. 이번 gate 구현·학습·평가를 먼저 끝낸다. 그 전에 새 모델, 추가 loss, frozen-head, alpha0, temporal memory, update gate를 함께 넣지 않는다. Train-only bank 설계 및 저장 공간 점검은 가능하지만 추가 학습을 현재 gate arm에 혼합하지 않는다.

## 7. 완료 산출물

- `docs/OMY_FRAME_GATE_RESULTS.md`: 설정, baseline 재사용 근거, 테스트, 정확한 명령, seed별·조건별 결과, gate 개입, 실패 사례, 한계.
- `docs/results/<gate_experiment_id>/`: resolved plan, provenance, 로그 요약, 표, 그림, 실행 상태.
- Guide 28절: 구현 전 설명을 실제 구현 상태에 맞춰 갱신하되 아직 측정하지 않은 성공을 쓰지 않는다.
- 최종 보고: branch/commit, completed/failed/pending 목록, GPU queue 상태, 결과 경로. 실행을 걸어둔 상태와 완료를 구분한다.

## 참고 근거

- Selective Sensor Fusion for Neural Visual-Inertial Odometry (CVPR 2019): https://arxiv.org/abs/1903.01534
- Gated Multimodal Units for Information Fusion (2017): https://arxiv.org/abs/1702.01992

입력별 선택적 융합 원리의 근거이며, 우리의 scalar gate와 2g 초기화가 pose tracking에서 검증됐다는 뜻은 아니다.
