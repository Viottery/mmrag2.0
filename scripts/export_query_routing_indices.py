#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export compact query-routing indices from boundary filtering outputs."
    )
    parser.add_argument(
        "--output-root",
        required=True,
        help="Root directory that contains per-spec boundary filtering outputs.",
    )
    parser.add_argument(
        "--indices-dir",
        default=None,
        help="Optional output directory for compact index files. Defaults to <output-root>/indices.",
    )
    return parser


def iter_jsonl(file_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not file_path.exists():
        return rows
    with file_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def write_jsonl(file_path: Path, rows: list[dict[str, Any]]) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    output_root = Path(args.output_root).resolve()
    indices_dir = Path(args.indices_dir).resolve() if args.indices_dir else output_root / "indices"
    indices_dir.mkdir(parents=True, exist_ok=True)

    summary_paths = sorted(output_root.glob("*/summary.json"))
    manifest: dict[str, Any] = {
        "output_root": str(output_root),
        "indices_dir": str(indices_dir),
        "datasets": [],
    }

    all_rows: list[dict[str, Any]] = []
    keep_rows: list[dict[str, Any]] = []
    global_index = 0

    for summary_path in summary_paths:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        spec_name = summary["name"]
        dataset_dir = indices_dir / spec_name
        dataset_dir.mkdir(parents=True, exist_ok=True)

        dataset_manifest: dict[str, Any] = {
            "name": spec_name,
            "dataset": summary["dataset"],
            "artifact": summary["artifact"],
            "spec_path": summary["spec_path"],
            "decisions": summary["decisions"],
            "files": {},
        }

        dataset_all_rows: list[dict[str, Any]] = []
        for decision in ("keep", "review", "drop"):
            source_key = {"keep": "kept", "review": "review", "drop": "drop"}[decision]
            source_path = Path(summary["artifacts"][source_key]).resolve()
            raw_rows = iter_jsonl(source_path)
            compact_rows: list[dict[str, Any]] = []
            for decision_index, row in enumerate(raw_rows):
                global_index += 1
                compact = {
                    "global_index": global_index,
                    "decision_index": decision_index,
                    "source_name": spec_name,
                    "dataset": row["dataset"],
                    "artifact": row["artifact"],
                    "split": row["split"],
                    "record_id": row["record_id"],
                    "decision": row["decision"],
                    "score": row["score"],
                    "query": row["query"],
                    "query_positive_groups": [group["name"] for group in row.get("query_positive_groups", [])],
                    "query_positive_group_counts_by_role": row.get("query_positive_group_counts_by_role", {}),
                    "positive_groups": [group["name"] for group in row.get("positive_groups", [])],
                    "negative_groups": [group["name"] for group in row.get("negative_groups", [])],
                    "spec_path": summary["spec_path"],
                    "source_jsonl": str(source_path),
                }
                compact_rows.append(compact)
                dataset_all_rows.append(compact)
                all_rows.append(compact)
                if decision == "keep":
                    keep_rows.append(compact)

            decision_path = dataset_dir / f"{decision}_index.jsonl"
            write_jsonl(decision_path, compact_rows)
            dataset_manifest["files"][decision] = str(decision_path)

        all_path = dataset_dir / "all_index.jsonl"
        write_jsonl(all_path, dataset_all_rows)
        dataset_manifest["files"]["all"] = str(all_path)
        manifest["datasets"].append(dataset_manifest)

    write_jsonl(indices_dir / "all_query_routing_index.jsonl", all_rows)
    write_jsonl(indices_dir / "keep_query_routing_index.jsonl", keep_rows)
    (indices_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output_root": str(output_root),
                "indices_dir": str(indices_dir),
                "dataset_count": len(summary_paths),
                "all_rows": len(all_rows),
                "keep_rows": len(keep_rows),
                "manifest": str(indices_dir / "manifest.json"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
