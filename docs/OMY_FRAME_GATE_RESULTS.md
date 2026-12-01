# 프레임별 geometry gate 결과 (omy_frame_gate_002)

2026-12-01 · 실행 완료(57/57 작업, 실패 0) · 브랜치 `feat/omy-frame-gate`.
명세: `OMY_FRAME_GATE_HANDOFF.md`. 실행 순서: `OMY_GATE_OVERNIGHT_PLAN.md`. 시작 지시: `OMY_GATE_CLAUDE_START.md`.
원자료: `docs/results/omy_frame_gate_002/`. 체크포인트는 Git에 올리지 않았고, 위치와 해시는 아래 "재현"에 적었습니다. **Test 16은 열지 않았습니다.**

## 한 줄 요약

- **frame gate는 학습 중에 실제로 상황에 맞춰 움직였습니다.**
  - 물체가 거의 안 보일 때 g≈0.87~0.90, 잘 보일 때 g≈0.18~0.21입니다.
  - 가려지면 기하 정보를 키우고, 보이면 줄이는 방향입니다.
- **그러나 추적 성능은 좋아지지 않았습니다.**
  - 주 지표(validation 16, frame − none, 같은 seed)는 **+3.15 ± 7.16 mm**입니다. seed별로는 +11.3 / +0.3 / −2.1입니다.
  - constant − none은 **−0.35 ± 0.93 mm**입니다.
  - 두 차이 모두 아래에 적은 실행 간 변동 범위 안에 있습니다.
- **같은 설정을 다시 학습해도 rollout 결과가 크게 달라집니다.** 이게 가장 중요한 발견입니다. 몇 개의 불안정한 clip이 결과를 좌우하므로, 현재 validation 16개와 seed 3개로는 몇 mm 수준의 구조 차이를 가려낼 수 없습니다.

## 1. 구현과 검증

| 항목 | 상태 |
|---|---|
| 모델 | `fusion_gate=none\|frame\|constant` (`src/robot_conditioned_pose/model.py`). none은 기존 `F=V+αC` 경로를 그대로 씁니다. frame/constant는 `F=V+α(2g)C`이고, 마지막 Linear를 0으로 초기화해 g0=0.5입니다. |
| RNG | gate는 forked RNG 범위에서 만듭니다. 같은 seed면 공통 초기 tensor와 전역 RNG 상태(shuffle, dropout)가 none과 같습니다. CPU 테스트와 GPU smoke 모두에서 세 arm의 epoch 0 train 오차가 6.3716 mm로 같았습니다. |
| 체크포인트 | `architecture` metadata를 저장합니다. 이 정보가 없으면 legacy none으로만 읽습니다. 구조가 다르면 strict 로딩이 실패합니다. 재개 시 numpy/python RNG도 저장하고 복원합니다. |
| 평가기 | metadata로 구조를 복원합니다. `--gate-override`(raw g)를 지원합니다. `gate.jsonl`에 프레임 × 보정 반복마다 g, m, α, residual ratio를 기록합니다(GT 필드 없음). |
| 테스트 | `tests/test_frame_gate.py` 11개 포함, 전체 137 passed / 1 skipped. 확인한 항목: 초기 출력 일치, broadcast와 샘플 독립성, override 의미(g=0이면 heads(V), g=.5면 none 식, α<0에서도 성립), constant의 입력 무관성, 로깅 부작용 없음, 2회 update 후 gate 첫 층 gradient 발생, CNN 고정, metadata와 legacy, 재개 결과와 연속 실행 결과의 bit 일치, legacy none 학습과 동일. |
| GPU smoke | `omy_frame_gate_001`은 실패했고 기록을 보존했습니다(`docs/results/omy_frame_gate_001/README.md`). 원인은 worktree의 서브모듈 미초기화와 runner의 smoke 경로 버그였고, 둘 다 수정했습니다. `002` smoke는 3 arm × 2 epoch, 실제 렌더링 rollout 2개 clip, g=0 개입까지 통과했습니다. smoke 결과는 성능표에서 제외했습니다. |

## 2. 실험 조건

- **데이터:** train은 pilot 36 + expansion 50 = 86개 clip입니다. 기존 재학습 cache(5,523 샘플)를 재사용했습니다. validation은 expansion 16개이고, train과 parent가 겹치지 않음을 검사했습니다.
- **학습:** 20 epoch, batch 4, warmup 0, lr 1e-4(branch/gate)와 1e-5(heads), AdamW 기본값(wd 0.01), clip 1.0입니다. 모든 arm이 같은 pretrained heads에서 출발했습니다(warm-start 아님). best.pt는 one-step validation 최소값으로 골랐고, rollout을 보고 다시 고르지 않았습니다.
- **baseline:** 사용자 결정에 따라 **matched none 3개를 새로 학습**했습니다. 기존 재학습 geometry는 reference로만 씁니다(5절 재현성 참고).
- **평가:** 모든 arm이 같은 저장된 초기 pose를 씁니다.
  - oracle: 시뮬레이터 frame-0 pose
  - registered: oracle visible mask를 사용한 FoundationPose 등록
  - 공통: refinement 2회, frame 0 제외, GT reset 없음, CAD 표면 4096점, seed 2026
