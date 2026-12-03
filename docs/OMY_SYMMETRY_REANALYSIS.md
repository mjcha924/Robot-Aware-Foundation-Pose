# 대칭 고려 재평가 (omy_symmetry_reanalysis_001)

2026-12-03 · 두 번째 RTX 5080 · 브랜치 `feat/omy-fusion-ablation`.
학습과 새 rollout 없이, 이미 있는 val16 rollout 4,864개(fusion ablation 1·2단계, 로봇 표현 ablation, 각 reference)를 다시 채점했다.
지표 정의는 계산 전에 commit했다(`scripts/analyze_symmetry_errors.py`, `dcfaf76`). Test16은 열지 않았다.
원자료: [results/omy_symmetry_reanalysis_001/](results/omy_symmetry_reanalysis_001/)(`tables.md`, `results.json`, log).

## 왜 했나

- 기준 모델의 남은 오차가 cylinder clip에 몰려 있었다(relative_motion 회전 29.5°).
- 어떤 mesh에도 `symmetries_mesh`가 선언되어 있지 않다. 학습 loss와 기존 지표 모두 identity 대칭만 쓴다.
- mesh 형상 확인(회전한 표면 sample의 chamfer):
  - cylinder(EXPO 마커, 지름 19 mm × 길이 121 mm): mesh +y 축에 대해 연속 대칭이고, 양 끝 뒤집기도 거의 대칭이다(~1.1 mm).
  - box(Jell-O 상자, 89 × 73 × 30 mm): x·y·z축 180° 대칭(1.3–1.6 mm).
  - asymmetric: 대칭 없음.
- 둘 다 인쇄된 texture가 있다. 즉 **형상으로는 대칭이지만 이미지로는 일부 구별할 수 있다.** 그래서 이 분석은 "오차가 대칭 방향으로 생기는가"를 나누는 것이지, 그 오차가 원리적으로 관측 불가능하다는 뜻은 아니다.

## 지표

clip별 frame 1.. 평균, clip macro, seed 평균.
- **ADD-S**: 자세를 적용한 표면 sample 512점에서 실제 표면까지 최근접 거리의 평균.
- **rot sym**: 형상 대칭을 뺀 회전 오차.
  - cylinder는 대칭축 방향 차이(끝 뒤집기 허용)다.
  - box는 identity와 180° 뒤집기 3개 중 최소다.
  - asymmetric은 기존 회전 오차와 같다.
- **cylinder 분해**: tilt(축 방향 차이)와 twist(축 둘레 회전, swing-twist 분해).

## 결과

### 1. 남은 회전 오차는 대부분 cylinder 축 둘레 회전(twist)이다

reference, hide-hold, oracle, seed 42–45:

| 대상 | surface mm (기존) | ADD-S mm | rot ° (기존) | rot sym ° |
|---|---:|---:|---:|---:|
| 전체 16 clip | 1.49 | 1.10 | 3.68 | **1.08** |
| cylinder 6 | 2.65 | 1.69 | 8.19 | 1.26 |
| box 6 | 0.77 | 0.71 | 0.85 | 0.85 |
| asymmetric 4 | 0.83 | 0.80 | 1.17 | 1.17 |

- `cylinder_relative_motion_03`의 29.5°는 거의 전부 twist다(tilt 1.0°, twist 29.5°). 축 방향은 1° 이내로 맞는다.
- 다른 cylinder clip도 tilt는 0.6–2.0°이고, twist가 3–5°다.
- box와 asymmetric은 hide-hold에서 이미 0.7–0.8 mm, 1° 안팎이다.

### 2. 진짜로 남은 오차: cylinder를 잡고 옮길 때의 위치

- `cylinder_grasp_transport_03/05`는 ADD-S로도 2.3 / 3.7 mm가 남는다. 나머지 clip은 모두 ≤ 1.4 mm다.
- 이 오차는 축에 수직인 방향의 위치 오차가 주다(radial 2.75 / 4.47 mm, 축 방향 1.96 / 0.81 mm).
- gripper가 가늘고 긴 물체를 쥐고 가리는 구간에서 깊이나 측면 위치가 어긋나는 것으로 보인다.

### 3. ablation 판정 재확인 (hide-hold, oracle, 같은 판정 규칙)

- **1단계 회전 PROMISING(concat, film, bicross)은 모두 사라진다.** rot sym Δ는 −0.03, +0.07, +0.01°다. 1단계에서 보였던 회전 이득은 cylinder twist의 변화였다.
- **late·joint의 회전 악화(+10.5°, +5.1°)도 대부분 twist다.** rot sym으로는 +0.12°, +0.78°다(joint는 seed 43 한 개가 +3.0°).
  - ADD-S로는 joint만 HARMFUL(+0.12 mm)이고, late는 −0.02 mm다.
- **cad-only는 여전히 HARMFUL이다**(ADD-S +0.30 mm, 4 seed 모두 악화). 다만 회전 +11.9°도 대부분 twist다(rot sym +0.17°).
  - 로봇 geometry가 주로 cylinder의 축 둘레 회전을 잡아 주고 있었다는 뜻이다.
- link-tokens는 ADD-S HARMFUL(+0.28 mm)이다. seed 43의 lost clip 영향이다.
- aux-proximity는 ADD-S HARMFUL로 그대로이고, branch-dropout은 새로 HARMFUL(+0.14 mm)이 된다.
- 8 seed 2단계(concat, film, bicross)는 ADD-S와 rot sym 모두 p ≥ 0.30이다. **결론("개선 없음")은 바뀌지 않는다.**

### 4. static 정책의 box full_occlusion

- oracle에서 기존 회전 67°가 rot sym으로는 3.4°다. 가림 동안 상자가 대칭으로 같은 모양인 180° 뒤집힌 자세로 갔다는 뜻이다.
- registered에서는 rot sym으로도 33.9°, ADD-S 42.9 mm다. 이쪽은 실제 추적 실패다.

## 결론

1. 지금까지의 회전 지표는 cylinder 축 twist가 지배했다. 형상 대칭을 빼면 기준 모델은 hide-hold에서 **ADD-S 1.10 mm, 회전 1.08°**다.
2. 구조 ablation의 "회전 개선/악화"는 대부분 twist의 변화였다. 그래도 2단계 결론은 그대로다. fusion·표현을 바꿀 근거는 없다.
3. 형상 대칭을 빼고도 남는 오차는 **cylinder grasp_transport의 측면 위치 오차(2–4 mm)**가 대부분이다.

## 다음 단계 제안

- 앞으로 판정 지표에 **ADD-S와 rot sym을 함께 보고**한다. twist는 texture로만 알 수 있는 별도 항목으로 분리한다. 판정 기준을 바꿀지는 사용 목적(축 둘레 회전이 필요한가)에 따라 정한다.
- twist가 필요 없다면, **cylinder 연속 대칭을 선언하고 학습**하는 것을 시험할 수 있다(`geometry.pose_loss`는 대칭 목록을 지원한다). 연속 대칭은 이산 sample(예: 10° 간격)로 근사해야 하고, cache에 대칭이 어떻게 들어가는지 확인이 필요하다.
- 실제로 남은 오차를 줄이려면 **cylinder grasp_transport**를 봐야 한다. frame별 오차와 가림 정도, gripper 접촉 구간을 나란히 놓고 원인을 확인한다.
