#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from mmrag.cross_dataset import run_experiment
from mmrag.cross_dataset.relevance import load_config


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = ROOT / "configs" / "cross_dataset_relevance_pilot_v1.yaml"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a pilot experiment for cross-dataset query-document relevance using selected-query document pools."
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="YAML config for the cross-dataset relevance pilot.",
    )
    parser.add_argument(
        "--output-root",
        default=None,
        help="Optional override for runtime.output_root.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    config = load_config(
        Path(args.config).resolve(),
        output_root_override=Path(args.output_root).resolve() if args.output_root else None,
    )
    summary = run_experiment(config)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
