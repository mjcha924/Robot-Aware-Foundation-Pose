# hide-carry 재평가 결과 (omy_hide_carry_ref_001)

2026-12-03 · 두 번째 RTX 5080 · 브랜치 `feat/omy-fusion-ablation` · 코드 `edcebd5`(분석 `7412108`).
계획: [OMY_HIDE_CARRY_REF_PLAN.md](OMY_HIDE_CARRY_REF_PLAN.md)(실행 전 commit). 원자료: [results/omy_hide_carry_ref_001/](results/omy_hide_carry_ref_001/).
Test16은 열지 않았다.

## 실행

- 08:52 → 09:35. hide-carry 평가 16/16 완료, 실패 0, 재시도 0.
- hide-hold는 fusion ablation 1·2단계 reference rollout을 재사용했다.
- 제외한 seed나 clip은 없다.

## 앞선 분석: cylinder grasp_transport 오차가 생기는 구간

reference, hide-hold, oracle, seed 42–45. clip별 frame 평균 ADD-S(mm)를 정책 상태로 나눴다.

| 구간 | cylinder gt_03 | cylinder gt_05 | box gt_03 | asymmetric gt_03 |
|---|---:|---:|---:|---:|
| 잡기 전 | 0.68 | 0.66 | 0.50 | 0.74 |
| 닫힘, 아직 운반 전 | 0.99 | 1.16 | 1.02 | 0.83 |
| 운반 중, 보임 | 1.31 | 1.35 | 0.88 | 0.98 |
| **운반 중, 가려짐(hold)** | **12.08** (80 frame) | **21.29** (101 frame) | 7.01 (7 frame) | (없음) |
| 놓은 뒤 | 1.37 | 0.69 | 0.48 | 1.02 |

- 오차는 운반 중 가려진 구간에 몰려 있다. hide-hold는 이 구간에 이전 자세를 그대로 두어서, 손과 함께 움직이는 물체를 놓친다.
- 시뮬레이터 기록상 운반 중 물체가 손 안에서 미끄러진 양은 0.16 mm다.
- 오차는 대부분 cylinder 축에 수직인 방향의 위치 오차다.

## 결과 (8 seed, Δ = hide-carry − hide-hold)

| init | 지표 | hide-hold | hide-carry | Δ | 개선 seed | p |
|---|---|---:|---:|---:|---:|---:|
| **oracle (주)** | ADD-S mm | 1.135 | 1.045 | −0.090 | 7/8 | 0.52 |
| | rot sym ° | 1.197 | 1.211 | +0.014 | 3/8 | 0.88 |
| | surface mm (기존) | 1.530 | 1.612 | +0.083 | 6/8 | 0.80 |
| registered (보조) | ADD-S mm | 1.152 | 0.951 | −0.202 | 7/8 | 0.023 |
| | rot sym ° | 1.179 | 1.174 | −0.005 | 4/8 | 0.95 |

**사전 규칙(oracle ADD-S, p < 0.05)으로는 개선이 아니다**(p 0.52, Holm 1.0). 이유는 두 방향 효과가 섞여 있기 때문이다.

- **좋아진 곳:** cylinder grasp_transport_03 / 05의 ADD-S가 2.19 → 1.22, 3.59 → 1.78 mm다. oracle에서는 8 seed 중 나빠진 seed가 없다. 이 정책이 겨냥한 오차는 실제로 줄었다.
- **나빠진 곳:** box를 놓는 순간이다.
  - oracle에서 실패 clip이 2개 생겼다.
    - `box_release_retreat_03` s43: 33.8 mm, final 57.7 mm. hidden-policy 브랜치에서 본 실패와 같은 clip, 같은 seed 번호다.
    - `box_grasp_transport_03` s45: 22.8 mm, final 196 mm.
  - hide-hold에서는 이 두 clip 모두 final 0.3 mm로 회복한다.
  - 실패가 없는 seed에서도 `box_release_retreat_03`은 8 seed 중 6–7개에서 나쁘다.

### 실패 원인 (두 clip 동일)

1. 상자를 내려놓는 동안 그리퍼가 아직 닫힘으로 읽힌다. 물체는 약 20% 보이지만 hidden fraction 추정이 0.86–0.91이라 가려짐으로 판정된다.
2. 그래서 hide-carry가 attached-hold로 손을 따라간다.
3. 실제로 물체는 놓이는 중이라 손과 같이 움직이지 않는다. 오차가 frame당 약 0.6 mm씩 커진다.
4. 그리퍼가 열리면 static-hold로 바뀌지만, 이미 7–8 mm 어긋난 상태다. 다시 보일 때 refine이 회복하지 못한다(s45는 final 196 mm).

즉 hide-carry의 "운반 중" 판단이 **놓기 시작한 순간을 늦게 알아챈다**. 이 위험은 hidden-policy 결과에서 "남은 위험"으로 적어 둔 것과 같다.

## 결론

- 남은 오차(cylinder 운반 중 가려짐)는 추적 정책 문제다. hide-carry가 그 오차를 절반 이하로 줄인다.
- 그러나 놓는 순간의 실패를 새로 만들어서, 사전 규칙으로는 채택할 수 없다. hide-hold를 유지한다.
- 고쳐야 할 것은 "가려진 동안 손을 따라갈지"를 **놓기 시작했을 때 멈추는 판단**이다. 예:
  - 그리퍼 열림 속도
  - 손이 위로 빠지는 움직임(retreat)
  - attached 상태로 가려진 기간의 상한
- feat/omy-hidden-policy의 Stage-3 IMM 필터 계획이 이 부분을 다룬다(정적/운반 모드 확률 추정). 그 결과와 맞춰 보는 것이 순서다.
