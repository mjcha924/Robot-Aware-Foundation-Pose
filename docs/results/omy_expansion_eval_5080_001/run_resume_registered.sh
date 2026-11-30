#!/bin/bash
# Resume after power loss 2026-11-30 (~12:58 boot). Oracle stage was complete. The partial
# registered/ (visual baseline 25/66) is kept untouched as interrupted; the registered stage
# is rerun from scratch into registered-r2/ with identical commands.
set -euo pipefail
cd /home/a09/mj-projects/Robot-Aware-Foundation-Pose
export PATH=~/miniforge3/envs/rafp/bin:$PATH
R=outputs/omy_expansion_eval_5080_001; D=/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001; M=$D/dataset_manifest.json; S="--manifest $M --splits train validation"
P4=outputs/omy_validation_5080_004/training
mkdir $R/registered-r2
git rev-parse HEAD > $R/registered-r2/code_commit_start.txt; git status --porcelain --untracked-files=no >> $R/registered-r2/code_commit_start.txt
python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $R/initial-registered --initialization external --methods visual --output $R/registered-r2/baselines --execute > $R/registered-r2-baselines.log 2>&1; echo REGISTERED_BASELINES_DONE
for s in 42 43 44; do
  python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $R/initial-registered --initialization external --methods \
    --checkpoint visual-ft=$P4/temporal-visual-s$s/best.pt --checkpoint cad-only=$P4/temporal-cad-only-s$s/best.pt --checkpoint geometry=$P4/temporal-geometry-s$s/best.pt \
    --output $R/registered-r2/seed-$s --execute > $R/registered-r2-s$s.log 2>&1; echo REGISTERED_DONE $s
done
echo ALL_DONE
