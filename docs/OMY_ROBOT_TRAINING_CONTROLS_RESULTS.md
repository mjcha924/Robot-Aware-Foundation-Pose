# OMY 로봇 점 학습 대조: 무작위 로봇 점, 섞은 로봇 상태

2026-11-29, RTX 5080. 실행 기록은 `outputs/omy_validation_5080_007`에 있고, 옮겨 둔 결과는 `docs/results/omy_validation_5080_007`에 있다. 학습·평가 전에 [plan.json](results/omy_validation_5080_007/plan.json)에 판정 기준을 적어 두었다. 이 실험은 [cad-only-768 결과](OMY_CAD_POINT_COUNT_RESULTS.md)로 "점 수" 가설이 빠진 뒤의 후속이다.

## 결론

- **무작위 로봇 점으로는 개선이 재현되지 않는다.** 로봇과 무관한 무작위 점 512개로 학습하고 평가하면 cylinder_A_04는 5.85mm다. cad-only는 6.59, geometry는 1.45다. 남은 개선 비율은 −0.13으로, 사전 기준(≤ 0.2)에서 "실제 로봇 점이 필요하다"에 해당한다.
  - seed 차이가 크다. s42는 10.35mm로 cad-only보다 나쁘고, s44는 2.50mm로 꽤 좋다.
- **로봇 상태를 섞어서 학습하면 개선이 일부만 남는다.** 형상은 진짜 로봇이고 상태는 다른 시퀀스 것이다. 평가 때는 실제 상태를 넣었다. cylinder_A_04는 3.92mm로, 남은 비율은 +0.37 [+0.02, +0.79]다. 사전 기준으로는 "부분 / 결론 유보"다.
- **섞어서 학습하면 쉬운 시퀀스가 나빠진다.** 쉬운 7개가 1.30mm로, 세 seed 모두 1.28–1.32다. geometry와 cad-only는 1.00–1.02다. 학습 때 로봇이 물체와 무관한 곳에 있다가 평가 때 물체 근처에 나타나는, 학습 분포와 다른 입력 때문일 가능성이 있다. 확인한 것은 아니다.
- **005 결과와 합쳐 본 그림**(가설이다):
  - geometry는 추론 때 로봇 상태가 틀려도 크게 흔들리지 않는다(005).
  - 그러나 학습 때 로봇과 무관한 점을 주면 개선이 생기지 않는다(random-robot).
  - 상태가 틀린 진짜 로봇 점을 주면 일부만 생긴다(shuffled-robot).
  - 따라서 정확한 로봇 상태로 학습한 경험이 개선에 기여한다. 다만 학습된 모델은 추론 때 그 상태 값에 민감하지 않다.
  - 이 그림은 seed 3개와 시퀀스 1개(cylinder_A_04)에 기대고 있고, seed 간 편차가 효과 크기만큼 크다.

## 무엇을 바꿨나

| 모델 | 학습·검증 때 로봇 행 | 평가 때 로봇 행 | 나머지 |
|---|---|---|---|
| geometry (004) | 실제 측정 상태 | 실제 측정 상태 | — |
| **geometry-random-robot** | 무작위 점 512개 | 같은 무작위 점 | geometry와 동일 |
| **geometry-shuffled-robot** | 다른 시퀀스 샘플의 로봇 행 | 실제 측정 상태 | geometry와 동일 |
| cad-only (004) | 없음 | 없음 | — |

- **무작위 점**:
  - xyz는 축별 정규분포다. 평균은 (−0.42, 0.63, −0.04), 표준편차는 (1.20, 0.91, 1.38)이다(물체 지름으로 정규화한 hypothesis 좌표). 학습 cache의 실제 로봇 점 통계로, 학습 전에 계산했고 validation은 쓰지 않았다.
  - normal은 무작위 단위벡터, is_robot은 1, 속도 채널은 0이다.
  - 같은 (시퀀스, 프레임)에서는 학습 epoch마다, 그리고 평가 때도 똑같은 점이 나온다. 전역 RNG는 건드리지 않는다.
- **섞기**: 샘플 i의 로봇 행을 같은 split의 샘플 (i + N/2) mod N에서 가져온다. 모든 샘플에서 donor가 다른 시퀀스인지 확인했다.
- cache, seed, epoch, lr, best.pt 선택 방식은 004와 같다. 섞기·무작위 변환은 validation에도 적용했다. 그래서 best.pt는 같은 변환을 거친 validation 기준이다.
- 비교의 유효성 확인: 004 geometry를 새 코드로 다시 돌렸더니 9개 × 3 seed에서 평균 오차 차이가 0.0이었다.

## oracle-first-frame 초기화 (사전 판정 대상)

mm, frame 0 제외. retained = (cad-only − X) / (cad-only − geometry), seed별.

