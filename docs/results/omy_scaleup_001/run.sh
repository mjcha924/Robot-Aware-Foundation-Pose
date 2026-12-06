#!/bin/bash
# Stage 4b scale-up (docs/OMY_SCALEUP_PLAN.md): caches -> training B/C x 3 seeds -> evaluation. Never overwrites.
set -u
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
O=outputs/omy_scaleup_001; POOL=$O/pool_v2/pool.json
OLD=/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001
log(){ echo "$(date '+%m-%d %H:%M') $*" | tee -a $O/run.log; }
space(){ [ $(df --output=avail -k / | tail -1) -ge $(($1*1024*1024)) ] || { log "STOP free disk below $1 GB"; exit 1; }; }
git rev-parse HEAD > $O/code_commit.txt; git status --short | grep -v '^??' > $O/code_dirty.txt
lst(){ python -c "import json;[print(r['path']) for r in json.load(open('$POOL'))['sequences'] if r['robot']=='$1' and r['split']=='$2']"; }
for c in omy franka; do
  if [ ! -f $O/cache/$c-train/manifest.json ]; then
    [ -d $O/cache/$c-train ] && { log "STOP partial cache $c-train"; exit 1; }
    space 9
    mkdir -p $O/cache; log "prepare $c-train"
    mapfile -t SQ < <(lst $c train)
    python scripts/prepare_robot_refiner.py "${SQ[@]}" --output $O/cache/$c-train --stride 5 --seed 0 --hypothesis previous > $O/cache/$c-train.log 2>&1 || { log "FAIL prepare $c"; exit 1; }
  fi
done
space 3
for model in B C; do
  [ $model = B ] && TR=$OLD/motion-train,$O/cache/omy-train || TR=$OLD/motion-train,$O/cache/omy-train,$O/cache/franka-train
  for seed in 42 43 44; do
    out=$O/training/geometry-$model-s$seed
    [ -f $out/best.pt ] && continue
    [ -d $out ] && { log "STOP partial training $out"; exit 1; }
    mkdir -p $O/training; log "train $model s$seed"
    python scripts/train_robot_refiner.py --train $TR --val $OLD/motion-validation --output $out --mode geometry --fusion-gate none \
      --epochs 20 --batch-size 4 --lr 1e-4 --head-lr 1e-5 --seed $seed --no-tensorboard > $out.log 2>&1 || { log "FAIL train $model s$seed"; exit 1; }
  done
done
space 2; log "training done"
python - <<PY
import json, numpy as np, sys
from pathlib import Path
sys.path.insert(0, 'src')
from robot_conditioned_pose.omy_sequence import open_sequence
d = Path('$O/initial-oracle'); d.mkdir(exist_ok=True)
for r in json.load(open('$POOL'))['sequences']:
    if r['split'] != 'heldout': continue
    f = d/(r['name']+'.npy')
    if not f.exists(): np.save(f, np.asarray(open_sequence(r['path']).target(0), dtype=np.float32))
PY
mapfile -t J < $O/jobs.txt
for w in 1 2 3; do L=(); for i in "${!J[@]}"; do [ $((i%3+1)) = $w ] && L+=("${J[$i]}"); done; $O/worker.sh $w "${L[@]}" > $O/worker$w.log 2>&1 & done
wait; log ALL_DONE
