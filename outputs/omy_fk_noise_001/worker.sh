#!/bin/bash
# usage: worker.sh <id> "<set>:<policy>:<init>:<model>" ...   set = test2 | val16
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
F=outputs/omy_final_001; O=outputs/omy_fk_noise_001; BP=outputs/omy_bias_filter_001/params
VD=/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001
VI=/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_expansion_eval_5080_001
VAL=$(python -c "import json;print(' '.join(sorted(s for s,m in json.load(open('$VD/dataset_manifest.json'))['sequences'].items() if m['split']=='validation')))")
for job in "${@:2}"; do
  IFS=: read set pol init model pert <<< "$job"
  case $pol in
    static) fp=(); polname=static ;;
    imm-bias-sf-own) polname=imm-bias-sf; [ $model = foundationpose ] && fp=(--filter-params $BP/foundationpose.json) || fp=(--filter-params $F/params/${model%-s4?}-s42.json) ;;
    imm-bias-sf-shared) polname=imm-bias-sf; fp=(--filter-params $BP/geometry-none-s42.json) ;;
  esac
  [ $model = foundationpose ] && ck=(--method visual) || ck=(--method learned --checkpoint $F/training/$model/best.pt)
  [ $init = oracle ] && tag=oracle-first-frame || tag=external
  out=$O/eval/$pert/$pol/$model; mkdir -p $out
  L=()
  if [ $set = test2 ]; then while read s path robot sc; do L+=("$s $path $robot"); done < $F/test2.txt
  else for s in $VAL; do L+=("$s $VD/$s omy"); done; fi
  for line in "${L[@]}"; do
    read s path robot <<< "$line"
    if [ $set = test2 ]; then ip=$F/initial-$init/$s.npy; else ip=$VI/initial-$init/$s.npy; fi
    if [ $robot = franka ]; then rob=(--effector-link panda_hand --policy-calibration outputs/omy_newdata_001/calibration_franka.json); else rob=(--effector-link link6 --policy-calibration outputs/omy_filter_001/calibration.json); fi
    for try in 1 2 3 4; do
      [ -f $out/$s/summary.json ] && break
      [ -d $out/$s ] && { echo "SKIP partial output $out/$s exists"; break; }
      [ $try = 4 ] && { echo "FAIL $set $init $pol $model $s"; break; }
      python scripts/evaluate_robot_tracker.py $path --initial-pose $ip --initialization $tag "${ck[@]}" --output $out/$s --iterations 2 --policy $polname --robot-perturbation $pert "${rob[@]}" "${fp[@]}" >> $out.log 2>&1 || { echo "RETRY $try $set $init $pol $model $s $(date +%H:%M)"; rm -rf $out/$s; sleep 120; }
    done
  done
  echo "DONE $set $init $pol $model $(date +%H:%M)"
done
echo "WORKER_$1_DONE"
