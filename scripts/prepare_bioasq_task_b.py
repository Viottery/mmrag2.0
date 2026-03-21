#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data.registry import DatasetRegistry


DEFAULT_CONFIG_NAME = "bioasq_11b_source"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Download and normalize bigbio/bioasq_task_b into the local mmRAG hf_saved layout. "
            "Run this script from a legacy datasets environment that still supports dataset scripts."
        )
    )
    parser.add_argument(
        "--repo-id",
        default="bigbio/bioasq_task_b",
        help="Hugging Face dataset repo to load.",
    )
    parser.add_argument(
        "--config-name",
        default=DEFAULT_CONFIG_NAME,
        help="Dataset config name. Defaults to the latest source-schema release.",
    )
    parser.add_argument(
        "--data-dir",
        default=str(ROOT / "data" / "raw" / "bioasq" / "source_files"),
        help="Directory containing the official BioASQ zip files expected by bigbio/bioasq_task_b.",
    )
    parser.add_argument(
        "--source-json",
        default=None,
        help="Use a local BioASQ JSON file directly, for example training11b.json. This bypasses the HF dataset script path.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "data" / "raw" / "bioasq" / "qa"),
        help="Artifact output directory. hf_saved will be written under this path.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Remove an existing output directory before preparing the dataset.",
    )
    return parser


def _flatten_text_items(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, list):
        items: list[str] = []
        for item in value:
            items.extend(_flatten_text_items(item))
        return items
    text = str(value).strip()
    return [text] if text else []


def normalize_bioasq_example(example: dict[str, Any]) -> dict[str, Any]:
    documents: list[dict[str, Any]] = []
    for snippet in example.get("snippets") or []:
        if not isinstance(snippet, dict):
            continue
        documents.append(
            {
                "text": snippet.get("text"),
                "title": snippet.get("document"),
                "doc_id": snippet.get("document"),
                "begin_section": snippet.get("beginSection"),
                "end_section": snippet.get("endSection"),
                "offset_in_begin_section": snippet.get("offsetInBeginSection"),
                "offset_in_end_section": snippet.get("offsetInEndSection"),
            }
        )

    if not documents:
        for url in example.get("documents") or []:
            documents.append(
                {
                    "text": None,
                    "title": url,
                    "doc_id": url,
                    "begin_section": None,
                    "end_section": None,
                    "offset_in_begin_section": None,
                    "offset_in_end_section": None,
                }
            )

    answer = _flatten_text_items(example.get("exact_answer"))
    if not answer:
        answer = _flatten_text_items(example.get("ideal_answer"))

    normalized = dict(example)
    normalized["query"] = example.get("body")
    normalized["documents"] = documents
    normalized["answer"] = answer
    normalized["document_urls"] = list(example.get("documents") or [])
    return normalized


def expected_files_for_config(config_name: str) -> list[str]:
    if config_name == "bioasq_blurb_bigbio_qa":
        return ["BioASQ-training7b.zip", "Task7BGoldenEnriched.zip"]

    match = re.fullmatch(r"bioasq_(\d+)b_(?:source|bigbio_qa)", config_name)
    if not match:
        return []

    version = int(match.group(1))
    if version == 2:
        return ["BioASQ-trainingDataset2b.zip", "Task2BGoldenEnriched.zip"]
    if version == 3:
        return ["BioASQ-trainingDataset3b.zip", "Task3BGoldenEnriched.zip"]
    return [f"BioASQ-training{version}b.zip", f"Task{version}BGoldenEnriched.zip"]


def _infer_split_from_filename(path: Path) -> str:
    name = path.name.lower()
    if "golden" in name or "test" in name:
        return "test"
    if "dev" in name or "valid" in name:
        return "validation"
    return "train"


