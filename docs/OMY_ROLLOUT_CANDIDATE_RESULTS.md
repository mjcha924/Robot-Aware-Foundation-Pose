# OMY rollout candidate training: results (omy_rollout_cand_001)

Design: `docs/OMY_ROLLOUT_CANDIDATE_TRAINING_PLAN.md` (commit `2336e36`). Code: `5ba6371` (runner, plan) and
`26b9dc3` (checker fix); branch `feat/omy-rollout-candidates`, merged into `feat/omy-frame-gate`.
Run on 2026-12-01 on one RTX 5080, in parallel with other jobs (training wall times are therefore not a speed benchmark).
The expansion test split (16 clips) was never listed, opened or used.

## 한눈에 보기 (Korean summary)

- **한 일:** 학습 클립 86개를 고정된 모델 두 개(visual-ft, geometry-none s42)로 실제 추적했어요. 첫 refinement 직전 입력 자세(= 모델이 실제로 겪는 실수)를 모아 후보 은행(bank)을 만들었어요.
  - **P:** 기존 노이즈 후보만 사용
  - **M:** 같은 순서에서 절반을 rollout 후보로 바꿈
  - 시드 42/43/44로 학습해서 val16에서 비교했어요.
- **결과:** M은 잡고 옮기기(−8.2 mm)와 놓고 빠지기(−0.9 mm)에서 세 시드 모두 좋아졌어요. 하지만 완전 가림 장면(검증 2클립)에서 크게 나빠졌어요(+32 mm). 전체 평균 차이(+1.7±3.2 mm)는 같은 설정을 다시 학습할 때 생기는 흔들림(약 ±9 mm)보다 작아서, **M이 더 낫다고 결론 내릴 수 없어요.**
- **등록 초기화 M-s44:** box_full_occlusion_03 한 클립이 최종 오차 9.8 m까지 발산했어요. 숨기지 않고 그대로 기록했어요.

## 1. What was run

| item | setting |
|---|---|
| model | PointNet++ geometry refiner, fusion gate `none`; CachedHeads dropout 0.1 (unchanged), fusion attention dropout 0; same loss and decoder; no Point Transformer, branch dropout, frozen head or update gate |
| start | original pretrained heads (base cache `heads.pt`, sha256 `c588e644…`), no warm start |
| optimisation | 20 epochs × 1,381 batches × batch 4 = 27,620 optimizer steps for both arms; AdamW lr 1e-4, head lr 1e-5, wd 0.01, grad clip 1.0 |
| base cache | `omy_retrain_5080_001/motion-train`, 5,521 samples (manifest sha256 `80d6911e…`); validation cache `motion-validation`, 1,239 samples (`23686851…`) |
| producers (fixed before collection) | visual-ft = retrain `temporal-visual-s42/best.pt` (sha256 `75dcb91a…`); geometry-none = `omy_frame_gate_002/training/geometry-none-s42/best.pt` (`550aa121…`) |
| rollout | train 86 clips, oracle-first-frame, 2 refinements/frame, static propagation, continuous over all frames, **no GT reset**; candidate = recorded input of the first refinement; anchors = stride 5 from frame 1 (same as base cache) |
| arm P | base candidates only (`GT_prev + N(0,1 cm), N(0,10°)`) |
| arm M | same anchor order as P; per batch `round(0.5 × 4)` slots replaced by the same anchor's rollout candidate; producer picked uniformly by a separate numpy RNG (seed = 1000 + learner seed) |
| seeds | 42, 43, 44 (paired P/M) |
| evaluation | val16, 2 iterations, `best.pt` (minimum validation surface error); oracle-first-frame primary, every checkpoint evaluated twice (`learned`, `repeat`); registered init (oracle-mask-assisted FoundationPose register) as auxiliary |

Commands: `outputs/omy_rollout_cand_001/run_main.sh` (runner `scripts/run_omy_rollout_candidate_experiment.py`
with `docs/results/omy_rollout_cand_001/plan_input.json`; resumed once with `--retry-failed`, see §6).
Tests: `pytest tests` → 144 passed.

## 2. Candidate bank (frozen 2026-12-01 14:10 before any training)

