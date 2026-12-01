# Point encoder 비교 seed 확장 (s45–49) 및 실패 clip 분석

2026-12-01 · 두 번째 RTX 5080 · plan `configs/omy_point_transformer_002_seeds.json` (plan hash는 `docs/results/omy_point_transformer_002_seeds/resolved_plan.json`).
`omy_point_transformer_001`(s42–44, `OMY_POINT_TRANSFORMER_RESULTS.md`)과 설정·데이터·모델 코드가 같고 seed만 다르다
(두 plan의 resolved 설정은 seed/ID 외 차이 없음; `src/`와 학습·평가 스크립트는 59e977b 이후 변경 없음).
10 학습 + 20 평가 job 모두 exit 0, 실패·재시도 없음. 합친 8 seed 분석은 `docs/results/omy_point_transformer_002_seeds/combined_8seeds/`.

## 요약

- **8 seed에서도 향상은 확인되지 않았다.** Primary(oracle-init val16) clip-macro: PN2 5.56 mm, PT 7.16 mm.
  Paired PT − PN2 = **+1.60 ± 5.97 mm** (SE 2.11, 95% CI −3.39 ~ +6.59, sign-flip p = 0.48, PT 우세 4/8 seed).
  보조(registered): PN2 6.77, PT 6.83, paired **+0.05 ± 4.94 mm** (p = 0.98, 4/8).
- One-step validation: PN2 3.063, PT 3.110 mm (paired +0.047 ± 0.080, PT 우세 3/8).
- s42–44에서 본 평균(PN2 4.08 / PT 4.71)은 s45–49에서 두 arm 모두 커졌다(실패 clip 빈도 차이). seed 간 분산이 arm 차이보다 크다.
- 16 clip 중 13개는 8 seed 내내 두 arm 모두 clean/recovered이고 clip별 평균 차이 |Δ| ≤ 0.6 mm.
  평균 차이는 3개 clip(전부 완전 가림 구간을 포함)에서만 생긴다.

## Outcome 빈도 (8 seed, clean / recovered / spin / lost)

| clip | init | PN2 | PT |
|---|---|---|---|
| box_full_occlusion_03 | oracle | 4 / 0 / 2 / 2 | 2 / 0 / 0 / 6 |
| | registered | 2 / 0 / 2 / 4 | 1 / 0 / 3 / 4 |
| cylinder_grasp_transport_03 | oracle | 1 / 3 / 0 / 4 | 5 / 3 / 0 / 0 |
| | registered | 1 / 3 / 0 / 4 | 4 / 2 / 0 / 2 |
| cylinder_grasp_transport_05 | oracle | 1 / 5 / 0 / 2 | 2 / 5 / 0 / 1 |
| | registered | 1 / 5 / 0 / 2 | 3 / 5 / 0 / 0 |
| cylinder_full_occlusion_03 | oracle | 8 / 0 / 0 / 0 | 7 / 1 / 0 / 0 |
| | registered | 8 / 0 / 0 / 0 | 5 / 3 / 0 / 0 |

- PT는 grasp-transport 원통 clip의 lost가 적고(oracle 6→1, registered 6→2), box 완전 가림 clip의 lost가 많다(oracle 2→6).
  서로 상쇄되어 평균은 구분되지 않는다. 방향이 clip 유형별로 반대라는 관찰은 8 seed에서도 유지됐지만 clip 1–2개에 기반한다.

## 실패 clip frame 분석 (`scripts/analyze_failure_clips.py`)

대상: box_full_occlusion_03, cylinder_grasp_transport_03, cylinder_grasp_transport_05 × 2 init × 2 arm × 8 seed = 96 rollout.
지속 실패(0.1 diameter 초과 15 frame 연속) 시작 69건 중 **66건은 가시율 0, 나머지 3건도 0.1 이하**에서 시작했다.

- box_full_occlusion_03: 정지한 상자 위로 로봇 팔이 지나감(frame 45–75, 53–65 완전 가림). 가시율이 떨어지는 동안 모든 run이
  팔을 따라 30–60 mm 끌려가고, 다시 보일 때 제자리로 돌아오는지(clean) 아니면 어긋난 위치(≈45–170 mm)에 고정되는지(lost)가 갈린다.
- cylinder_grasp_transport_03/05: 운반 중(가시율 ≈0.45)에는 두 arm 모두 1–2 mm. place/release에서 그리퍼가 물체를 완전히 가리고
  (가시율 0) 그리퍼가 열리며 물러날 때 추정이 그리퍼를 따라 끌려간다. 재출현 시 복구 여부가 결과를 정한다.
- 물체가 보이는 구간에서 arm 간 차이는 0.1 mm 수준이다.

해석: 큰 오차는 encoder의 표현력이 아니라 "관측이 없는 동안 추정이 로봇에 끌려가고, 재출현 시 복구가 확률적으로 성공/실패"하는 구조에서 나온다.
Encoder 교체는 이 확률을 clip별로 다르게 바꿀 뿐 일관되게 줄이지 않는다.

## 결론과 다음 후보

- 이 소형 PTv1-inspired encoder는 8 seed에서도 PointNet++ 대비 향상을 보이지 않는다(차이는 0과 구분되지 않음). 비용은 +34% encoder 파라미터, +7% 학습 시간.
- 같은 원인 분석에 근거하면, 더 큰 point encoder보다 완전 가림 구간 처리가 우선이다:
  1. 기존 checkpoint에 학습 없는 가시성 기반 처리: 관측 없음 → 이전 pose 유지(정지) 또는 grasp 중이면 그리퍼 부착 전파
     (`src/robot_conditioned_pose/motion_prior.py`), 재출현 시 재정렬. 가시율 정보를 런타임에 얻는 방법(oracle mask vs 추정)부터 정해야 한다.
  2. rollout(자기 예측 입력) 학습 또는 가림 증강.
- Val16만으로 구조를 추가 선택하지 않았고 Test16은 미개봉이다.

## 파일

`docs/results/omy_point_transformer_002_seeds/`: resolved_plan.json, status.json, tables_s45-49.md, results_s45-49.json.gz,
training/<run>/{metrics.jsonl, run.json}, checkpoint_sha256.txt, run_seeds.sh, seeds_console.log,
combined_8seeds/{tables.md, stats_8seeds.txt, results.json.gz, resolved_plan.json, status.json, failure_clips/}.
합친 분석 root(`$RAFP_WORK/outputs/omy_point_transformer_combined_8seeds`)는 001과 002의 training/eval 폴더 symlink와
seed 42–49로 바꾼 resolved plan으로 구성했다(재현: `python scripts/analyze_encoder_experiment.py --resolved-plan <root>/resolved_plan.json`).
Checkpoint·데이터는 Git에 넣지 않았다.
