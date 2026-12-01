#!/bin/bash
# Main queue for omy_point_transformer_001. Sequential; stops on the first failed job (logs kept, no automatic retry).
source /run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/activate.sh
cd "/home/mecha/rv project/rafp-point-transformer"
P=configs/omy_point_transformer_001.json
echo "MAIN_START $(date -Is) commit $(git rev-parse HEAD)"
python scripts/run_omy_encoder_experiment.py plan --plan $P --execute && python scripts/run_omy_encoder_experiment.py queue --plan $P --execute
echo "MAIN_EXIT $? $(date -Is)"
