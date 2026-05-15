#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../.."
PY=${PYTHON_BIN:-python3}
[ -f .env ] && set -a && . ./.env && set +a
OUT="outputs/paper_eval_v2_rag/seed_42/shard2"
[ -f "$OUT/results/summary.json" ] && echo "shard2 done, skip" && exit 0
while true; do
  PYTHONPATH=src "$PY" scripts/paper_eval_v2/run_rag_v2.py \
    --config experiments/paper_eval_v2_rag/config.yaml \
    --output-dir "$OUT" \
    --random-seed 42 \
    --sample-per-source "${SAMPLE_PER_SOURCE:-80}" \
    --max-sources "${MAX_SOURCES:-6}" \
    --retrievers dense_e5_base,dense_contriever \
    --modes rag && break
  echo "[retry][shard2] failed, sleep 3s then continue..."
  sleep 3
done
