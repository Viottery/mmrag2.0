#!/usr/bin/env sh
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
RUNNER="$ROOT_DIR/scripts/paper_eval_v1/run_experiment.py"
PYTHON_BIN="/home/cxu/anaconda3/envs/mmrag2/bin/python"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

run_exp() {
  exp_dir="$1"
  config="$ROOT_DIR/experiments/paper_eval_v1/$exp_dir/config.yaml"
  echo "[smoke] $exp_dir"
  "$PYTHON_BIN" "$RUNNER" \
    --config "$config" \
    --dry-run \
    --sample-per-source 24 \
    --max-sources 4 \
    --random-seed 42 >/tmp/"$exp_dir"_smoke.json
}

run_exp E0_data_audit
run_exp E1_stage1_routing_effectiveness
run_exp E2_stage2_context_independence
run_exp E3_router_benchmark
run_exp E4_hierarchical_risk_coverage
run_exp E5_cross_domain_mixed_routing
run_exp E6_cross_modal_mixed_routing
run_exp E7_retriever_benchmark
run_exp E8_generator_benchmark
run_exp E9_rag_matrix
run_exp E10_adaptive_rag
run_exp E11_evaluator_study
run_exp E12_error_analysis

echo "[smoke] done"
