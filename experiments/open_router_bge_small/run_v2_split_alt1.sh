#!/usr/bin/env sh
set -eu

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
PYTHON_BIN="/home/cxu/anaconda3/envs/mmrag2/bin/python"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

DATA_DIR="$ROOT_DIR/data/processed/open_router_bge_small_v2_split_alt1"
MODEL_DIR="$ROOT_DIR/outputs/open_router/bge_small_biencoder_v2_split_alt1"
EVAL_DIR="$ROOT_DIR/outputs/open_router/bge_small_biencoder_v2_split_alt1_eval"

TRAIN_CLASSES="chartqa,wikitablequestions,docvqa,scifact,barexam_qa,scirgen_geo,bioasq,natural_questions,spiqa"
SEEN_CLASSES="scigraphqa,scidqa,dochop_qa"
UNSEEN_CLASSES="finragbench_v,housing_qa,omnieval,open_australian_legal_qa"

"$PYTHON_BIN" "$ROOT_DIR/scripts/open_router/prepare_biencoder_data_v2.py" \
  --selected-root "$ROOT_DIR/outputs/query_context_independent_filtering_formal_complete_current" \
  --datasets-yaml "$ROOT_DIR/configs/datasets.yaml" \
  --output-dir "$DATA_DIR" \
  --seed 42 \
  --split-name "alt1_finance_legal_unseen" \
  --profile-mode full \
  --train-classes "$TRAIN_CLASSES" \
  --seen-test-classes "$SEEN_CLASSES" \
  --unseen-test-classes "$UNSEEN_CLASSES" \
  --min-samples-per-class 30 \
  --profile-examples-per-class 8 \
  --negatives-per-query 8 \
  --candidate-size 8

"$PYTHON_BIN" "$ROOT_DIR/scripts/open_router/train_bge_biencoder_v2.py" \
  --data-dir "$DATA_DIR" \
  --model-name "BAAI/bge-small-en-v1.5" \
  --output-dir "$MODEL_DIR" \
  --loss triplet \
  --epochs 3 \
  --batch-size 24 \
  --lr 2e-5 \
  --max-length 256 \
  --max-negatives-per-query 4 \
  --warmup-ratio 0.1

"$PYTHON_BIN" "$ROOT_DIR/scripts/open_router/eval_biencoder_router_v2.py" \
  --data-dir "$DATA_DIR" \
  --model-dir "$MODEL_DIR" \
  --output "$EVAL_DIR/summary.json" \
  --batch-size 32 \
  --seed 42
