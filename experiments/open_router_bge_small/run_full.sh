#!/usr/bin/env sh
set -eu

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
PYTHON_BIN="/home/cxu/anaconda3/envs/mmrag2/bin/python"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

$PYTHON_BIN "$ROOT_DIR/scripts/open_router/prepare_biencoder_data.py" \
  --selected-root "$ROOT_DIR/outputs/query_context_independent_filtering_formal_complete_current" \
  --datasets-yaml "$ROOT_DIR/configs/datasets.yaml" \
  --output-dir "$ROOT_DIR/data/processed/open_router_bge_small" \
  --seed 42 \
  --min-samples-per-class 30 \
  --negatives-per-query 6

$PYTHON_BIN "$ROOT_DIR/scripts/open_router/train_bge_biencoder.py" \
  --data-dir "$ROOT_DIR/data/processed/open_router_bge_small" \
  --model-name "BAAI/bge-small-en-v1.5" \
  --output-dir "$ROOT_DIR/outputs/open_router/bge_small_biencoder" \
  --epochs 2 \
  --batch-size 32 \
  --lr 2e-5 \
  --max-length 256 \
  --warmup-ratio 0.1

$PYTHON_BIN "$ROOT_DIR/scripts/open_router/eval_biencoder_router.py" \
  --data-dir "$ROOT_DIR/data/processed/open_router_bge_small" \
  --model-dir "$ROOT_DIR/outputs/open_router/bge_small_biencoder" \
  --output "$ROOT_DIR/outputs/open_router/bge_small_biencoder_eval/summary.json"
