#!/bin/bash
# Main queue for omy_frame_gate_002. Sequential; stops on the first failed job (log kept).
cd /home/a09/mj-projects/rafp-frame-gate
export PATH=~/miniforge3/envs/rafp/bin:$PATH
P=docs/results/omy_frame_gate_002/plan_input.json
echo "MAIN_START $(date -Is) commit $(git rev-parse HEAD)"
python scripts/run_omy_frame_gate_experiment.py queue --plan $P --execute
echo "MAIN_EXIT $? $(date -Is)"
