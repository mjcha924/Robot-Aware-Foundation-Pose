# OMY cad-only-768: 점 수를 맞춘 대조 결과

2026-11-29, RTX 5080. 실행 기록은 `outputs/omy_validation_5080_006`에 있고, 옮겨 둔 결과는 `docs/results/omy_validation_5080_006`에 있다. 학습·평가 전에 [plan.json](results/omy_validation_5080_006/plan.json)에 판정 기준을 적어 두었다.

## 결론

- **점 수는 cylinder_A_04 개선을 설명하지 못한다.** CAD 점을 256개에서 768개로 늘려 geometry와 점 수를 맞춰도 cylinder_A_04 오차는 8.08mm였다. cad-only는 6.59, geometry는 1.45다. 사전 기준(gap closed ≤ 0.2)으로는 "점 수는 원인 아님"이다. seed 평균 gap closed는 −0.48 [−1.35, +0.06]이다.
- **회전 drift도 그대로다.** cylinder_A_04에서 위치 오차는 약 1mm로 다른 모델과 같다. 평균 회전 오차는 71° [39–88]로, cad-only 57°, geometry 4.7°다. 이 회전 분해는 보조 기록이다.
- **쉬운 7개 시퀀스는 차이가 없다.** 1.02mm로, cad-only 1.00, geometry 1.02다.
- **완전 가림(cylinder_C_04)은 오히려 나빠졌다.** 놓친 run은 oracle 초기화에서 2/3, registered 초기화에서 3/3이다. cad-only는 각각 1/3, 2/3이고 geometry는 0/3, 0/3이다. 다만 사건이 하나뿐이라 무게를 두기 어렵다.
- 그래서 남은 후보는 **로봇 점의 형상·배치 분포**, 또는 학습 중 로봇 점이 주는 정규화 효과다. 이를 가르려면 무작위 로봇 점 학습이나 로봇 상태를 섞은 학습 대조가 필요하다. 이번 단계에서는 하지 않았다. *(2026-11-29 추가: [OMY_ROBOT_TRAINING_CONTROLS_RESULTS.md](OMY_ROBOT_TRAINING_CONTROLS_RESULTS.md)에서 실행했다.)*

## 무엇을 바꿨나

| 항목 | cad-only (004) | cad-only-768 (006) | geometry (004) |
|---|---|---|---|
| 모델 입력 점 | CAD 256 | CAD 768 | 로봇 512 + CAD 256 |
| 인코더/fusion/heads | 같음 | 같음 | 같음 |
| 학습 cache (visual token, hypothesis, target) | 003 cache | 같은 cache | 같은 cache |
| loss에 쓰는 CAD 점 | 256 | 256 (그대로) | 256 |
| seed, epoch, lr | 42/43/44, 20, 1e-4 / 1e-5 | 같음 | 같음 |

- CAD 768점은 기존 256점과 같은 방식으로 뽑았다(`trimesh.sample.sample_surface`, np seed 0).
- 학습 전에 같은 방식으로 256점을 다시 뽑아 45개 시퀀스 모두에서 cache의 CAD 행과 비트 단위로 같은지 확인했다.
- cache는 다시 만들지 않았다. 샘플을 읽을 때 CAD 입력 행만 바꾼다(`DenseCadDataset`).
- 로봇 행은 cad-only와 똑같이 모델 안에서 플래그로 빠진다.
- RNG 소비가 같아서 초기 가중치와 batch 순서는 같은 seed의 cad-only와 같다. 차이는 CAD 입력 점 수뿐이다.

비교의 유효성 확인: 004 cad-only checkpoint를 새 코드로 다시 돌렸더니 9개 시퀀스 × 3 seed에서 평균 오차 차이가 0.0이었다.

## oracle-first-frame 초기화 (사전 판정 대상)

mm, frame 0 제외. gap closed = (cad-only − cad-only-768) / (cad-only − geometry), seed별.

