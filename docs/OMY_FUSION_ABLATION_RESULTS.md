# Fusion·학습 방식 ablation 1차 결과 (omy_fusion_ablation_001)

2026-12-02 · 두 번째 RTX 5080 · 브랜치 `feat/omy-fusion-ablation` · 코드 `c2d38a7`.
계획과 판정 규칙: [OMY_FUSION_ABLATION_PLAN.md](OMY_FUSION_ABLATION_PLAN.md)(실행 전 commit, 이후 변경 없음).
원자료: [results/omy_fusion_ablation_001/](results/omy_fusion_ablation_001/)(`tables.md`, `results.json`, `status.json`, `resolved_plan.json`, console log).
checkpoint와 rollout은 Git 밖에 있다(`$RAFP_WORK/outputs/omy_fusion_ablation_001`). Test16은 열지 않았다.

## 실행

- 03:01 → 10:19 (7.3 시간).
- 학습 36/36 완료, 평가 152/152 완료. 실패 0, 재시도 0, 제외한 seed나 run 없음.

## 결론 (선별 단계, 주 비교 = hide-hold · oracle · val16 · seed 42–45)

| arm | surface mm | Δ surface (seed별) | rot ° | Δ rot (seed별) | 판정 (surface / rot) |
|---|---:|---|---:|---|---|
| reference | 1.49 | | 3.68 | | |
| **concat** | **1.32** | −0.17 [−0.10 −0.23 −0.33 −0.03] | **3.17** | −0.51 [−0.36 −0.94 −0.66 −0.08] | **PROMISING / PROMISING** |
| film | 1.42 | −0.07 [+0.08 −0.29 −0.14 +0.08] | 3.25 | −0.44 [−0.19 −0.92 −0.43 −0.21] | 불분명 / **PROMISING** |
| bicross | 1.46 | −0.03 [+0.11 −0.29 +0.02 +0.04] | 3.18 | −0.51 [−0.02 −1.02 −0.68 −0.30] | 불분명 / **PROMISING** |
| rotation-loss | 1.50 | +0.01 | 3.10 | −0.58 [−1.20 −1.25 +0.90 −0.78] | 불분명 / 불분명 |
| branch-dropout | 1.65 | +0.16 | 3.97 | +0.29 | 불분명 / 불분명 |
| freeze-heads | 1.71 | +0.22 | 4.42 | +0.74 | 불분명 / 불분명 |
| aux-proximity | 1.69 | +0.20 [+0.32 +0.09 +0.16 +0.24] | 4.17 | +0.49 | **HARMFUL** / 불분명 |
| joint | 2.36 | +0.86 (4 seed 모두 악화) | 8.82 | +5.14 | **HARMFUL / HARMFUL** |
| late | 2.29 | +0.79 (4 seed 모두 악화) | 14.19 | +10.51 | **HARMFUL / HARMFUL** |

sign-flip p는 4 seed에서 최소 0.125라 판정에 쓰지 않았다(`results.json`에 있음).

1. **concat**만 surface와 rotation 모두 4 seed 전부 개선됐다. 평균 surface는 −0.17 mm(약 11%), 회전은 −0.51°다.
   - 개선은 relative_motion(1.75 → 1.37 mm, 10.4 → 7.6°)과 full_occlusion·grasp_transport에서 나왔다.
   - one-step val도 4 seed 모두 reference보다 낮다(평균 2.91 vs 3.05 mm).
2. **film, bicross**는 회전만 PROMISING이다(−0.44°, −0.51°). surface 차이는 seed 사이에서 부호가 갈린다.
3. **joint, late**는 분명히 나쁘다. 회전 오차가 2–4배로 커지고 spin이 생긴다(relative_motion 28°, 45°).
   - late는 visual token을 바꾸지 않고 출력에 보정만 더한다. 즉 geometry가 visual token 수준에서 섞여야 한다는 근거다.
   - joint는 one-step val이 reference보다 낮은데(2.97 vs 3.05 mm) rollout에서는 나쁘다. one-step val만으로 구조를 고르면 안 된다는 예다.
4. 학습 방식 변경(freeze-heads, branch-dropout, aux-proximity, rotation-loss)은 hide-hold 주 비교에서 개선이 없다. aux-proximity는 surface에서 HARMFUL이다.
5. hide-hold에서는 어느 arm도 실패 clip이나 lost가 없다(joint·late 제외).
6. 기준선과 비교: 이 조건(hide-hold, oracle)의 reference 1.49 mm는 이미 kinematic-refine 5.21 / FP 5.04 mm(정책 없는 수치)보다 낮다. 정책 효과는 hidden-policy 브랜치 결과이고, 이 실험의 기여는 그 위에서 구조를 바꾼 차이뿐이다.

## 보조 결과 (판정에 쓰지 않음)

- registered init(hide-hold): 순서가 거의 같다. concat −0.10 mm / −0.56°, film −0.13 / −0.43°(둘 다 PROMISING), bicross 회전 PROMISING, late HARMFUL.
- 보이는 frame만 계산해도 같은 방향이다. concat −0.09 mm / −0.42°, film −0.06 / −0.47°.
- **static 정책**(가림 처리 없음)은 full_occlusion clip이 결과를 좌우하고 seed 간 편차가 ±10 mm다. 해석 가능한 차이는 하나다.
  - **freeze-heads**: full_occlusion 12.5 → 2.4 mm(oracle), 33.5 → 2.4 mm(registered).
  - 전체로는 oracle −1.24 mm, registered −4.34 mm / −4.18°이고, 4 seed 모두 개선(PROMISING)이다.
  - 가림 중에 pretrained head를 고정하면 결과가 덜 drift한다는 뜻으로 보인다. 다만 hide-hold를 켜면 이 이점이 사라지고 오히려 +0.22 mm다.
  - 주의: reference static rollout은 이전 실험(`combined_8seeds`)의 출력을 재사용했다. s/frame이 0.042로 다른 arm(0.062–0.066)과 다르므로 실행 조건이 같지 않았다. static 차이는 이 점을 감안해서 읽어야 한다.
- 학습 시간은 arm마다 10–12분이고 추론 속도 차이는 없다(0.060–0.067 s/frame, hide-hold).

## 한계

- 선별 단계는 seed 4개다. "PROMISING"은 4 seed 부호 일치와 최소 효과 크기뿐이며 통계적 유의성이 아니다.
- 모든 비교가 같은 val16(16 clip)이다. 2단계도 같은 val16이라 독립 검증이 아니다. 최종 확인은 Test16 계획(`OMY_TEST16_FINAL_PLAN.md`)을 따라야 한다.
- 각 arm의 hyperparameter(film MLP 크기, aux weight 0.1, rotation weight 0.5, dropout 0.25)는 한 값만 시험했다. "효과 없음"은 그 값에서의 결과다.

## 다음 단계 (계획에 정한 대로)

PROMISING arm(concat, film, bicross)만 2단계 확인에 들어간다.
- seed 46–49로 새로 학습한다. reference checkpoint와 static rollout은 이미 있다.
- 8 seed를 합쳐 hide-hold·oracle에서 sign-flip p로 판정한다(최소 p 0.0078).
- 설정은 `configs/omy_fusion_ablation_002_confirm.json`이다. 코드, arm, hyperparameter는 1단계와 같다.
