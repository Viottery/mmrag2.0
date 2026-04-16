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

from mmrag.boundary.filtering import render_comparison_report, run_boundary_filter


DEFAULT_SPECS = [
    ROOT / "data" / "processed" / "boundaries" / "housing_qa" / "questions_aux" / "boundary_spec.yaml",
    ROOT / "data" / "processed" / "boundaries" / "natural_questions" / "qa" / "boundary_spec.yaml",
]
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "boundary_filtering_demo_v1"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the stable boundary filtering demo on the default housing and NQ specs.")
    parser.add_argument(
        "--output-root",
        default=str(DEFAULT_OUTPUT_ROOT),
        help="Directory root for demo outputs.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional record limit applied to each demo spec.",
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
    output_root.mkdir(parents=True, exist_ok=True)

    summaries = []
    for spec_path in DEFAULT_SPECS:
        summary = run_boundary_filter(
            spec_path=spec_path.resolve(),
            output_root=output_root,
            limit=args.limit,
            example_limit=args.example_limit,
        )
        summaries.append(summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2))

    comparison_path = output_root / "comparison_report.md"
    comparison_path.write_text(render_comparison_report(summaries), encoding="utf-8")
    print(json.dumps({"comparison_report": str(comparison_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
