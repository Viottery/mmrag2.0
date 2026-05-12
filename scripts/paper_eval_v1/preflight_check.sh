#!/usr/bin/env sh
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"

MANIFEST="$ROOT_DIR/outputs/query_routing_filtering_complete_current/indices/manifest.json"
SELECTED_ROOT="$ROOT_DIR/outputs/query_context_independent_filtering_formal_complete_current"

ok=1

if [ -f "$ROOT_DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$ROOT_DIR/.env"
  set +a
fi

if [ -f "$MANIFEST" ]; then
  echo "[ok] manifest: $MANIFEST"
else
  echo "[fail] missing manifest: $MANIFEST"
  ok=0
fi

if [ -d "$SELECTED_ROOT" ]; then
  src_cnt=$(find "$SELECTED_ROOT" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
  echo "[ok] selected_root: $SELECTED_ROOT (sources=$src_cnt)"
else
  echo "[fail] missing selected_root: $SELECTED_ROOT"
  ok=0
fi

if [ -n "${OPENAI_API_KEY:-}" ] && [ -n "${OPENAI_BASE_URL:-}" ]; then
  echo "[ok] OPENAI_API_KEY / OPENAI_BASE_URL loaded"
else
  echo "[fail] missing OPENAI_API_KEY or OPENAI_BASE_URL (check .env)"
  ok=0
fi

for d in "$ROOT_DIR"/experiments/paper_eval_v1/E*; do
  [ -d "$d" ] || continue
  for f in config.yaml run.sh README.md; do
    if [ ! -f "$d/$f" ]; then
      echo "[fail] missing $d/$f"
      ok=0
    fi
  done
done

if [ "$ok" -eq 1 ]; then
  echo "[ok] preflight passed"
else
  echo "[fail] preflight failed"
  exit 1
fi
