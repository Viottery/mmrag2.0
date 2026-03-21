#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data import LocalDatasetCatalog
from mmrag.data.registry import DatasetRegistry


DEFAULT_IGNORE_DATASETS = {"omnieval"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check whether unified dataset access returns actual local content or only URL/filename references."
        )
    )
    parser.add_argument("datasets", nargs="*", help="Optional dataset slugs to inspect")
    parser.add_argument(
        "--records-per-split",
        type=int,
        default=1,
        help="How many records to inspect per split",
    )
    parser.add_argument(
        "--max-docs-per-record",
        type=int,
        default=8,
        help="How many document entries to inspect per record",
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "outputs" / "dataset_checks"),
        help="Directory for output reports",
    )
    parser.add_argument(
        "--basename",
        default="reference_content_report",
        help="Base filename for output reports",
    )
    return parser


def choose_datasets(args: argparse.Namespace, registry: DatasetRegistry) -> list[str]:
    if args.datasets:
        return list(args.datasets)
    return [dataset.slug for dataset in registry.list() if dataset.slug not in DEFAULT_IGNORE_DATASETS]


def is_url(value: str | None) -> bool:
    if not value:
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"}


class LocalRefResolver:
    def __init__(self, artifact_root: Path, local_files: list[str]) -> None:
        self.artifact_root = artifact_root
        self.file_set = set(local_files)
        self.basename_map: dict[str, list[str]] = defaultdict(list)
        for rel_path in local_files:
            self.basename_map[Path(rel_path).name].append(rel_path)

    def resolve(self, reference: str | None) -> str | None:
        if not reference:
            return None
        reference = reference.strip()
        if not reference or is_url(reference):
            return None

        direct_candidates = [
            reference.lstrip("./"),
            str(Path(reference).name),
            str(Path("hf_saved") / reference.lstrip("./")),
            str(Path("hf_saved") / Path(reference).name),
        ]
        for candidate in direct_candidates:
            if candidate in self.file_set:
                return candidate

        basename = Path(reference).name
        matches = self.basename_map.get(basename, [])
        if len(matches) == 1:
            return matches[0]
        return None


def first_non_empty(*values: Any) -> str | None:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def truncate_text(text: str | None, limit: int = 120) -> str | None:
    if text is None:
        return None
    if len(text) <= limit:
        return text
    return text[:limit] + "..."


def classify_document(doc: dict[str, Any], resolver: LocalRefResolver) -> dict[str, Any]:
    metadata = doc.get("metadata") or {}
    text = doc.get("text")
    if isinstance(text, str) and text.strip():
        return {
            "classification": "inline_text",
            "reference": first_non_empty(doc.get("doc_id"), doc.get("title"), metadata.get("path")),
            "local_path": None,
            "text_preview": truncate_text(text.strip()),
        }

    byte_length = metadata.get("byte_length")
    if isinstance(byte_length, int) and byte_length > 0:
        return {
            "classification": "inline_binary",
            "reference": first_non_empty(metadata.get("path"), doc.get("doc_id"), doc.get("title")),
            "local_path": metadata.get("path"),
            "text_preview": None,
        }

    archive_path = metadata.get("archive_path")
    bundle_dir = metadata.get("bundle_dir")
    archive_member = metadata.get("archive_member")
    if isinstance(archive_path, str) and Path(archive_path).exists():
        return {
            "classification": "local_archive_reference",
            "reference": first_non_empty(archive_member, doc.get("doc_id"), doc.get("title")),
            "local_path": archive_path,
            "text_preview": None,
        }
    if isinstance(bundle_dir, str) and Path(bundle_dir).exists():
        return {
            "classification": "local_archive_reference",
            "reference": first_non_empty(archive_member, doc.get("doc_id"), doc.get("title")),
            "local_path": bundle_dir,
            "text_preview": None,
        }

    reference = first_non_empty(metadata.get("path"), doc.get("doc_id"), doc.get("title"))
    if is_url(reference):
        return {
            "classification": "remote_reference_only",
            "reference": reference,
            "local_path": None,
            "text_preview": None,
        }

    local_path = resolver.resolve(reference)
    if local_path:
        return {
            "classification": "local_file_reference",
            "reference": reference,
            "local_path": local_path,
            "text_preview": None,
        }

    return {
        "classification": "unresolved_reference_only",
        "reference": reference,
        "local_path": None,
        "text_preview": None,
    }


