# 로봇 표현 ablation 결과 (omy_robot_repr_001)

2026-12-02 · 두 번째 RTX 5080 · 브랜치 `feat/omy-fusion-ablation` · 코드 `4d16ce5`.
계획과 판정 규칙: [OMY_ROBOT_REPR_PLAN.md](OMY_ROBOT_REPR_PLAN.md)(실행 전 commit, 이후 변경 없음).
원자료: [results/omy_robot_repr_001/](results/omy_robot_repr_001/)(`tables.md`, `results.json`, `status.json`, `resolved_plan.json`, console log, 실행 script).
checkpoint와 rollout은 Git 밖에 있다(`$RAFP_WORK/outputs/omy_robot_repr_001`). Test16은 열지 않았다.

## 실행

- 17:09 → 20:23 (3.2 시간).
- 학습 16/16 완료, 평가 64/64 완료. 실패 0, 재시도 0, 제외한 seed나 run 없음.

## 결론

**PROMISING arm이 없으므로 2단계(seed 46–49)는 하지 않는다.** 기존 표현(로봇 512 + CAD 256 점 → PointNet++)을 유지한다.

- **로봇 점은 필요하다.** cad-only는 4 seed 모두 크게 나쁘다(HARMFUL). 회전 오차가 3.7° → 15.6°로 커지고, 64 rollout 중 9개에서 spin이 생긴다.
- **물체 CAD 점은 이 val16에서 기여가 보이지 않는다.** robot-only는 reference와 차이가 없다(−0.03 mm / −0.18°, seed 간 부호가 갈림).
- **link 단위 요약(link-tokens)은 점보다 나쁘거나 같다.** 회전은 4 seed 모두 악화(HARMFUL, +0.86°)이고, seed 43에서 `box_release_retreat_03` 한 clip이 lost다.
- **전역 vector 하나(pointnet-global)로도 reference와 구별되지 않는다.** one-step val은 가장 낮지만 rollout 차이는 없다.

## 주 비교 (hide-hold · oracle · val16, seed 42–45)

| arm | surface mm | Δ surface (seed별) | rot ° | Δ rot (seed별) | 판정 (surface / rot) |
|---|---:|---|---:|---|---|
| reference (PN2, 로봇+CAD) | 1.49 | | 3.68 | | |
| cad-only | 2.75 | +1.26 [+1.37 +1.42 +1.18 +1.08] | 15.55 | +11.87 [+10.84 +15.33 +10.89 +10.43] | **HARMFUL / HARMFUL** |
| robot-only | 1.46 | −0.03 [+0.11 −0.12 −0.12 +0.02] | 3.50 | −0.18 [+0.01 −1.05 +0.00 +0.32] | 불분명 / 불분명 |
| link-tokens | 2.08 | +0.59 [−0.04 +2.00 +0.31 +0.07] | 4.54 | +0.86 [+0.16 +2.15 +0.04 +1.09] | 불분명 / **HARMFUL** |
| pointnet-global | 1.56 | +0.07 [+0.07 −0.14 +0.08 +0.26] | 3.45 | −0.23 [−0.29 −0.98 −0.24 +0.58] | 불분명 / 불분명 |

scenario별(surface mm / 회전 °, seed 평균):

| arm | full_occlusion | grasp_transport | release_retreat | relative_motion | partial_occlusion |
|---|---:|---:|---:|---:|---:|
| reference | 0.95 / 1.4 | 2.64 / 2.8 | 1.00 / 2.2 | 1.75 / 10.4 | 0.70 / 1.7 |
| cad-only | 1.33 / 2.0 | 4.32 / 17.2 | 2.38 / 15.7 | 3.79 / 33.6 | 1.07 / 4.2 |
| robot-only | 0.97 / 1.5 | 2.57 / 2.8 | 1.10 / 2.5 | 1.61 / 9.2 | 0.66 / 1.4 |
| link-tokens | 1.13 / 1.6 | 2.71 / 3.3 | 3.23 / 5.4 | 1.74 / 9.9 | 0.67 / 1.6 |
| pointnet-global | 0.80 / 1.4 | 3.00 / 2.3 | 1.16 / 3.0 | 1.63 / 9.1 | 0.61 / 1.3 |

