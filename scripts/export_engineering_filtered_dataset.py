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

from mmrag.data.engineering_filtered import export_engineering_filtered_dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export filtered selected queries into an engineering-oriented normalized dataset package."
    )
    parser.add_argument(
        "--results-root",
        default=str(ROOT / "outputs" / "query_context_independent_filtering_formal_complete_current"),
        help="Root directory that contains per-source selected_queries.jsonl outputs.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(
            ROOT
            / "data"
            / "processed"
            / "filtered_unified_dataset"
            / "formal_complete_current"
            / "engineering_normalized_v1"
        ),
        help="Output directory for the engineering normalized dataset package.",
    )
    parser.add_argument(
        "--source-name",
        action="append",
        default=[],
        help="Optional source directory name to export. Repeat to select multiple sources.",
    )
    parser.add_argument(
        "--limit-per-source",
        type=int,
        default=None,
        help="Optional limit for quick validation runs.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    manifest = export_engineering_filtered_dataset(
        results_root=args.results_root,
        output_dir=args.output_dir,
        include_sources=set(args.source_name) if args.source_name else None,
        limit_per_source=args.limit_per_source,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
