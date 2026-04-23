#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


NOTE_PATTERN = re.compile(
    r"group=(?P<source_group>[^-(),]+)->(?P<target_group>[^,()]+),\s*domain=(?P<source_domain>[^-(),]+)->(?P<target_domain>[^)]+)"
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Summarize cross-dataset relevance experiment results into Markdown and JSON artifacts."
    )
    parser.add_argument("--summary", required=True, help="Path to experiment summary.json")
    parser.add_argument("--output-dir", required=True, help="Directory to write analysis artifacts")
    parser.add_argument("--top-k", type=int, default=15, help="Number of top pairings to include")
    return parser


def mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def parse_notes(notes: str) -> dict[str, str]:
    match = NOTE_PATTERN.search(notes or "")
    if not match:
        return {}
    return {key: value.strip() for key, value in match.groupdict().items()}


def format_pair_row(item: dict[str, Any]) -> str:
    return (
        f"| `{item['pairing_name']}` | {item.get('control_label', '')} | "
        f"{float(item.get('weak_positive_query_rate', 0.0)):.3f} | "
        f"{float(item.get('strong_positive_query_rate', 0.0)):.3f} | "
        f"{int(item.get('query_count', 0))} | {item.get('notes', '')} |"
    )


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    summary_path = Path(args.summary)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    pairings = summary.get("pairings") or []
    non_self = [item for item in pairings if item.get("control_label") != "self_control"]

    thresholds = [0.05, 0.10, 0.15, 0.20, 0.25]
    threshold_stats: dict[str, dict[str, dict[str, float]]] = {}
    for label, items in {"all": pairings, "non_self": non_self}.items():
        threshold_stats[label] = {}
        total = len(items) or 1
        for threshold in thresholds:
            weak_hits = sum(1 for item in items if float(item.get("weak_positive_query_rate", 0.0)) >= threshold)
            strong_hits = sum(1 for item in items if float(item.get("strong_positive_query_rate", 0.0)) >= threshold)
            threshold_stats[label][f"{threshold:.2f}"] = {
                "weak_hits": weak_hits,
                "weak_share": weak_hits / total,
                "strong_hits": strong_hits,
                "strong_share": strong_hits / total,
            }

    control_agg: dict[str, dict[str, Any]] = {}
    grouped_by_control: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in pairings:
        grouped_by_control[str(item.get("control_label") or "unknown")].append(item)
    for label, items in sorted(grouped_by_control.items()):
        control_agg[label] = {
            "count": len(items),
            "mean_weak_rate": mean([float(item.get("weak_positive_query_rate", 0.0)) for item in items]),
            "mean_strong_rate": mean([float(item.get("strong_positive_query_rate", 0.0)) for item in items]),
        }

    domain_pair_agg: dict[str, dict[str, Any]] = {}
    grouped_by_domain_pair: dict[str, list[dict[str, Any]]] = defaultdict(list)
    group_pair_agg: dict[str, dict[str, Any]] = {}
    grouped_by_group_pair: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in pairings:
        parsed = parse_notes(str(item.get("notes") or ""))
        if not parsed:
            continue
        domain_key = f"{parsed['source_domain']}->{parsed['target_domain']}"
        group_key = f"{parsed['source_group']}->{parsed['target_group']}"
        grouped_by_domain_pair[domain_key].append(item)
        grouped_by_group_pair[group_key].append(item)

    for key, items in grouped_by_domain_pair.items():
        domain_pair_agg[key] = {
            "count": len(items),
            "mean_weak_rate": mean([float(item.get("weak_positive_query_rate", 0.0)) for item in items]),
            "mean_strong_rate": mean([float(item.get("strong_positive_query_rate", 0.0)) for item in items]),
        }

    for key, items in grouped_by_group_pair.items():
        group_pair_agg[key] = {
            "count": len(items),
            "mean_weak_rate": mean([float(item.get("weak_positive_query_rate", 0.0)) for item in items]),
            "mean_strong_rate": mean([float(item.get("strong_positive_query_rate", 0.0)) for item in items]),
        }

    top_non_self_by_weak = sorted(
        non_self,
        key=lambda item: (
            -float(item.get("weak_positive_query_rate", 0.0)),
            -float(item.get("strong_positive_query_rate", 0.0)),
            str(item.get("pairing_name") or ""),
        ),
    )[: args.top_k]
    top_non_self_by_strong = sorted(
        non_self,
        key=lambda item: (
            -float(item.get("strong_positive_query_rate", 0.0)),
            -float(item.get("weak_positive_query_rate", 0.0)),
            str(item.get("pairing_name") or ""),
        ),
    )[: args.top_k]

    payload = {
        "summary_path": str(summary_path),
        "pairing_count": len(pairings),
        "non_self_pairing_count": len(non_self),
        "threshold_stats": threshold_stats,
        "control_aggregates": control_agg,
        "domain_pair_aggregates": domain_pair_agg,
        "group_pair_aggregates": group_pair_agg,
        "top_non_self_by_weak": top_non_self_by_weak,
        "top_non_self_by_strong": top_non_self_by_strong,
    }
    (output_dir / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines: list[str] = [
        "# Cross-Dataset Relevance Result Summary",
        "",
        f"- Summary: `{summary_path}`",
        f"- Pairings: `{len(pairings)}`",
        f"- Non-self pairings: `{len(non_self)}`",
        f"- Validation mode: `{summary.get('validation_mode', '')}`",
        f"- LLM pairs used: `{summary.get('llm_pairs_used', 0)}`",
        "",
        "## Control Aggregates",
        "",
        "| control_label | count | mean weak rate | mean strong rate |",
        "|---|---:|---:|---:|",
    ]
    for label, item in sorted(control_agg.items()):
        lines.append(
            f"| `{label}` | {item['count']} | {item['mean_weak_rate']:.3f} | {item['mean_strong_rate']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## Threshold Stats",
            "",
            "### Non-self",
            "",
            "| threshold | weak hits | weak share | strong hits | strong share |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for threshold, item in threshold_stats["non_self"].items():
        lines.append(
            f"| >= {threshold} | {item['weak_hits']} | {item['weak_share']:.3f} | {item['strong_hits']} | {item['strong_share']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## Top Non-self By Weak Rate",
            "",
            "| pairing | control | weak | strong | queries | notes |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    for item in top_non_self_by_weak:
        lines.append(format_pair_row(item))

    lines.extend(
        [
            "",
            "## Top Non-self By Strong Rate",
            "",
            "| pairing | control | weak | strong | queries | notes |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    for item in top_non_self_by_strong:
        lines.append(format_pair_row(item))

    top_domain_pairs = sorted(
        domain_pair_agg.items(),
        key=lambda item: (-float(item[1]["mean_weak_rate"]), -float(item[1]["mean_strong_rate"]), item[0]),
    )[: args.top_k]
    lines.extend(
        [
            "",
            "## Top Domain-Level Directions",
            "",
            "| domain direction | count | mean weak rate | mean strong rate |",
            "|---|---:|---:|---:|",
        ]
    )
    for key, item in top_domain_pairs:
        lines.append(f"| `{key}` | {item['count']} | {item['mean_weak_rate']:.3f} | {item['mean_strong_rate']:.3f} |")

    top_group_pairs = sorted(
        group_pair_agg.items(),
        key=lambda item: (-float(item[1]["mean_weak_rate"]), -float(item[1]["mean_strong_rate"]), item[0]),
    )[: args.top_k]
    lines.extend(
        [
            "",
            "## Top Group-Level Directions",
            "",
            "| group direction | count | mean weak rate | mean strong rate |",
            "|---|---:|---:|---:|",
        ]
    )
    for key, item in top_group_pairs:
        lines.append(f"| `{key}` | {item['count']} | {item['mean_weak_rate']:.3f} | {item['mean_strong_rate']:.3f} |")

    (output_dir / "analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"output_dir": str(output_dir), "pairing_count": len(pairings)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
