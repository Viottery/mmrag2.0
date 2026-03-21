#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data import LocalDatasetCatalog


DEFAULT_CASES = [
    ("chartqa", "qa", "test"),
    ("wikitablequestions", "qa", "train"),
    ("spiqa", "dataset_repo", "train_val"),
    ("finragbench_v", "dataset_repo", "queries"),
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Demonstrate old and unified dataset access interfaces on representative datasets."
    )
    parser.add_argument(
        "cases",
        nargs="*",
        help="Optional dataset cases in the form dataset[:artifact[:split]]",
    )
    parser.add_argument(
        "--index",
        type=int,
        default=0,
        help="Sample index for unified random access",
    )
    parser.add_argument(
        "--iterate",
        type=int,
        default=2,
        help="Number of records to show from sequential iteration",
    )
    parser.add_argument(
        "--truncate-chars",
        type=int,
        default=160,
        help="Truncate long strings in console output; use 0 or a negative value to disable truncation",
    )
    return parser


def parse_case_specs(cases: list[str]) -> list[tuple[str, str | None, str | None]]:
    if not cases:
        return list(DEFAULT_CASES)

    parsed: list[tuple[str, str | None, str | None]] = []
    for case in cases:
        dataset, artifact, split = (case.split(":", 2) + [None, None])[:3]
        parsed.append((dataset, artifact, split))
    return parsed


def trim_text(value: str, truncate_chars: int | None) -> str:
    if truncate_chars is not None and len(value) > truncate_chars:
        return f"{value[:truncate_chars]}..."
    return value


def simplify(value: Any, truncate_chars: int | None) -> Any:
    if isinstance(value, bytes):
        return f"<bytes:{len(value)}>"
    if isinstance(value, str):
        return trim_text(value, truncate_chars)
    if isinstance(value, list):
        trimmed = [simplify(item, truncate_chars) for item in value[:8]]
        if len(value) > 8:
            trimmed.append(f"... ({len(value) - 8} more item(s))")
        return trimmed
    if isinstance(value, dict):
        simplified: dict[str, Any] = {}
        for key, item in value.items():
            if key == "native":
                continue
            simplified[key] = simplify(item, truncate_chars)
        return simplified
    return value


def print_json(title: str, payload: Any, truncate_chars: int | None) -> None:
    print(title)
    print(
        json.dumps(
            simplify(payload, truncate_chars),
            ensure_ascii=False,
            indent=2,
            sort_keys=False,
        )
    )


def choose_split(requested_split: str | None, handle: Any, view: Any) -> str | None:
    if requested_split:
        return requested_split
    split_names = view.split_names() or handle.split_names()
    if not split_names:
        return None
    for candidate in ("validation", "test", "train", "queries", "train_val", "data"):
        if candidate in split_names:
            return candidate
    return split_names[0]


def run_case(
    catalog: LocalDatasetCatalog,
    dataset: str,
    artifact: str | None,
    split: str | None,
    index: int,
    iterate: int,
    truncate_chars: int | None,
) -> None:
    handle = catalog.open(dataset, artifact_name=artifact)
    view = catalog.open_unified(dataset, artifact_name=artifact)
    selected_split = choose_split(split, handle, view)
    info = view.info()

    print(f"=== {dataset}:{handle.audit.artifact} ===")
    print(f"selected_split: {selected_split}")

    print_json(
        "old_entry.audit:",
        handle.audit.to_dict(),
        truncate_chars,
    )
    print_json(
        "old_entry.manifest:",
        handle.manifest(),
        truncate_chars,
    )
    print_json(
        "new_entry.info:",
        info.to_dict(),
        truncate_chars,
    )

    if selected_split is not None and info.split_counts.get(selected_split, 0) > index:
        record = view.get(index, split=selected_split)
        print_json(
            f"new_entry.get(index={index}, split={selected_split!r}):",
            record.to_dict(),
            truncate_chars,
        )

        sequential = [
            item.to_dict()
            for item in view.iter_records(split=selected_split, start=index, stop=index + iterate)
        ]
        print_json(
            f"new_entry.iter_records(split={selected_split!r}, start={index}, stop={index + iterate}):",
            sequential,
            truncate_chars,
        )
    else:
        print("No readable split/index combination was found for unified record sampling.")

    print()


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    truncate_chars = args.truncate_chars if args.truncate_chars and args.truncate_chars > 0 else None

    catalog = LocalDatasetCatalog()
    for dataset, artifact, split in parse_case_specs(args.cases):
        run_case(
            catalog=catalog,
            dataset=dataset,
            artifact=artifact,
            split=split,
            index=args.index,
            iterate=args.iterate,
            truncate_chars=truncate_chars,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
