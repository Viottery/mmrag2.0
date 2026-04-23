#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render weak/strong positive-rate matrices from a cross-dataset relevance summary."
    )
    parser.add_argument("--config", required=True, help="Experiment config YAML used for the run.")
    parser.add_argument("--summary", required=True, help="summary.json from the experiment output.")
    parser.add_argument("--output-dir", required=True, help="Directory to write matrix artifacts.")
    return parser


def matrix_to_markdown(title: str, row_labels: list[str], col_labels: list[str], matrix: list[list[float]]) -> str:
    lines = [f"## {title}", ""]
    header = "| source \\ target | " + " | ".join(col_labels) + " |"
    divider = "|---|" + "|".join(["---"] * len(col_labels)) + "|"
    lines.extend([header, divider])
    for label, row in zip(row_labels, matrix):
        lines.append("| " + label + " | " + " | ".join(f"{value:.3f}" for value in row) + " |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8")) or {}
    summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))

    query_order = list((config.get("query_sets") or {}).keys())
    doc_order = list((config.get("document_pools") or {}).keys())
    pairings = summary.get("pairings") or []
    pair_by_name = {item["pairing_name"]: item for item in pairings}
    config_pairings = config.get("pairings") or []

    weak_matrix: list[list[float]] = []
    strong_matrix: list[list[float]] = []
    control_matrix: list[list[str]] = []

    pairing_lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for item in config_pairings:
        source = str(item["source_query_set"])
        target = str(item["target_document_pool"])
        pairing_name = str(item["name"])
        summary_item = pair_by_name.get(pairing_name)
        if summary_item:
            pairing_lookup[(source, target)] = summary_item

    for source in query_order:
        weak_row: list[float] = []
        strong_row: list[float] = []
        control_row: list[str] = []
        for target in doc_order:
            item = pairing_lookup.get((source, target), {})
            weak_row.append(float(item.get("weak_positive_query_rate", 0.0)))
            strong_row.append(float(item.get("strong_positive_query_rate", 0.0)))
            control_row.append(str(item.get("control_label", "")))
        weak_matrix.append(weak_row)
        strong_matrix.append(strong_row)
        control_matrix.append(control_row)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "query_order": query_order,
        "doc_order": doc_order,
        "weak_positive_query_rate": weak_matrix,
        "strong_positive_query_rate": strong_matrix,
        "control_labels": control_matrix,
    }
    (output_dir / "pair_matrices.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = "\n".join(
        [
            "# Cross-Dataset Relevance Matrices",
            "",
            matrix_to_markdown("Weak Positive Query Rate", query_order, doc_order, weak_matrix),
            matrix_to_markdown("Strong Positive Query Rate", query_order, doc_order, strong_matrix),
        ]
    )
    (output_dir / "pair_matrices.md").write_text(markdown, encoding="utf-8")
    print(json.dumps({"output_dir": str(output_dir), "rows": len(query_order), "cols": len(doc_order)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
