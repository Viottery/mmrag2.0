#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../.."

PY=${PYTHON_BIN:-/home/cxu/anaconda3/envs/mmrag-exp311/bin/python}
[ -f .env ] && set -a && . ./.env && set +a

while true; do
  PYTHONPATH=src "$PY" scripts/paper_eval_v2/run_llm_judge_v2.py \
    --seed "${SEED:-42}" \
    --sample-per-source "${SAMPLE_PER_SOURCE:-80}" \
    --max-sources "${MAX_SOURCES:-6}" \
    --judge-model "DeepSeek-V3.1" \
    --targets "${TARGETS:-direct,oracle,rag}" \
    --timeout-sec "${TIMEOUT_SEC:-120}" \
    --max-retries "${MAX_RETRIES:-6}" \
    --retry-base-sec "${RETRY_BASE_SEC:-2.0}" \
    --cap-per-group "${CAP_PER_GROUP:-0}" \
    --output-root "${OUTPUT_ROOT:-outputs/paper_eval_v2_rag_llm_judge_v2/seed_42}" \
    && break
  echo "[retry][judge-deepseek] failed, sleep 3s then continue..."
  sleep 3
done
