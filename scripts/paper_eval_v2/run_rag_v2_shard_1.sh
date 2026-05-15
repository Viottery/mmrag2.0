#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../.."
PY=${PYTHON_BIN:-python3}
[ -f .env ] && set -a && . ./.env && set +a
OUT="outputs/paper_eval_v2_rag/seed_42/shard1"
[ -f "$OUT/results/summary.json" ] && echo "shard1 done, skip" && exit 0
while true; do
  PYTHONPATH=src "$PY" scripts/paper_eval_v2/run_rag_v2.py \
    --config experiments/paper_eval_v2_rag/config.yaml \
    --output-dir "$OUT" \
    --random-seed 42 \
    --sample-per-source "${SAMPLE_PER_SOURCE:-80}" \
    --max-sources "${MAX_SOURCES:-6}" \
    --retrievers bm25,dense_bge_base \
    --modes rag && break
  echo "[retry][shard1] failed, sleep 3s then continue..."
  sleep 3
done