- **GPU:** 실행 초반에 다른 프로젝트의 학습(walk)과 GPU를 같이 쓴 구간이 있습니다. 시간 값은 속도 benchmark가 아닙니다. 측정값: 학습 epoch 약 34초(1회 약 12분), 16 clip 평가 약 6분 15초, 학습 VRAM peak 약 194 MiB.

## 3. 주 결과: oracle 초기화, validation 16 (clip macro surface mm)

| arm | seed 42 | seed 43 | seed 44 | 평균 |
|---|---:|---:|---:|---:|
| none | 3.19 | 2.89 | 6.15 | 4.08 |
| frame | 14.49 | 3.17 | 4.04 | 7.23 |
| constant | 1.78 | 3.24 | 6.16 | 3.73 |

**같은 seed 끼리의 차이 (음수면 개선, 평균 ± 표준편차(ddof=1) [seed 42/43/44])**

| 비교 | 전체 | 부분 가림 (3) | 상대 운동 (3) | 놓기 (4) | 잡기 (4) | 완전 가림 (2) |
|---|---:|---:|---:|---:|---:|---:|
| frame − none | +3.15 ± 7.16 [+11.3/+0.3/−2.1] | +0.05 ± 0.06 | +0.03 ± 0.23 | −0.19 ± 1.06 | +12.62 ± 18.76 | +0.24 ± 21.56 |
| constant − none | −0.35 ± 0.93 [−1.4/+0.3/+0.0] | +0.04 ± 0.05 | −0.09 ± 0.33 | +0.16 ± 0.59 | −1.61 ± 4.41 | +0.15 ± 0.29 |

- **frame +3.15의 출처:** seed 42 하나입니다. 그 안에서도 클립 두 개가 차이를 만들었습니다.
  - cylinder_grasp_transport_03: none 28.2 → frame 162.8
  - box_full_occlusion_03: none 1.7 → frame 45.9
  - 나머지 14개 clip의 차이는 모두 3 mm 미만입니다.
- **부분 가림:** 세 geometry arm 모두 0.64~0.81 mm로 기존 이득을 유지했습니다. 참고로 visual-ft는 1.00~1.13 mm입니다.
- **결과 분류 (3 seed 합계, 48회):**

| arm | clean | recovered | spin | lost | final > 50 mm |
|---|---:|---:|---:|---:|---:|
| none | 38 | 6 | 1 | 3 | 4 |
| frame | 36 | 8 | 0 | 4 | 4 |
| constant | 36 | 9 | 1 | 2 | 3 |

- **보조 지표:**
  - 위치, 회전, ADD-S, bad-frame 비율은 `tables.md`에 있습니다.
  - re-appearance 회복 지표는 거의 모든 재등장에서 처음부터 오차가 문턱값 이하라 중앙값 0초입니다. 이번 데이터에서는 구별력이 낮았습니다.

**reference (다른 코드 시점과 학습량, 짝지은 비교 아님):**

| 모델 | 전체 (mm) |
|---|---|
| 원본 FoundationPose | 11.78 |
| kinematic-refine | 5.21 |
| 재학습 visual-ft | 5.78 / 5.93 / 5.88 |
| 이전 재학습 geometry | 9.48 / 11.72 / 6.15 |

## 4. gate는 무엇을 배웠나

- **분포:** one-step validation의 best epoch에서 g 평균 0.43~0.48, 표준편차 0.26~0.29, p05 0.04~0.11, p95 0.89~0.92입니다. 프레임마다 넓게 움직입니다.
- **크기:** α는 0.022~0.026이고, residual ratio ‖αmC‖/‖V‖는 0.067~0.071입니다. none은 α 0.029~0.034, ratio 0.097~0.105입니다. 평균적으로는 none보다 기하 기여를 줄였습니다.
- **constant:** g가 1.0으로 포화했습니다(m=2). 대신 α가 0.018~0.019로 줄어서 실제 기여(ratio 0.095~0.108)는 none과 비슷합니다. α와 중복된 전역 스케일이라는 예상과 일치합니다.
- **가림과의 관계 (rollout):** 가시도 정보는 분석에만 쓰고, gate 입력에는 넣지 않았습니다.

