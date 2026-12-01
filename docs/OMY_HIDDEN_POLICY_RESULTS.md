# OMY stage 2: no visual update while hidden — results (omy_hidden_policy_001)

Plan: `docs/OMY_HIDDEN_POLICY_PLAN.md` (written before any stage-2 validation run). Code `acaed05` on
`feat/omy-hidden-policy`; analysis `scripts/analyze_hidden_policy.py`. Run 2026-12-01 20:48–22:53, RTX 5080,
evaluation only (no retraining). Test 16 withheld.

## 한눈에 보기 (Korean summary)

- **한 일:** 물체가 가려졌다고 판단되면 이미지로 고치지 않아요. 그 대신 로봇 정보로 예측만 해요.
  - **hide-hold:** 그 자리에 둬요.
  - **hide-carry:** 그리퍼가 닫혀 있고 직전에 물체가 손과 같이 움직였으면 손을 따라가요.
  - 보이는 프레임에서는 원래 방식과 완전히 같아요. 가려진 프레임이 없는 클립은 모두 결과가 완전히 같은 것을 확인했어요.
- **결과:** 모든 모델에서 큰 실패가 거의 사라졌어요.
  - 실패 클립(평균 > 10 mm 또는 최종 > 50 mm) 수, 정답 첫 프레임 초기화 기준이에요.
    - static: 10개
    - hide-hold: 1개 (가려짐과 무관한 FoundationPose 실패)
    - hide-carry: 3개
  - geometry 모델들의 val16 평균은 hide-hold 1.3–1.7 mm, hide-carry 1.0–1.3 mm(실패 클립이 있는 s43 두 개는 3.3 mm)로 내려갔어요. static은 1.4–11.5 mm였어요.
  - 등록 초기화 M-s44는 235 mm → 1.03 mm가 됐어요.
- **미리 정한 성공 기준:** 완전 가림 개선(기준 1)은 모든 조합에서 통과했어요. 보이는 장면에서 0.5 mm 넘게 나빠지지 않을 것(기준 2)은 일부 조합에서 통과하지 못했어요. 통과하지 못한 경우는 두 가지예요.
  - hide-hold는 잡고 옮기는 중 가려지면 물체를 제자리에 둬서 +0.9~1.7 mm 나빠졌어요.
  - hide-carry는 s43 두 모델에서 box_release_retreat_03 클립 하나가 놓는 순간 가려졌다가 회전이 뒤집혔어요(+6 mm).

## Setup

| item | value |
|---|---|
| policies | static (existing evaluations), hide-hold, hide-carry (definitions in the plan) |
| thresholds | stage-1 `calibration.json` (TRAIN only): hidden fraction > 0.85 at τ = 0.1 diameter; gripper closed > 0.4508 |
| carry rule | `CarryEvidence` window 10 visible frames, 5 mm; TRAIN check (GT poses, best case): false attaches 217 → 5, balanced accuracy 0.784 → 0.957 (`check_carry_evidence.json`) |
| models | geometry-none s42/43/44 (`omy_frame_gate_002`), rollout P and M s42/43/44 (`omy_rollout_cand_001`), FoundationPose (method visual) |
| inits | oracle-first-frame (primary), registered (oracle-mask-assisted, auxiliary) |
| runs | 40 × val16, 2 iterations; 40/40 completed, 0 failed |

Checks: smoke (2 clips) passed; over all 40 runs, every clip with no frame judged hidden is bit-identical to static
(0 mismatches, compared on pose values). P-s44 has model weights identical to geometry-none-s44 (same configuration and
seed reproduced exactly; file hashes differ only by metadata), so P and none share their s44 result and are not
independent seeds there.

## Oracle-first-frame: clip-macro surface error mm (static → hide-hold / hide-carry)

| model | static | hide-hold | hide-carry | full_occlusion static → hold / carry | rot deg static → hold / carry | lost_final50 static → hold / carry |
|---|---:|---:|---:|---|---|---|
| none-s42 | 3.19 | 1.40 | 1.22 | 1.81 → 1.17 / 1.17 | 4.36 → 3.49 / 3.60 | 1 → 0 / 0 |
| none-s43 | 2.89 | 1.69 | 3.35 | 2.04 → 1.09 / 1.09 | 5.07 → 4.45 / 10.74 | 1 → 0 / 1 |
| none-s44 (= P-s44) | 6.15 | 1.52 | 1.15 | 23.15 → 0.63 / 0.63 | 12.82 → 3.60 / 3.73 | 2 → 0 / 0 |
| P-s42 | 1.77 | 1.57 | 1.31 | 1.72 → 1.21 / 1.21 | 4.08 → 3.86 / 4.28 | 0 → 0 / 0 |
| P-s43 | 6.04 | 1.62 | 3.33 | 1.91 → 1.29 / 1.29 | 4.67 → 3.50 / 9.50 | 1 → 0 / 1 |
| M-s42 | 1.45 | 1.43 | 1.18 | 1.98 → 0.71 / 0.71 | 3.80 → 3.35 / 3.42 | 0 → 0 / 0 |
| M-s43 | 6.10 | 1.27 | 1.05 | 39.46 → 0.59 / 0.59 | 5.48 → 3.14 / 3.05 | 1 → 0 / 0 |
| M-s44 | 11.51 | 1.70 | 1.08 | 82.12 → 0.77 / 0.77 | 7.06 → 2.84 / 2.36 | 1 → 0 / 0 |
| FoundationPose | 11.78 | 3.66 | 3.44 | 60.25 → 1.48 / 1.48 | 26.77 → 17.27 / 17.25 | 1 → 0 / 0 |

