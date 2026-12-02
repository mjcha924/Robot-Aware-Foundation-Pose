# 가림 구간 처리 정책 (학습 없음, inference-only) 결과

2026-12-01 · 두 번째 RTX 5080 · runner `scripts/run_occlusion_policy_experiment.py`, 분석 `scripts/analyze_occlusion_policy.py`,
코드 commit 18d5174 (정책 구현 ddb9340). 대상: `omy_point_transformer_001`/`_002_seeds`의 checkpoint 16개(8 seed × PN2/PT) 그대로,
val16, 초기 pose·평가 설정 동일. Baseline은 기존 policy-none rollout. 96 job(3 정책 × 2 init × 16 checkpoint, 각 16 clip) 전부 exit 0.
첫 실행은 runner 상태 파일 쓰기 경합으로 6 job 후 중단 → lock 추가 후 1회 재실행(완료된 6 job은 결과 유지, 재평가하지 않음). Test16 미개봉.

## 정책

매 frame 정적 전파 후, 예측 pose에서 CAD 표면점을 투영해 관측 depth와 비교한 **추정 가시율**(`src/robot_conditioned_pose/visibility.py`)로 결정:

- 가시율 ≥ 0.2 → 기존대로 refine.
- 가시율 < 0.2 → `hold`(refine 생략, 정적 전파 pose 유지).
  `hold-attach`는 그리퍼 관절(rh_l1) ≥ 0.5 이고 추정 물체 원점이 link6에서 0.35 m 이내면 link6 운동으로 전파(`attach`).
- `oracle` 가시율 변형은 시뮬레이터 가시율을 쓰는 **진단용 상한**이며 실제 사용 불가.

임계값(0.2 / 0.5 / 0.35 m)은 전체 실행 전에 고정했지만 0.5·0.35 m는 val clip의 grasp 기하에서 정했다. **held-out 확인이 필요하다.**

## 결과 (val16 clip-macro surface error, mm; Δ는 checkpoint별 paired, sign-flip p)

| init | 조건 | PN2 | PT | 전체 | Δ vs baseline | p | 개선 ckpt | lost>50 mm | s/frame |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| oracle | baseline | 5.56 | 7.16 | 6.36 | | | | 17/256 | 0.043 |
| | **hold-attach-depth** | 3.59 | 1.72 | **2.65** | −3.71 ± 4.30 | 0.0009 | 14/16 | 6/256 | 0.067 |
| | hold-depth | 14.55 | 13.98 | 14.26 | +7.90 ± 4.25 | <0.0001 | 0/16 | 48/256 | 0.063 |
| | hold-attach-oracle (상한) | 1.16 | 1.17 | 1.16 | −5.20 ± 4.17 | <0.0001 | 16/16 | 0/256 | 0.070 |
| registered | baseline | 6.77 | 6.83 | 6.80 | | | | 21/256 | 0.043 |
| | **hold-attach-depth** | 3.58 | 2.26 | **2.92** | −3.88 ± 4.94 | 0.008 | 11/16 | 12/256 | 0.068 |
| | hold-depth | 14.25 | 14.11 | 14.18 | +7.38 ± 3.37 | <0.0001 | 0/16 | 48/256 | 0.063 |
| | hold-attach-oracle (상한) | 1.15 | 1.17 | 1.16 | −5.64 ± 3.50 | <0.0001 | 16/16 | 0/256 | 0.067 |

- **hold-attach-depth(실제 사용 가능한 변형)는 두 init 모두 평균 오차를 절반 이하로 줄였다.** (oracle 6.36 → 2.65, registered 6.80 → 2.92 mm)
- **hold 단독은 오히려 크게 나빠졌다.** 그리퍼가 물체를 쥐고 가리는 동안 정지 유지하면 물체가 운반되는 걸 놓친다(box grasp/release clip 16/16 lost). attach가 필수다.
- Oracle 가시율 상한은 1.16 mm, lost 0. 추정 가시율 쪽에 아직 1.5 mm 정도 여지가 남아 있다.
- 비용: 0.043 → 0.067 s/frame(+56%, 가시율 계산; 최적화하지 않음).
- PT − PN2: hold-attach-depth에서 −1.87(oracle, p=0.25) / −1.32(registered, p=0.31), 상한에서는 +0.01 / +0.02. 정책 적용 후에도 encoder 차이는 0과 구분되지 않는다.