| 가시도 (visible/amodal) | <5% | 5~50% | 50~80% | ≥80% |
|---|---:|---:|---:|---:|
| 평균 g, seed 42/43/44 | 0.87 / 0.87 / 0.90 | 0.56 / 0.62 / 0.61 | 0.31 / 0.40 / 0.33 | 0.19 / 0.21 / 0.18 |

  - 상관계수 corr(g, 가시도)는 −0.65 / −0.78 / −0.74입니다.
  - rollout 평균 g(0.32~0.36)는 train cache 평균 g(0.44 / 0.49 / 0.47)보다 낮습니다. rollout에서는 잘 보이는 프레임 비중이 더 크기 때문입니다.
- **실패 후 g가 높게 남는 경우:** `figures/timeseries_box_full_occlusion_03.png`를 보면, seed 42는 재등장 후 추적을 잃었고 g가 0.83 근처에 머물렀습니다. 회복한 seed 43, 44는 g가 0.1 전후로 돌아갔습니다. 실패 감지 신호로 쓸 수 있을지는 별도 검증이 필요합니다.
- **완전 가림 구간에서는 세 arm 모두 오차가 30~50 mm까지 올라갑니다.** gate로 기하 정보를 키워도 가림 중에 버티지는 못했고, 차이는 재등장 후 회복 여부에서 납니다.

## 5. 재현성: 같은 설정, 같은 seed로 다시 학습했을 때

이번 none은 기존 재학습 geometry와 같은 cache, 설정, seed입니다(코드 경로도 테스트로 동일함을 확인).

| seed | train loss 비교 | 기존 rollout 전체 (mm) | 이번 rollout 전체 (mm) |
|---|---|---:|---:|
| 44 | 20 epoch 모두 bit 동일 | 6.15 | 6.15 (clip별로도 동일) |
| 42 | epoch 0부터 1e-8 수준 차이 | 9.48 | 3.19 |
| 43 | epoch 0부터 1e-8 수준 차이 | 11.72 | 2.89 |

- seed 42, 43의 차이 원인은 GPU 비결정성으로 추정합니다. 이전 실행은 평가 job과 GPU를 공유했습니다. 정확한 원인은 확인하지 않았습니다.
- 예: box_full_occlusion_03 seed 42가 126.1 mm(lost)에서 1.7 mm(clean)로 바뀌었습니다.
- 즉 **극히 작은 수치 차이가 소수 clip의 성공·실패를 뒤집습니다.** 이번 frame − none +3.15 mm, constant − none −0.35 mm는 같은 설정 재실행의 차이(−6.3, −8.8 mm)보다 작습니다.

## 6. gate 개입 진단 (추가 학습 없음, frame best.pt, oracle)

| 고정한 raw g | 전체 − none | 부분 가림 | 잡기 | 완전 가림 |
|---|---:|---:|---:|---:|
| 학습된 gate | +3.15 | +0.05 | +12.62 | +0.24 |
| 0.5 (m=1) | +1.94 ± 5.38 | +0.13 | −1.31 | +18.28 |
| train 평균 g | +0.61 ± 5.23 | +0.12 | −4.69 | +14.63 |
| 0 (기하 경로 끔) | +1.75 ± 2.10 | **+0.57 ± 0.09** | −2.97 | +17.55 |

- g=0으로 끄면 부분 가림이 세 seed 모두 0.5~0.7 mm 나빠집니다. **부분 가림의 이득이 기하 경로에서 온다는 일관된 증거**입니다.
- 나머지 조건은 seed 사이 흔들림이 커서, 학습된 gate가 고정 gate보다 낫다고 결론 내릴 수 없습니다.
- 이 개입은 학습 때와 다른 분포에서 돌린 것이라 인과적 결론으로 쓰지 않습니다.

## 7. 보조 평가

**registered 초기화:**
- frame − none은 +2.12 ± 3.80 [+6.3/+1.1/−1.0]입니다.
- constant − none은 +1.96 ± 8.47 [−4.0/+11.7/−1.8]입니다. constant seed 43이 완전 가림 91.7 mm를 냈습니다.

**로봇 입력 교란 (oracle, 같은 seed의 none도 같은 교란을 받은 결과와 비교):**

| 교란 | frame − none 전체 | 완전 가림 |
|---|---:|---:|
| delay 15 frame | −4.45 ± 2.83 [−6.1/−1.2/−6.1] | −41.7 |
| joint noise 0.02 rad | −2.52 ± 3.43 | −35.3 |
| donor swap | +1.60 ± 3.88 | +3.1 |

