# 최종 실험 계획: 12-08 데이터 재학습 + test2 최종 평가 (초안, 실행 전)

작성 2026-12-12. **이 문서는 학습과 test2 실행 전에 커밋한다.** test2는 이 계획에서 한 번만 쓴다. test2 결과를 보고
seed, 체크포인트, 정책, 임계값, 파라미터를 고르지 않는다. 출력 `outputs/omy_final_001`.

## 0. 이 실험이 답할 질문

| | 비교 (같은 초기화, 같은 clip) | 의미 |
|---|---|---|
| Q1 | FoundationPose + imm-bias-sf − FoundationPose static | 필터만으로 얻는 이득 |
| Q2 | E + imm-bias-sf − FoundationPose + imm-bias-sf | 필터를 같게 둔 뒤 남는, 학습된 리파이너의 이득 |
| **Q3** | **E − E-cad (static, imm-bias-sf 각각)** | **같은 데이터에서 로봇 포인트 입력의 효과 (데이터·파인튜닝 효과와 분리)** |
| Q4 | E − C′ (imm-bias-sf, static) | 12-08 데이터(relative_motion 등)의 효과 |

## 0.1 test2 쌍둥이 clip 제외 (2026-12-12, 이 계획을 커밋하기 전에 발견)

- test2 30 clip 중 11개가 학습 데이터의 clip과 로봇·물체 궤적이 같았다(대부분 손·물체 경로 차이 0.0 mm). 배경, 조명, 일부는
  카메라만 다르다. 데이터 브랜치는 parent group ID로만 겹침을 검사했고, ID에 배경 이름이 들어가 달라졌다.
- 규칙: 같은 로봇이고, 공통 길이에서 손(effector) world 경로의 최대 차이가 20 mm 미만이며, 길이 차이가 10% 이내이면 쌍둥이로 본다.
  쌍둥이가 속한 parent group 전체(조명 변형 포함)를 **학습에서 뺀다.** 검사는 test2 30개 × 학습 후보 전체(기존 86, C pool,
  12-08 학습)로 했다. 결과 `docs/results/omy_final_001/test2_twin_scan.json`, 제외 목록 `training_exclusions.json`.
- 제외: 12-08 학습 76 → 63 clip(11 group), C pool 학습 74 → 61 시퀀스(3 group). 기존 86 clip(A cache)에는 쌍둥이가 없다.
- 그래서 C도 같은 제외를 적용해 다시 학습한다(**C′**). 기존 C는 이 실험에서 쓰지 않는다. test2 30개 전부를 주 평가에 쓴다.

## 1. 모델

모든 학습은 기존 설정 그대로: `train_robot_refiner.py --fusion-gate none --epochs 20 --batch-size 4 --lr 1e-4 --head-lr 1e-5
--seed {42,43,44}`, 원래 pretrained heads에서 출발, best.pt = validation16 one-step cache(`omy_retrain_5080_001/motion-validation`)
최소. 구조 변경 없음.

| 이름 | mode | 학습 cache | 상태 |
|---|---|---|---|
| FoundationPose | (원본 refiner, `--method visual`) | — | 기존 |
| **C′** | geometry | A(`omy_retrain_5080_001/motion-train`) + C pool 학습에서 쌍둥이 group을 뺀 `cprime-{omy,franka}` | 새로 학습 |
| **E** | geometry | C′의 cache + **`req1208-omy`, `req1208-franka`** (쌍둥이 제외) | 새로 학습 |
| **E-cad** | cad-only | E와 같은 cache | 새로 학습 |

- 새 cache: 12-08 학습 63 clip(OMY 46, Franka 17)과 C′ pool(OMY 54, Franka 7), `prepare_robot_refiner.py --stride 5 --seed 0
  --hypothesis previous` (C cache와 같은 명령). 12-08 조명 변형 152개는 넣지 않는다(변수를 하나만 바꾸기 위해). C pool에 원래
  있던 조명 변형은 C와 같게 둔다.

## 2. 필터 파라미터 (공정성)

- 지금 기하 모델은 모두 A-s42에서 맞춘 `omy_bias_filter_001/params/geometry-none-s42.json`을 쓴다. FoundationPose는 자기
  측정으로 맞춘 `foundationpose.json`을 쓴다.
- 이번에는 각 family(C′, E, E-cad)의 **s42 체크포인트로** 같은 TRAIN 117개 시퀀스(기존 86 + 3c의 31; `collect_measurements_train.py`,
  `fit_bias_params.py`, 같은 혼합 노이즈와 같은 bin)에서 다시 맞춘다 → `own` 파라미터. 같은 family의 s43/s44도 이 파일을 쓴다.
  test2와 validation은 읽지 않는다.
- 리파이너마다 다른 것은 bias 표(`bias`)뿐이다. R 표, Q, 모드 전환 확률은 원래부터 모든 리파이너가 같은 값(`docs/results/omy_filter_001/params/imm.json`)을 쓰고, 이번에도 바꾸지 않는다.
  `fit_bias_params.py`에 측정 디렉터리 옵션(`--old`, `--new`)을 추가했고, 기존 경로를 넘기면 `geometry-none-s42.json`이 note를 빼고 그대로 다시 만들어지는 것을 확인했다.
