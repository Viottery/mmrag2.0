#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data import LocalDatasetCatalog
from mmrag.data.registry import DatasetRegistry


PREFERRED_SPLITS = ("validation", "dev", "test", "train", "data")
MAX_DIRECT_JSON_BYTES = 64 * 1024 * 1024


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Smoke-test local dataset access by sampling each registered artifact."
    )
    parser.add_argument("datasets", nargs="*", help="Optional dataset slugs to validate")
    parser.add_argument(
        "--limit",
        type=int,
        default=1,
        help="Number of sampled rows or file entries to keep in preview output",
    )
    parser.add_argument(
        "--truncate-chars",
        type=int,
        default=160,
        help="Truncate long string fields in sample output; use 0 or a negative value to disable truncation",
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "outputs" / "dataset_checks"),
        help="Directory for validation reports",
    )
    parser.add_argument(
        "--basename",
        default="sample_read_report",
        help="Base filename for output reports",
    )
    return parser


def choose_split(split_names: list[str]) -> str | None:
    if not split_names:
        return None
    for candidate in PREFERRED_SPLITS:
        if candidate in split_names:
            return candidate
    return split_names[0]


def simplify_preview(preview: Any) -> Any:
    if isinstance(preview, dict) and "manifest" in preview:
        preview = dict(preview)
        manifest = dict(preview.get("manifest", {}))
        data_files = manifest.get("data_files")
        if isinstance(data_files, dict):
            manifest["data_file_counts"] = {
                split: len(paths) for split, paths in data_files.items()
            }
            manifest.pop("data_files", None)
        preview["manifest"] = manifest
        return preview
    return preview


def simplify_audit_dict(audit_dict: dict[str, Any]) -> dict[str, Any]:
    audit_dict = dict(audit_dict)
    data_files = audit_dict.get("data_files")
    if isinstance(data_files, dict):
        audit_dict["data_file_counts"] = {
            split: len(paths) for split, paths in data_files.items()
        }
        audit_dict.pop("data_files", None)
    return audit_dict


def determine_probe_mode(audit: Any) -> str:
    if audit.completeness == "missing":
        return "skip_missing"
    if audit.completeness == "placeholder":
        return "skip_placeholder"
    if audit.access_mode == "file_bundle" and audit.load_mode in {"csv", "tsv", "json"} and audit.data_files:
        return "direct_file_sample"
    if audit.can_load_structured and (
        audit.access_mode in {"hf_saved", "structured_snapshot"} or audit.data_files
    ):
        return "structured_sample"
    return "path_probe"


def status_for_probe(audit: Any, probe_mode: str, sample: Any, error: str | None) -> str:
    if error:
        return "error"
    if probe_mode in {"skip_missing", "skip_placeholder"}:
        return "skipped"
    if audit.completeness == "partial":
        return "warning"
    return "ok"


def _trim_text(text: str, truncate_chars: int | None) -> str:
    if truncate_chars is not None and len(text) > truncate_chars:
        return f"{text[:truncate_chars]}..."
    return text


def _trim_value(value: Any, truncate_chars: int | None) -> Any:
    if isinstance(value, bytes):
        return f"<bytes:{len(value)}>"
    if isinstance(value, str):
        return _trim_text(value, truncate_chars)
    if isinstance(value, list):
        trimmed = [_trim_value(item, truncate_chars) for item in value[:24]]
        if len(value) > 24:
            trimmed.append(f"... ({len(value) - 24} more item(s))")
        return trimmed
    if isinstance(value, dict):
        return {key: _trim_value(item, truncate_chars) for key, item in value.items()}
    return value


