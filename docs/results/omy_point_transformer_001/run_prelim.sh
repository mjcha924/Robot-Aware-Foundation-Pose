#!/bin/bash
# Preliminary stages (repeatability, smoke, overfit, benchmark). Sequential; stops on first failure.
source /run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/activate.sh
cd "/home/mecha/rv project/rafp-point-transformer"
P=configs/omy_point_transformer_001_prelim.json
echo "PRELIM_START $(date -Is) commit $(git rev-parse HEAD)"
python scripts/run_omy_encoder_experiment.py plan --plan $P --execute && python scripts/run_omy_encoder_experiment.py repeat --plan $P --execute && python scripts/run_omy_encoder_experiment.py smoke --plan $P --execute
echo "PRELIM_EXIT $? $(date -Is)"