| seed | cyl_A geometry | cyl_A cad-only | cyl_A cad-only-768 | gap closed | all9 cad-only-768 | cyl_C cad-only-768 (final) |
|---|---|---|---|---|---|---|
| 42 | 1.45 | 4.70 | 5.16 | −0.14 | 6.55 | 46.56 (197.5) |
| 43 | 1.27 | 10.07 | 9.55 | +0.06 | 2.72 | 7.76 (0.5) |
| 44 | 1.63 | 4.99 | 9.53 | −1.35 | 7.19 | 48.13 (198.6) |
| 평균 | 1.45 | 6.59 | 8.08 | −0.48 | 5.49 | 34.15 |

전체 9개 평균: geometry 2.34, cad-only 4.27, cad-only-768 5.49. 놓침(final > 50mm): geometry 0/27, cad-only 1/27, cad-only-768 2/27. cad-only-768 s43은 cad-only s43처럼 cylinder_C_04를 끝까지 되찾았다(final 0.5mm).

## registered 초기화 (같이 보고, 판정에는 쓰지 않음)

005와 같은 FoundationPose 등록 초기 pose다. 정답 mask는 쓰고 pose 정답은 쓰지 않았다.

| 그룹 | geometry | cad-only | cad-only-768 |
|---|---|---|---|
| all9 | 2.22 | 5.34 | 6.86 |
| easy7 | 1.02 | 1.00 | 1.02 |
| cylinder_A_04 | 1.43 | 8.31 | 7.18 (gap closed +0.02 [−0.60, +0.58]) |
| cylinder_C_04 | 11.48 | 32.77 | 47.42 |
| 놓침 | 0/27 | 2/27 | 3/27 |

## 보조: cylinder_A_04 위치·회전 분해

판정 지표가 아니다. 마커 긴 축 회전이 중요하다는 사용자 판단에 따라 함께 기록한다.

| 초기화 | 모델 | 평균 위치 오차 mm | 평균 회전 오차 ° (s42 / s43 / s44) |
|---|---|---|---|
| oracle | geometry | 0.9–1.0 | 5.3 / 2.9 / 6.0 |
| oracle | cad-only | 1.0–1.1 | 36.5 / 95.9 / 38.2 |
| oracle | cad-only-768 | 1.0–1.1 | 39.4 / 88.1 / 86.9 |
| registered | geometry | — | 5.3 / 2.8 / 6.0 |
| registered | cad-only | — | 37.8 / 97.8 / 89.8 |
| registered | cad-only-768 | 1.0–1.1 | 52.2 / 87.7 / 39.9 |

## 학습 비용 (측정값)

| 모델 | best val one-step mm (s42/43/44) | 20 epoch 시간 s | peak CUDA MiB |
|---|---|---|---|
| cad-only-768 | 3.642 / 3.641 / 3.686 | 187 / 184 / 180 | 193 |
| cad-only | 3.596 / 3.649 / 3.695 | 199 / 168 / 169 | 193 |
| geometry | 3.519 / 3.612 / 3.608 | 169 / 167 / 166 | 193 |

- one-step validation 오차는 세 모델이 거의 같다. 추적 성능 차이를 미리 보여 주지 못한다는 이전 관찰과 같다.
- peak CUDA는 세 모델 모두 193MiB로 측정됐다. 점 인코더보다 다른 부분의 메모리가 더 큰 것으로 보인다.

## 한계

- validation 9개를 checkpoint 선택과 평가에 함께 썼다. 독립 test는 없다.
- 부분 가림 근거는 사실상 cylinder_A_04 하나, 완전 가림은 cylinder_C_04 하나다. seed는 3개다.
- 768점을 새로 뽑았기 때문에 "같은 256점 + 512점 추가"가 아니다. 뽑는 방식은 같지만 개별 점은 다르다.
- 로봇 점이 왜 회전 drift를 막는지는 여전히 모른다. 이번에 지운 것은 "점 수" 가설 하나다.

## 재현

```bash
export PATH=~/miniforge3/envs/rafp/bin:$PATH
bash outputs/omy_validation_5080_006/run_all.sh        # 학습 3 seed + oracle/registered 평가 (약 40분)
python scripts/summarize_cad_point_count.py --stage outputs/omy_validation_5080_006 \
  --reference-004 outputs/omy_validation_5080_004 --reference-005 outputs/omy_validation_5080_005 \
  --output <새 디렉터리>
```

코드 commit: 68ca056 (학습·평가 실행), 요약 스크립트는 이후 commit.
