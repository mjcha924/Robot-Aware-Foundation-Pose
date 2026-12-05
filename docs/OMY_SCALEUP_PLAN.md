# Stage 4b (scaled up): retrain the geometry refiner on all new data, OMY and Franka mixed (plan, before any training)

Request (2026-12-06): put the grasp / release handover (4a) on hold; retrain what has worked so far on the new data, at a
larger scale and with both robots, to check whether the current model is biased toward the first few training sequences.
This replaces the 4b section of docs/OMY_STAGE4_PLAN.md (which waited for more Franka data). 4a stays implemented but is not
run.

## Data (read-only, omy-tracking-dataset outputs; `scripts/build_scaleup_pool.py`)

Data-branch state on 2026-12-06: no generation process is running; the last batch (generation_completion_20261205) stopped at
00:06 on an OMY trial that failed its behaviour check, with 5 Franka trials accepted.

Pool rule (in the script docstring): every split=train sequence whose expansion_acceptance passed, plus accepted lighting
derivatives of pooled parents, excluding frames already in the old 86-sequence train cache, diagnostic / compatibility
samples and the data branch's reserved Franka pause_reverse family; one copy per (parent group, sequence name). The script
stops if any pool group is in the old train cache or in any validation / test group (only the split field of non-train
manifests is read).

Split by parent group, per robot: sha256(group) mod 3 == 0 -> held-out, topped up to at least ceil(n/3) groups in sha256
order. Lighting derivatives and other views of a group stay together.
- Correction before any training: the first version (outputs/omy_scaleup_001/pool, kept) only guaranteed one Franka
  group, which gave a single 504-frame Franka held-out clip. pool_v2 is used.

| robot / split | groups | parents | lighting derivatives | frames |
|---|---:|---:|---:|---:|
| OMY train | 14 | 22 | 38 | 26,578 |
| OMY held-out | 7 | 12 | 24 | 14,472 |
| Franka train | 6 | 8 | 6 | 9,517 |
| Franka held-out | 3 | 3 | 0 | 1,708 |

Franka held-out covers grasp_transport, partial_occlusion and release_retreat (one group each).

## Models (geometry refiner, the mode used by geometry-none; seeds 42 / 43 / 44)

- A: existing geometry-none (old 86 OMY train sequences, 5,521 samples). Not retrained.
- B: old cache + new OMY train.
- C: old cache + new OMY train + Franka train.
- Same settings as geometry-none: `--mode geometry --fusion-gate none --epochs 20 --batch-size 4 --lr 1e-4 --head-lr 1e-5`,
  best.pt chosen on the same validation16 one-step cache (motion-validation). New caches: `prepare_robot_refiner.py --stride 5
  --seed 0 --hypothesis previous` (identical settings to the old cache; provenance checked equal).
- B vs C: effect of adding Franka (C also has more samples; size is not matched, noted as a limit).
  A vs B: effect of more and more varied OMY data.

## Evaluation (oracle-first-frame init unless stated)

- Held-out OMY (36 sequences) and held-out Franka (3), all four refiners (A, B, C, FoundationPose as reference, not
  retrained).
- validation16, both inits, for B and C. A numbers are the existing stage-3 / 3d runs (same code path, same clips,
  initial poses and checkpoints). This is another use of validation16, labelled.
- Policies (the ones that worked so far): static, hide-carry, imm-corr, imm-bias-sf. Same calibration and parameter files as
  before (IMM / bias parameters were fitted with geometry-none-s42 measurements and are transferred unchanged to B and C).
  imm-bias-sf on OMY held-out is partly in-sample for its bias table (fitted with all 31 OMY-O parents).
- Reported regardless of outcome: clip-macro surface error, rotation, ADD-S (supplementary), failure clips, per scenario,
  per robot; the cause clips from docs/OMY_NEWDATA_EVAL_RESULTS.md if they are in the held-out set.

## Not done here

test16; the 4a handover; any change to metrics, thresholds or the validation split; refitting IMM / bias parameters.
