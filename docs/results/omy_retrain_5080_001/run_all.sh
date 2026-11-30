#!/bin/bash
set -euo pipefail
cd /home/a09/mj-projects/Robot-Aware-Foundation-Pose
export PATH=~/miniforge3/envs/rafp/bin:$PATH
W=outputs/omy_retrain_5080_001; E=outputs/omy_expansion_eval_5080_001
D=/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001; M=$D/dataset_manifest.json
PD=/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_pilot
git rev-parse HEAD > $W/code_commit_start.txt; git status --porcelain --untracked-files=no >> $W/code_commit_start.txt
(cd $D && sha256sum -c --quiet checksums.sha256) && echo EXPANSION_CHECKSUMS_OK
(cd $PD && sha256sum -c --quiet accepted_checksums.sha256) && echo PILOT_CHECKSUMS_OK
mapfile -t TRAIN < <(python - <<PY
import json
p=json.load(open('configs/omy_pilot_manifest_20261124.json'))['sequences']
e=json.load(open('$M'))['sequences']
for r in p.values():
    if r['split']=='train': print('$PD/dataset/'+r['path'])
for r in e.values():
    if r['split']=='train': print('$D/'+r['path'])
PY
)
mapfile -t VAL < <(python -c "import json;[print('$D/'+r['path']) for r in json.load(open('$M'))['sequences'].values() if r['split']=='validation']")
echo "train ${#TRAIN[@]} val ${#VAL[@]}"; [ ${#TRAIN[@]} -eq 86 ] && [ ${#VAL[@]} -eq 16 ]
python scripts/prepare_robot_refiner.py "${TRAIN[@]}" --output $W/motion-train --stride 5 --seed 0 --hypothesis previous > $W/prepare-train.log 2>&1; echo PREPARE_TRAIN_DONE
python scripts/prepare_robot_refiner.py "${VAL[@]}" --output $W/motion-validation --stride 5 --seed 0 --hypothesis previous > $W/prepare-val.log 2>&1; echo PREPARE_VAL_DONE
# cad-only-768 looks meshes up as <root>/<sequence>; one directory of symlinks to both datasets (names do not collide)
mkdir $W/cad_dataset_links; for s in "${TRAIN[@]}" "${VAL[@]}"; do ln -s "$s" $W/cad_dataset_links/; done
mkdir $W/training
for s in 42 43 44; do for m in visual cad-only geometry cad-only-768 geometry-random-robot geometry-shuffled-robot; do
  extra=(); [ $m = cad-only-768 ] && extra=(--cad-dataset $W/cad_dataset_links)
  python scripts/train_robot_refiner.py --train $W/motion-train --val $W/motion-validation --mode $m --seed $s \
    --epochs 20 --batch-size 4 --warmup-epochs 0 --lr 1e-4 --head-lr 1e-5 "${extra[@]}" \
    --output $W/training/temporal-$m-s$s > $W/training/temporal-$m-s$s.log 2>&1; echo TRAIN_DONE $m $s
done; done
T=$W/training; S="--manifest $M --splits validation"
for s in 42 43 44; do
  python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $E/initial-oracle --initialization oracle-first-frame --methods \
    --checkpoint visual-ft=$T/temporal-visual-s$s/best.pt --checkpoint cad-only=$T/temporal-cad-only-s$s/best.pt \
    --checkpoint geometry=$T/temporal-geometry-s$s/best.pt --checkpoint cad-only-768=$T/temporal-cad-only-768-s$s/best.pt \
    --checkpoint geometry-random-robot=$T/temporal-geometry-random-robot-s$s/best.pt --checkpoint geometry-shuffled-robot=$T/temporal-geometry-shuffled-robot-s$s/best.pt \
    --output $W/eval/oracle/seed-$s --execute > $W/eval-oracle-s$s.log 2>&1; echo EVAL_ORACLE_DONE $s
done
for s in 42 43 44; do
  python scripts/run_omy_comparison.py --dataset $D $S --initial-poses $E/initial-registered --initialization external --methods \
    --checkpoint visual-ft=$T/temporal-visual-s$s/best.pt --checkpoint cad-only=$T/temporal-cad-only-s$s/best.pt --checkpoint geometry=$T/temporal-geometry-s$s/best.pt \
    --output $W/eval/registered/seed-$s --execute > $W/eval-registered-s$s.log 2>&1; echo EVAL_REGISTERED_DONE $s
done
echo ALL_DONE
