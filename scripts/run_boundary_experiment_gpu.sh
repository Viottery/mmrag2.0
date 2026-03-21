#!/usr/bin/env bash
set -euo pipefail

EXPERIMENT="${1:-docvqa_qa}"
MODEL_PATH="${MODEL_PATH:-/home/model/bge-large-en-v1.5}"
PYTHON_BIN="${PYTHON_BIN:-/home/cxu/anaconda3/envs/bge_exp/bin/python}"
PROJECT_ROOT="${PROJECT_ROOT:-/home/cxu/mmrag2}"
OUTPUT_ROOT="${OUTPUT_ROOT:-${PROJECT_ROOT}/outputs/boundary_experiments}"
LOG_DIR="${LOG_DIR:-${PROJECT_ROOT}/outputs/logs}"
GPU_ID="${CUDA_VISIBLE_DEVICES:-0}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG_FILE="${LOG_DIR}/boundary_${EXPERIMENT}_${TIMESTAMP}.log"

mkdir -p "${LOG_DIR}"
mkdir -p "${OUTPUT_ROOT}"

export CUDA_VISIBLE_DEVICES="${GPU_ID}"
export TOKENIZERS_PARALLELISM=false

echo "[run] experiment=${EXPERIMENT}" | tee "${LOG_FILE}"
echo "[run] model_path=${MODEL_PATH}" | tee -a "${LOG_FILE}"
echo "[run] cuda_visible_devices=${CUDA_VISIBLE_DEVICES}" | tee -a "${LOG_FILE}"
echo "[run] output_root=${OUTPUT_ROOT}" | tee -a "${LOG_FILE}"
echo "[run] log_file=${LOG_FILE}" | tee -a "${LOG_FILE}"

START_EPOCH="$(date +%s)"

/usr/bin/time -p \
  "${PYTHON_BIN}" \
  "${PROJECT_ROOT}/scripts/run_embedding_boundary_experiment.py" \
  --experiments "${EXPERIMENT}" \
  --model-path "${MODEL_PATH}" \
  --device cuda \
  --output-root "${OUTPUT_ROOT}" \
  2>&1 | tee -a "${LOG_FILE}"

END_EPOCH="$(date +%s)"
WALL_CLOCK_SECONDS="$((END_EPOCH - START_EPOCH))"

echo "[done] wall_clock_seconds=${WALL_CLOCK_SECONDS}" | tee -a "${LOG_FILE}"
echo "[done] summary_json=${OUTPUT_ROOT}/${EXPERIMENT}/summary.json" | tee -a "${LOG_FILE}"
echo "[done] report_md=${OUTPUT_ROOT}/${EXPERIMENT}/report.md" | tee -a "${LOG_FILE}"