Smoke (`outputs/omy_rollout_smoke_001`, 2 train clips) passed: linkage diff 0, cache mismatches 0, re-render diff 0, 1-epoch P/M training.

| producer | samples | anchors covered | invalid | fallback | trans err p50 / p90 / p99 / max (mm) | rot err p50 / p90 (deg) | > 0.1 diameter |
|---|---:|---:|---:|---:|---|---|---:|
| visual-ft | 5,521 | 5,521 / 5,521 | 0 | 0 | 0.73 / 8.0 / 262 / 352 | 1.4 / 91.1 | 9.1 % |
| geometry-none | 5,521 | 5,521 / 5,521 | 0 | 0 | 0.70 / 4.7 / 263 / 315 | 1.2 / 20.6 | 8.0 % |

Fraction beyond 0.1 diameter by scenario (visual-ft / geometry-none): full_occlusion 55.8 % / 73.5 % (355 samples),
relative_motion 19.1 % / 8.3 %, release_retreat 10.9 % / 8.4 %, grasp_transport 4.3 % / 2.1 %, pilot 3.7 % / 2.8 %, partial_occlusion 0 % / 0 %.
These sizes are diagnostics only; nothing was filtered or selected by them.

Checks (`check_rollout_candidates.py`, 4 listed train clips re-derived, file hashes and anchors for all samples):
hypothesis = propagated previous prediction max diff 0.0; cache hypothesis/target/points/anchor/file-hash mismatches 0;
`heads.pt` equals the base cache; 4 re-rendered samples per producer max abs diff 0.0.

| cache (not in Git) | manifest sha256 |
|---|---|
| `outputs/omy_rollout_cand_001/bank/cache/visual-ft-rollout-train` (4.5 GB) | `c5960e1ec1b85eab3d8e80d7ba67060a60c6f025d734e377acf82d8c0e2782b1` |
| `outputs/omy_rollout_cand_001/bank/cache/geometry-none-rollout-train` (4.5 GB) | `637c55f99bcda24fbc93660a9c00206249d89f8a881c22e9598f94daeacf64a3` |

## 3. Training provenance

| run | optimizer steps | samples base / rollout / fallback (20 epochs) | producer visual-ft / geometry-none | best epoch | best val surface (mm) |
|---|---:|---|---|---:|---:|
| P-s42 | 27,620 | 110,420 / 0 / 0 | – | 15 | 3.08 |
| P-s43 | 27,620 | 110,420 / 0 / 0 | – | 16 | 3.03 |
| P-s44 | 27,620 | 110,420 / 0 / 0 | – | 19 | 3.12 |
| M-s42 | 27,620 | 55,220 / 55,200 / 0 | 27,635 / 27,565 | 17 | 3.40 |
| M-s43 | 27,620 | 55,220 / 55,200 / 0 | 27,713 / 27,487 | 16 | 3.40 |
| M-s44 | 27,620 | 55,220 / 55,200 / 0 | 27,768 / 27,432 | 14 | 3.35 |

Actual mix ratio 55,200 / 110,420 = 49.99 %. Anchor order (`anchors.jsonl`) is identical between P and M for every seed
(27,620 batches compared). Peak CUDA memory 0.19 GiB per training process.
Note: the validation loss is computed on base-perturbation validation candidates, so M's higher best val (3.35–3.40 vs 3.03–3.12 mm)
is not a tracking result.

## 4. Results: val16 clip-macro surface error (mm)

Two lost definitions are reported separately:
- **lost_final50:** final-frame surface error > 50 mm.
- **outcome (failure analysis):** a clip with ≥ 15 consecutive frames > 0.1 diameter is classified recovered / spin (final ADD-S < 0.1 diameter) / lost; otherwise clean.

