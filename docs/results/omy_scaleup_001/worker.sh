#!/bin/bash
# usage: worker.sh <id> "<set>:<policy>:<init>:<model>" ...   set = heldout | val16 (validation16; test16 never listed)
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
O=outputs/omy_scaleup_001; POOL=$O/pool_v2/pool.json; P=outputs/omy_bias_filter_001/params
D=/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001
IR=/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_expansion_eval_5080_001
mapfile -t HO < <(python -c "import json;[print(r['name'],r['path'],r['robot']) for r in json.load(open('$POOL'))['sequences'] if r['split']=='heldout']")
VAL=$(python -c "import json;print(' '.join(sorted(s for s,m in json.load(open('$D/dataset_manifest.json'))['sequences'].items() if m['split']=='validation')))")
for job in "${@:2}"; do
  IFS=: read set pol init model <<< "$job"
  case $model in
    foundationpose) ck=(--method visual); par=$P/foundationpose.json ;;
    geometry-none-*) ck=(--method learned --checkpoint outputs/omy_frame_gate_002/training/$model/best.pt); par=$P/geometry-none-s42.json ;;
    geometry-[BC]-*) ck=(--method learned --checkpoint $O/training/$model/best.pt); par=$P/geometry-none-s42.json ;;
  esac
  case $pol in static|hide-carry) fp=() ;; imm-corr) fp=(--filter-params docs/results/omy_filter_001/params/imm-corr.json) ;; *) fp=(--filter-params $par) ;; esac
  [ $init = oracle ] && tag=oracle-first-frame || tag=external
  out=$O/eval/$set/$init/$pol/$model; mkdir -p $out
  if [ $set = heldout ]; then L=("${HO[@]}"); else L=(); for s in $VAL; do L+=("$s $D/$s omy"); done; fi
  for line in "${L[@]}"; do
    read s path robot <<< "$line"
    if [ $set = heldout ]; then ip=$O/initial-oracle/$s.npy; else ip=$IR/initial-$init/$s.npy; fi
    if [ $robot = franka ]; then rob=(--effector-link panda_hand --policy-calibration outputs/omy_newdata_001/calibration_franka.json); else rob=(--effector-link link6 --policy-calibration outputs/omy_filter_001/calibration.json); fi
    for try in 1 2 3 4; do
      [ -f $out/$s/summary.json ] && break
      [ -d $out/$s ] && { echo "SKIP partial output $out/$s exists"; break; }
      [ $try = 4 ] && { echo "FAIL $set $init $pol $model $s"; break; }
      python scripts/evaluate_robot_tracker.py $path --initial-pose $ip --initialization $tag "${ck[@]}" --output $out/$s --iterations 2 --policy $pol "${rob[@]}" "${fp[@]}" >> $out.log 2>&1 || { echo "RETRY $try $set $init $pol $model $s $(date +%H:%M)"; sleep 120; }
    done
  done
  echo "DONE $set $init $pol $model $(date +%H:%M)"
done
echo "WORKER_$1_DONE"
