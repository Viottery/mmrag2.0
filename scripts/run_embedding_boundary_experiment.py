#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator

import numpy as np
import pyarrow.ipc as ipc
import pyarrow.parquet as pq
import torch
from sentence_transformers import SentenceTransformer
from sklearn.cluster import AgglomerativeClustering, DBSCAN
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.neighbors import NearestNeighbors


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

STOPWORDS_DIR = ROOT / "resources" / "stopwords"
OUTPUT_ROOT = ROOT / "outputs" / "boundary_experiments"
MODEL_PATH = Path("/home/model/bge-base-en-v1.5")
EXPORT_RECORDS_PYTHON = "/home/cxu/anaconda3/envs/mmrag2/bin/python"

from mmrag.data import LocalDatasetCatalog
from mmrag.data.registry import DatasetRegistry

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_/-]{1,}|[\u4e00-\u9fff]{2,}")
MULTISPACE_RE = re.compile(r"\s+")
GENERIC_NOISE_TERMS = {
    "question",
    "questions",
    "answer",
    "answers",
    "document",
    "documents",
    "title",
    "text",
    "list",
    "data",
    "using",
    "used",
    "based",
    "supporting",
    "snippet",
    "citation",
    "citations",
    "article",
    "template",
    "learn",
    "remove",
    "improve",
}


def load_stopwords(file_path: Path) -> set[str]:
    if not file_path.exists():
        return set()
    tokens = set()
    for raw_line in file_path.read_text(encoding="utf-8", errors="replace").splitlines():
        token = raw_line.strip().lower()
        if token and not token.startswith("#"):
            tokens.add(token)
    return tokens


STOPWORDS = load_stopwords(STOPWORDS_DIR / "en.txt") | load_stopwords(STOPWORDS_DIR / "zh.txt") | GENERIC_NOISE_TERMS


@dataclass
class ExperimentConfig:
    name: str
    sample_target: int
    top_terms: int
    bucket_terms: int
    embedding_batch_size: int
    candidate_pool_target: int | None = None
    dataset_slug: str | None = None
    artifact_name: str | None = None
    record_builder: str = "generic_unified"
    export_reader: str = "auto"
    enable_visual_proxy: bool = False
    visual_proxy_model: str = "openai/clip-vit-base-patch32"
    visual_proxy_top_k: int = 3


