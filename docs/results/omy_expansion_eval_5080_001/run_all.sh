#!/bin/bash
# GPU jobs one at a time. Output: outputs/omy_expansion_eval_5080_001
set -euo pipefail
cd /home/a09/mj-projects/Robot-Aware-Foundation-Pose
export PATH=~/miniforge3/envs/rafp/bin:$PATH
R=outputs/omy_expansion_eval_5080_001; D=/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001; M=$D/dataset_manifest.json; S="--manifest $M --splits train validation"
P4=outputs/omy_validation_5080_004/training; P6=outputs/omy_validation_5080_006/training; P7=outputs/omy_validation_5080_007/training
git rev-parse HEAD > $R/code_commit_start.txt; git status --porcelain --untracked-files=no >> $R/code_commit_start.txt
python scripts/prepare_omy_initial_poses.py --dataset $D $S --output $R/initial-oracle --oracle-first-frame > $R/initial-oracle.log 2>&1; echo INIT_ORACLE_DONE
python scripts/prepare_registered_initial_poses.py --dataset $D $S --output $R/initial-registered > $R/initial-registered.log 2>&1; echo INIT_REGISTERED_DONE
python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $R/initial-oracle --initialization oracle-first-frame --methods visual kinematic-refine --output $R/oracle/baselines --execute > $R/oracle-baselines.log 2>&1; echo ORACLE_BASELINES_DONE
for s in 42 43 44; do
  python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $R/initial-oracle --initialization oracle-first-frame --methods \
    --checkpoint visual-ft=$P4/temporal-visual-s$s/best.pt --checkpoint cad-only=$P4/temporal-cad-only-s$s/best.pt \
    --checkpoint geometry=$P4/temporal-geometry-s$s/best.pt --checkpoint cad-only-768=$P6/temporal-cad-only-768-s$s/best.pt \
    --checkpoint geometry-random-robot=$P7/temporal-geometry-random-robot-s$s/best.pt --checkpoint geometry-shuffled-robot=$P7/temporal-geometry-shuffled-robot-s$s/best.pt \
    --output $R/oracle/seed-$s --execute > $R/oracle-s$s.log 2>&1; echo ORACLE_DONE $s
done
python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $R/initial-registered --initialization external --methods visual --output $R/registered/baselines --execute > $R/registered-baselines.log 2>&1; echo REGISTERED_BASELINES_DONE
for s in 42 43 44; do
  python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $R/initial-registered --initialization external --methods \
    --checkpoint visual-ft=$P4/temporal-visual-s$s/best.pt --checkpoint cad-only=$P4/temporal-cad-only-s$s/best.pt --checkpoint geometry=$P4/temporal-geometry-s$s/best.pt \
    --output $R/registered/seed-$s --execute > $R/registered-s$s.log 2>&1; echo REGISTERED_DONE $s
done
echo ALL_DONE
