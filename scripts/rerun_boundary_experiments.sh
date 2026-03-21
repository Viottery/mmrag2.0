#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="${PROJECT_ROOT:-/home/cxu/mmrag2}"
PYTHON_BIN="${PYTHON_BIN:-/home/cxu/anaconda3/envs/bge_exp/bin/python}"
MODEL_PATH="${MODEL_PATH:-/home/model/bge-large-en-v1.5}"
DEVICE="${DEVICE:-auto}"
OUTPUT_ROOT="${OUTPUT_ROOT:-${PROJECT_ROOT}/outputs/boundary_experiments}"
LOG_DIR="${LOG_DIR:-${PROJECT_ROOT}/outputs/logs}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG_FILE="${LOG_DIR}/boundary_rerun_house_nq_docvqa_${TIMESTAMP}.log"

mkdir -p "${OUTPUT_ROOT}"
mkdir -p "${LOG_DIR}"

export TOKENIZERS_PARALLELISM=false

echo "[run] experiments=housing_qa_questions_aux natural_questions_qa docvqa_qa" | tee "${LOG_FILE}"
echo "[run] model_path=${MODEL_PATH}" | tee -a "${LOG_FILE}"
echo "[run] device=${DEVICE}" | tee -a "${LOG_FILE}"
echo "[run] output_root=${OUTPUT_ROOT}" | tee -a "${LOG_FILE}"
echo "[run] log_file=${LOG_FILE}" | tee -a "${LOG_FILE}"

START_EPOCH="$(date +%s)"

/usr/bin/time -p \
  "${PYTHON_BIN}" \
  "${PROJECT_ROOT}/scripts/run_embedding_boundary_experiment.py" \
  --experiments housing_qa_questions_aux natural_questions_qa docvqa_qa \
  --model-path "${MODEL_PATH}" \
  --device "${DEVICE}" \
  --output-root "${OUTPUT_ROOT}" \
  2>&1 | tee -a "${LOG_FILE}"

END_EPOCH="$(date +%s)"
WALL_CLOCK_SECONDS="$((END_EPOCH - START_EPOCH))"

echo "[done] wall_clock_seconds=${WALL_CLOCK_SECONDS}" | tee -a "${LOG_FILE}"
echo "[done] housing_summary=${OUTPUT_ROOT}/housing_qa_questions_aux/summary.json" | tee -a "${LOG_FILE}"
echo "[done] natural_questions_summary=${OUTPUT_ROOT}/natural_questions_qa/summary.json" | tee -a "${LOG_FILE}"
echo "[done] docvqa_summary=${OUTPUT_ROOT}/docvqa_qa/summary.json" | tee -a "${LOG_FILE}"
