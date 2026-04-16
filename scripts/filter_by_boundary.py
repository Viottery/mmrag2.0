#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.boundary.filtering import OUTPUT_ROOT, run_boundary_filter


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Filter local QA/doc records using a configurable boundary spec.")
    parser.add_argument(
        "specs",
        nargs="+",
        help="One or more boundary spec YAML files.",
    )
    parser.add_argument(
        "--output-root",
        default=str(OUTPUT_ROOT),
        help="Directory root for boundary filtering outputs.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on processed records per spec.",
    )
    parser.add_argument(
        "--example-limit",
        type=int,
        default=8,
        help="Maximum number of representative examples to keep per decision in the summary/report.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    output_root = Path(args.output_root)

    summaries = []
    for raw_path in args.specs:
        spec_path = Path(raw_path).resolve()
        summary = run_boundary_filter(
            spec_path=spec_path,
            output_root=output_root,
            limit=args.limit,
            example_limit=args.example_limit,
        )
        summaries.append(summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