### 해석

- cad-only의 악화는 모든 scenario에서 나타난다. relative_motion 회전이 10° → 34°로 가장 크다. 로봇 geometry가 물체 회전을 잡는 주된 단서라는 뜻이다.
- robot-only가 reference와 같다는 것은, 현재 학습에서 CAD 점 token이 거의 쓰이지 않는다는 뜻으로 읽을 수 있다. 다만 val16의 물체가 train과 같은 3종(box·cylinder·asymmetric)이다. 새 물체에서도 CAD가 필요 없다는 근거는 아니다.
- link-tokens의 lost clip `box_release_retreat_03`은 fusion ablation 2단계에서 concat seed 48이 lost된 clip과 같다. 이 clip이 구조 변경에 취약한 것으로 보인다. 계획대로 제외하지 않았다. registered init에서는 같은 seed에서 lost가 없다(Δ +0.04 mm / −0.01°).
- pointnet-global은 one-step val이 4 seed 모두 가장 낮다(2.77–2.80 mm, reference 약 3.05). 그래도 rollout은 차이가 없다. fusion ablation의 joint·concat처럼, one-step val로 구조를 고르면 안 된다는 예가 하나 더 나왔다.
- pointnet-global은 추론이 가장 빠르다(0.047 vs 0.067 s/frame, hide-hold). 학습도 6.8분으로 가장 짧다. 성능이 같다면 속도가 중요한 경우 대안이 될 수 있지만, 이번 결과만으로 바꿀 근거는 아니다(8 seed 확인 안 함).

## 보조 결과 (판정에 쓰지 않음)

- registered init(hide-hold): cad-only만 HARMFUL이다(+1.00 mm / +10.0°). 나머지는 불분명하다. pointnet-global −0.10 mm / −0.29°, robot-only −0.02 / −0.22°, link-tokens +0.04 / −0.01°.
- 보이는 frame만 계산해도 같은 방향이다. cad-only +1.28 mm / +12.8°이고, 나머지는 |Δ| ≤ 0.15°다(link-tokens 제외: +0.64 mm / +0.74°, lost clip 영향).
- static 정책은 full_occlusion clip이 결과를 좌우하고 seed 간 편차가 ±10 mm다. 해석 가능한 차이는 cad-only의 회전 악화(+15° oracle, +14° registered)뿐이다.
  - reference static rollout은 이전 실험 출력을 재사용했다(s/frame 0.042, 다른 arm 0.047–0.077). fusion ablation과 같은 주의가 필요하다.
- one-step val(best.pt): cad-only 3.08–3.14, robot-only 2.97–3.06, link-tokens 2.98–3.01, pointnet-global 2.77–2.80 mm.

## 한계

- seed 4개 선별 단계다. "불분명"은 효과가 없다는 증명이 아니라 이 규칙으로 구별되지 않았다는 뜻이다.
- val16 한 세트, 물체 3종이다. CAD 점의 필요성은 새 물체 데이터가 있어야 판단할 수 있다.
- link-tokens는 link 요약 통계 한 가지 설계만 시험했다(관절값 MLP는 cache에 관절값이 없어서 넣지 않았다).

## 다음 단계 제안

- 로봇 표현 비교는 여기서 닫는다. 로봇 점이 필요하다는 것만 확실하다.
- 남은 오차는 여전히 relative_motion 회전(약 9–10°)과 grasp_transport(2.6 mm)에 몰려 있다. 구조 변경(fusion·표현)으로는 줄지 않았다.
  - 다음은 데이터 쪽이 맞아 보인다: 학습 perturbation 분포(보류 중, pilot 36 sequence 필요), data-scaling curve.
- CAD 점이 필요한지는 새 물체(Franka box 등 data-generation 브랜치 데이터)로 일반화 시험을 할 때 다시 본다.