## Clip별 (oracle init, 16 checkpoint 평균 mm [lost])

| clip | baseline | hold-attach-depth | hold-attach-oracle |
|---|---:|---:|---:|
| box_full_occlusion_03 | 59.06 [10] | 0.50 [0] | 0.54 [0] |
| cylinder_grasp_transport_03 | 8.47 [4] | 2.17 [0] | 2.19 [0] |
| cylinder_grasp_transport_05 | 15.56 [3] | 2.47 [0] | 2.03 [0] |
| cylinder_release_retreat_03 | 5.52 [0] | 1.28 [0] | 1.66 [0] |
| cylinder_full_occlusion_03 | 2.00 [0] | 0.66 [0] | 0.66 [0] |
| **box_release_retreat_03** | 0.71 [0] | **16.83 [3]** | 0.83 [0] |
| **box_partial_occlusion_03** | 0.73 [0] | **6.33 [2]** | 0.79 [0] |
| **box_grasp_transport_03** | 0.79 [0] | **3.26 [1]** | 0.84 [0] |
| 나머지 8 clip | 변화 ≤ 0.07 mm | | |

Registered init도 같은 양상(box_grasp_transport_03은 7.61 mm [7]로 더 나쁨). 전체 표: `docs/results/omy_occlusion_policy_001/tables.md`.

## 새로 생긴 실패: box clip의 "lost trap"

- 회귀는 모두 상자 grasp 관련 clip이다(`box_release_retreat_03`, `box_partial_occlusion_03`, `box_grasp_transport_03`). 이 clip들에서 시뮬레이터 가시율 ≥ 0.5인데 hold/attach된 frame이 각각 797 / 360 / 361개 나왔다. Oracle 변형에서는 0개다.
- 대표 사례(PN2 s44, box_release_retreat_03): release 중 그리퍼가 0.5 아래로 열리는데 추정 가시율은 ≈0.19라 attach가 아닌 hold가 된다. 추정이 어긋나면, 틀린 pose에서 보면 그리퍼가 앞에 있으므로 추정 가시율이 계속 낮게 나온다. 실제 가시율은 1.0이다.
- 가끔 도는 refine은 물러나는 그리퍼 쪽으로 추정을 끌고 가서, 결국 206 mm까지 벌어졌다.
- 원인: 가시율을 **자기 예측 pose에서** 계산하므로, 한번 틀리면 hold에서 빠져나오지 못하는 자기참조 구조다.
- 상자(grasp 시 그리퍼 대부분에 가려짐)에서 추정 가시율이 임계값 근처에 머무는 것도 기여한다.

## 결론과 다음 후보

- 큰 오차의 원인이 encoder가 아니라 가림 구간 처리라는 이전 분석이 inference-only 실험으로 확인됐다. 학습 없이 val 평균 오차가 57–58% 줄었고, lost는 17→6(oracle)·21→12(registered)이다.
- 다만 새 실패 유형(lost trap)이 생겼고, 임계값을 val 기하로 정했으므로 이 수치는 낙관적일 수 있다.
- 다음 후보(이 실험에서는 적용하지 않음; val에서 추가 튜닝하지 않으려는 의도):
  1. hold 최대 지속 시간을 두거나, 장시간 hold 후 재등록(registration)으로 탈출.
  2. 가시율을 예측 pose 하나가 아니라 주변 후보/전파 pose에서도 계산해 자기참조를 완화.
  3. 위 변경 후 held-out(Test16 또는 새 seed clip)에서 한 번에 확인.

## 파일

`docs/results/omy_occlusion_policy_001/`: tables.md, results.json.gz, status.json(96 job), run_occlusion.sh, occlusion_console.log.
Rollout 출력·checkpoint·데이터는 Git에 넣지 않았다(`$RAFP_WORK/outputs/omy_occlusion_policy_001`).
재현: `python scripts/analyze_occlusion_policy.py --baseline $RAFP_WORK/outputs/omy_point_transformer_combined_8seeds --policy-root $RAFP_WORK/outputs/omy_occlusion_policy_001`.