Failure-analysis outcomes (clean/recovered/spin/lost) and per-scenario columns: `docs/results/omy_hidden_policy_001/tables.md`.

## Pre-registered criteria (paired with static, same checkpoint)

| init | family | hide-hold: c1 / c2 (worst visible change) | hide-carry: c1 / c2 (worst visible change) |
|---|---|---|---|
| oracle | none | yes / yes (+0.00) | yes / **no** (+6.20) |
| oracle | P | yes / **no** (+0.90) | yes / **no** (+6.51) |
| oracle | M | yes / **no** (+1.07) | yes / yes (+0.00) |
| oracle | FoundationPose | yes / yes | yes / yes |
| registered | none | yes / yes | yes / yes |
| registered | P | yes / **no** (+1.19) | yes / **no** (+6.73) |
| registered | M | yes / **no** (+1.65) | yes / yes |
| registered | FoundationPose | yes / yes | yes / yes |

c1: full_occlusion better in every seed. c2: no visible-dominated scenario (grasp_transport, partial_occlusion,
relative_motion, release_retreat) worse by > 0.5 mm in any seed. Neither policy passes c2 for every family, so by the
rule fixed in the plan neither is declared the new default.

Paired all-clip change (oracle, mean over seeds): hide-hold −2.54 (none), −3.08 (P), −4.88 (M), −8.11 (FoundationPose) mm;
hide-carry −2.17, −2.72, −5.25, −8.33 mm. Registered: hide-hold −3.44 / −3.24 / −77.82 / −1.46; hide-carry −3.80 / −2.97 / −78.26 / −1.67 mm.

## Where each policy fails

- **hide-hold, grasp_transport (+0.9 to +1.7 mm on the scenario mean):** while the object is carried and hidden, holding it in
  place leaves it behind; refinement recovers it after re-appearance, so the damage is small, but it is the reason for c2 failures.
- **hide-carry, box_release_retreat_03 (none-s43 and P-s43, both inits; mean 33.8 mm, final 57.7 mm, outcome spin):**
  the hidden flag fires at frames 120–131 while the object is 20–34 % visible and being released. The attached and then
  static hold drift to 16 mm; when refinement resumes it converges with a flipped box orientation (translation error ~2 mm,
  rotation wrong). hide-hold drifted similarly (17.6 mm) but recovered the right orientation in the same clip.
- **FoundationPose cylinder_relative_motion_03 (13.3 mm)** is unchanged by both policies: no frame is judged hidden there; it is a
  visible-frame failure.

Runtime hidden flag vs GT label (visible/amodal < 0.1), all frames of all oracle runs: hide-hold 2,996 hit / 64 missed hidden
frames, 857 flagged frames that the label calls visible (e.g. the 0.20–0.34 visibility frames of the release clip above).

## Interpretation

- Not updating from the image while the object is hidden removes nearly all large failures for every model, including plain
  FoundationPose, at no cost on clips without hidden frames (bit-identical). This is the effect the rollout-candidate experiment
  could not get from training.
- Once hidden frames are handled, the differences between checkpoints that dominated earlier comparisons (e.g. M-s44's 235 mm)
  mostly disappear: all geometry checkpoints land at 1.0–1.7 mm (hide-carry, excluding the release-clip failure).
- Remaining risk is the hidden flag on *partially* visible frames during release; the carry decision itself did not cause a failure
  in these runs.

## Limits

- Validation clips were inspected in the step-0 diagnosis that motivated the carry rule (recorded in the plan). Thresholds were not
  tuned on validation, but the design was informed by 3 validation clips; the test split is needed for an unbiased number.
- full_occlusion has 2 clips; release failure is one clip in two checkpoints.
- P-s44 = none-s44 (identical weights), so the P and none families share one seed.
- Registered init is oracle-mask-assisted.

## Files

- In Git: `docs/results/omy_hidden_policy_001/` (tables.md, results.json, calibration.json, check_carry_evidence.json, jobs.txt, code_commit.txt).
- Not in Git: `outputs/omy_hidden_policy_001/eval/` (poses, policy.jsonl per clip), worker logs, smoke.
