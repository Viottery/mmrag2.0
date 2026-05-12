#!/usr/bin/env sh
set -eu

if [ -d "./scripts/paper_eval_v1" ] && [ -d "./experiments/paper_eval_v1" ]; then
  ROOT_DIR="$(pwd)"
else
  SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "/bin/sh")" && pwd)"
  ROOT_DIR="$(CDPATH= cd -- "$SCRIPT_DIR/../../.." && pwd)"
fi

PYTHON_BIN="/home/cxu/anaconda3/envs/mmrag2/bin/python"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

"$PYTHON_BIN" "$ROOT_DIR/scripts/paper_eval_v1/run_experiment.py"   --config "$ROOT_DIR/experiments/paper_eval_v1/E1_stage1_routing_effectiveness/config.yaml"   --dry-run   --sample-per-source 80   --max-sources 6
