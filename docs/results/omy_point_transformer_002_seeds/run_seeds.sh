#!/bin/bash
# Seed extension (45-49) of omy_point_transformer_001. train -> evaluate -> analyze; stops on first failure, no automatic retry.
source /run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/activate.sh
cd "/home/mecha/rv project/rafp-point-transformer"
P=configs/omy_point_transformer_002_seeds.json
R="python scripts/run_omy_encoder_experiment.py"
echo "SEEDS_START $(date -Is) commit $(git rev-parse HEAD)"
$R plan --plan $P --execute && $R train --plan $P --execute && $R evaluate --plan $P --execute && $R analyze --plan $P --execute
echo "SEEDS_EXIT $? $(date -Is)"