| init | run | all | full_occl (2) | grasp_transport (4) | partial_occl (3) | relative_motion (3) | release_retreat (4) | lost_final50 | clean/rec/spin/lost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| oracle | P-s42 | 1.77 | 1.72 | 1.86 | 0.65 | 1.64 | 2.63 | 0/16 | 13/3/0/0 |
| oracle | P-s43 | 6.04 | 1.91 | 18.59 | 0.69 | 1.71 | 2.82 | 1/16 | 13/2/0/1 |
| oracle | P-s44 | 6.15 | 23.15 | 9.59 | 0.70 | 1.61 | 1.72 | 2/16 | 12/2/1/1 |
| oracle | M-s42 | 1.45 | 1.98 | 1.53 | 0.63 | 1.76 | 1.48 | 0/16 | 14/2/0/0 |
| oracle | M-s43 | 6.10 | 39.46 | 1.71 | 0.67 | 1.50 | 1.32 | 1/16 | 12/3/0/1 |
| oracle | M-s44 | 11.51 | 82.12 | 2.06 | 0.73 | 1.06 | 1.55 | 1/16 | 12/3/0/1 |
| registered | P-s42 | 4.22 | 20.82 | 1.90 | 0.65 | 1.66 | 2.85 | 1/16 | 12/3/1/0 |
| registered | P-s43 | 4.18 | 1.87 | 11.31 | 0.69 | 1.71 | 2.70 | 1/16 | 13/2/0/1 |
| registered | P-s44 | 6.38 | 23.15 | 9.30 | 0.68 | 1.63 | 2.92 | 2/16 | 12/2/1/1 |
| registered | M-s42 | 1.39 | 1.49 | 1.54 | 0.63 | 1.77 | 1.49 | 0/16 | 14/2/0/0 |
| registered | M-s43 | 1.45 | 2.16 | 1.78 | 0.67 | 1.52 | 1.30 | 0/16 | 12/4/0/0 |
| registered | M-s44 | 235.16 | 1871.62 | 1.98 | 0.72 | 1.07 | 1.51 | 1/16 | 12/3/0/1 |

### Paired M − P, same seed (mm; negative = M better; mean ± sd [s42/s43/s44])

| init | all | full_occl | grasp_transport | partial_occl | relative_motion | release_retreat |
|---|---|---|---|---|---|---|
| oracle | +1.70 ± 3.17 [−0.3/+0.1/+5.4] | +32.26 ± 29.71 [+0.3/+37.6/+59.0] | −8.24 ± 8.29 [−0.3/−16.9/−7.5] | −0.00 | −0.21 ± 0.33 | −0.94 ± 0.69 [−1.1/−1.5/−0.2] |
| registered | +74.40 ± 133.69 [−2.8/−2.7/+228.8] | +609.81 ± 1072.75 [−19.3/+0.3/+1848.5] | −5.74 ± 4.79 [−0.4/−9.5/−7.3] | +0.00 | −0.21 ± 0.34 | −1.39 ± 0.02 |

(In `tables.md` this section is headed "Paired difference vs none"; the analysis script was run with `--baseline-arm P`,
so the values are M − P. The heading text is a leftover of the frame-gate script.)

### Translation / rotation (rotation is primary; ADD-S supplementary), all 16

| init | run | trans mm | rot deg | ADD-S mm | bad-frame fraction |
|---|---|---:|---:|---:|---:|
| oracle | P-s42 / M-s42 | 1.35 / 1.05 | 4.08 / 3.80 | 1.11 / 0.98 | 0.023 / 0.021 |
| oracle | P-s43 / M-s43 | 5.63 / 5.70 | 4.67 / 5.48 | 5.05 / 4.71 | 0.041 / 0.070 |
| oracle | P-s44 / M-s44 | 3.19 / 11.07 | 12.82 / 7.06 | 2.72 / 9.04 | 0.085 / 0.071 |
| registered | P-s42 / M-s42 | 1.76 / 1.01 | 8.23 / 3.70 | 1.41 / 0.96 | 0.070 / 0.020 |
| registered | P-s43 / M-s43 | 3.73 / 1.07 | 5.00 / 3.75 | 2.92 / 0.96 | 0.040 / 0.023 |
| registered | P-s44 / M-s44 | 3.41 / 234.88 | 13.05 / 9.56 | 2.79 / 232.69 | 0.088 / 0.070 |

M has lower mean rotation error in 5 of 6 paired runs; the remaining one (oracle s43) is worse by 0.8°.

### Failures (clips with mean > 10 mm or final > 50 mm; mean / final mm)

