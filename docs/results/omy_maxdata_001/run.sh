#!/bin/bash
# Max-data retrain + val16 / test16 (second use) evaluation (docs/OMY_MAXDATA_PLAN.md). Never overwrites.
set -u
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
O=outputs/omy_maxdata_001; S=outputs/omy_scaleup_001; POOL=$S/pool_v2/pool.json
OLD=/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001
log(){ echo "$(date '+%m-%d %H:%M') $*" | tee -a $O/run.log; }
space(){ [ $(df --output=avail -k / | tail -1) -ge $(($1*1024*1024)) ] || { log "STOP free disk below $1 GB"; exit 1; }; }
git rev-parse HEAD > $O/code_commit.txt
for c in omy franka; do
  if [ ! -f $O/cache/$c-heldout/manifest.json ]; then
    [ -d $O/cache/$c-heldout ] && { log "STOP partial cache $c-heldout"; exit 1; }
    space 5; mkdir -p $O/cache; log "prepare $c-heldout"
    mapfile -t SQ < <(python -c "import json;[print(r['path']) for r in json.load(open('$POOL'))['sequences'] if r['robot']=='$c' and r['split']=='heldout']")
    python scripts/prepare_robot_refiner.py "${SQ[@]}" --output $O/cache/$c-heldout --stride 5 --seed 0 --hypothesis previous > $O/cache/$c-heldout.log 2>&1 || { log "FAIL prepare $c"; exit 1; }
  fi
done
TR=$OLD/motion-train,$S/cache/omy-train,$S/cache/franka-train,$O/cache/omy-heldout,$O/cache/franka-heldout
space 2
for seed in 42 43 44; do
  out=$O/training/geometry-D-s$seed
  [ -f $out/best.pt ] && continue
  [ -d $out ] && { log "STOP partial training $out"; exit 1; }
  mkdir -p $O/training; log "train D s$seed"
  python scripts/train_robot_refiner.py --train $TR --val $OLD/motion-validation --output $out --mode geometry --fusion-gate none \
    --epochs 20 --batch-size 4 --lr 1e-4 --head-lr 1e-5 --seed $seed --no-tensorboard > $out.log 2>&1 || { log "FAIL train D s$seed"; exit 1; }
done
log "training done"; space 1
mapfile -t J < $O/jobs.txt
for w in 1 2 3; do L=(); for i in "${!J[@]}"; do [ $((i%3+1)) = $w ] && L+=("${J[$i]}"); done; $O/worker.sh $w "${L[@]}" > $O/worker$w.log 2>&1 & done
wait; log ALL_DONE