EXPERIMENTS = {
    "housing_qa_questions_aux": ExperimentConfig(
        name="housing_qa_questions_aux",
        sample_target=1200,
        top_terms=200,
        bucket_terms=48,
        embedding_batch_size=48,
        candidate_pool_target=None,
        dataset_slug="housing_qa",
        artifact_name="questions_aux",
        record_builder="housing_questions_aux",
    ),
    "natural_questions_qa": ExperimentConfig(
        name="natural_questions_qa",
        sample_target=2400,
        top_terms=300,
        bucket_terms=72,
        embedding_batch_size=32,
        candidate_pool_target=24000,
        dataset_slug="natural_questions",
        artifact_name="qa",
        record_builder="natural_questions_qa",
    ),
    "docvqa_qa": ExperimentConfig(
        name="docvqa_qa",
        sample_target=2200,
        top_terms=240,
        bucket_terms=64,
        embedding_batch_size=32,
        candidate_pool_target=None,
        dataset_slug="docvqa",
        artifact_name="qa",
        record_builder="docvqa_qa",
    ),
    "chartqa_qa": ExperimentConfig(
        name="chartqa_qa",
        sample_target=1800,
        top_terms=220,
        bucket_terms=60,
        embedding_batch_size=32,
        candidate_pool_target=10000,
        dataset_slug="chartqa",
        artifact_name="qa",
        export_reader="analysis_view",
        enable_visual_proxy=True,
    ),
    "scigraphqa_qa": ExperimentConfig(
        name="scigraphqa_qa",
        sample_target=1800,
        top_terms=240,
        bucket_terms=64,
        embedding_batch_size=32,
        candidate_pool_target=8000,
        dataset_slug="scigraphqa",
        artifact_name="qa",
    ),
    "mrag_bench_qa_and_corpus": ExperimentConfig(
        name="mrag_bench_qa_and_corpus",
        sample_target=1200,
        top_terms=200,
        bucket_terms=48,
        embedding_batch_size=32,
        candidate_pool_target=None,
        dataset_slug="mrag_bench",
        artifact_name="qa_and_corpus",
    ),
    "spiqa_dataset_repo": ExperimentConfig(
        name="spiqa_dataset_repo",
        sample_target=1800,
        top_terms=240,
        bucket_terms=64,
        embedding_batch_size=32,
        candidate_pool_target=12000,
        dataset_slug="spiqa",
        artifact_name="dataset_repo",
    ),
    "finragbench_v_dataset_repo": ExperimentConfig(
        name="finragbench_v_dataset_repo",
        sample_target=1600,
        top_terms=220,
        bucket_terms=56,
        embedding_batch_size=32,
        candidate_pool_target=None,
        dataset_slug="finragbench_v",
        artifact_name="dataset_repo",
    ),
    "omnieval_qa": ExperimentConfig(
        name="omnieval_qa",
        sample_target=1800,
        top_terms=240,
        bucket_terms=60,
        embedding_batch_size=32,
        candidate_pool_target=None,
        dataset_slug="omnieval",
        artifact_name="qa",
        record_builder="omnieval_qa",
    ),
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run embedding-based boundary experiments on selected datasets.")
    parser.add_argument(
        "--experiments",
        nargs="*",
        help="Experiment keys to run",
    )
    parser.add_argument(
        "--auto-text-only",
        action="store_true",
        help="Build experiment configs for all locally available text-only dataset artifacts.",
    )
    parser.add_argument(
        "--output-root",
        default=str(OUTPUT_ROOT),
        help="Output directory root",
    )
    parser.add_argument(
        "--model-path",
        default=str(MODEL_PATH),
        help="Local sentence-transformer embedding model path",
    )
    parser.add_argument(
        "--device",
        choices=["auto", "cpu", "cuda"],
        default="auto",
        help="Execution device for embedding inference",
    )
    return parser


def normalize_whitespace(text: str) -> str:
    return MULTISPACE_RE.sub(" ", text).strip()


def truncate_text(text: str, limit: int) -> str:
    text = normalize_whitespace(text)
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def detokenize(tokens: list[str]) -> str:
    if not tokens:
        return ""
    text = " ".join(tokens)
    text = re.sub(r"\s+([,.;:!?%])", r"\1", text)
    text = re.sub(r"([\(\[\{])\s+", r"\1", text)
    text = re.sub(r"\s+([\)\]\}])", r"\1", text)
    text = re.sub(r"\s+'\s+", "'", text)
    return normalize_whitespace(text)


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(text.lower()):
        token = raw.strip()
        if len(token) <= 1:
            continue
        if token in STOPWORDS:
            continue
        if token.isdigit():
            continue
        tokens.append(token)
    return tokens


def unique_tokens(text: str) -> set[str]:
    return set(tokenize(text))


def length_bin(text: str) -> str:
    length = len(text.split())
    if length <= 20:
        return "short"
    if length <= 60:
        return "medium"
    if length <= 140:
        return "long"
    return "xlong"


def evenly_spaced_indices(length: int, limit: int) -> list[int]:
    if length <= 0 or limit <= 0:
        return []
    if length <= limit:
        return list(range(length))
    if limit == 1:
        return [0]
    step = (length - 1) / (limit - 1)
    return sorted({int(round(step * i)) for i in range(limit)})


def allocate_uniform_quotas(bucket_counts: dict[str, int], target: int) -> dict[str, int]:
    remaining = target
    quotas = {bucket: 0 for bucket in bucket_counts}
    active = {bucket for bucket, count in bucket_counts.items() if count > 0}
    while remaining > 0 and active:
        progressed = False
        for bucket in sorted(active):
            if quotas[bucket] < bucket_counts[bucket]:
                quotas[bucket] += 1
                remaining -= 1
                progressed = True
                if remaining == 0:
                    break
        active = {bucket for bucket in active if quotas[bucket] < bucket_counts[bucket]}
        if not progressed:
            break
    return quotas


def svg_scatter(points: np.ndarray, labels: np.ndarray, title: str) -> str:
    width = 1200
    height = 900
    padding = 70
    unique_labels = sorted(set(int(label) for label in labels))
    palette = [
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
        "#8c564b",
        "#e377c2",
        "#7f7f7f",
        "#bcbd22",
        "#17becf",
        "#003f5c",
        "#58508d",
        "#bc5090",
        "#ff6361",
        "#ffa600",
    ]

    x_values = points[:, 0]
    y_values = points[:, 1]
    x_min, x_max = float(np.min(x_values)), float(np.max(x_values))
    y_min, y_max = float(np.min(y_values)), float(np.max(y_values))
    if x_min == x_max:
        x_max += 1.0
    if y_min == y_max:
        y_max += 1.0

    def scale_x(value: float) -> float:
        return padding + (value - x_min) / (x_max - x_min) * (width - 2 * padding)

    def scale_y(value: float) -> float:
        return height - padding - (value - y_min) / (y_max - y_min) * (height - 2 * padding)

    circle_parts: list[str] = []
    for point, label in zip(points, labels):
        color = "#bfbfbf" if int(label) == -1 else palette[int(label) % len(palette)]
        circle_parts.append(
            f'<circle cx="{scale_x(float(point[0])):.2f}" cy="{scale_y(float(point[1])):.2f}" r="3.2" fill="{color}" fill-opacity="0.76" />'
        )

    legend_parts: list[str] = []
    legend_y = padding
    for label in unique_labels[:20]:
        color = "#bfbfbf" if label == -1 else palette[label % len(palette)]
        legend_parts.append(
            f'<rect x="{width - 235}" y="{legend_y}" width="14" height="14" fill="{color}" />'
            f'<text x="{width - 214}" y="{legend_y + 12}" font-size="14" font-family="sans-serif">cluster {label}</text>'
        )
        legend_y += 22

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f'<rect width="100%" height="100%" fill="white" />'
        f'<text x="{padding}" y="38" font-size="28" font-family="sans-serif">{html.escape(title)}</text>'
        f'<text x="{padding}" y="62" font-size="14" fill="#555" font-family="sans-serif">2D t-SNE projection of sampled joint QA+document embeddings</text>'
        + "".join(circle_parts)
        + "".join(legend_parts)
        + "</svg>"
    )