| init | seed | P | M |
|---|---|---|---|
| oracle | 42 | – | – |
| oracle | 43 | cylinder_grasp_transport_05 70.1 / 322.3 | box_full_occlusion_03 76.0 / 106.7 |
| oracle | 44 | cylinder_grasp_transport_03 31.0 / 193.4; box_full_occlusion_03 44.7 / 57.7 | box_full_occlusion_03 162.3 / 214.7 |
| registered | 42 | box_full_occlusion_03 39.8 / 51.5 | – |
| registered | 43 | cylinder_grasp_transport_05 40.9 / 166.5 | – |
| registered | 44 | cylinder_grasp_transport_03 31.1 / 192.1; box_full_occlusion_03 44.8 / 57.7 | box_full_occlusion_03 3741.3 / 9806.7 |

Pattern: M removes the grasp-transport cylinder failures in every seed where P had them, but box_full_occlusion_03 becomes
M's failure clip (2 of 3 oracle seeds; registered s44 diverges to metres). Re-appearance recovery after occlusion:
P 35/34/33 and M 35/34/34 occlusion events recovered (oracle s42/43/44); median recovery time 0 s for all runs.

### Repeatability

Every checkpoint re-evaluated (`repeat`): 16/16 clips bit-identical, max diff 0.0000 mm for all six runs.

## 5. Interpretation

- **No overall improvement claim.** Paired M − P over all 16 clips is +1.70 ± 3.17 mm (oracle). Stage 0 showed that
  retraining the *same* none-s42 configuration gives 3.19 / 9.48 / 10.57 / 12.00 mm on val16, i.e. training noise of
  roughly ±9 mm on this mean. P itself reproduces the frame-gate `none` setting and lands at 1.77 / 6.04 / 6.15 mm
  (frame gate none: 3.19 / 2.89 / 6.15 mm).
- **Scenario-level signal, consistent in sign across seeds:** grasp_transport (M better in 3/3 seeds, both inits) and
  release_retreat (3/3, both inits). These are scenarios where the producers' own drift is moderate, so the candidates resemble
  what the refiner meets.
- **Full occlusion gets worse with M.** Its bank candidates are dominated by large drifts (56–74 % beyond 0.1 diameter, up to
  ~260 mm); with only 2 validation clips, one clip (box_full_occlusion_03) decides the scenario mean. This matches the earlier
  failure analysis: during 0 % visibility the image cannot correct the pose, and training on far-off candidates without visual
  evidence appears to make the refiner move further rather than hold.
- Rotation (primary per project rule) improves in 5/6 paired runs, but the margins are within seed spread.

## 6. Failures in the run itself and how they were handled

- `bank-check-visual-ft` first failed with a `KeyError`: the checker tried to re-derive samples from sequences it had not loaded.
  Fixed in `26b9dc3` (re-derive only listed sequences; hash and anchor checks still over all samples). The failed log is kept in
  `outputs/omy_rollout_cand_001/logs/`; the queue was resumed with `--retry-failed` (no completed job was re-run).
- No invalid candidates and no fallbacks occurred (reason codes nonfinite / invalid_homogeneous / nonpositive_depth /
  crop_or_render_failed were all zero).
- Final status: 33/33 jobs completed with exit 0 (`docs/results/omy_rollout_cand_001/status.json`); nothing is still running.

## 7. Limits

- 3 seeds; full_occlusion has 2 validation clips, so its scenario mean is one-clip-dominated.
- GPU was shared with other jobs; training is not deterministic on this machine (stage 0), so per-seed differences are noisy.
- Registered init uses the oracle visible mask (oracle-mask-assisted), not a deployable detector.
- One rollout bank per producer; producers were fixed by rule (seed 42), not tuned.

## 8. Files

Checkpoints and caches are not in Git.

