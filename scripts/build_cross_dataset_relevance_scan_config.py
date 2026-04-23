#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

from mmrag.data.registry import DatasetRegistry


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SELECTED_RESULTS_ROOT = ROOT / "outputs" / "query_context_independent_filtering_formal_complete_current"
DEFAULT_MANIFEST_PATH = ROOT / "outputs" / "query_routing_filtering_complete_current" / "indices" / "manifest.json"
DEFAULT_OUTPUT_CONFIG = ROOT / "configs" / "cross_dataset_relevance_full_scan_v1.yaml"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a full-scan config for cross-dataset relevance over all available selected-query sources."
    )
    parser.add_argument("--selected-results-root", default=str(DEFAULT_SELECTED_RESULTS_ROOT))
    parser.add_argument("--manifest-path", default=str(DEFAULT_MANIFEST_PATH))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT_CONFIG))
    parser.add_argument("--query-max-items", type=int, default=20)
    parser.add_argument("--doc-max-items", type=int, default=50)
    parser.add_argument("--judge-top-k-per-query", type=int, default=1)
    parser.add_argument("--dense-backend", default="lexical_hash")
    parser.add_argument("--include-self", action="store_true", default=True)
    parser.add_argument("--no-include-self", dest="include_self", action="store_false")
    parser.add_argument("--exclude-source", action="append", default=[])
    return parser


def sanitize_name(text: str) -> str:
    return text.replace("/", "_").replace("-", "_")


def load_manifest(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def selected_source_names(results_root: Path) -> list[str]:
    names: list[str] = []
    for path in sorted(results_root.glob("*/selected_queries.jsonl")):
        names.append(path.parent.name)
    return names


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    results_root = Path(args.selected_results_root).resolve()
    manifest_path = Path(args.manifest_path).resolve()
    output_path = Path(args.output).resolve()

    manifest = load_manifest(manifest_path)
    manifest_index = {item["name"]: item for item in manifest.get("datasets", [])}
    registry = DatasetRegistry()

    excluded = set(args.exclude_source or [])
    source_names = [name for name in selected_source_names(results_root) if name in manifest_index and name not in excluded]

    source_rows: list[dict[str, Any]] = []
    for index, source_name in enumerate(source_names, start=1):
        item = manifest_index[source_name]
        dataset_slug = str(item["dataset"])
        spec = registry.get(dataset_slug)
        source_rows.append(
            {
                "source_name": source_name,
                "dataset": dataset_slug,
                "artifact": str(item["artifact"]),
                "group": spec.group,
                "domain": spec.domain,
                "modalities": list(spec.modalities),
                "display_name": spec.display_name,
                "order_key": (spec.group, spec.domain, spec.slug, source_name),
                "sample_seed_query": 1000 + index,
                "sample_seed_doc": 2000 + index,
            }
        )
    source_rows.sort(key=lambda row: row["order_key"])

    query_sets: dict[str, Any] = {}
    document_pools: dict[str, Any] = {}
    pairings: list[dict[str, Any]] = []

    for row in source_rows:
        key = sanitize_name(row["source_name"])
        query_sets[key] = {
            "source_name": row["source_name"],
            "max_items": int(args.query_max_items),
            "sample_seed": row["sample_seed_query"],
        }
        document_pools[key] = {
            "source_name": row["source_name"],
            "max_items": int(args.doc_max_items),
            "sample_seed": row["sample_seed_doc"],
            "dedupe": True,
            "min_text_chars": 40,
            "text_mode": "title_document",
        }

    for left in source_rows:
        left_key = sanitize_name(left["source_name"])
        for right in source_rows:
            right_key = sanitize_name(right["source_name"])
            if not args.include_self and left["source_name"] == right["source_name"]:
                continue
            if left["source_name"] == right["source_name"]:
                control_label = "self_control"
            elif left["domain"] == right["domain"]:
                control_label = "same_domain"
            elif left["group"] == right["group"]:
                control_label = "same_group"
            else:
                control_label = "cross_group"
            pairings.append(
                {
                    "name": f"{left_key}__to__{right_key}",
                    "source_query_set": left_key,
                    "target_document_pool": right_key,
                    "control_label": control_label,
                    "notes": (
                        f"{left['dataset']}/{left['artifact']} -> {right['dataset']}/{right['artifact']} "
                        f"(group={left['group']}->{right['group']}, domain={left['domain']}->{right['domain']})"
                    ),
                }
            )

    payload = {
        "input": {
            "selected_results_root": str(results_root),
            "query_routing_manifest_path": str(manifest_path),
        },
        "query_sets": query_sets,
        "document_pools": document_pools,
        "retrieval": {
            "bm25_k1": 1.2,
            "bm25_b": 0.75,
            "top_k_lexical": 15,
            "top_k_dense": 15,
            "top_k_fused": 5,
            "rrf_k": 60,
            "dense_backend": args.dense_backend,
            "lexical_hash_dim": 512,
            "embedding_device": "cpu",
        },
        "validation": {
            "mode": "heuristic",
            "judge_top_k_per_query": int(args.judge_top_k_per_query),
            "max_doc_chars": 900,
            "llm_max_pairs_total": 0,
            "llm_max_pairs_per_pairing": 0,
        },
        "runtime": {
            "output_root": "outputs/cross_dataset_relevance_full_scan_v1",
            "save_doc_pool_snapshots": True,
            "save_review_markdown": False,
        },
        "pairings": pairings,
        "source_metadata": [
            {
                key: value
                for key, value in row.items()
                if key not in {"order_key", "sample_seed_query", "sample_seed_doc"}
            }
            for row in source_rows
        ],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(
        json.dumps(
            {
                "output": str(output_path),
                "source_count": len(source_rows),
                "pairing_count": len(pairings),
                "query_max_items": int(args.query_max_items),
                "doc_max_items": int(args.doc_max_items),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
