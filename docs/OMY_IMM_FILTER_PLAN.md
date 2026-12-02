# OMY stage 3: replace the hidden rules by an IMM filter on SE(3) (omy_filter_001) — plan

Written 2026-12-02, before any stage-3 validation run. Branch `feat/omy-hidden-policy`. All numbers below come from TRAIN
only (`scripts/measurement_noise_train.py`, `scripts/mode_stats_train.py`; outputs in `docs/results/omy_filter_001/`).
Validation was used in earlier stages (recorded there). Test 16 is being used once for the hide rules
(`OMY_TEST16_FINAL_PLAN.md`); any later test16 number for this filter is a second use and will be labelled so.

## Why

hide-hold / hide-carry are 0/1 rules: trust the image fully or not at all, attach fully or not at all. Stage 2c showed a
"small update" gate creeps. A filter replaces both switches by distributions: a measurement weight that follows the
measurement noise and the prediction uncertainty, and a probability of being held.

## TRAIN findings that fix the design

Measurement = refined pose from the prediction (producer geometry-none-s42, 86 train sequences, 9,193 frames).
Conditional on a good prediction (< 5 mm), the measurement error grows smoothly with the probe hidden fraction h:

| h | 0–0.2 | 0.2–0.4 | 0.4–0.6 | 0.6–0.7 | 0.7–0.8 | 0.8–0.85 | 0.85–0.9 | 0.9–0.95 | 0.95–1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| per-axis trans std mm | 0.24 | 0.39 | 0.54 | 0.67 | 0.90 | 1.52 | 1.35 | 2.27 | 2.81 |
| asym rot p50 / p90 deg | 0.6 / 1.3 | 0.9 / 2.0 | 1.4 / 2.9 | 1.0 / 5.3 | 2.2 / 5.0 | 2.4 / 5.5 | 2.4 / 6.6 | 2.3 / 4.5 | – |
| P(meas worse than prediction) | 0.50 | 0.27 | 0.34 | 0.38 | 0.41 | 0.59 | 0.57 | 0.51 | 0.69 |

- Measurement errors are strongly correlated in time (lag 3 frames: 0.81 at h < 0.4, 0.54 at h ≥ 0.85), because each
  refinement starts from the previous output. A filter that treats them as independent will over-trust a biased
  measurement under occlusion (the creep seen in stage 2c).
- Motion model (GT, link6): mode switch per frame with the gripper closed 0.46 % (static → held) / 0.43 % (held → static);
  open: 0.24 % / 22.7 %. Process noise of the matching mode, per axis: static trans 0.15 / 0.07 / 0.39 mm, rot 0.46 / 1.15 /
  0.06 deg; held trans 0.23 / 0.22 / 0.59 mm, rot 0.53 / 1.42 / 0.43 deg.

## Filter (fixed now)

- State: world object pose T (camera poses known), error state ξ ∈ R^6 (rotation, translation) with T = T̂ Exp(ξ), covariance P.
- Modes: static (T_k = T_{k-1}) and held (T_k = E_k E_{k-1}^-1 T_{k-1}, link6 FK). IMM with switching matrix chosen by the
  gripper reading (closed / open values above), Q per mode = diagonal of the per-axis variances above.
- Measurement: one refinement per frame, started from the prior mean of the more probable mode (in camera frame), mapped
  to world. Innovation ν = Log(T̂^-1 z), H = I. R(h) diagonal: translation per-axis variance and rotation variance
  (rotation std = p50 × 1.4826 of the asymmetric object, nearest populated bin) from the table above, looked up at h of
  the probe at the refinement start (same probe as before).
- Mode probabilities updated with the Gaussian innovation likelihood of each mode; output = posterior mean of the more
  probable mode (no SE(3) averaging).
- Initial: mode static with probability 1, P = R(0).

Two variants, both fixed now and both reported:

| variant | R |
|---|---|
| imm | R(h) from the table (independent-noise assumption) |
| imm-corr | R(h) × (1+ρ)/(1−ρ), ρ = per-frame correlation from the lag-3 values (ρ = c^(1/3)): h < 0.4: c 0.81; 0.4–0.7: 0.74; 0.7–0.85: 0.56; ≥ 0.85: 0.54 |

Degenerate check (unit test): static mode only, R = 0 for h ≤ 0.85 and R = ∞ above reproduces hide-hold's decision.

## Runs, checks, criteria

- 16 checkpoints (none, P, M, frame, constant × s42/43/44, FoundationPose) × 2 variants × 2 inits = 64 runs, val16, 2 iterations,
  output `outputs/omy_filter_001/eval/`, after the test16 run has finished (GPU not shared).
- Criteria as stage 2 (paired with static: c1 full_occlusion better in every seed; c2 no visible scenario worse > 0.5 mm),
  plus failure-clip counts against hide-hold and hide-carry. A variant passing c1 and c2 for every family in both inits is the
  candidate to replace the rules; otherwise results are recorded as they are.
- Unlike the hide rules, the filter changes visible frames too (the output is a weighted pose, not the refinement), so the
  bit-identity check does not apply; reported instead: clips with no hidden frames, filter − static.
