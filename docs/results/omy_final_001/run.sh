#!/bin/bash
# Final experiment (docs/OMY_FINAL_EVAL_PLAN.md): caches -> initial poses -> train C'/E/E-cad -> own bias params -> eval. Never overwrites.
set -u
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
O=outputs/omy_final_001
A=/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_retrain_5080_001
log(){ echo "$(date '+%m-%d %H:%M') $*" | tee -a $O/run.log; }
space(){ [ $(df --output=avail -k / | tail -1) -ge $(($1*1024*1024)) ] || { log "STOP free disk below $1 GB"; exit 1; }; }
git rev-parse HEAD > $O/code_commit.txt; git status --short | grep -v '^??' > $O/code_dirty.txt
# 1. caches
for c in cprime-omy cprime-franka req1208-omy req1208-franka; do
  if [ ! -f $O/cache/$c/manifest.json ]; then
    [ -d $O/cache/$c ] && { log "STOP partial cache $c"; exit 1; }
    space 9; mkdir -p $O/cache; log "prepare $c"
    mapfile -t SQ < $O/$c.txt
    python scripts/prepare_robot_refiner.py "${SQ[@]}" --output $O/cache/$c --stride 5 --seed 0 --hypothesis previous > $O/cache/$c.log 2>&1 || { log "FAIL prepare $c"; exit 1; }
  fi
done
# 2. initial poses for test2
if [ ! -f $O/initial-oracle/.done ]; then
  log "initial-oracle"; python - <<PY || { log "FAIL initial-oracle"; exit 1; }
import json, numpy as np, sys
from pathlib import Path
sys.path.insert(0, 'src')
from robot_conditioned_pose.omy_sequence import open_sequence
d = Path('$O/initial-oracle'); d.mkdir(exist_ok=True)
for n, r in json.load(open('$O/test2_manifest.json'))['sequences'].items():
    np.save(d/(n+'.npy'), np.asarray(open_sequence(r['path']).target(0), dtype=np.float32))
(d/'.done').write_text('ok')
PY
fi
if [ ! -f $O/initial-registered/initialization.json ] && [ ! -f $O/initial-registered/.done ]; then
  [ -d $O/initial-registered ] && { log "STOP partial initial-registered"; exit 1; }
  log "initial-registered"
  python scripts/prepare_registered_initial_poses.py --dataset / --manifest $O/test2_manifest.json --splits test2 --output $O/initial-registered > $O/initial-registered.log 2>&1 || { log "FAIL initial-registered"; exit 1; }
  touch $O/initial-registered/.done
fi
# 3. training
CP=$A/motion-train,$O/cache/cprime-omy,$O/cache/cprime-franka
EE=$CP,$O/cache/req1208-omy,$O/cache/req1208-franka
for spec in Cp:geometry:$CP E:geometry:$EE Ecad:cad-only:$EE; do
  IFS=: read name mode TR <<< "$spec"
  for seed in 42 43 44; do
    out=$O/training/$name-s$seed
    [ -f $out/best.pt ] && continue
    [ -d $out ] && { log "STOP partial training $out"; exit 1; }
    space 3; mkdir -p $O/training; log "train $name s$seed"
    python scripts/train_robot_refiner.py --train $TR --val $A/motion-validation --output $out --mode $mode --fusion-gate none \
      --epochs 20 --batch-size 4 --lr 1e-4 --head-lr 1e-5 --seed $seed --no-tensorboard > $out.log 2>&1 || { log "FAIL train $name s$seed"; exit 1; }
  done
done
log "training done"
# 4. own bias parameters (TRAIN only, s42 checkpoint per family)
for name in Cp E Ecad; do
  [ -f $O/params/$name-s42.json ] && continue
  for part in old extra; do
    [ -f $O/measurements_$part/$name-s42/COLLECT_DONE ] && continue
    [ -d $O/measurements_$part/$name-s42 ] && { log "STOP partial measurements $part $name"; exit 1; }
    [ $part = old ] && sq=() || sq=(--sequences outputs/omy_bias_filter_001/extra_train_sequences.json)
    log "collect $part $name-s42"
    python scripts/collect_measurements_train.py --refiner $name-s42 --checkpoint $O/training/$name-s42/best.pt "${sq[@]}" --output $O/measurements_$part > $O/collect_${part}_$name.log 2>&1 || { log "FAIL collect $part $name"; exit 1; }
    touch $O/measurements_$part/$name-s42/COLLECT_DONE
  done
  mkdir -p $O/params
  python scripts/fit_bias_params.py --refiner $name-s42 --old $O/measurements_old/$name-s42 --new $O/measurements_extra/$name-s42 --output $O/params/$name-s42.json > $O/fit_$name.log 2>&1 || { log "FAIL fit $name"; exit 1; }
done
log "params done"; space 2
# 5. evaluation
mapfile -t J < $O/jobs.txt
for w in 1 2 3; do L=(); for i in "${!J[@]}"; do [ $((i%3+1)) = $w ] && L+=("${J[$i]}"); done; $O/worker.sh $w "${L[@]}" > $O/worker$w.log 2>&1 & done
wait; log ALL_DONE
