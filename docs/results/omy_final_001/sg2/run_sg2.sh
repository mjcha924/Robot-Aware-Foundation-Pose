#!/bin/bash
# SG2 (AI Worker) demo, docs/OMY_FINAL_EVAL_PLAN.md sec. 6. Not part of any claim. Run after the main run (ALL_DONE). Never overwrites.
# E checkpoint: the seed whose validation16 one-step best is the median of the three (fixed rule, independent of test2 and SG2).
set -u
cd /home/a09/mj-projects/rafp-frame-gate; export PATH=~/miniforge3/envs/rafp/bin:$PATH
F=outputs/omy_final_001; O=$F/sg2
grep -q ALL_DONE $F/run.log || { echo "main run not finished"; exit 1; }
E=$(python - <<PY
import json
best={}
for s in (42,43,44):
    v=[json.loads(l)['val_surface_error_m'] for l in open('$F/training/E-s%d/metrics.jsonl'%s) if 'val_surface_error_m' in l] if __import__('os').path.exists('$F/training/E-s%d/metrics.jsonl'%s) else None
    if v is None:
        v=[json.loads(l)['val_surface_error_m'] for l in open('$F/training/E-s%d.log'%s) if l.startswith('{') and 'val_surface_error_m' in l]
    best[s]=min(v)
s=sorted(best,key=best.get)[1]; print('E-s%d'%s)
json.dump(dict(rule='median validation16 one-step best of E s42-44', best_val_m=best, chosen='E-s%d'%s), open('$O/chosen_checkpoint.json','w'), indent=1)
PY
)
echo "E checkpoint $E"
while read n p; do
  for spec in foundationpose:static foundationpose:imm-bias-sf $E:static $E:imm-bias-sf; do
    IFS=: read model pol <<< "$spec"
    out=$O/eval/$pol/$model/$n
    [ -f $out/summary.json ] && continue
    [ -d $out ] && { echo "SKIP partial $out"; continue; }
    mkdir -p $(dirname $out)
    if [ $model = foundationpose ]; then ck=(--method visual); par=outputs/omy_bias_filter_001/params/foundationpose.json
    else ck=(--method learned --checkpoint $F/training/$model/best.pt); par=$F/params/E-s42.json; fi
    [ $pol = static ] && fp=() || fp=(--filter-params $par)
    python scripts/evaluate_robot_tracker.py $p --initial-pose $O/initial-oracle/$n.npy --initialization oracle-first-frame "${ck[@]}" \
      --output $out --iterations 2 --policy $pol --effector-link end_effector_r_link --policy-calibration $O/calibration_sg2.json "${fp[@]}" >> $O/eval.log 2>&1 \
      || echo "FAIL $model $pol $n"
  done
done < $O/sequences.txt
echo SG2_DONE
