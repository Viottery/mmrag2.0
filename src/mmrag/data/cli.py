from __future__ import annotations

import argparse
import json
from typing import Iterable

from .access import LocalDatasetCatalog
from .downloader import DatasetDownloadManager
from .registry import DatasetRegistry


def _print_table(rows: list[dict[str, str]], headers: list[str]) -> None:
    if not rows:
        print("No rows.")
        return
    widths = {header: len(header) for header in headers}
    for row in rows:
        for header in headers:
            widths[header] = max(widths[header], len(str(row.get(header, ""))))

    header_line = "  ".join(header.ljust(widths[header]) for header in headers)
    divider = "  ".join("-" * widths[header] for header in headers)
    print(header_line)
    print(divider)
    for row in rows:
        print("  ".join(str(row.get(header, "")).ljust(widths[header]) for header in headers))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="mmRAG dataset preparation CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List registered datasets")
    subparsers.add_parser("status", help="Show local dataset status")

    audit_parser = subparsers.add_parser("audit", help="Audit local completeness and access modes")
    audit_parser.add_argument("datasets", nargs="*", help="Optional dataset slugs to audit")
    audit_parser.add_argument("--json", action="store_true")

    show_parser = subparsers.add_parser("show", help="Show one dataset spec")
    show_parser.add_argument("dataset")

    manifest_parser = subparsers.add_parser("manifest", help="Show one artifact manifest with access details")
    manifest_parser.add_argument("dataset")
    manifest_parser.add_argument("--artifact")

    preview_parser = subparsers.add_parser("preview", help="Preview one downloaded artifact")
    preview_parser.add_argument("dataset")
    preview_parser.add_argument("--artifact")
    preview_parser.add_argument("--limit", type=int, default=2)
    preview_parser.add_argument("--split", help="Optional split name for structured datasets")
    preview_parser.add_argument(
        "--truncate-chars",
        type=int,
        default=240,
        help="Truncate long string fields in preview output; use 0 or a negative value to disable truncation",
    )

    doctor_parser = subparsers.add_parser("doctor", help="Check optional dependencies")
    doctor_parser.add_argument("--json", action="store_true")

    download_parser = subparsers.add_parser("download", help="Download one or more datasets")
    download_parser.add_argument("datasets", nargs="*")
    download_parser.add_argument("--all", action="store_true", help="Download every registered dataset")
    download_parser.add_argument("--artifact", action="append", help="Artifact name to download")
    download_parser.add_argument("--force", action="store_true", help="Overwrite existing downloads")
    download_parser.add_argument(
        "--skip-gated",
        action="store_true",
        help="Skip artifacts that require a Hugging Face token or acceptance gate",
    )
    download_parser.add_argument(
        "--skip-manual",
        action="store_true",
        help="Skip manual placeholder artifacts instead of materializing stub files",
    )
    download_parser.add_argument(
        "--allow-remote-code",
        action="store_true",
        help="Allow HF dataset loaders that require trust_remote_code=True",
    )

    return parser


def _dataset_rows(registry: DatasetRegistry) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for dataset in registry.list():
        rows.append(
            {
                "slug": dataset.slug,
                "group": dataset.group,
                "domain": dataset.domain,
                "modalities": ",".join(dataset.modalities),
                "artifacts": ",".join(dataset.artifacts),
            }
        )
    return rows


def _check_modules() -> dict[str, str]:
    import importlib

    results: dict[str, str] = {}
    for module_name in ("yaml", "datasets", "huggingface_hub", "pandas"):
        try:
            importlib.import_module(module_name)
            results[module_name] = "ok"
        except Exception:
            results[module_name] = "missing"
    return results


def _resolve_download_targets(args: argparse.Namespace, registry: DatasetRegistry) -> Iterable[str]:
    if args.all:
        return [dataset.slug for dataset in registry.list()]
    if not args.datasets:
        raise SystemExit("Provide one or more dataset slugs, or use --all.")
    return args.datasets


def _resolve_audit_targets(args: argparse.Namespace, registry: DatasetRegistry) -> Iterable[str]:
    if not args.datasets:
        return [dataset.slug for dataset in registry.list()]
    return args.datasets


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    registry = DatasetRegistry()
    catalog = LocalDatasetCatalog(registry=registry)
    downloader = DatasetDownloadManager(registry=registry)

    if args.command == "list":
        _print_table(_dataset_rows(registry), ["slug", "group", "domain", "modalities", "artifacts"])
        return 0

    if args.command == "status":
        _print_table(catalog.status_rows(), ["dataset", "artifact", "status", "path"])
        return 0

    if args.command == "audit":
        reports = []
        for dataset_slug in _resolve_audit_targets(args, registry):
            reports.extend(catalog.audit_dataset(dataset_slug))
        if args.json:
            print(json.dumps([report.to_dict() for report in reports], indent=2, ensure_ascii=False))
        else:
            rows = [report.to_row() for report in reports]
            _print_table(
                rows,
                ["dataset", "artifact", "status", "completeness", "access_mode", "load_mode", "size", "issues"],
            )
        return 0

    if args.command == "show":
        print(catalog.describe_json(args.dataset))
        return 0

    if args.command == "manifest":
        handle = catalog.open(args.dataset, artifact_name=args.artifact)
        print(json.dumps(handle.manifest(), indent=2, ensure_ascii=False, default=str))
        return 0

    if args.command == "preview":
        truncate_chars = args.truncate_chars if args.truncate_chars and args.truncate_chars > 0 else None
        preview = catalog.preview(
            args.dataset,
            artifact_name=args.artifact,
            limit=args.limit,
            split=args.split,
            truncate_chars=truncate_chars,
        )
        print(json.dumps(preview, indent=2, ensure_ascii=False, default=str))
        return 0

    if args.command == "doctor":
        result = _check_modules()
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            rows = [{"module": key, "status": value} for key, value in result.items()]
            _print_table(rows, ["module", "status"])
        return 0

    if args.command == "download":
        all_results = []
        for dataset_slug in _resolve_download_targets(args, registry):
            all_results.extend(
                downloader.download_dataset(
                    dataset_slug,
                    artifacts=args.artifact,
                    force=args.force,
                    allow_remote_code=args.allow_remote_code,
                    skip_gated=args.skip_gated,
                    skip_manual=args.skip_manual,
                )
            )
        rows = [
            {
                "dataset": result.dataset,
                "artifact": result.artifact,
                "status": result.status,
                "path": result.path,
                "message": result.message,
            }
            for result in all_results
        ]
        _print_table(rows, ["dataset", "artifact", "status", "path", "message"])
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 1
