#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import pyarrow.ipc as ipc


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data import LocalDatasetCatalog
from mmrag.boundary.analysis_views import (
    AnalysisViewOptions,
    analysis_row_to_boundary_record,
    build_analysis_rows_from_unified_record,
    supports_analysis_view,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export boundary-experiment input records for one local dataset artifact.")
    parser.add_argument("dataset")
    parser.add_argument("artifact")
    parser.add_argument(
        "--candidate-pool-target",
        type=int,
        default=None,
        help="Optional maximum candidate pool size before downstream sampling.",
    )
    parser.add_argument(
        "--output-json",
        required=True,
        help="Path to write the exported JSON array.",
    )
    parser.add_argument(
        "--reader",
        choices=["auto", "generic_unified", "analysis_view"],
        default="auto",
        help="Record export profile. `auto` enables analysis_view for supported visual datasets.",
    )
    parser.add_argument(
        "--enable-visual-proxy",
        action="store_true",
        help="Enable the optional CLIP-based visual proxy for datasets such as ChartQA.",
    )
    parser.add_argument(
        "--visual-proxy-model",
        default="openai/clip-vit-base-patch32",
        help="Model name or local path for the optional visual-text aligner.",
    )
    parser.add_argument(
        "--visual-proxy-top-k",
        type=int,
        default=3,
        help="Number of top visual proxy labels to keep when visual proxy is enabled.",
    )
    return parser


def normalize_whitespace(text: str) -> str:
    return " ".join(str(text).split())


def truncate_text(text: str, limit: int) -> str:
    text = normalize_whitespace(text)
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def evenly_spaced_indices(length: int, limit: int) -> list[int]:
    if length <= 0 or limit <= 0:
        return []
    if length <= limit:
        return list(range(length))
    if limit == 1:
        return [0]
    step = (length - 1) / (limit - 1)
    return sorted({int(round(step * i)) for i in range(limit)})


def split_quotas(split_counts: dict[str, int], target: int) -> dict[str, int]:
    if target <= 0:
        return {split: 0 for split in split_counts}
    total = sum(split_counts.values())
    if total <= 0:
        return {split: 0 for split in split_counts}

    quotas = {split: 0 for split in split_counts}
    for split, count in split_counts.items():
        if count <= 0:
            continue
        quotas[split] = max(1, int(target * count / total))
        quotas[split] = min(quotas[split], count)

    assigned = sum(quotas.values())
    splits_by_size = sorted(split_counts, key=lambda split: split_counts[split], reverse=True)
    while assigned < target:
        progressed = False
        for split in splits_by_size:
            if quotas[split] >= split_counts[split]:
                continue
            quotas[split] += 1
            assigned += 1
            progressed = True
            if assigned >= target:
                break
        if not progressed:
            break

    while assigned > target:
        progressed = False
        for split in reversed(splits_by_size):
            if quotas[split] <= 0:
                continue
            quotas[split] -= 1
            assigned -= 1
            progressed = True
            if assigned <= target:
                break
        if not progressed:
            break

    return quotas


def to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return normalize_whitespace(value)
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        pieces = [to_text(item) for item in value]
        return normalize_whitespace(" ".join(piece for piece in pieces if piece))
    if isinstance(value, dict):
        try:
            return normalize_whitespace(json.dumps(value, ensure_ascii=False, sort_keys=True))
        except Exception:
            return normalize_whitespace(repr(value))
    return normalize_whitespace(str(value))


def truncate_join(parts: list[str], limit: int) -> str:
    text = normalize_whitespace(" ".join(part for part in parts if part))
    if not text:
        return ""
    return truncate_text(text, limit)


def boundary_record_from_unified(record: Any) -> dict[str, Any] | None:
    documents = list(record.documents or [])
    title_parts = [to_text(doc.get("title")) or to_text(doc.get("doc_id")) for doc in documents[:3]]
    doc_text_parts = []
    for doc in documents[:3]:
        text = to_text(doc.get("text"))
        if text:
            doc_text_parts.append(text)
            continue
        metadata = doc.get("metadata") or {}
        fallback = to_text(metadata.get("archive_member") or metadata.get("path") or metadata.get("source_file"))
        if fallback:
            doc_text_parts.append(fallback)

    question = to_text(record.query)
    answer = to_text(record.answer)
    document_title = truncate_join(title_parts, 220)
    document_text = truncate_join(doc_text_parts, 1400)

    if not any([question, answer, document_title, document_text]):
        return None

    return {
        "record_id": f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
        "question": question,
        "answer": answer,
        "document_title": document_title,
        "document_text": document_text,
        "joint_text": normalize_whitespace(
            "\n".join(
                part
                for part in [
                    f"Question: {question}" if question else None,
                    f"Answer: {answer}" if answer else None,
                    f"Document title: {document_title}" if document_title else None,
                    f"Document snippet: {document_text}" if document_text else None,
                ]
                if part
            )
        ),
        "bucket_text": normalize_whitespace(
            " ".join(part for part in [question, answer, document_title, document_text[:700]] if part)
        ),
        "metadata": {
            "split": record.split,
            "index": record.index,
            "document_count": len(documents),
        },
    }


def trim_records_evenly(records: list[dict[str, Any]], limit: int | None) -> list[dict[str, Any]]:
    if limit is None or len(records) <= limit:
        return records
    return [records[index] for index in evenly_spaced_indices(len(records), limit)]


def export_analysis_view_records(
    dataset_slug: str,
    artifact_name: str,
    candidate_pool_target: int | None,
    *,
    enable_visual_proxy: bool,
    visual_proxy_model: str,
    visual_proxy_top_k: int,
) -> list[dict[str, Any]]:
    catalog = LocalDatasetCatalog()
    view = catalog.open_unified(dataset_slug, artifact_name=artifact_name)
    split_names = view.split_names()
    options = AnalysisViewOptions(
        document_char_limit=1600,
        enable_visual_proxy=enable_visual_proxy,
        visual_proxy_model=visual_proxy_model,
        visual_proxy_top_k=visual_proxy_top_k,
    )

    records: list[dict[str, Any]] = []
    split_counts = {split_name: view.count(split_name) for split_name in split_names}
    total_count = sum(split_counts.values())
    quotas: dict[str, int] | None = None
    if candidate_pool_target is not None and total_count > candidate_pool_target:
        quotas = split_quotas(split_counts, candidate_pool_target)

    for split_name in split_names:
        if quotas is None:
            source_records = view.iter_records(split=split_name)
            for record in source_records:
                for row in build_analysis_rows_from_unified_record(record, options):
                    records.append(analysis_row_to_boundary_record(row))
            continue

        for index in evenly_spaced_indices(split_counts[split_name], quotas.get(split_name, 0)):
            record = view.get(index, split=split_name)
            for row in build_analysis_rows_from_unified_record(record, options):
                records.append(analysis_row_to_boundary_record(row))

    return trim_records_evenly(records, candidate_pool_target)


def export_generic_records(dataset_slug: str, artifact_name: str, candidate_pool_target: int | None) -> list[dict[str, Any]]:
    catalog = LocalDatasetCatalog()
    view = catalog.open_unified(dataset_slug, artifact_name=artifact_name)
    split_names = view.split_names()
    if not split_names:
        return []

    split_counts = {split_name: view.count(split_name) for split_name in split_names}
    total_count = sum(split_counts.values())

    if candidate_pool_target is not None and total_count > candidate_pool_target:
        quotas = split_quotas(split_counts, candidate_pool_target)
        records: list[dict[str, Any]] = []
        for split_name in split_names:
            count = split_counts[split_name]
            for index in evenly_spaced_indices(count, quotas.get(split_name, 0)):
                row = boundary_record_from_unified(view.get(index, split=split_name))
                if row is not None:
                    records.append(row)
        return records

    records = []
    for split_name in split_names:
        for record in view.iter_records(split=split_name):
            row = boundary_record_from_unified(record)
            if row is not None:
                records.append(row)
    return records


def export_housing_questions(artifact_name: str) -> list[dict[str, Any]]:
    zip_path = ROOT / "data" / "raw" / "housing_qa" / artifact_name / "data" / f"{artifact_name}.json.zip"
    with zipfile.ZipFile(zip_path) as archive:
        inner_name = archive.namelist()[0]
        with archive.open(inner_name) as handle:
            rows = json.load(handle)

    records: list[dict[str, Any]] = []
    for row in rows:
        statutes = row.get("statutes") or []
        statute_bits = []
        for item in statutes[:3]:
            excerpt = item.get("excerpt") or ""
            citation = item.get("citation") or ""
            if citation or excerpt:
                statute_bits.append(f"{citation}: {excerpt}".strip(": "))
        document_text = " ".join(statute_bits)
        answer = row.get("answer") or ""
        question = row.get("question") or ""
        records.append(
            {
                "record_id": f"housing_{artifact_name}_{row.get('idx')}",
                "question": question,
                "answer": answer,
                "document_title": row.get("state") or "",
                "document_text": document_text,
                "joint_text": normalize_whitespace(
                    f"Question: {question}\nAnswer: {answer}\nSupporting document: {document_text}"
                ),
                "bucket_text": normalize_whitespace(
                    f"{question} {row.get('original_question','')} {document_text[:600]}"
                ),
                "metadata": {
                    "state": row.get("state"),
                    "question_group": row.get("question_group"),
                    "original_question": row.get("original_question"),
                    "artifact": artifact_name,
                },
            }
        )
    return records


def export_scirgen_geo() -> list[dict[str, Any]]:
    arrow_path = ROOT / "data" / "raw" / "scirgen_geo" / "qa" / "hf_saved" / "train" / "data-00000-of-00001.arrow"
    records: list[dict[str, Any]] = []
    with arrow_path.open("rb") as handle:
        reader = ipc.open_stream(handle)
        for batch in reader:
            for row in batch.to_pylist():
                context = row.get("context") or {}
                metadata = context.get("metadata") or {}
                theme_names = [item.get("nameEn") for item in context.get("themeList") or [] if item.get("nameEn")]
                keyword_names = [item.get("keywordEn") for item in context.get("placeKeywordList") or [] if item.get("keywordEn")]
                document_title = metadata.get("titleEn") or metadata.get("titleCn") or "ScIRGen-Geo context"
                document_text = truncate_join(
                    [
                        metadata.get("description"),
                        metadata.get("descriptionCn"),
                        "Themes: " + ", ".join(theme_names) if theme_names else "",
                        "Places: " + ", ".join(keyword_names) if keyword_names else "",
                        metadata.get("instructions"),
                    ],
                    1400,
                )

                query_groups = row.get("query") or {}
                for group_name, items in query_groups.items():
                    if not isinstance(items, list):
                        continue
                    for index, item in enumerate(items):
                        if not isinstance(item, dict):
                            continue
                        question = normalize_whitespace(item.get("QuestionEn") or item.get("QuestionCn") or "")
                        answer = normalize_whitespace(item.get("AnswerEn") or item.get("AnswerCn") or "")
                        if not question and not answer:
                            continue
                        records.append(
                            {
                                "record_id": f"scirgen_geo_{row.get('id')}_{group_name}_{index}",
                                "question": question,
                                "answer": answer,
                                "document_title": document_title,
                                "document_text": document_text,
                                "joint_text": normalize_whitespace(
                                    f"Question: {question}\nAnswer: {answer}\nDocument title: {document_title}\nDocument snippet: {document_text}"
                                ),
                                "bucket_text": normalize_whitespace(
                                    f"{question} {answer} {document_title} {document_text[:700]}"
                                ),
                                "metadata": {
                                    "split": row.get("split") or "train",
                                    "group_name": group_name,
                                    "level": item.get("Level"),
                                },
                            }
                        )
    return records


def main() -> int:
    args = build_parser().parse_args()

    if args.dataset == "housing_qa" and args.artifact in {"questions", "questions_aux"}:
        records = export_housing_questions(args.artifact)
    elif args.dataset == "scirgen_geo" and args.artifact == "qa":
        records = export_scirgen_geo()
    elif args.reader == "analysis_view" or (
        args.reader == "auto" and supports_analysis_view(args.dataset, args.artifact)
    ):
        records = export_analysis_view_records(
            args.dataset,
            args.artifact,
            args.candidate_pool_target,
            enable_visual_proxy=args.enable_visual_proxy,
            visual_proxy_model=args.visual_proxy_model,
            visual_proxy_top_k=args.visual_proxy_top_k,
        )
    else:
        records = export_generic_records(args.dataset, args.artifact, args.candidate_pool_target)

    output_path = Path(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