def _load_questions_from_json(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and isinstance(payload.get("questions"), list):
        return payload["questions"]
    raise ValueError(f"Unsupported BioASQ JSON structure in {path}")


def _extract_pmid(url: str | None) -> str | None:
    if not url:
        return None
    match = re.search(r"/pubmed/(\d+)", url)
    if match:
        return match.group(1)
    match = re.search(r"[?&]term=(\d+)", url)
    if match:
        return match.group(1)
    return None


def write_document_index(output_dir: Path, rows_by_split: dict[str, list[dict[str, Any]]]) -> None:
    documents: dict[str, dict[str, Any]] = {}
    for split_name, rows in rows_by_split.items():
        for row in rows:
            question_id = row.get("id")
            for url in row.get("document_urls") or []:
                entry = documents.setdefault(
                    url,
                    {
                        "document_url": url,
                        "pmid": _extract_pmid(url),
                        "splits": set(),
                        "question_ids": set(),
                        "snippet_texts": [],
                    },
                )
                entry["splits"].add(split_name)
                if question_id:
                    entry["question_ids"].add(question_id)
            for snippet in row.get("documents") or []:
                url = snippet.get("doc_id") or snippet.get("title")
                if not url:
                    continue
                entry = documents.setdefault(
                    url,
                    {
                        "document_url": url,
                        "pmid": _extract_pmid(url),
                        "splits": set(),
                        "question_ids": set(),
                        "snippet_texts": [],
                    },
                )
                entry["splits"].add(split_name)
                if question_id:
                    entry["question_ids"].add(question_id)
                text = snippet.get("text")
                if text and text not in entry["snippet_texts"]:
                    entry["snippet_texts"].append(text)

    derived_dir = output_dir / "derived"
    derived_dir.mkdir(parents=True, exist_ok=True)

    with (derived_dir / "document_index.jsonl").open("w", encoding="utf-8") as handle:
        for url in sorted(documents):
            entry = documents[url]
            serializable = {
                "document_url": entry["document_url"],
                "pmid": entry["pmid"],
                "splits": sorted(entry["splits"]),
                "question_count": len(entry["question_ids"]),
                "snippet_count": len(entry["snippet_texts"]),
                "snippet_texts": entry["snippet_texts"],
            }
            handle.write(json.dumps(serializable, ensure_ascii=False) + "\n")

    pmids = sorted({entry["pmid"] for entry in documents.values() if entry["pmid"]})
    (derived_dir / "pmids.txt").write_text("\n".join(pmids) + ("\n" if pmids else ""), encoding="utf-8")


def write_metadata(output_dir: Path, repo_id: str, config_name: str | None) -> None:
    registry = DatasetRegistry()
    dataset = registry.get("bioasq")
    artifact = dataset.artifacts["qa"]

    metadata = {
        "dataset_slug": dataset.slug,
        "artifact_name": artifact.name,
        "dataset_display_name": dataset.display_name,
        "group": dataset.group,
        "domain": dataset.domain,
        "modalities": dataset.modalities,
        "artifact": asdict(artifact),
        "prepared_from": {
            "repo_id": repo_id,
            "config_name": config_name,
        },
    }
    (output_dir / "_mmrag_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def main() -> int:
    args = build_parser().parse_args()

    output_dir = Path(args.output_dir).resolve()
    data_dir = Path(args.data_dir).resolve()
    hf_saved_dir = output_dir / "hf_saved"

    if output_dir.exists() and args.force:
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        from datasets import Dataset, DatasetDict, load_dataset
    except ImportError as exc:
        raise SystemExit(
            "Missing dependency 'datasets'. Create a legacy environment first, for example:\n"
            "  conda create -y -n bioasq_dl python=3.10\n"
            "  conda activate bioasq_dl\n"
            "  pip install 'datasets==2.19.2' 'huggingface_hub<1.0' pyarrow"
        ) from exc

    source_json = Path(args.source_json).resolve() if args.source_json else None
    rows_by_split: dict[str, list[dict[str, Any]]] = {}

    if source_json is not None:
        if not source_json.exists():
            raise SystemExit(f"BioASQ source JSON does not exist: {source_json}")
        split_name = _infer_split_from_filename(source_json)
        rows_by_split[split_name] = [
            normalize_bioasq_example(row) for row in _load_questions_from_json(source_json)
        ]
    else:
        if not data_dir.exists():
            raise SystemExit(
                f"BioASQ source directory does not exist: {data_dir}\n"
                f"Place the official source files there first, for example: {', '.join(expected_files_for_config(args.config_name)) or 'the files required by your chosen config'}"
            )

        direct_json_files = sorted(data_dir.glob("*.json"))
        if direct_json_files:
            for path in direct_json_files:
                split_name = _infer_split_from_filename(path)
                rows_by_split[split_name] = [
                    normalize_bioasq_example(row) for row in _load_questions_from_json(path)
                ]
        else:
            expected_files = expected_files_for_config(args.config_name)
            missing_files = [filename for filename in expected_files if not (data_dir / filename).exists()]
            if missing_files:
                raise SystemExit(
                    "BioASQ source files are missing from the local data_dir.\n"
                    f"data_dir: {data_dir}\n"
                    f"missing: {', '.join(missing_files)}"
                )

            kwargs: dict[str, Any] = {
                "path": args.repo_id,
                "trust_remote_code": True,
                "data_dir": str(data_dir),
            }
            if args.config_name:
                kwargs["name"] = args.config_name

            try:
                dataset = load_dataset(**kwargs)
            except Exception as exc:
                message = str(exc)
                if "Dataset scripts are no longer supported" in message or "trust_remote_code" in message:
                    raise SystemExit(
                        "The current Python environment cannot load script-based Hugging Face datasets.\n"
                        "Run this script from a legacy datasets environment, for example:\n"
                        "  conda create -y -n bioasq_dl python=3.10\n"
                        "  conda activate bioasq_dl\n"
                        "  pip install 'datasets==2.19.2' 'huggingface_hub<1.0' pyarrow"
                    ) from exc
                raise

            dataset = dataset.map(normalize_bioasq_example, desc="Normalizing BioASQ task-B rows")
            dataset.save_to_disk(str(hf_saved_dir))
            rows_by_split = {split_name: [dict(row) for row in split_data] for split_name, split_data in dataset.items()}
            write_document_index(output_dir, rows_by_split)
            write_metadata(output_dir, repo_id=args.repo_id, config_name=args.config_name)
            print(f"Saved normalized BioASQ task-B dataset to {hf_saved_dir}")
            print(f"Wrote metadata to {output_dir / '_mmrag_metadata.json'}")
            print(f"Wrote derived document index to {output_dir / 'derived' / 'document_index.jsonl'}")
            return 0

    dataset = DatasetDict(
        {split_name: Dataset.from_list(rows) for split_name, rows in rows_by_split.items()}
    )
    dataset.save_to_disk(str(hf_saved_dir))
    write_document_index(output_dir, rows_by_split)
    write_metadata(output_dir, repo_id=args.repo_id, config_name=args.config_name)

    print(f"Saved normalized BioASQ task-B dataset to {hf_saved_dir}")
    print(f"Wrote metadata to {output_dir / '_mmrag_metadata.json'}")
    print(f"Wrote derived document index to {output_dir / 'derived' / 'document_index.jsonl'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
