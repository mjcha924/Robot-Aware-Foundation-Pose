#!/bin/bash
cd /home/a09/mj-projects/rafp-frame-gate
export PATH=~/miniforge3/envs/rafp/bin:$PATH
P=docs/results/omy_frame_gate_002/plan_input.json
python scripts/run_omy_frame_gate_experiment.py queue --plan $P --smoke --execute
echo "SMOKE_EXIT $?"
