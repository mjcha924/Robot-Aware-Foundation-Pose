#!/bin/bash
# usage: worker.sh <id> "<set>:<policy>:<init>:<model>" ...   set = val16 | test16 (second use, docs/OMY_MAXDATA_PLAN.md)
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
O=outputs/omy_maxdata_001; P=outputs/omy_bias_filter_001/params
D=/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001
IV=/home/a09/mj-projects/Robot-Aware-Foundation-Pose/outputs/omy_expansion_eval_5080_001; IT=outputs/omy_test16_final_001
for job in "${@:2}"; do
  IFS=: read set pol init model <<< "$job"
  [ $set = val16 ] && split=validation || split=test
  SEQ=$(python -c "import json;print(' '.join(sorted(s for s,m in json.load(open('$D/dataset_manifest.json'))['sequences'].items() if m['split']=='$split')))")
  [ $set = val16 ] && IP=$IV/initial-$init || IP=$IT/initial-$init
  case $model in
    foundationpose) ck=(--method visual); par=$P/foundationpose.json ;;
    geometry-none-*) ck=(--method learned --checkpoint outputs/omy_frame_gate_002/training/$model/best.pt); par=$P/geometry-none-s42.json ;;
    geometry-C-*) ck=(--method learned --checkpoint outputs/omy_scaleup_001/training/$model/best.pt); par=$P/geometry-none-s42.json ;;
    geometry-D-*) ck=(--method learned --checkpoint $O/training/$model/best.pt); par=$P/geometry-none-s42.json ;;
  esac
  case $pol in static) fp=() ;; hide-carry) fp=(--policy hide-carry --policy-calibration outputs/omy_filter_001/calibration.json) ;;
    imm-corr) fp=(--policy imm-corr --policy-calibration outputs/omy_filter_001/calibration.json --filter-params docs/results/omy_filter_001/params/imm-corr.json) ;;
    *) fp=(--policy $pol --policy-calibration outputs/omy_filter_001/calibration.json --filter-params $par) ;; esac
  [ $init = oracle ] && tag=oracle-first-frame || tag=external
  out=$O/eval/$set/$init/$pol/$model; mkdir -p $out
  for s in $SEQ; do
    for try in 1 2 3 4; do
      [ -f $out/$s/summary.json ] && break
      [ -d $out/$s ] && { echo "SKIP partial output $out/$s exists"; break; }
      [ $try = 4 ] && { echo "FAIL $set $init $pol $model $s"; break; }
      python scripts/evaluate_robot_tracker.py $D/$s --initial-pose $IP/$s.npy --initialization $tag "${ck[@]}" --output $out/$s --iterations 2 "${fp[@]}" >> $out.log 2>&1 || { echo "RETRY $try $set $init $pol $model $s $(date +%H:%M)"; sleep 120; }
    done
  done
  echo "DONE $set $init $pol $model $(date +%H:%M)"
done
echo "WORKER_$1_DONE"