- delay와 noise에서는 frame이 세 seed 모두 같거나 더 좋았습니다.
- 다만 차이의 대부분은 완전 가림 clip 2개에서 나왔습니다. 교란 없는 none도 같은 clip에서 seed와 재실행에 따라 2 mm와 60 mm 이상을 오가므로, 강건성이 좋아졌다고 주장하지 않습니다.

## 8. 기존 4개 미회복 사례 (분석용, 학습에 넣지 않음)

| clip | none | frame | constant | 이전 재학습 geometry |
|---|---|---|---|---|
| box_full_occlusion_03 | s42 1.7 · s43 2.4 · **s44 44.7 spin** | **s42 45.9 lost** · s43 2.2 · s44 2.3 | s42 2.3 · s43 2.1 · **s44 42.2 spin** | **126.1 / 121.9 / 44.7** |
| cylinder_grasp_transport_03 | **28.2 / 15.6 / 31.0 모두 lost** | **162.8 lost** / **25.0 lost** / 6.8 | 2.6 / **24.8 lost** / **29.7 lost** | 2.3 / 6.5 / **31.0 lost** |
| cylinder_grasp_transport_05 | 2.8 / 3.9 / 5.6 | 5.2 / 4.0 / **34.5 lost** | 2.7 / 3.9 / 4.1 | 3.8 / **36.3 lost** / 5.6 |

- 실패 위치가 arm과 실행마다 옮겨 다닙니다. 특정 arm이 이 사례들을 해결했다고 볼 수 없습니다.
- 계획서의 "같은 hypothesis에 geometry / branch-off / visual-ft를 적용하는 one-step 진단"과 "crop, 깊이 단위 분석"은 **수행하지 않았습니다(대기)**. 시계열(오차, g, 가시도)만 그림으로 남겼습니다.

## 9. 해석과 한계

1. **"gate가 성능을 올렸다"는 결론은 낼 수 없습니다.** gate의 적응 동작은 분명하지만, 주 지표 차이는 실행 간 변동보다 작습니다.
2. **현재 평가 설계의 해상도 문제가 먼저입니다.** 결과가 소수 불안정 clip(cylinder grasp, box full occlusion)의 성공·실패로 결정됩니다. 다음 비교 전에 아래가 필요해 보입니다.
   - seed 수 늘리기, 또는 같은 seed 재실행으로 변동 측정
   - 불안정 clip을 따로 보고하기
   - 결정적(deterministic) GPU 설정 검토
   - (선택은 사용자 결정) 지표·split을 이 결과에 맞춰 바꾸지는 않았습니다.
3. **부분 가림의 기하 이득은 일관됩니다**(g=0 개입에서 +0.5~0.7 mm). 완전 가림 중 오차 상승은 어떤 arm도 막지 못했습니다. 이 문제는 gate가 아니라 update 차단이나 kinematic 전환 쪽 과제로 남습니다.
4. validation 16, seed 3, 완전 가림 clip 2개의 탐색 결과입니다. test 16으로 확인하지 않았습니다.

## 10. 상태 목록

| 상태 | 항목 |
|---|---|
| **완료** | 구현, 테스트, smoke(002), none/frame/constant × 3 seeds 학습, oracle 평가(9), train 평균 g 측정(3), 개입 평가 g=0.5/평균/0(9), registered 평가(9), robustness delay/noise/swap × none/frame(18), 분석표와 그림 |
| **실패 (수정 후 대체)** | smoke `omy_frame_gate_001` (기록 보존) |
| **대기 (미수행)** | 실패 사례의 same-hypothesis one-step 진단과 crop/깊이 분석, last.pt 민감도 평가, constant 교란 평가, 재현성 변동을 직접 재는 반복 실행, rollout 후보 bank 준비 |
| **실행 중** | 없음 (GPU queue 비어 있음) |

## 11. 재현

```bash
cd ~/mj-projects/rafp-frame-gate        # worktree, branch feat/omy-frame-gate
P=docs/results/omy_frame_gate_002/plan_input.json
python scripts/run_omy_frame_gate_experiment.py plan  --plan $P --execute
python scripts/run_omy_frame_gate_experiment.py queue --plan $P --smoke --execute
python scripts/run_omy_frame_gate_experiment.py queue --plan $P --execute     # 학습 → 평가 → 분석
```

- 실행 코드: commit `61d66e7`(resolved plan의 `code_commit`, 모든 run.json에 기록).
- 출력: `~/mj-projects/rafp-frame-gate/outputs/omy_frame_gate_002/`
- 체크포인트 해시: `docs/results/omy_frame_gate_002/checkpoint_sha256.txt`
- 작업 상태: `status.json`
- 전체 결과: `results.json.gz`, 표: `tables.md`, 그림: `figures/`
