#!/usr/bin/env sh
set -eu

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
sh "$ROOT_DIR/experiments/paper_eval_v1/E17_open_candidate_routing/run.sh"
sh "$ROOT_DIR/experiments/paper_eval_v1/E18_unseen_generalization/run.sh"
sh "$ROOT_DIR/experiments/paper_eval_v1/E19_open_reject_risk/run.sh"
sh "$ROOT_DIR/experiments/paper_eval_v1/E20_incremental_label_growth/run.sh"
