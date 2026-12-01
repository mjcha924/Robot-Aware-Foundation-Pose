# 경량 Point Transformer encoder vs PointNet++: 결과 (omy_point_transformer_001)

2026-12-01 · 두 번째 RTX 5080 · 코드 `bb79b2d` · plan hash `727e9b51281ded0f`.
설계 `OMY_POINT_TRANSFORMER_DESIGN.md`, 실제 실행 기록 `OMY_POINT_TRANSFORMER_MACHINE2.md`,
전체 표 `docs/results/omy_point_transformer_001/tables.md`, 원자료 `results.json.gz`.

## 요약

> 후속(2026-12-01): seed 45–49 추가와 실패 clip frame 분석은 `OMY_POINT_TRANSFORMER_SEEDS_RESULTS.md`. 8 seed paired oracle +1.60 ± 5.97 mm (p = 0.48), 결론 동일.

- **향상은 확인되지 않았다.** Primary(oracle-init val16) clip-macro surface error: PN2 4.08 mm, PT 4.71 mm.
  같은 seed paired 차이 PT − PN2 = **+0.63 ± 3.95 mm** (seed 42/43/44: −1.46 / +5.19 / −1.83). 보조(registered-init): +1.73 ± 4.50 mm.
- 평균 차이는 두 실패 clip이 좌우한다. 3 seed로는 방향을 결론 낼 수 없다.
  - `cylinder_grasp_transport_03`: PN2는 3 seed 모두 lost(최종 77–193 mm), PT는 oracle에서 3 seed 모두 추적 유지(clean/recovered, 평균 2.5–4.8 mm). 일관된 유일한 큰 이득. 단 registered-init에서는 PT도 s42/s43에서 lost.
  - `box_full_occlusion_03`: PT s43이 새로 lost(99 mm; PN2 2.4 mm clean). s44는 두 arm 모두 실패(spin→lost).
- 나머지 대부분의 clip은 차이가 ±0.2 mm 안팎이며 PT가 약간 나쁜 쪽이 더 많다(clip별 PT 우세: oracle 6/7/8 of 16).
- One-step validation loss(best.pt 선택 기준)도 PT가 평균 0.08 mm 나쁘다(PN2 3.063, PT 3.138 mm).
- 비용: encoder 파라미터 +34%(361,280 → 485,888; 전체 trainable +2.7%), 학습 epoch +7.5%(23.0 → 24.7 s), peak allocated 193 → 211 MiB,
  rollout 시간은 사실상 동일(0.059 → 0.060 s/frame).
- 환경 재현성: 기준 checkpoint 반복 평가 bit 동일, 본 PN2 s42는 첫 GPU 결과와 weights·validation 곡선·rollout까지 bit 단위 일치.

## 1. 조건 (설계서 그대로, 변경 없음)

- Arms: `pointnet2`(기존) / `point_transformer_local`(PTv1-inspired local vector attention). mode geometry, fusion_gate none.
  새 dropout·rollout 학습·gate·pretrained point weight 없음.
- 데이터: 기존 cache train 5,521 sample(86 clip) / validation 1,239 sample(expansion val16). 파일 5,523개는 manifest·heads 포함 수.
  Test16은 전송하지 않았고 열지 않았다.
- 학습: 20 epoch, batch 4, drop_last False → run당 27,620 optimizer step(양 arm 동일). AdamW, encoder/fusion 1e-4, heads 1e-5,
  grad clip 1, warmup 0. 두 arm 모두 원본 pretrained heads(cache heads.pt)에서 출발.
  공통 seed 상태에서 heads·norm·attention·alpha·project·position 초기값이 동일하고, PT 고유 layer는 별도 RNG.
  DataLoader 순서와 head dropout RNG stream이 두 arm에서 동일(테스트로 확인).
- 선택: best.pt = one-step validation surface loss 최소 epoch. Rollout으로 재선택하지 않음.
- 평가: val16, refinement 2, frame0 제외, GT reset 없음, CAD 4096점/seed 2026, 같은 initial pose 파일(oracle / registered,
  registered는 oracle visible mask를 사용한 등록).
- 모든 seed·clip 결과를 포함했다. 성능으로 seed나 실패 결과를 제외하지 않았다.

## 2. Primary: oracle init (clip-macro surface error mm)

| arm | s42 | s43 | s44 | mean | trans mm | rot deg | ADD-S mm | bad frac | final>50 mm lost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PN2 | 3.19 | 2.89 | 6.15 | **4.08** | 2.79 | 7.42 | 2.23 | 0.052 | 4/48 |
| PT | 1.73 | 8.09 | 4.32 | **4.71** | 4.02 | 7.10 | 3.18 | 0.057 | 2/48 |
| PT − PN2 | −1.46 | +5.19 | −1.83 | **+0.63 ± 3.95** | | | | | |

시나리오별 paired 차이(mean, per seed): grasp_transport −5.67 (−6.32/−2.85/−7.82), full_occlusion +17.02 (+0.07/+49.93/+1.07),
relative_motion −0.26, release_retreat −0.13, partial_occlusion +0.01. 물체별: cylinder −3.82, box +5.49, asymmetric +0.04.
grasp_transport와 cylinder의 이득은 대부분 `cylinder_grasp_transport_03` 한 clip에서 나온다.

