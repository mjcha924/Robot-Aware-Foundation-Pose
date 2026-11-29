#!/bin/bash
# cad-only-768 stage (plan.json). GPU jobs run one at a time.
set -euo pipefail
cd /home/a09/mj-projects/Robot-Aware-Foundation-Pose
export PATH=~/miniforge3/envs/rafp/bin:$PATH
R=outputs/omy_validation_5080_006; W=outputs/omy_training_5080_003; R4=outputs/omy_validation_5080_004
D=~/mj-projects/omy-tracking-dataset/outputs/omy_pilot/dataset
IO=outputs/omy_comparison_5080_001/initial-oracle; IR=outputs/omy_validation_5080_005/initial-registered-v2
git rev-parse HEAD > $R/code_commit_run.txt
mkdir -p $R/training
for seed in 42 43 44; do
  python scripts/train_robot_refiner.py --train $W/motion-train --val $W/motion-validation --mode cad-only-768 --cad-dataset $D \
    --seed $seed --epochs 20 --batch-size 4 --warmup-epochs 0 --lr 1e-4 --head-lr 1e-5 \
    --output $R/training/temporal-cad-only-768-s$seed > $R/training/temporal-cad-only-768-s$seed.log 2>&1
  echo TRAIN_DONE $seed
done
for seed in 42 43 44; do
  python scripts/run_robot_mismatch.py --dataset $D --initial-poses $IO --initialization oracle-first-frame --perturbations none \
    --checkpoint cad-only-rerun=$R4/training/temporal-cad-only-s$seed/best.pt \
    --checkpoint cad-only-768=$R/training/temporal-cad-only-768-s$seed/best.pt \
    --output $R/evaluation/oracle/seed-$seed --execute > $R/evaluation-oracle-s$seed.log 2>&1
  echo EVAL_ORACLE_DONE $seed
done
for seed in 42 43 44; do
  python scripts/run_robot_mismatch.py --dataset $D --initial-poses $IR --initialization external --perturbations none \
    --checkpoint cad-only-768=$R/training/temporal-cad-only-768-s$seed/best.pt \
    --output $R/evaluation/registered/seed-$seed --execute > $R/evaluation-registered-s$seed.log 2>&1
  echo EVAL_REGISTERED_DONE $seed
done
echo ALL_DONE
