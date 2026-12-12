#!/bin/bash
set -eu
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
O=outputs/omy_final_001; S=$O/smoke; mkdir -p $S
A=/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001
SO=$(grep relative_motion_push $O/req1208-omy.txt | head -1); SF=$(head -1 $O/req1208-franka.txt)
echo "smoke omy $SO franka $SF"
python scripts/prepare_robot_refiner.py $SO --output $S/cache-omy --stride 5 --seed 0 --hypothesis previous --max-frames-per-sequence 60 > $S/cache-omy.log 2>&1
python scripts/prepare_robot_refiner.py $SF --output $S/cache-franka --stride 5 --seed 0 --hypothesis previous --max-frames-per-sequence 60 > $S/cache-franka.log 2>&1
for mode in geometry cad-only; do
  python scripts/train_robot_refiner.py --train $S/cache-omy,$S/cache-franka --val $A/motion-validation --output $S/train-$mode --mode $mode --fusion-gate none --epochs 1 --batch-size 4 --lr 1e-4 --head-lr 1e-5 --seed 42 --no-tensorboard > $S/train-$mode.log 2>&1
  echo "train $mode ok"
done
python - <<PY
import numpy as np, sys; sys.path.insert(0,'src')
from robot_conditioned_pose.omy_sequence import open_sequence
np.save('$S/init.npy', np.asarray(open_sequence('$SO').target(0), dtype=np.float32))
PY
python scripts/evaluate_robot_tracker.py $SO --initial-pose $S/init.npy --initialization oracle-first-frame --method learned --checkpoint $S/train-cad-only/best.pt --output $S/eval-cad --iterations 2 --policy imm-bias-sf --effector-link link6 --policy-calibration outputs/omy_filter_001/calibration.json --filter-params outputs/omy_bias_filter_001/params/geometry-none-s42.json > $S/eval.log 2>&1
echo "eval ok"
python scripts/collect_measurements_train.py --refiner smoke-geometry --checkpoint $S/train-geometry/best.pt --output $S/meas --limit-sequences 1 --limit-frames 8 > $S/collect.log 2>&1
python scripts/collect_measurements_train.py --refiner smoke-cad --checkpoint $S/train-cad-only/best.pt --output $S/meas --limit-sequences 1 --limit-frames 8 >> $S/collect.log 2>&1
python scripts/fit_bias_params.py --refiner smoke-cad --old $S/meas/smoke-cad --new $S/meas/smoke-cad --output $S/params-smoke.json > $S/fit.log 2>&1
echo "collect+fit ok"; echo SMOKE_DONE