def cluster_keywords(records: list[dict[str, Any]], key: str = "joint_text", top_k: int = 10) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for record in records:
        counter.update(unique_tokens(record[key]))
    return counter.most_common(top_k)


def extract_nq_answer(record: dict[str, Any]) -> str:
    annotations = record.get("annotations") or {}
    short_answers = annotations.get("short_answers") or []
    for item in short_answers:
        texts = item.get("text") or []
        for text in texts:
            if text:
                return text
    yes_no = annotations.get("yes_no_answer") or []
    for item in yes_no:
        if item in (0, "NO"):
            return "No"
        if item in (1, "YES"):
            return "Yes"
    return ""


def extract_nq_document_snippet(record: dict[str, Any], max_tokens: int = 120) -> str:
    doc = record.get("document") or {}
    token_block = doc.get("tokens") or {}
    tokens = token_block.get("token") or []
    is_html = token_block.get("is_html") or [False] * len(tokens)
    long_candidates = record.get("long_answer_candidates") or {}
    start_tokens = long_candidates.get("start_token") or []
    end_tokens = long_candidates.get("end_token") or []
    top_level = long_candidates.get("top_level") or []

    candidate_index = None
    annotations = record.get("annotations") or {}
    long_answers = annotations.get("long_answer") or []
    for answer in long_answers:
        idx = answer.get("candidate_index", -1)
        if isinstance(idx, int) and idx >= 0:
            candidate_index = idx
            break
    if candidate_index is None:
        for idx, is_top in enumerate(top_level):
            if is_top:
                candidate_index = idx
                break
    if candidate_index is None or candidate_index >= len(start_tokens):
        selected = [token for token, html_flag in zip(tokens[:max_tokens], is_html[:max_tokens]) if not html_flag]
        return detokenize(selected[:max_tokens])

    start = int(start_tokens[candidate_index])
    end = int(end_tokens[candidate_index])
    selected_tokens: list[str] = []
    for token, html_flag in zip(tokens[start:end], is_html[start:end]):
        if html_flag:
            continue
        if token.startswith("<") and token.endswith(">"):
            continue
        selected_tokens.append(token)
        if len(selected_tokens) >= max_tokens:
            break
    return detokenize(selected_tokens)


def iter_housing_questions_aux() -> Iterator[dict[str, Any]]:
    yield from iter_housing_questions_artifact("questions_aux")