실패 분석(15연속 bad 기준, clean/recovered/spin/lost): PN2 14/1/0/1, 12/3/0/1, 12/2/1/1 · PT 14/2/0/0, 11/4/0/1, 14/1/0/1.
Outcome 변화(PN2→PT): s42 cyl_grasp_03 lost→clean, cyl_grasp_05 clean→recovered; s43 box_full_occ_03 clean→lost,
cyl_full_occ_03 clean→recovered, cyl_grasp_03 lost→recovered, cyl_rel_motion_03 recovered→clean;
s44 box_full_occ_03 spin→lost, cyl_grasp_03 lost→clean, cyl_grasp_05 recovered→clean.

## 3. 보조: registered init

| arm | s42 | s43 | s44 | mean | lost>50 mm |
|---|---:|---:|---:|---:|---:|
| PN2 | 5.80 | 2.91 | 6.38 | 5.03 | 5/48 |
| PT | 6.26 | 9.64 | 4.38 | 6.76 | 5/48 |
| PT − PN2 | +0.46 | +6.73 | −2.00 | **+1.73 ± 4.50** | |

Registered에서는 PT의 cyl_grasp_03 이득이 s44에서만 나타나고(s42/s43은 두 arm 모두 lost),
`cylinder_full_occlusion_03`이 3 seed 모두 clean→recovered(약 +3 mm)로 PT가 나빠진다. box_full_occ_03 s43 PT lost는 동일.

## 4. One-step validation (best.pt 선택 기준)

| seed | PN2 best val mm (epoch) | PT best val mm (epoch) |
|---|---:|---:|
| 42 | 3.081 (13) | 3.169 (12) |
| 43 | 2.991 (13) | 3.166 (12) |
| 44 | 3.116 (19) | 3.080 (16) |

PT의 train loss는 비슷하거나 약간 낮다(s42 final 1.651 vs 1.722 mm). One-step 기준으로 일반화 이득은 보이지 않는다.

## 5. 비용 (이 기기 실측)

| | PN2 | PT |
|---|---:|---:|
| encoder params | 361,280 | 485,888 (+34.5%) |
| trainable params | 4,572,999 | 4,697,607 (+2.7%) |
| train s/epoch (실제 학습) | 23.0 | 24.7 |
| run당 학습 시간 | 461 s | 493 s |
| peak allocated MiB (학습) | 193 | 211 |
| train step batch4 (benchmark) | 10.9 ms, 194/224 MiB alloc/reserved | 11.7 ms, 210/234 MiB |
| refinement forward batch1 (benchmark) | 6.07 ms | 6.42 ms |
| oracle val16 rollout | 368 s (0.059 s/frame) | 373 s (0.060 s/frame) |

파라미터가 다르므로 동일 용량 비교가 아니다. 이득이 확인되지 않았으므로 widened-MLP 용량 대조는 이번에 수행하지 않았다.

## 6. 재현성

- 기준 checkpoint(frame-gate-002 none s42) 2회 평가: 2 clip 542 frame pose bit 동일(1.7119 / 0.7615 mm), 첫 GPU와 일치.
- 본 PN2 s42: 20 epoch validation 곡선과 best.pt weights가 첫 GPU frame-gate none s42와 bit 동일.
  Oracle val16 rollout 16 clip 모두 일치(최대 차 8.9e-16 mm). 따라서 PN2 arm은 첫 GPU baseline의 정확한 재현이고,
  arm 간 차이는 encoder 교체에서 온 것이다.
- 그러나 seed 간 분산(PN2 2.89–6.15 mm)은 큰 실패 clip 1–2개가 만든다. 3 seed paired sd 3.95 mm는 평균 차이 0.63 mm보다 훨씬 크다.

## 7. 해석과 한계

- 결론: 이 소형 local vector-attention 집계는 같은 학습 budget에서 PointNet++-style MLP+max 대비 pose tracking 향상을 보이지 않는다.
  평균은 오히려 약간 나쁘지만 통계적으로 구분되지 않는다.
- 관찰: PT는 `cylinder_grasp_transport_03`의 PN2 고유 실패를 oracle init에서 3 seed 모두 피했다. 이것은 특정 실패 양상
  (원통 grasp 중 가림)에 대한 구조 차이일 수 있으나 단일 clip이고, registered init에서는 유지되지 않았다.
  반대로 full-occlusion clip에서 새 실패가 나왔다. 완전 가림 구간은 관측 불가능성이 커서 encoder 교체로 해결되지 않는다는
  설계서의 우려와 일치한다.
- 이 결과로 Point Transformer 계열 전체(PTv1 full/PTv2/PTv3)의 순위를 주장하지 않는다. 비교한 것은 같은 grouping을 쓰는 두 소형 encoder다.
- Val16만 보고 구조·threshold를 추가로 고르지 않았다. Test16은 미개봉이다.
- 후속 후보(이번 범위 밖): seed 수 확대로 실패 clip 빈도 추정, cylinder_grasp_transport_03 / box_full_occlusion_03의 frame별 오류·가시성 분석,
  용량을 맞춘 widened PN2 대조.

## 8. 파일

`docs/results/omy_point_transformer_001/`: resolved_plan.json, status.json(job별 상태·초·exit code), tables.md, results.json.gz,
training/<run>/{metrics.jsonl, run.json}, checkpoint_sha256.txt, benchmark/, repeatability/, prelim/(예비 plan·smoke·benchmark),
environment/machine2(env-check, pip freeze, conda list, nvcc, nvidia-smi, activate.sh, constraints.txt),
environment/machine1_source(첫 기기 환경 기록), transfer_verification.log, run_main.sh, run_prelim.sh, main_console.log.
Checkpoint·cache·weights·데이터는 Git에 넣지 않았다(이 기기 `$RAFP_WORK/outputs/omy_point_transformer_001/`).