| seed | geometry | cad-only | random-robot | retained | shuffled-robot | retained |
|---|---|---|---|---|---|---|
| 42 | 1.45 | 4.70 | 10.35 | −1.73 | 3.74 | +0.30 |
| 43 | 1.27 | 10.07 | 4.69 | +0.61 | 3.10 | +0.79 |
| 44 | 1.63 | 4.99 | 2.50 | +0.74 | 4.94 | +0.02 |
| **평균** | 1.45 | 6.59 | 5.85 | **−0.13** | 3.92 | **+0.37** |

| 그룹 (seed 평균) | geometry | cad-only | random-robot | shuffled-robot |
|---|---|---|---|---|
| all9 | 2.34 | 4.27 | 4.16 | 4.17 |
| easy7 | 1.02 | 1.00 | 1.07 | 1.30 |
| cylinder_C_04 | 12.45 | 24.81 | 24.12 | 24.47 |
| 놓침 (final > 50mm) | 0/27 | 1/27 | 1/27 | 1/27 |

cylinder_C_04에서 놓친 run은 세 대조 모두 s44 하나다. s43에서는 random-robot과 shuffled-robot도 cad-only처럼 끝까지 회복했다(final 0.6mm).

## registered 초기화 (같이 보고, 판정에는 쓰지 않음)

| 그룹 (seed 평균) | geometry | cad-only | random-robot | shuffled-robot |
|---|---|---|---|---|
| all9 | 2.22 | 5.34 | 5.45 | 4.00 |
| easy7 | 1.02 | 1.00 | 1.07 | 1.30 |
| cylinder_A_04 | 1.43 | 8.31 | 5.81 (retained −0.03) | 3.64 (retained +0.61) |
| cylinder_C_04 | 11.48 | 32.77 | 35.78 | 23.22 |
| 놓침 | 0/27 | 2/27 | 2/27 | 1/27 |

## 보조: cylinder_A_04 회전 분해

판정 지표가 아니다. 평균 회전 오차(°)를 s42 / s43 / s44 순서로 적었다. oracle 초기화 기준이다.

| 모델 | 회전 오차 | 평균 | 평균 위치 오차 mm |
|---|---|---|---|
| geometry | 5.3 / 2.9 / 6.0 | 4.7 | 0.9–1.0 |
| shuffled-robot | 18.2 / 13.9 / 30.1 | 20.7 | 1.4–1.8 |
| random-robot | 96.1 / 29.9 / 11.6 | 45.9 | 1.1–1.3 |
| cad-only | 36.5 / 95.9 / 38.2 | 56.9 | 1.0–1.1 |
| cad-only-768 (006) | 39.4 / 88.1 / 86.9 | 71.5 | 1.0–1.1 |

registered 초기화에서도 거의 같았다. random-robot은 95.9 / 29.8 / 11.0, shuffled-robot은 17.1 / 8.3 / 29.5다. 회전으로 보면 shuffled-robot이 geometry와 cad-only 사이에 있고, 세 seed 모두 cad-only보다 낫다. 위치 오차는 shuffled-robot이 조금 크다.

## 학습 비용 (측정값)

| 모델 | best val one-step mm (s42/43/44) | 20 epoch 시간 s | peak CUDA MiB |
|---|---|---|---|
| geometry-random-robot | 3.675 / 3.787 / 3.751 | 182 / 180 / 180 | 193 |
| geometry-shuffled-robot | 3.744 / 3.772 / 3.672 | 198 / 198 / 199 | 193 |
| geometry (004) | 3.519 / 3.612 / 3.608 | 169 / 167 / 166 | 193 |

두 대조의 validation은 변환된 입력 기준이라 geometry와 직접 비교할 수 없다.

## 한계

- 부분 가림 근거가 cylinder_A_04 하나다. seed 3개의 편차가 크다. 예를 들어 random-robot은 2.50–10.35mm, cad-only는 4.70–10.07mm다. "부분" 판정은 효과가 중간이라는 뜻일 수도 있고, 표본이 작다는 뜻일 수도 있다.
- validation 9개를 checkpoint 선택과 평가에 함께 썼다. 독립 test가 없다.
- 무작위 점의 분포(가우시안, 축별 평균·표준편차)는 하나의 선택이다. 다른 분포, 예를 들어 로봇 bounding box 안의 균일 분포는 시험하지 않았다.
- shuffled-robot은 학습과 평가의 입력 분포가 다르다. 학습은 틀린 상태, 평가는 맞는 상태다. 쉬운 시퀀스의 하락이 이 차이 때문인지는 확인하지 않았다. 평가 때도 섞은 상태를 넣는 대조는 하지 않았다.
- 시뮬레이터 데이터만 썼다.

## 재현

```bash
export PATH=~/miniforge3/envs/rafp/bin:$PATH
bash outputs/omy_validation_5080_007/run_all.sh        # 학습 6회 + 평가 135회 (약 75분)
python scripts/summarize_robot_controls.py --stage outputs/omy_validation_5080_007 \
  --reference-004 outputs/omy_validation_5080_004 --reference-005 outputs/omy_validation_5080_005 \
  --output <새 디렉터리>
```

코드 commit: dbc6ad8 (학습·평가 실행), 요약 스크립트는 이후 commit.
