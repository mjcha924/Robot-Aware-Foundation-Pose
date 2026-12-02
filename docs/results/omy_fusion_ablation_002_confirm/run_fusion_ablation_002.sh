#!/bin/bash
W=/run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work
L=$W/logs/fusion_ablation_002_console.log
source $W/activate.sh
cd "/home/mecha/rv project/rafp-fusion-ablation"
echo "FA_START $(date -Iseconds) $(git rev-parse HEAD)" >> $L
python scripts/run_omy_fusion_ablation.py --plan configs/omy_fusion_ablation_002_confirm.json --workers 3 --threads 4 --execute >> $L 2>&1
echo "FA_EXIT $? $(date -Iseconds)" >> $L
