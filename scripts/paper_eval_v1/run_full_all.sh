#!/usr/bin/env sh
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
RUNNER="$ROOT_DIR/scripts/paper_eval_v1/run_experiment.py"
if [ -n "${PYTHON_BIN:-}" ]; then
  :
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  PYTHON_BIN="python3"
fi

# Auto-load project .env so OPENAI_API_KEY/OPENAI_BASE_URL are visible in tmux/nohup runs.
if [ -f "$ROOT_DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$ROOT_DIR/.env"
  set +a
fi

OUT_ROOT="${1:-$ROOT_DIR/outputs/paper_eval_v1_full}"
SEEDS="${SEEDS:-42 43 44}"
SAMPLE_PER_SOURCE="${SAMPLE_PER_SOURCE:-250}"
MAX_SOURCES="${MAX_SOURCES:-0}"
EXPERIMENTS="E0_data_audit E1_stage1_routing_effectiveness E2_stage2_context_independence E3_router_benchmark E4_hierarchical_risk_coverage E5_cross_domain_mixed_routing E6_cross_modal_mixed_routing E7_retriever_benchmark E8_generator_benchmark E9_rag_matrix E10_adaptive_rag E11_evaluator_study E12_error_analysis"

count_words() {
  # shellcheck disable=SC2086
  set -- $1
  echo $#
}

log_ts() {
  printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"
}

SEED_COUNT=$(count_words "$SEEDS")
EXP_COUNT=$(count_words "$EXPERIMENTS")
TOTAL_STEPS=$((SEED_COUNT * EXP_COUNT))
STEP_IDX=0
RUN_START_TS=$(date +%s)

run_exp() {
  exp_dir="$1"
  seed="$2"
  step_idx="$3"
  config="$ROOT_DIR/experiments/paper_eval_v1/$exp_dir/config.yaml"
  out_dir="$OUT_ROOT/seed_${seed}/$exp_dir"
  pct=$((step_idx * 100 / TOTAL_STEPS))
  log_ts "[full][${step_idx}/${TOTAL_STEPS}][${pct}%] seed=${seed} exp=${exp_dir} start"
  start_ts=$(date +%s)
  "$PYTHON_BIN" "$RUNNER" \
    --config "$config" \
    --random-seed "$seed" \
    --sample-per-source "$SAMPLE_PER_SOURCE" \
    --max-sources "$MAX_SOURCES" \
    --output-dir "$out_dir"
  end_ts=$(date +%s)
  elapsed=$((end_ts - start_ts))
  log_ts "[full][${step_idx}/${TOTAL_STEPS}] seed=${seed} exp=${exp_dir} done (${elapsed}s)"
}

mkdir -p "$OUT_ROOT"

for seed in $SEEDS; do
  for exp_dir in $EXPERIMENTS; do
    STEP_IDX=$((STEP_IDX + 1))
    run_exp "$exp_dir" "$seed" "$STEP_IDX"
  done
done

RUN_END_TS=$(date +%s)
RUN_ELAPSED=$((RUN_END_TS - RUN_START_TS))
log_ts "[full] done. outputs: $OUT_ROOT total_elapsed=${RUN_ELAPSED}s"