- 민감도: 기하 family에는 기존 공유 파라미터(`shared`)로도 돌린다. 주 결과는 `own`.
- hidden 판정 calibration은 그대로: OMY `omy_filter_001/calibration.json`, Franka `omy_newdata_001/calibration_franka.json`.
- `collect_measurements_train.py`의 `--refiner`가 `omy_frame_gate_002/training` 아래 이름만 받으므로, 체크포인트 경로를 받도록
  고쳤다(`--checkpoint`, 기본 동작은 그대로). smoke에서 geometry/cad-only 체크포인트로 수집과 적합이 돌아가는 것을 확인했다.

## 3. 평가

**주 평가: test2, 30 clip** (OMY 20, Franka 10; 14,270 frames). 구성: grasp_transport 6, partial_occlusion 6, release_retreat 6,
full_occlusion 6 (long 4, short 2), relative_motion 6 (push 2, twist 2, slip 1, regrasp 1). hidden_grasp 없음.

| 초기화 | 정책 | 리파이너 | run 수 |
|---|---|---|---:|
| oracle-first-frame (주) | static, imm-bias-sf(own) | FoundationPose, C′×3, E×3, E-cad×3 | 20 |
| oracle-first-frame | imm-bias-sf(shared) | C′×3, E×3, E-cad×3 | 9 |
| registered (보조, oracle mask 사용 FoundationPose 등록) | static, imm-bias-sf(own) | 위와 같음 | 20 |

- 2 iterations, frame 0 제외, GT reset 없음. 실행 스크립트는 `omy_scaleup_001/worker.sh`와 같은 형식(3 worker, 실패 시 같은
  설정으로 최대 3회 재시도, 부분 출력이 있으면 덮어쓰지 않고 멈춤).
- **보조 확인: validation16**, oracle, C′/E/E-cad × static/imm-bias-sf(own) = 18 run. 학습이 정상인지 보는 용도이며 선택에 쓰지 않는다.
- test16은 쓰지 않는다(이미 두 번 사용).

## 4. 지표와 판정

- 지표: clip별 평균 표면 오차(mm, CAD 표면 4096점)와 평균 회전 오차(deg)를 함께 주 지표로 본다. 실패 clip(평균 > 10 mm 또는
  최종 > 50 mm) 수, ADD-S(보조), 장면별·로봇별 표.
- 통계: 각 clip에서 seed 3개 평균 → 비교 쌍의 clip별 차이 30개 → paired bootstrap 10,000회, 95% CI. seed별 부호도 같이 보고한다.
- 판정 문구(미리 고정):
  - CI가 0을 넘지 않고 3개 seed 쌍 중 3개가 같은 방향 → "개선 확인".
  - CI가 0을 포함 → "차이를 확인하지 못함". 평균만으로 개선이라 쓰지 않는다.
  - 장면별(각 6 clip)은 서술만 하고 판정하지 않는다. relative_motion은 push/twist/slip/regrasp를 나눠서 보여 준다.
- 사후 분석(결과를 보고 추가한 것)은 "사후"라고 표시한다.

## 5. 실행 순서와 예상 시간 (RTX 5080 하나, 단계는 순차)

| 단계 | 내용 | 예상 |
|---|---|---|
| 0 | smoke (학습 clip만 사용, test2 미사용): cache, geometry/cad-only 1 epoch, 평가 1 clip, 측정 수집과 적합 — **통과** | 완료 |
| 1 | cache 4개 + test2 초기 pose(oracle, registered) (9 GB 여유 미만이면 멈춤) | 0.5 h |
| 2 | C′, E, E-cad 학습 9회 | 5–6 h |
| 3 | own 필터 파라미터: C′/E/E-cad s42 측정 수집 + 적합 | 2.3 h |
| 4 | test2 49 run + validation16 18 run | 7–8 h |
| 5 | 분석, 표, 보고서 | — |

합계 약 16시간. 실행 `outputs/omy_final_001/run.sh`, 작업 목록 `jobs.txt`(67개), 평가 `worker.sh`. 오늘 저녁에 시작하면 내일 오전에 끝난다. 시간이 모자라면 줄이는 순서(미리 정함): ① registered 초기화 → ② shared
민감도 run. 주 평가(oracle, own)는 줄이지 않는다.

## 6. AI Worker (SG2) 데모 (주장에 쓰지 않음)

- E-s44(또는 seed 중앙값 체크포인트, test2 결과와 무관하게 validation16 one-step으로 고름) + static / imm-bias-sf를 SG2 realism
  12 clip에 재학습 없이 적용. ideal depth와 ZED depth 비교, overlay 영상.
- SG2는 hidden 판정 calibration이 없다. effector link `end_effector_r_link`, 그리퍼 닫힘 임계값은 SG2 그리퍼 진단 clip
  (`sample_finger_001`)에서 정한다. 데모용이며 그렇게 표시한다.

## 7. 알려진 위험

- relative_motion에서 imm-bias-sf는 "손에 잡힌 물체는 손과 같이 움직인다" 가정이 깨진다. E가 좋아져도 필터가 그 이득을 깎을 수
  있으므로 static과 필터 결과를 둘 다 본다.
- test2 relative_motion은 6 clip뿐이라 Q4의 장면별 결론은 약하다.
- overhead 카메라 full_occlusion clip(test2 6개 모두 overhead)은 예전에 물체가 작게 보여 모든 모델이 흔들렸던 조건이다.
- 학습 seed 간 편차가 크다(C imm-bias-sf test16 3.8–7.2 mm). 그래서 판정은 seed 평균과 부호 일치를 같이 본다.
- 쌍둥이 규칙은 손 경로 기준이라, 궤적이 다르지만 비슷한 장면(같은 레시피 이름, 다른 시드)은 남는다. 이런 clip은 분석에서 따로 표시한다.
