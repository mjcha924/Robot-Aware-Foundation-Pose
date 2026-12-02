#!/bin/bash
# Inference-only occlusion policy evaluation (omy_occlusion_policy_001). No automatic retry.
source /run/media/mecha/7879f118-9399-4e3f-915b-2e81f5310a1e/home/mech1/rafp-work/activate.sh
cd "/home/mecha/rv project/rafp-point-transformer"
O=$RAFP_WORK/outputs
echo "OCC_START $(date -Is) commit $(git rev-parse HEAD)"
python scripts/run_occlusion_policy_experiment.py --source $O/omy_point_transformer_001 --source $O/omy_point_transformer_002_seeds \
  --output $O/omy_occlusion_policy_001 --workers 4 --execute
echo "OCC_EXIT $? $(date -Is)"
