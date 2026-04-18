#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-/home/cxu/anaconda3/envs/mmrag2/bin/python}"
MODEL_NAME="${MMRAG_VISUAL_PROXY_MODEL:-openai/clip-vit-base-patch32}"
DEVICE="${DEVICE:-cpu}"
EMBED_MODEL_PATH="${EMBED_MODEL_PATH:-/home/model/bge-base-en-v1.5}"
CANDIDATE_POOL_TARGET="${CANDIDATE_POOL_TARGET:-}"
FILTER_LIMIT="${FILTER_LIMIT:-}"
OUTPUT_ROOT="${OUTPUT_ROOT:-$PROJECT_ROOT/outputs/chartqa_visual_pipeline}"
EXPORT_JSON="${EXPORT_JSON:-$OUTPUT_ROOT/chartqa_boundary_records.json}"
BOUNDARY_OUTPUT_ROOT="${BOUNDARY_OUTPUT_ROOT:-$OUTPUT_ROOT/boundary_experiments}"
FILTER_OUTPUT_ROOT="${FILTER_OUTPUT_ROOT:-$OUTPUT_ROOT/query_routing_filtering}"

mkdir -p "$OUTPUT_ROOT" "$BOUNDARY_OUTPUT_ROOT" "$FILTER_OUTPUT_ROOT"

echo "[check] python=$PYTHON_BIN"
"$PYTHON_BIN" -c "import PIL, torch, transformers, sentence_transformers" >/dev/null 2>&1 || {
  echo "[error] chartqa visual pipeline requires Pillow + torch + transformers + sentence_transformers in the selected environment."
  echo "[hint] install with: $PYTHON_BIN -m pip install -e '.[boundary,vision]'"
  exit 1
}

echo "[step] export chartqa boundary records with visual proxy"
EXPORT_CMD=(
  "$PYTHON_BIN" "$PROJECT_ROOT/scripts/export_boundary_records.py"
  chartqa
  qa
  --reader analysis_view
  --enable-visual-proxy
  --visual-proxy-model "$MODEL_NAME"
  --output-json "$EXPORT_JSON"
)
if [[ -n "$CANDIDATE_POOL_TARGET" ]]; then
  EXPORT_CMD+=(--candidate-pool-target "$CANDIDATE_POOL_TARGET")
fi
"${EXPORT_CMD[@]}"

echo "[step] summarize visual proxy status"
"$PYTHON_BIN" - "$EXPORT_JSON" <<'PY'
import collections
import json
import sys

path = sys.argv[1]
rows = json.load(open(path, "r", encoding="utf-8"))
status_counter = collections.Counter()
label_counter = collections.Counter()
for row in rows:
    meta = row.get("metadata") or {}
    status_counter[meta.get("visual_proxy_status") or "missing"] += 1
    for label in meta.get("visual_proxy_labels") or []:
        label_counter[label] += 1
print(json.dumps({
    "rows": len(rows),
    "visual_proxy_status": dict(status_counter),
    "top_visual_labels": label_counter.most_common(10),
}, ensure_ascii=False, indent=2))
PY

echo "[step] run chartqa embedding boundary experiment"
"$PYTHON_BIN" "$PROJECT_ROOT/scripts/run_embedding_boundary_experiment.py" \
  --experiments chartqa_qa \
  --output-root "$BOUNDARY_OUTPUT_ROOT" \
  --model-path "$EMBED_MODEL_PATH" \
  --device "$DEVICE"

echo "[step] run chartqa content boundary filter"
CONTENT_FILTER_CMD=(
  "$PYTHON_BIN" "$PROJECT_ROOT/scripts/filter_by_boundary.py"
  "$PROJECT_ROOT/data/processed/boundaries/chartqa/qa/boundary_spec.yaml"
  --output-root "$FILTER_OUTPUT_ROOT"
  --example-limit 6
)
if [[ -n "$FILTER_LIMIT" ]]; then
  CONTENT_FILTER_CMD+=(--limit "$FILTER_LIMIT")
fi
"${CONTENT_FILTER_CMD[@]}"

echo "[step] run chartqa query routing filter"
QUERY_FILTER_CMD=(
  "$PYTHON_BIN" "$PROJECT_ROOT/scripts/filter_by_boundary.py"
  "$PROJECT_ROOT/data/processed/boundaries/chartqa/qa/query_routing_spec.yaml"
  --output-root "$FILTER_OUTPUT_ROOT"
  --example-limit 6
)
if [[ -n "$FILTER_LIMIT" ]]; then
  QUERY_FILTER_CMD+=(--limit "$FILTER_LIMIT")
fi
"${QUERY_FILTER_CMD[@]}"

echo "[done] outputs"
echo "  export_json=$EXPORT_JSON"
echo "  boundary_output_root=$BOUNDARY_OUTPUT_ROOT"
echo "  filter_output_root=$FILTER_OUTPUT_ROOT"
