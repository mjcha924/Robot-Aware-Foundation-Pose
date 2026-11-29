#!/bin/bash
# Random/shuffled robot training controls (plan.json). GPU jobs run one at a time.
set -euo pipefail
cd /home/a09/mj-projects/Robot-Aware-Foundation-Pose
export PATH=~/miniforge3/envs/rafp/bin:$PATH
R=outputs/omy_validation_5080_007; W=outputs/omy_training_5080_003; R4=outputs/omy_validation_5080_004
D=~/mj-projects/omy-tracking-dataset/outputs/omy_pilot/dataset
IO=outputs/omy_comparison_5080_001/initial-oracle; IR=outputs/omy_validation_5080_005/initial-registered-v2
git rev-parse HEAD > $R/code_commit_run.txt
mkdir -p $R/training
for mode in geometry-random-robot geometry-shuffled-robot; do for seed in 42 43 44; do
  python scripts/train_robot_refiner.py --train $W/motion-train --val $W/motion-validation --mode $mode \
    --seed $seed --epochs 20 --batch-size 4 --warmup-epochs 0 --lr 1e-4 --head-lr 1e-5 \
    --output $R/training/temporal-$mode-s$seed > $R/training/temporal-$mode-s$seed.log 2>&1
  echo TRAIN_DONE $mode $seed
done; done
for seed in 42 43 44; do
  python scripts/run_robot_mismatch.py --dataset $D --initial-poses $IO --initialization oracle-first-frame --perturbations none \
    --checkpoint geometry-rerun=$R4/training/temporal-geometry-s$seed/best.pt \
    --checkpoint random-robot=$R/training/temporal-geometry-random-robot-s$seed/best.pt \
    --checkpoint shuffled-robot=$R/training/temporal-geometry-shuffled-robot-s$seed/best.pt \
    --output $R/evaluation/oracle/seed-$seed --execute > $R/evaluation-oracle-s$seed.log 2>&1
  echo EVAL_ORACLE_DONE $seed
done
for seed in 42 43 44; do
  python scripts/run_robot_mismatch.py --dataset $D --initial-poses $IR --initialization external --perturbations none \
    --checkpoint random-robot=$R/training/temporal-geometry-random-robot-s$seed/best.pt \
    --checkpoint shuffled-robot=$R/training/temporal-geometry-shuffled-robot-s$seed/best.pt \
    --output $R/evaluation/registered/seed-$seed --execute > $R/evaluation-registered-s$seed.log 2>&1
  echo EVAL_REGISTERED_DONE $seed
done
echo ALL_DONE
