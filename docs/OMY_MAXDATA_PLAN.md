# Max-data retrain of the best setup and test16 measurement (plan, before any training or test16 run)

Request (2026-12-06): retrain the best setup with as much data as possible and measure its performance. The user chose
"train on all data, measure on val16 and test16" when asked, which approves the **second use of test16**. Every test16
number below is labelled as second use.

## Best setup (fixed from earlier stages, nothing selected here)

- Refiner: geometry mode (FoundationPose refiner fine-tuned with robot surface points), fusion gate none.
- Filter: imm-bias-sf (docs/OMY_BIAS_FILTER2_RESULTS.md), same parameter file (outputs/omy_bias_filter_001/params/
  geometry-none-s42.json) and calibration (outputs/omy_filter_001/calibration.json, identical to the test16 first-use
  calibration). Franka sequences are not in val16 / test16, so only the OMY calibration is used here.

## Model D (seeds 42 / 43 / 44)

- Training data: old 86-sequence cache + new OMY train + Franka train (the C data) + the stage-4b held-out OMY (36
  sequences) and Franka (3) caches. The held-out caches are built with the same command and settings
  (`prepare_robot_refiner.py --stride 5 --seed 0 --hypothesis previous`). After this, the stage-4b held-out set is no
  longer held out for D.
- Same training settings as A / B / C (`--mode geometry --fusion-gate none --epochs 20 --batch-size 4 --lr 1e-4
  --head-lr 1e-5`); best.pt on the validation16 one-step cache, as before. No other selection.

## Evaluation

- validation16, both inits: D with static, hide-carry, imm-corr, imm-bias-sf.
- **test16 (second use)**, both inits (oracle-first-frame primary, registered auxiliary), initial poses from the first use
  (outputs/omy_test16_final_001/initial-*), 2 iterations:
  - models: A (geometry-none s42-44), C (s42-44), D (s42-44), FoundationPose (original pretrained refiner);
  - policies: static, hide-carry, imm-corr, imm-bias-sf.
  - Static and hide-carry for A and FoundationPose repeat first-use runs with the current code (comparison in the same run;
    first-use numbers are kept and also reported).
- Reported as they come, no pass / fail: clip-macro surface error, rotation, ADD-S (supplementary), per scenario, failure
  clips; D + imm-bias-sf vs original FoundationPose (static) and vs the first-use best (geometry + hide-carry).
- Nothing is chosen on test16 (no seed, policy, checkpoint or threshold). After this, test16 is not used for tuning.

Outputs: outputs/omy_maxdata_001.