def _sample_delimited_file(
    file_path: Path,
    delimiter: str,
    limit: int,
    truncate_chars: int | None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with file_path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        for index, row in enumerate(reader):
            if index >= limit:
                break
            rows.append({key: _trim_value(value, truncate_chars) for key, value in row.items()})
    return rows


def _sample_json_file(file_path: Path, limit: int, truncate_chars: int | None) -> Any:
    suffix = file_path.suffix.lower()
    if suffix == ".jsonl":
        rows = []
        with file_path.open("r", encoding="utf-8", errors="replace") as handle:
            for index, line in enumerate(handle):
                if index >= limit:
                    break
                line = line.strip()
                if not line:
                    continue
                rows.append(_trim_value(json.loads(line), truncate_chars))
        return rows

    file_size = file_path.stat().st_size
    if file_size > MAX_DIRECT_JSON_BYTES:
        return {
            "note": (
                "JSON file is too large for eager direct parsing during smoke test; "
                "falling back to metadata-only probe."
            ),
            "file_size_bytes": file_size,
        }

    with file_path.open("r", encoding="utf-8", errors="replace") as handle:
        payload = json.load(handle)

    if isinstance(payload, list):
        return [_trim_value(item, truncate_chars) for item in payload[:limit]]
    if isinstance(payload, dict):
        trimmed = {}
        for index, (key, value) in enumerate(payload.items()):
            if index >= limit:
                break
            trimmed[key] = _trim_value(value, truncate_chars)
        return trimmed
    return _trim_value(payload, truncate_chars)


def direct_file_sample(
    audit: Any,
    selected_split: str | None,
    limit: int,
    truncate_chars: int | None,
) -> dict[str, Any]:
    if selected_split is None or selected_split not in audit.data_files:
        raise RuntimeError("No structured file is available for direct sampling.")

    file_path = Path(audit.data_files[selected_split][0])
    if audit.load_mode == "tsv":
        sample = _sample_delimited_file(file_path, "\t", limit, truncate_chars)
    elif audit.load_mode == "csv":
        sample = _sample_delimited_file(file_path, ",", limit, truncate_chars)
    elif audit.load_mode == "json":
        sample = _sample_json_file(file_path, limit, truncate_chars)
    else:
        raise RuntimeError(f"Direct sampling is not implemented for load mode '{audit.load_mode}'.")

    return {
        "path": str(file_path),
        "sample": sample,
    }


def _disable_media_decoding(dataset: Any) -> Any:
    try:
        from datasets import Audio, Image
    except Exception:
        return dataset

    features = getattr(dataset, "features", None)
    if not features:
        return dataset

    for column_name, feature in features.items():
        try:
            if isinstance(feature, Image):
                dataset = dataset.cast_column(column_name, Image(decode=False))
            elif isinstance(feature, Audio):
                dataset = dataset.cast_column(column_name, Audio(decode=False))
        except Exception:
            continue
    return dataset


def _sample_loaded_dataset(
    loaded: Any,
    selected_split: str | None,
    limit: int,
    truncate_chars: int | None,
) -> Any:
    if hasattr(loaded, "items"):
        split_name = selected_split
        if split_name is None:
            available = list(loaded.keys())
            split_name = choose_split(available)
        if split_name not in loaded:
            raise RuntimeError(f"Unknown split '{split_name}'.")
        split_data = _disable_media_decoding(loaded[split_name])
        return [
            _trim_value(split_data[index], truncate_chars)
            for index in range(min(limit, len(split_data)))
        ]

    loaded = _disable_media_decoding(loaded)
    return [_trim_value(loaded[index], truncate_chars) for index in range(min(limit, len(loaded)))]


def structured_sample_with_fallback(
    handle: Any,
    selected_split: str | None,
    limit: int,
    truncate_chars: int | None,
) -> Any:
    try:
        preview = handle.head(
            split=selected_split,
            limit=limit,
            truncate_chars=truncate_chars,
        )
    except Exception as exc:
        error_text = str(exc)
        if "Pillow" in error_text or "soundfile" in error_text or "librosa" in error_text:
            loaded = handle.load_structured()
            return _sample_loaded_dataset(
                loaded=loaded,
                selected_split=selected_split,
                limit=limit,
                truncate_chars=truncate_chars,
            )
        raise

    if isinstance(preview, dict) and "error" in preview:
        error_text = str(preview["error"])
        if "Pillow" in error_text or "soundfile" in error_text or "librosa" in error_text:
            loaded = handle.load_structured()
            return _sample_loaded_dataset(
                loaded=loaded,
                selected_split=selected_split,
                limit=limit,
                truncate_chars=truncate_chars,
            )
    return preview


def validate_artifact(
    catalog: LocalDatasetCatalog,
    dataset_slug: str,
    artifact_name: str,
    limit: int,
    truncate_chars: int | None,
) -> dict[str, Any]:
    started = time.perf_counter()
    audit = catalog.audit_artifact(dataset_slug, artifact_name)
    handle = catalog.open(dataset_slug, artifact_name)
    split_names = handle.split_names()
    selected_split = choose_split(split_names)
    probe_mode = determine_probe_mode(audit)

    sample: Any = None
    error: str | None = None
    notes: list[str] = []

    try:
        if probe_mode == "structured_sample":
            sample = structured_sample_with_fallback(
                handle=handle,
                selected_split=selected_split,
                limit=limit,
                truncate_chars=truncate_chars,
            )
        elif probe_mode == "direct_file_sample":
            sample = direct_file_sample(
                audit=audit,
                selected_split=selected_split,
                limit=limit,
                truncate_chars=truncate_chars,
            )
        elif probe_mode == "path_probe":
            sample = {
                "path": str(handle.load()),
                "files": handle.local_files(limit=limit),
            }
            if audit.completeness == "repo_only":
                notes.append("Repository is present locally, but this is not benchmark payload.")
        elif probe_mode == "skip_placeholder":
            notes.append("Artifact is only a placeholder and cannot be sampled as dataset content.")
        elif probe_mode == "skip_missing":
            notes.append("Artifact is not available locally.")
    except Exception as exc:
        error = str(exc)

    if isinstance(sample, dict) and "error" in sample and error is None:
        error = str(sample["error"])

    result_status = status_for_probe(audit, probe_mode, sample, error)
    elapsed_seconds = round(time.perf_counter() - started, 3)

    return {
        "dataset": dataset_slug,
        "artifact": artifact_name,
        "result_status": result_status,
        "probe_mode": probe_mode,
        "selected_split": selected_split,
        "elapsed_seconds": elapsed_seconds,
        "audit": simplify_audit_dict(audit.to_dict()),
        "notes": notes,
        "error": error,
        "sample": _trim_value(simplify_preview(sample), truncate_chars),
    }


def build_summary(results: list[dict[str, Any]]) -> dict[str, Any]:
    status_counts = Counter(item["result_status"] for item in results)
    completeness_counts = Counter(item["audit"]["completeness"] for item in results)
    probe_counts = Counter(item["probe_mode"] for item in results)
    return {
        "artifact_count": len(results),
        "result_status": dict(status_counts),
        "completeness": dict(completeness_counts),
        "probe_mode": dict(probe_counts),
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Dataset Sample Read Report")
    lines.append("")
    lines.append(f"Generated at: `{report['generated_at']}`")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    summary = report["summary"]
    lines.append(f"- Artifacts checked: `{summary['artifact_count']}`")
    lines.append(f"- Result status: `{summary['result_status']}`")
    lines.append(f"- Completeness: `{summary['completeness']}`")
    lines.append(f"- Probe mode: `{summary['probe_mode']}`")
    lines.append("")
    lines.append("## Per Artifact")
    lines.append("")
    lines.append("| Dataset | Artifact | Result | Completeness | Probe | Split | Time | Error |")
    lines.append("|---|---|---|---|---|---|---:|---|")
    for item in report["results"]:
        audit = item["audit"]
        error = (item["error"] or "").replace("\n", " ")
        if len(error) > 120:
            error = f"{error[:120]}..."
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{item['dataset']}`",
                    f"`{item['artifact']}`",
                    f"`{item['result_status']}`",
                    f"`{audit['completeness']}`",
                    f"`{item['probe_mode']}`",
                    f"`{item['selected_split'] or '-'}`",
                    f"`{item['elapsed_seconds']:.3f}s`",
                    error or "-",
                ]
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    truncate_chars = args.truncate_chars if args.truncate_chars and args.truncate_chars > 0 else None
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    registry = DatasetRegistry()
    catalog = LocalDatasetCatalog(registry=registry)

    if args.datasets:
        dataset_slugs = args.datasets
    else:
        dataset_slugs = [dataset.slug for dataset in registry.list()]

    results: list[dict[str, Any]] = []
    for dataset_slug in dataset_slugs:
        dataset = registry.get(dataset_slug)
        for artifact_name in dataset.artifacts:
            result = validate_artifact(
                catalog=catalog,
                dataset_slug=dataset.slug,
                artifact_name=artifact_name,
                limit=args.limit,
                truncate_chars=truncate_chars,
            )
            results.append(result)
            print(
                f"[{result['result_status']}] {dataset.slug}:{artifact_name} "
                f"probe={result['probe_mode']} split={result['selected_split'] or '-'} "
                f"time={result['elapsed_seconds']:.3f}s"
            )

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(ROOT),
        "datasets": dataset_slugs,
        "summary": build_summary(results),
        "results": results,
    }

    json_path = output_dir / f"{args.basename}.json"
    md_path = output_dir / f"{args.basename}.md"

    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")

    print(f"Saved JSON report to {json_path}")
    print(f"Saved Markdown report to {md_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