| run | `best.pt` sha256 | path |
|---|---|---|
| P-s42 | `b1e0944c158a57307f1818d16994a2ee4add4373d3d46428dafc329dcbf909b6` | `outputs/omy_rollout_cand_001/training/geometry-P-s42/best.pt` |
| P-s43 | `c7cfeb64e794166d38b9b3aff5838612d083b50bea7db1145b09fefc7bb92cbd` | `…/geometry-P-s43/best.pt` |
| P-s44 | `1ec1303188212a7f22c62e7ceaded84cde74d499f0c5e431c876e514ef5c64c8` | `…/geometry-P-s44/best.pt` |
| M-s42 | `949326c06bd566ea900230259038a31f868ef13cd8816fe4f5f2d979ac40fbcf` | `…/geometry-M-s42/best.pt` |
| M-s43 | `d883dbb1354675ae10027dc90feae72b24b1f65cbec1a354f28290e92805d414` | `…/geometry-M-s43/best.pt` |
| M-s44 | `f3bc0ac7820672fad0f82e60c83f7a20a880bed738930539ca0ebbb19db3c17b` | `…/geometry-M-s44/best.pt` |

Root: `~/mj-projects/rafp-rollout/outputs/omy_rollout_cand_001/` (bank/, training/, eval/, analysis/, logs/).
In Git (`docs/results/omy_rollout_cand_001/`): plan_input.json, resolved_plan.json, status.json, bank_freeze.json,
check-*.json, tables.md, results.json.

---

# Stage 0 and stage 1 (same session, reported separately)

## Stage 0: determinism

- Evaluation is deterministic: re-evaluating the same checkpoint gives bit-identical clip results (also confirmed for all six
  checkpoints above).
- Training is not: four trainings of the same geometry-none s42 configuration gave val16 means of 3.19 / 9.48 / 10.57 / 12.00 mm
  (`~/mj-projects/rafp-frame-gate/outputs/omy_stability_001`). Differences smaller than this spread should not be read as effects.

## Stage 1: tracking policies without retraining (`omy_policy_001`, code `38f6a03`)

Policies: **static** (existing), **attach-closed** (gripper closed → move object rigidly with the effector),
**dual** (refine a static and an attached candidate; visible → higher FoundationPose score, hidden → gripper hint),
**dual-hold** (dual, but skip refinement while hidden). Thresholds calibrated on train only
(`docs/results/omy_policy_001/calibration.json`): gripper closed if mean finger joint > 0.4508 (Otsu; closed in 72 % of train frames);
hidden if fraction > 0.85 (balanced accuracy 0.977). Val16, oracle-first-frame; all 21 evaluations completed.

Clip-macro surface error mm (lost_final50 count):

| model | static | attach-closed | dual | dual-hold |
|---|---:|---:|---:|---:|
| geometry-none-s42 | 3.19 (1) | 13.61 (2) | 5.44 (2) | 1.86 (0) |
| geometry-none-s43 | 2.89 (1) | 4.07 (1) | 2.84 (1) | 1.93 (0) |
| geometry-none-s44 | 6.15 (2) | 6.12 (2) | 4.39 (1) | 6.01 (1) |
| geometry-frame-s42 | 14.49 (2) | 1.79 (0) | 11.79 (2) | 8.44 (2) |
| geometry-frame-s43 | 3.17 (1) | 3.27 (1) | 3.21 (1) | 6.34 (1) |
| geometry-frame-s44 | 4.04 (1) | 3.59 (1) | 11.04 (2) | 1.92 (0) |
| FoundationPose (visual) | 11.78 (1) | 5.17 (0) | 5.25 (0) | 8.36 (1) |

Per-clip means over the six geometry checkpoints (full table: `docs/results/omy_policy_001/tables.md`):
cylinder_grasp_transport_03 44.9 → 1.7 mm and cylinder_release_retreat_03 6.0 → 1.4 mm with dual-hold, but
box_full_occlusion_03 16.5 → 37.0, cylinder_full_occlusion_03 1.7 → 10.2 and box_release_retreat_03 0.7 → 6.5 mm.

Interpretation: attaching to the gripper helps when the object really is held (grasp/transport), and hurts when the gripper
is closed but the object is not held or is occluded by something else. No policy is better for every checkpoint; dual-hold is
better than static for all three geometry-none seeds but not for geometry-frame. FoundationPose (no robot input) benefits most
from attach-closed / dual (11.78 → 5.2 mm). No default is changed on this basis.