def iter_housing_questions_artifact(artifact_name: str) -> Iterator[dict[str, Any]]:
    if artifact_name not in {"questions", "questions_aux"}:
        raise ValueError(f"Unsupported housing artifact: {artifact_name}")

    zip_path = ROOT / "data" / "raw" / "housing_qa" / artifact_name / "data" / f"{artifact_name}.json.zip"
    with zipfile.ZipFile(zip_path) as archive:
        inner_name = archive.namelist()[0]
        with archive.open(inner_name) as handle:
            rows = json.load(handle)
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
        yield {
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


def iter_omnieval_json_rows(file_path: Path) -> Iterator[dict[str, Any]]:
    with file_path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw_line in handle:
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            payload = json.loads(raw_line)
            if isinstance(payload, list):
                for item in payload:
                    if isinstance(item, dict):
                        yield item
            elif isinstance(payload, dict):
                yield payload


def iter_omnieval_qa() -> Iterator[dict[str, Any]]:
    base = ROOT / "data" / "raw" / "omnieval" / "qa"
    for file_path in sorted(base.rglob("*.jsonl")):
        split_name = file_path.relative_to(base).parts[0]
        for index, row in enumerate(iter_omnieval_json_rows(file_path)):
            question = str(row.get("question") or "")
            answer_payload = row.get("answer") or []
            if isinstance(answer_payload, list):
                answer = normalize_whitespace(" ".join(str(item) for item in answer_payload if item))
            else:
                answer = str(answer_payload)
            passage_payload = row.get("relevant_passage") or []
            if isinstance(passage_payload, list):
                document_text = normalize_whitespace(" ".join(str(item) for item in passage_payload if item))
            else:
                document_text = str(passage_payload)
            topic_name = str(row.get("topic_name") or "")
            task_name = str(row.get("task_name") or "")
            document_title = normalize_whitespace(" / ".join(part for part in [topic_name, task_name] if part))
            yield {
                "record_id": f"omnieval_{split_name}_{file_path.stem}_{index}",
                "question": question,
                "answer": answer,
                "document_title": document_title,
                "document_text": document_text,
                "joint_text": normalize_whitespace(
                    f"Question: {question}\nAnswer: {answer}\nDocument title: {document_title}\nDocument snippet: {document_text}"
                ),
                "bucket_text": normalize_whitespace(f"{question} {topic_name} {task_name} {document_text[:600]}"),
                "metadata": {
                    "split": split_name,
                    "topic_name": topic_name,
                    "task_name": task_name,
                    "source_file": str(file_path.relative_to(base)),
                },
            }


def iter_docvqa_qa() -> Iterator[dict[str, Any]]:
    base = ROOT / "data" / "raw" / "docvqa" / "qa" / "hf_saved"
    split_dirs = ["train", "validation", "test"]
    for split_name in split_dirs:
        split_dir = base / split_name
        for arrow_path in sorted(split_dir.glob("*.arrow")):
            with arrow_path.open("rb") as handle:
                reader = ipc.open_stream(handle)
                for batch in reader:
                    for row in batch.to_pylist():
                        question = str(row.get("question") or "")
                        answers = row.get("answers") or []
                        answer = normalize_whitespace(" ".join(str(item) for item in answers if item))
                        ocr_results = row.get("ocr_results") or {}
                        lines = ocr_results.get("lines") or []
                        line_texts = [
                            str(item.get("text") or "").strip()
                            for item in lines
                            if isinstance(item, dict) and str(item.get("text") or "").strip()
                        ]
                        document_text = normalize_whitespace(" ".join(line_texts[:24]))
                        document_text = truncate_text(document_text, 1200)
                        other_metadata = row.get("other_metadata") or {}
                        document_title = str(
                            other_metadata.get("image")
                            or other_metadata.get("ucsf_document_id")
                            or f"{split_name}_{row.get('question_id')}"
                        )
                        yield {
                            "record_id": f"docvqa_{split_name}_{row.get('question_id')}",
                            "question": question,
                            "answer": answer,
                            "document_title": document_title,
                            "document_text": document_text,
                            "joint_text": normalize_whitespace(
                                f"Question: {question}\nAnswer: {answer}\nDocument title: {document_title}\nDocument snippet: {document_text}"
                            ),
                            "bucket_text": normalize_whitespace(f"{question} {answer} {document_text[:700]}"),
                            "metadata": {
                                "split": split_name,
                                "question_id": row.get("question_id"),
                                "image": other_metadata.get("image"),
                                "doc_id": other_metadata.get("doc_id"),
                                "arrow_file": arrow_path.name,
                            },
                        }


def _to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return normalize_whitespace(value)
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        pieces = [_to_text(item) for item in value]
        return normalize_whitespace(" ".join(piece for piece in pieces if piece))
    if isinstance(value, dict):
        try:
            return normalize_whitespace(json.dumps(value, ensure_ascii=False, sort_keys=True))
        except Exception:
            return normalize_whitespace(repr(value))
    return normalize_whitespace(str(value))


def _truncate_join(parts: list[str], limit: int) -> str:
    text = normalize_whitespace(" ".join(part for part in parts if part))
    if not text:
        return ""
    return truncate_text(text, limit)


def _split_quotas(split_counts: dict[str, int], target: int) -> dict[str, int]:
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


def boundary_record_from_unified(record: Any) -> dict[str, Any] | None:
    documents = list(record.documents or [])
    title_parts = [_to_text(doc.get("title")) or _to_text(doc.get("doc_id")) for doc in documents[:3]]
    doc_text_parts = []
    for doc in documents[:3]:
        text = _to_text(doc.get("text"))
        if text:
            doc_text_parts.append(text)
            continue
        metadata = doc.get("metadata") or {}
        fallback = _to_text(metadata.get("archive_member") or metadata.get("path") or metadata.get("source_file"))
        if fallback:
            doc_text_parts.append(fallback)

    question = _to_text(record.query)
    answer = _to_text(record.answer)
    document_title = _truncate_join(title_parts, 220)
    document_text = _truncate_join(doc_text_parts, 1400)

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


def build_generic_unified_records(
    dataset_slug: str,
    artifact_name: str,
    candidate_pool_target: int | None,
    *,
    export_reader: str = "auto",
    enable_visual_proxy: bool = False,
    visual_proxy_model: str = "openai/clip-vit-base-patch32",
    visual_proxy_top_k: int = 3,
) -> list[dict[str, Any]]:
    export_script = ROOT / "scripts" / "export_boundary_records.py"
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as handle:
        output_path = Path(handle.name)

    command = [
        EXPORT_RECORDS_PYTHON,
        str(export_script),
        dataset_slug,
        artifact_name,
        "--reader",
        export_reader,
        "--output-json",
        str(output_path),
    ]
    if candidate_pool_target is not None:
        command.extend(["--candidate-pool-target", str(candidate_pool_target)])
    if enable_visual_proxy:
        command.append("--enable-visual-proxy")
    if visual_proxy_model:
        command.extend(["--visual-proxy-model", visual_proxy_model])
    if visual_proxy_top_k > 0:
        command.extend(["--visual-proxy-top-k", str(visual_proxy_top_k)])

    subprocess.run(command, check=True)
    records = json.loads(output_path.read_text(encoding="utf-8"))
    output_path.unlink(missing_ok=True)
    return records


def iter_scirgen_geo_qa() -> Iterator[dict[str, Any]]:
    arrow_path = ROOT / "data" / "raw" / "scirgen_geo" / "qa" / "hf_saved" / "train" / "data-00000-of-00001.arrow"
    with arrow_path.open("rb") as handle:
        reader = ipc.open_stream(handle)
        for batch in reader:
            for row in batch.to_pylist():
                context = row.get("context") or {}
                metadata = context.get("metadata") or {}
                theme_names = [item.get("nameEn") for item in context.get("themeList") or [] if item.get("nameEn")]
                keyword_names = [item.get("keywordEn") for item in context.get("placeKeywordList") or [] if item.get("keywordEn")]
                document_title = metadata.get("titleEn") or metadata.get("titleCn") or "ScIRGen-Geo context"
                document_text = _truncate_join(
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
                        question = item.get("QuestionEn") or item.get("QuestionCn") or ""
                        answer = item.get("AnswerEn") or item.get("AnswerCn") or ""
                        question = normalize_whitespace(question)
                        answer = normalize_whitespace(answer)
                        if not question and not answer:
                            continue
                        yield {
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


def iter_natural_questions() -> Iterator[dict[str, Any]]:
    base = ROOT / "data" / "raw" / "natural_questions" / "qa"
    parquet_files = sorted((base / "default").glob("*.parquet")) + sorted((base / "dev").glob("*.parquet"))
    for file_path in parquet_files:
        parquet = pq.ParquetFile(file_path)
        for batch in parquet.iter_batches(
            batch_size=64,
            columns=["id", "document", "question", "long_answer_candidates", "annotations"],
        ):
            for row in batch.to_pylist():
                question = ((row.get("question") or {}).get("text")) or ""
                answer = extract_nq_answer(row)
                doc = row.get("document") or {}
                title = doc.get("title") or ""
                snippet = extract_nq_document_snippet(row)
                yield {
                    "record_id": f"nq_{row.get('id')}",
                    "question": question,
                    "answer": answer,
                    "document_title": title,
                    "document_text": snippet,
                    "joint_text": normalize_whitespace(
                        f"Question: {question}\nAnswer: {answer}\nDocument title: {title}\nDocument snippet: {snippet}"
                    ),
                    "bucket_text": normalize_whitespace(f"{question} {title} {snippet[:500]}"),
                    "metadata": {
                        "source_file": file_path.name,
                    },
                }


def build_natural_questions_candidate_pool(target_size: int) -> list[dict[str, Any]]:
    base = ROOT / "data" / "raw" / "natural_questions" / "qa"
    parquet_files = sorted((base / "default").glob("*.parquet")) + sorted((base / "dev").glob("*.parquet"))
    file_row_counts = [pq.ParquetFile(path).metadata.num_rows for path in parquet_files]
    average_rows = max(1, int(statistics.mean(file_row_counts)))
    file_target = max(1, min(len(parquet_files), math.ceil(target_size / average_rows)))
    selected_file_indices = evenly_spaced_indices(len(parquet_files), file_target)
    selected_files = [parquet_files[index] for index in selected_file_indices]
    candidate_rows: list[dict[str, Any]] = []

    for file_path in selected_files:
        parquet = pq.ParquetFile(file_path)
        for batch in parquet.iter_batches(
            batch_size=64,
            columns=["id", "document", "question", "long_answer_candidates", "annotations"],
        ):
            for row in batch.to_pylist():
                question = ((row.get("question") or {}).get("text")) or ""
                answer = extract_nq_answer(row)
                doc = row.get("document") or {}
                title = doc.get("title") or ""
                snippet = extract_nq_document_snippet(row)
                candidate_rows.append(
                    {
                        "record_id": f"nq_{row.get('id')}",
                        "question": question,
                        "answer": answer,
                        "document_title": title,
                        "document_text": snippet,
                        "joint_text": normalize_whitespace(
                            f"Question: {question}\nAnswer: {answer}\nDocument title: {title}\nDocument snippet: {snippet}"
                        ),
                        "bucket_text": normalize_whitespace(f"{question} {title} {snippet[:500]}"),
                        "metadata": {
                            "source_file": file_path.name,
                        },
                    }
                )
    return candidate_rows


def choose_sample_target(total_count: int, artifact_name: str) -> int:
    if total_count <= 0:
        return 0
    if artifact_name in {"corpus", "passages", "statutes"}:
        if total_count <= 1200:
            return total_count
        if total_count <= 20000:
            return 1000
        return 1200
    if total_count <= 1200:
        return total_count
    if total_count <= 10000:
        return 1200
    if total_count <= 50000:
        return 1500
    return 1800


def choose_candidate_pool_target(total_count: int, sample_target: int, artifact_name: str) -> int | None:
    if total_count <= sample_target * 2:
        return None
    multiplier = 4
    if artifact_name in {"corpus", "passages", "statutes"}:
        multiplier = 3
    target = sample_target * multiplier
    return min(total_count, max(sample_target, target))


def build_text_only_experiments() -> dict[str, ExperimentConfig]:
    registry = DatasetRegistry()
    catalog = LocalDatasetCatalog(registry=registry)
    experiments: dict[str, ExperimentConfig] = {}

    for dataset in registry.list():
        if dataset.modalities != ["text"]:
            continue
        for artifact_name in dataset.artifacts:
            key = f"{dataset.slug}_{artifact_name}"
            if key in EXPERIMENTS:
                experiments[key] = EXPERIMENTS[key]
                continue

            audit = catalog.audit_artifact(dataset.slug, artifact_name)
            if audit.completeness not in {"raw", "standardized"}:
                continue
            if audit.access_mode in {"git_repo", "placeholder", "missing"}:
                continue

            try:
                total_count: int | None = catalog.open_unified(dataset.slug, artifact_name=artifact_name).count()
            except Exception:
                total_count = None

            if total_count is None:
                sample_target = 1000 if artifact_name in {"corpus", "passages", "statutes"} else 1200
                candidate_pool_target = 3000 if artifact_name in {"corpus", "passages", "statutes"} else 4800
                top_terms = 200
            else:
                sample_target = choose_sample_target(total_count, artifact_name)
                if sample_target <= 0:
                    continue
                candidate_pool_target = choose_candidate_pool_target(total_count, sample_target, artifact_name)
                top_terms = 240 if total_count > 40000 else 200
            bucket_terms = 60 if sample_target >= 1500 else 48

            record_builder = "generic_unified"
            if dataset.slug == "housing_qa" and artifact_name in {"questions", "questions_aux"}:
                record_builder = f"housing_{artifact_name}"
            elif dataset.slug == "scirgen_geo" and artifact_name == "qa":
                record_builder = "scirgen_geo_qa"

            experiments[key] = ExperimentConfig(
                name=key,
                sample_target=sample_target,
                top_terms=top_terms,
                bucket_terms=bucket_terms,
                embedding_batch_size=32,
                candidate_pool_target=candidate_pool_target,
                dataset_slug=dataset.slug,
                artifact_name=artifact_name,
                record_builder=record_builder,
            )

    return experiments


def build_records_for_experiment(config: ExperimentConfig) -> list[dict[str, Any]]:
    if config.record_builder == "housing_questions_aux":
        return list(iter_housing_questions_artifact("questions_aux"))
    if config.record_builder == "housing_questions":
        return list(iter_housing_questions_artifact("questions"))
    if config.record_builder == "docvqa_qa":
        return list(iter_docvqa_qa())
    if config.record_builder == "omnieval_qa":
        return list(iter_omnieval_qa())
    if config.record_builder == "natural_questions_qa":
        target = config.candidate_pool_target or 24000
        print(f"[step] {config.name}: building full-dataset candidate pool of about {target} records", flush=True)
        records = build_natural_questions_candidate_pool(target)
        print(f"[step] {config.name}: candidate pool size = {len(records)}", flush=True)
        return records
    if config.record_builder == "scirgen_geo_qa":
        return list(iter_scirgen_geo_qa())
    if config.dataset_slug and config.artifact_name:
        return build_generic_unified_records(
            dataset_slug=config.dataset_slug,
            artifact_name=config.artifact_name,
            candidate_pool_target=config.candidate_pool_target,
            export_reader=config.export_reader,
            enable_visual_proxy=config.enable_visual_proxy,
            visual_proxy_model=config.visual_proxy_model,
            visual_proxy_top_k=config.visual_proxy_top_k,
        )
    raise KeyError(f"Unknown record builder for experiment: {config.name}")


def top_terms_from_records(records: Iterable[dict[str, Any]], limit: int) -> list[str]:
    counter: Counter[str] = Counter()
    for record in records:
        counter.update(unique_tokens(record["bucket_text"]))
    return [term for term, _ in counter.most_common(limit)]


def dominant_bucket_term(text: str, top_terms: list[str]) -> str:
    token_set = set(tokenize(text))
    for term in top_terms:
        if term in token_set:
            return term
    return "__other__"


def bucket_label(record: dict[str, Any], top_terms: list[str]) -> str:
    dominant = dominant_bucket_term(record["bucket_text"], top_terms)
    return f"{dominant}|{length_bin(record['bucket_text'])}"


def bucket_counts(records: Iterable[dict[str, Any]], top_terms: list[str]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for record in records:
        counts[bucket_label(record, top_terms)] += 1
    return dict(counts)


def sample_by_bucket(records: Iterable[dict[str, Any]], top_terms: list[str], quotas: dict[str, int], counts: dict[str, int]) -> list[dict[str, Any]]:
    target_positions = {
        bucket: set(evenly_spaced_indices(count, quotas.get(bucket, 0)))
        for bucket, count in counts.items()
        if quotas.get(bucket, 0) > 0
    }
    seen: dict[str, int] = defaultdict(int)
    sampled: list[dict[str, Any]] = []
    for record in records:
        bucket = bucket_label(record, top_terms)
        position = seen[bucket]
        if position in target_positions.get(bucket, set()):
            sampled_record = dict(record)
            sampled_record["bucket"] = bucket
            sampled.append(sampled_record)
        seen[bucket] += 1
    return sampled


def cluster_embeddings(embeddings: np.ndarray) -> np.ndarray:
    reduced = PCA(n_components=min(50, embeddings.shape[1], max(8, embeddings.shape[0] - 1)), random_state=42).fit_transform(embeddings)
    nn = NearestNeighbors(n_neighbors=min(10, len(reduced)), metric="cosine")
    nn.fit(reduced)
    distances, _ = nn.kneighbors(reduced)
    k_dist = distances[:, -1]
    eps = float(np.clip(np.quantile(k_dist, 0.90), 0.10, 0.32))
    min_samples = max(6, min(12, len(reduced) // 150))
    labels = DBSCAN(metric="cosine", eps=eps, min_samples=min_samples).fit_predict(reduced)

    n_clusters = len({label for label in labels if label != -1})
    noise_ratio = float(np.mean(labels == -1))
    if n_clusters < 3 or n_clusters > 30 or noise_ratio > 0.45:
        fallback_clusters = max(6, min(18, int(round(math.sqrt(len(reduced)) / 2))))
        labels = AgglomerativeClustering(
            n_clusters=fallback_clusters,
            metric="cosine",
            linkage="average",
        ).fit_predict(reduced)
    return labels


def representative_indices(embeddings: np.ndarray, labels: np.ndarray, cluster_id: int, top_k: int = 5) -> list[int]:
    cluster_positions = np.where(labels == cluster_id)[0]
    cluster_vectors = embeddings[cluster_positions]
    centroid = np.mean(cluster_vectors, axis=0)
    centroid /= np.linalg.norm(centroid) + 1e-12
    sims = cluster_vectors @ centroid
    order = np.argsort(-sims)
    return [int(cluster_positions[idx]) for idx in order[:top_k]]


def color_palette(n: int) -> list[str]:
    base = [
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
        "#8c564b",
        "#e377c2",
        "#7f7f7f",
        "#bcbd22",
        "#17becf",
    ]
    if n <= len(base):
        return base[:n]
    return [base[i % len(base)] for i in range(n)]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_experiment(
    config: ExperimentConfig,
    records: list[dict[str, Any]],
    model: SentenceTransformer,
    model_path: str,
    device_name: str,
    input_build_seconds: float,
    output_dir: Path,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    experiment_start = time.perf_counter()
    timing_seconds: dict[str, float] = {"input_build": round(input_build_seconds, 3)}

    print(f"[step] {config.name}: counting top lexical terms", flush=True)
    step_start = time.perf_counter()
    top_terms = top_terms_from_records(records, config.top_terms)
    timing_seconds["top_terms"] = round(time.perf_counter() - step_start, 3)

    print(f"[step] {config.name}: counting lexical buckets", flush=True)
    step_start = time.perf_counter()
    counts = bucket_counts(records, top_terms[: config.bucket_terms])
    quotas = allocate_uniform_quotas(counts, config.sample_target)
    timing_seconds["bucket_counting"] = round(time.perf_counter() - step_start, 3)

    print(f"[step] {config.name}: sampling evenly from {len(counts)} buckets", flush=True)
    step_start = time.perf_counter()
    sampled = sample_by_bucket(records, top_terms[: config.bucket_terms], quotas, counts)
    timing_seconds["sampling"] = round(time.perf_counter() - step_start, 3)

    sampled_path = output_dir / "sampled_records.jsonl"
    step_start = time.perf_counter()
    write_jsonl(sampled_path, sampled)
    timing_seconds["write_sampled_records"] = round(time.perf_counter() - step_start, 3)

    print(f"[step] {config.name}: embedding {len(sampled)} sampled records", flush=True)
    joint_texts = [record["joint_text"] for record in sampled]
    step_start = time.perf_counter()
    embeddings = model.encode(
        joint_texts,
        batch_size=config.embedding_batch_size,
        normalize_embeddings=True,
        show_progress_bar=True,
        convert_to_numpy=True,
    )
    timing_seconds["embedding"] = round(time.perf_counter() - step_start, 3)

    print(f"[step] {config.name}: clustering", flush=True)
    step_start = time.perf_counter()
    labels = cluster_embeddings(embeddings)
    pca_50 = PCA(n_components=min(50, embeddings.shape[1], max(8, len(embeddings) - 1)), random_state=42).fit_transform(embeddings)
    perplexity = max(10, min(40, len(sampled) // 30))
    tsne = TSNE(n_components=2, perplexity=perplexity, init="pca", learning_rate="auto", random_state=42)
    points = tsne.fit_transform(pca_50)
    timing_seconds["clustering_and_projection"] = round(time.perf_counter() - step_start, 3)

    unique_clusters = sorted(set(int(label) for label in labels))
    cluster_rows: list[dict[str, Any]] = []
    cluster_sections: list[str] = []

    for cluster_id in unique_clusters:
        cluster_records = [sampled[idx] for idx, label in enumerate(labels) if int(label) == cluster_id]
        reps = representative_indices(embeddings, labels, cluster_id, top_k=5)
        keywords = cluster_keywords(cluster_records)
        cluster_rows.append(
            {
                "cluster_id": int(cluster_id),
                "size": len(cluster_records),
                "keywords": [{"term": term, "count": count} for term, count in keywords],
                "representative_indices": reps,
            }
        )

        cluster_sections.append(f"## Cluster {cluster_id}\n")
        cluster_sections.append(f"- Size: `{len(cluster_records)}`\n")
        cluster_sections.append(
            "- Keywords: " + ", ".join(f"`{term}`({count})" for term, count in keywords[:10]) + "\n"
        )
        cluster_sections.append("\n### Representative QA + Document\n")
        for rank, idx in enumerate(reps, start=1):
            record = sampled[idx]
            cluster_sections.append(f"#### Example {rank}\n")
            cluster_sections.append(f"- Record ID: `{record['record_id']}`\n")
            cluster_sections.append(f"- Bucket: `{record['bucket']}`\n")
            cluster_sections.append(f"- Question: {record['question']}\n")
            if record.get("answer"):
                cluster_sections.append(f"- Answer: {truncate_text(str(record['answer']), 260)}\n")
            if record.get("document_title"):
                cluster_sections.append(f"- Document title: {record['document_title']}\n")
            cluster_sections.append(f"- Document snippet: {truncate_text(record['document_text'], 420)}\n")
            cluster_sections.append("\n")

    scatter_path = output_dir / "cluster_scatter.svg"
    step_start = time.perf_counter()
    scatter_path.write_text(svg_scatter(points, labels, f"{config.name} cluster map"), encoding="utf-8")
    timing_seconds["write_scatter"] = round(time.perf_counter() - step_start, 3)
    timing_seconds["total"] = round(time.perf_counter() - experiment_start, 3)

    summary = {
        "experiment": config.name,
        "model_path": model_path,
        "device": device_name,
        "keyword_counting_mode": "per_record_binary_presence",
        "input_record_count": len(records),
        "sample_target": config.sample_target,
        "sampled_count": len(sampled),
        "bucket_count": len(counts),
        "top_bucket_counts": Counter(counts).most_common(20),
        "top_terms": top_terms[:40],
        "clusters": cluster_rows,
        "scatter_svg": str(scatter_path),
        "timing_seconds": timing_seconds,
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    report_lines = [
        f"# {config.name} Boundary Experiment",
        "",
        f"- Model: `{model_path}`",
        f"- Device: `{device_name}`",
        "- Keyword counting mode: `per_record_binary_presence`",
        f"- Input records: `{len(records)}`",
        f"- Sampled records: `{len(sampled)}`",
        f"- Lexical buckets: `{len(counts)}`",
        f"- Scatter plot: `{scatter_path.name}`",
        f"- Timing (seconds): `{json.dumps(timing_seconds, ensure_ascii=False)}`",
        "",
        "## Sampling",
        "",
        "- Top lexical terms for bucketing: " + ", ".join(f"`{term}`" for term in top_terms[:20]),
        "",
        "## Cluster Summary",
        "",
        *(cluster_sections),
    ]
    (output_dir / "report.md").write_text("\n".join(report_lines), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    experiment_map = dict(EXPERIMENTS)
    text_only_experiments: dict[str, ExperimentConfig] = {}
    if args.auto_text_only:
        text_only_experiments = build_text_only_experiments()
        experiment_map.update(text_only_experiments)

    if args.experiments:
        selected_experiments = args.experiments
    elif args.auto_text_only:
        selected_experiments = sorted(text_only_experiments)
    else:
        selected_experiments = list(EXPERIMENTS)

    unknown = [key for key in selected_experiments if key not in experiment_map]
    if unknown:
        known = ", ".join(sorted(experiment_map))
        raise KeyError(f"Unknown experiment(s): {', '.join(unknown)}. Known experiments: {known}")

    if not Path(args.model_path).exists():
        raise FileNotFoundError(f"Model path does not exist: {args.model_path}")

    if args.device == "auto":
        device_name = "cuda" if torch.cuda.is_available() else "cpu"
    elif args.device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA was requested via --device cuda but is not available in this runtime.")
        device_name = "cuda"
    else:
        device_name = "cpu"

    if device_name == "cuda":
        print(f"[load] embedding model from {args.model_path} on GPU", flush=True)
    else:
        print(f"[load] embedding model from {args.model_path} on CPU", flush=True)
    model = SentenceTransformer(args.model_path, device=device_name)

    for experiment_key in selected_experiments:
        config = experiment_map[experiment_key]
        build_start = time.perf_counter()
        records = build_records_for_experiment(config)
        input_build_seconds = time.perf_counter() - build_start
        run_experiment(
            config=config,
            records=records,
            model=model,
            model_path=args.model_path,
            device_name=device_name,
            input_build_seconds=input_build_seconds,
            output_dir=output_root / experiment_key,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
