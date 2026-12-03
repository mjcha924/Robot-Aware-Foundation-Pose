# hide-carry 재평가 (omy_hide_carry_ref_001): 실행 전 계획

2026-12-03 · 두 번째 RTX 5080 · 브랜치 `feat/omy-fusion-ablation`. 학습 없음, 평가만. Test16은 열지 않는다.
설정 `configs/omy_hide_carry_ref_001.json`, runner `scripts/run_omy_fusion_ablation.py`.

## 배경

- 대칭 고려 재평가([OMY_SYMMETRY_REANALYSIS.md](OMY_SYMMETRY_REANALYSIS.md))에서 대칭을 빼고도 남는 오차는 cylinder grasp_transport였다.
- 그 오차를 구간별로 나눠 보면(reference, hide-hold, oracle, seed 42–45), 거의 전부 **물체가 손에 들려 옮겨지면서 가려진 구간**에서 생긴다.
  - ADD-S가 이 구간에서 12 / 21 mm이고, 가리기 전에는 1.3 mm 안팎이다.
  - hide-hold는 가려지면 이전 자세를 그대로 두기 때문에, 들려서 움직이는 물체를 놓친다.
- 시뮬레이터 기록상 carry 중 물체가 손 안에서 미끄러진 양은 0.16 mm다. 즉 원인은 추적 정책이다.
- hide-carry(가려졌을 때 gripper가 닫혀 있고 직전에 물체가 손과 함께 움직였으면 손을 따라감)는 feat/omy-hidden-policy에서 다른 checkpoint로 시험되었다.
  - 결과: val16 1.3–1.7 → 1.0–1.3 mm. 다만 seed 43 두 모델에서 `box_release_retreat_03`가 실패했다.
- 지금의 reference checkpoint(pointnet2 geometry, seed 42–49)로는 아직 평가하지 않았다.

## 비교

- reference checkpoint 8개(seed 42–49) × init(oracle 주, registered 보조) × val16.
- 새로 돌리는 것은 hide-carry 16 job뿐이다. hide-hold rollout은 fusion ablation 1·2단계의 reference를 재사용한다(같은 checkpoint, 같은 코드 경로, 같은 calibration).
- 정책·calibration은 hidden-policy 브랜치 그대로다. threshold를 바꾸지 않는다.

## 판정 (실행 전 고정)

- 주 지표: oracle init, val16 clip-macro ADD-S(mm)와 rot sym(°)(`scripts/analyze_symmetry_errors.py` 정의). 기존 surface/rot도 함께 보고한다.
- Δ = hide-carry − hide-hold, seed별 짝 비교, 8 seed 양측 sign-flip p.
- **개선**: ADD-S Δ < 0, p < 0.05. 회전은 rot sym으로 따로 보고한다(두 지표 Holm 보정 함께 표기).
- 함께 보고: clip별 Δ, 실패 clip(mean > 10 mm 또는 final > 50 mm), lost, 특히 `box_release_retreat_03`.
- 실패한 job은 재시도하지 않고 그대로 보고한다. seed와 clip은 제외하지 않는다.
