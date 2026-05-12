#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from mmrag.paper_eval import run_experiment


ROOT = Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run mmRAG paper-eval experiment (E0-E12).")
    parser.add_argument("--config", required=True, help="Path to experiment config YAML.")
    parser.add_argument("--dry-run", action="store_true", help="Enable dry-run mode.")
    parser.add_argument("--sample-per-source", type=int, default=None, help="Per-source sample cap for quick tests.")
    parser.add_argument("--max-sources", type=int, default=None, help="Max number of sources to load.")
    parser.add_argument("--random-seed", type=int, default=None, help="Random seed override.")
    parser.add_argument("--output-dir", default=None, help="Optional output directory override.")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    overrides = {}
    if args.dry_run:
        overrides["dry_run"] = True
    if args.sample_per_source is not None:
        overrides["sample_per_source"] = int(args.sample_per_source)
    if args.max_sources is not None:
        overrides["max_sources"] = int(args.max_sources)
    if args.random_seed is not None:
        overrides["random_seed"] = int(args.random_seed)
    if args.output_dir:
        output_path = Path(args.output_dir)
        if not output_path.is_absolute():
            output_path = (ROOT / output_path).resolve()
        overrides["output_dir"] = str(output_path)
    payload = run_experiment(Path(args.config).resolve(), overrides=overrides)
    compact = {
        "experiment_id": payload.get("experiment_id"),
        "output_dir": payload.get("output_dir"),
        "dry_run": payload.get("dry_run"),
        "sample_per_source": payload.get("sample_per_source"),
        "max_sources": payload.get("max_sources"),
        "run_summary_path": str(Path(payload.get("output_dir", "")) / "run_summary.json"),
    }
    print(json.dumps(compact, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