def inspect_artifact(
    catalog: LocalDatasetCatalog,
    dataset_slug: str,
    artifact_name: str,
    records_per_split: int,
    max_docs_per_record: int,
) -> dict[str, Any]:
    handle = catalog.open(dataset_slug, artifact_name=artifact_name)
    audit = handle.audit
    result: dict[str, Any] = {
        "dataset": dataset_slug,
        "artifact": artifact_name,
        "status": audit.status,
        "completeness": audit.completeness,
        "access_mode": audit.access_mode,
        "load_mode": audit.load_mode,
        "issues": list(audit.issues),
    }

    if audit.completeness in {"missing", "placeholder"}:
        result["check_status"] = "skipped"
        result["reason"] = audit.completeness
        return result

    if audit.completeness == "repo_only":
        result["check_status"] = "skipped"
        result["reason"] = "repo_only"
        return result

    view = catalog.open_unified(dataset_slug, artifact_name=artifact_name)
    try:
        split_names = view.split_names()
    except Exception as exc:
        result["check_status"] = "error"
        result["reason"] = f"split_names_failed: {exc}"
        return result
    if not split_names:
        result["check_status"] = "skipped"
        result["reason"] = "no_split"
        return result

    resolver = LocalRefResolver(Path(audit.path), handle.local_files())
    doc_counter: Counter[str] = Counter()
    sampled_records: list[dict[str, Any]] = []

    for split_name in split_names:
        try:
            split_count = view.count(split_name)
        except Exception as exc:
            result["check_status"] = "error"
            result["reason"] = f"count_failed[{split_name}]: {exc}"
            return result
        if split_count <= 0:
            continue
        for index in range(min(records_per_split, split_count)):
            try:
                record = view.get(index, split=split_name)
            except Exception as exc:
                result["check_status"] = "error"
                result["reason"] = f"get_failed[{split_name}#{index}]: {exc}"
                return result
            docs = list(record.documents or [])[:max_docs_per_record]
            classifications = [classify_document(doc, resolver) for doc in docs]
            for item in classifications:
                doc_counter[item["classification"]] += 1
            sampled_records.append(
                {
                    "split": split_name,
                    "index": index,
                    "query": truncate_text(record.query),
                    "answer_preview": truncate_text(record.answer if isinstance(record.answer, str) else None),
                    "document_count": len(record.documents or []),
                    "documents": classifications,
                }
            )

    result["sampled_records"] = sampled_records
    result["document_classifications"] = dict(doc_counter)

    problematic = doc_counter["remote_reference_only"] > 0 or doc_counter["unresolved_reference_only"] > 0
    empty_docs = any(item["document_count"] == 0 for item in sampled_records)

    if problematic:
        result["check_status"] = "flagged"
    elif empty_docs:
        result["check_status"] = "warning"
    else:
        result["check_status"] = "ok"
    return result


def render_markdown(results: list[dict[str, Any]]) -> str:
    lines = [
        "# Reference Content Check",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Summary",
        "",
    ]

    status_counter = Counter(result["check_status"] for result in results)
    for status in ("flagged", "warning", "error", "ok", "skipped"):
        lines.append(f"- `{status}`: {status_counter.get(status, 0)}")

    flagged = [result for result in results if result["check_status"] == "flagged"]
    warnings = [result for result in results if result["check_status"] == "warning"]

    if flagged:
        lines.extend(["", "## Flagged", ""])
        for result in flagged:
            lines.append(
                f"- `{result['dataset']}:{result['artifact']}` -> {json.dumps(result.get('document_classifications', {}), ensure_ascii=False)}"
            )

    if warnings:
        lines.extend(["", "## Warning", ""])
        for result in warnings:
            lines.append(
                f"- `{result['dataset']}:{result['artifact']}` -> {json.dumps(result.get('document_classifications', {}), ensure_ascii=False)}"
            )

    lines.extend(["", "## Details", ""])
    for result in results:
        lines.append(f"### `{result['dataset']}:{result['artifact']}`")
        lines.append("")
        lines.append(f"- `check_status`: `{result['check_status']}`")
        lines.append(f"- `completeness`: `{result['completeness']}`")
        lines.append(f"- `access_mode`: `{result['access_mode']}`")
        lines.append(f"- `load_mode`: `{result['load_mode']}`")
        if "reason" in result:
            lines.append(f"- `reason`: `{result['reason']}`")
        if result.get("document_classifications"):
            lines.append(
                f"- `document_classifications`: `{json.dumps(result['document_classifications'], ensure_ascii=False)}`"
            )
        if result.get("issues"):
            lines.append(f"- `issues`: `{'; '.join(result['issues'])}`")
        for sample in result.get("sampled_records", [])[:3]:
            lines.append(
                f"- sample `{sample['split']}#{sample['index']}` docs={sample['document_count']} query={json.dumps(sample['query'], ensure_ascii=False)}"
            )
            for doc in sample.get("documents", [])[:4]:
                ref = doc.get("reference")
                local_path = doc.get("local_path")
                lines.append(
                    "  "
                    + f"class={doc['classification']} ref={json.dumps(ref, ensure_ascii=False)} local={json.dumps(local_path, ensure_ascii=False)}"
                )
        lines.append("")

    return "\n".join(lines) + "\n"


def main() -> int:
    args = build_parser().parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    registry = DatasetRegistry()
    catalog = LocalDatasetCatalog(registry=registry)

    results: list[dict[str, Any]] = []
    for dataset_slug in choose_datasets(args, registry):
        dataset = registry.get(dataset_slug)
        for artifact_name in dataset.artifacts:
            result = inspect_artifact(
                catalog=catalog,
                dataset_slug=dataset_slug,
                artifact_name=artifact_name,
                records_per_split=args.records_per_split,
                max_docs_per_record=args.max_docs_per_record,
            )
            results.append(result)
            print(
                f"[{result['check_status']}] {dataset_slug}:{artifact_name} "
                f"classifications={json.dumps(result.get('document_classifications', {}), ensure_ascii=False)}"
            )

    json_path = output_dir / f"{args.basename}.json"
    md_path = output_dir / f"{args.basename}.md"
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown(results), encoding="utf-8")
    print(f"Saved JSON report to {json_path}")
    print(f"Saved Markdown report to {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
