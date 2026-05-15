#!/usr/bin/env sh
set -eu

if [ -d "./scripts/paper_eval_v1" ] && [ -d "./experiments/paper_eval_v1" ]; then
  ROOT_DIR="$(pwd)"
else
  SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
  ROOT_DIR="$(CDPATH= cd -- "$SCRIPT_DIR/../../.." && pwd)"
fi

PYTHON_BIN="/home/cxu/anaconda3/envs/mmrag2/bin/python"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

"$PYTHON_BIN" "$ROOT_DIR/scripts/paper_eval_v1/open_routing_eval.py" \
  --config "$ROOT_DIR/experiments/paper_eval_v1/E20_incremental_label_growth/config.yaml"
