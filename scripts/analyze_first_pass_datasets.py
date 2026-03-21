#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import math
import pickletools
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data import LocalDatasetCatalog
from mmrag.data.registry import DatasetRegistry


PREFERRED_SPLITS = ("validation", "dev", "test", "train", "corpus", "data")
DEFAULT_OUTPUT_DIR = ROOT / "outputs" / "first_pass_analysis"
DEFAULT_SAMPLE_RECORDS = 3
DEFAULT_THEME_SAMPLE_SIZE = 160
DEFAULT_TOP_K = 15
MAX_STRING_CHARS = 320
MAX_LIST_ITEMS = 8
MAX_DICT_ITEMS = 12
STOPWORDS_DIR = ROOT / "resources" / "stopwords"
CATEGORICAL_FIELD_EXCLUDES = {
    "id",
    "uid",
    "source_file",
    "url",
    "path",
    "version_id",
}

DEFAULT_EN_STOPWORDS = {
    "a",
    "about",
    "after",
    "all",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "below",
    "between",
    "both",
    "but",
    "by",
    "can",
    "could",
    "did",
    "do",
    "does",
    "for",
    "from",
    "had",
    "has",
    "have",
    "how",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "may",
    "more",
    "most",
    "no",
    "not",
    "of",
    "on",
    "or",
    "other",
    "our",
    "over",
    "please",
    "should",
    "since",
    "so",
    "some",
    "such",
    "than",
    "that",
    "the",
    "their",
    "them",
    "there",
    "these",
    "they",
    "this",
    "those",
    "through",
    "to",
    "under",
    "up",
    "use",
    "using",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "will",
    "with",
    "would",
    "yes",
    "no",
}

DEFAULT_ZH_STOPWORDS = {
    "一个",
    "一些",
    "上",
    "下",
    "与",
    "为",
    "了",
    "以及",
    "但是",
    "你",
    "什么",
    "从",
    "他们",
    "他",
    "你们",
    "使",
    "例如",
    "其中",
    "其",
    "内容",
    "关于",
    "到",
    "和",
    "在",
    "如何",
    "如果",
    "对",
    "将",
    "是",
    "有",
    "没有",
    "某",
    "根据",
    "该",
    "请",
    "这些",
    "这",
    "那",
    "问题",
}

TEXT_PATH_EXCLUDES = (
    "annotation",
    "id",
    "url",
    "path",
    "mime",
    "date",
    "bytes",
    "citation",
    "long_answer",
    "token",
    "start_byte",
    "end_byte",
    "is_html",
    "html",
    "sparql",
    "template",
    "version_id",
    "when_scraped",
    "source_file",
)

TEXT_PATH_PRIORITIES = {
    "question": 10,
    "query": 10,
    "claim": 10,
    "text": 9,
    "answer": 8,
    "explanation": 8,
    "abstract": 8,
    "title": 7,
    "prompt": 5,
    "label": 4,
    "caption": 4,
}

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_/-]{1,}|[\u4e00-\u9fff]{2,}")


def load_stopwords(file_path: Path, fallback: set[str]) -> set[str]:
    words = set(fallback)
    if not file_path.exists():
        return words
    for raw_line in file_path.read_text(encoding="utf-8", errors="replace").splitlines():
        token = raw_line.strip().lower()
        if not token or token.startswith("#"):
            continue
        words.add(token)
    return words


EN_STOPWORDS = load_stopwords(STOPWORDS_DIR / "en.txt", DEFAULT_EN_STOPWORDS)
ZH_STOPWORDS = load_stopwords(STOPWORDS_DIR / "zh.txt", DEFAULT_ZH_STOPWORDS)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate first-pass dataset observation reports for locally available datasets."
    )
    parser.add_argument("datasets", nargs="*", help="Optional dataset slugs to analyze")
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for analysis outputs",
    )
    parser.add_argument(
        "--sample-records",
        type=int,
        default=DEFAULT_SAMPLE_RECORDS,
        help="Number of sample records to keep in each report",
    )
    parser.add_argument(
        "--theme-sample-size",
        type=int,
        default=DEFAULT_THEME_SAMPLE_SIZE,
        help="Number of sampled rows used for keyword/theme observation",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=DEFAULT_TOP_K,
        help="Number of top terms and metadata values to keep",
    )
    return parser


def choose_split(split_names: Iterable[str]) -> str | None:
    names = list(split_names)
    if not names:
        return None
    for candidate in PREFERRED_SPLITS:
        if candidate in names:
            return candidate
    return names[0]


def json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def scrub_value(value: Any) -> Any:
    if isinstance(value, bytes):
        return f"<bytes:{len(value)}>"
    if isinstance(value, str):
        return value if len(value) <= MAX_STRING_CHARS else value[:MAX_STRING_CHARS] + "..."
    if isinstance(value, list):
        items = [scrub_value(item) for item in value[:MAX_LIST_ITEMS]]
        if len(value) > MAX_LIST_ITEMS:
            items.append(f"... ({len(value) - MAX_LIST_ITEMS} more item(s))")
        return items
    if isinstance(value, dict):
        if set(value.keys()) <= {"bytes", "path"}:
            payload = value.get("bytes")
            if isinstance(payload, (bytes, bytearray)):
                payload = f"<bytes:{len(payload)}>"
            elif payload is not None:
                payload = "<bytes>"
            return {"bytes": payload, "path": value.get("path")}
        output: dict[str, Any] = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= MAX_DICT_ITEMS:
                output["..."] = f"{len(value) - MAX_DICT_ITEMS} more field(s)"
                break
            output[str(key)] = scrub_value(item)
        return output
    return value


def evenly_spaced_indices(length: int, limit: int) -> list[int]:
    if length <= 0 or limit <= 0:
        return []
    if length <= limit:
        return list(range(length))
    if limit == 1:
        return [0]
    step = (length - 1) / (limit - 1)
    indices = {int(round(step * index)) for index in range(limit)}
    return sorted(indices)


def flatten_string_leaves(value: Any, prefix: str = "") -> list[tuple[str, str]]:
    leaves: list[tuple[str, str]] = []
    if isinstance(value, str):
        text = value.strip()
        if text:
            leaves.append((prefix, text))
        return leaves
    if isinstance(value, list):
        if value and all(isinstance(item, str) for item in value):
            joined = " ".join(item.strip() for item in value if item and item.strip())
            if joined:
                leaves.append((prefix, joined))
            return leaves
        for index, item in enumerate(value[:3]):
            child_prefix = f"{prefix}[{index}]" if prefix else f"[{index}]"
            leaves.extend(flatten_string_leaves(item, child_prefix))
        return leaves
    if isinstance(value, dict):
        for key, item in value.items():
            child_prefix = f"{prefix}.{key}" if prefix else str(key)
            leaves.extend(flatten_string_leaves(item, child_prefix))
        return leaves
    return leaves


def text_path_score(path: str, text: str) -> int:
    lowered = path.lower()
    if any(token in lowered for token in TEXT_PATH_EXCLUDES):
        return -100
    score = 0
    for key, weight in TEXT_PATH_PRIORITIES.items():
        if key in lowered:
            score += weight
    if "." not in path:
        score += 2
    length = len(text.strip())
    if length >= 24:
        score += 2
    if length >= 80:
        score += 1
    return score


def detect_text_paths(sample_records: list[dict[str, Any]], limit: int = 4) -> list[str]:
    scores: Counter[str] = Counter()
    for record in sample_records:
        for path, text in flatten_string_leaves(record):
            score = text_path_score(path, text)
            if score > 0:
                scores[path] += score
    return [path for path, _ in scores.most_common(limit)]


def extract_path_text(record: Any, path: str) -> str:
    current = record
    if not path:
        return ""
    for part in path.split("."):
        if "[" in part:
            base, _, tail = part.partition("[")
            if base:
                if not isinstance(current, dict) or base not in current:
                    return ""
                current = current[base]
            if not isinstance(current, list):
                return ""
            index = int(tail.rstrip("]"))
            if index >= len(current):
                return ""
            current = current[index]
            continue
        if not isinstance(current, dict) or part not in current:
            return ""
        current = current[part]
    if isinstance(current, str):
        return current
    if isinstance(current, list) and current and all(isinstance(item, str) for item in current):
        return " ".join(current)
    return ""


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(text.lower()):
        token = raw.strip()
        if len(token) <= 1:
            continue
        if token in EN_STOPWORDS or token in ZH_STOPWORDS:
            continue
        if token.isdigit():
            continue
        tokens.append(token)
    return tokens


def top_pairs(counter: Counter[str], top_k: int) -> list[dict[str, Any]]:
    return [{"value": value, "count": count} for value, count in counter.most_common(top_k)]


def term_summary(texts: list[str], top_k: int) -> dict[str, Any]:
    term_counter: Counter[str] = Counter()
    bigram_counter: Counter[str] = Counter()
    lengths: list[int] = []

    for text in texts:
        if not text:
            continue
        text = text.strip()
        if not text:
            continue
        lengths.append(len(text))
        tokens = tokenize(text)
        term_counter.update(tokens)
        bigram_counter.update(
            f"{tokens[index]} {tokens[index + 1]}"
            for index in range(max(0, len(tokens) - 1))
        )

    return {
        "sample_text_count": len(lengths),
        "text_length_stats": summarize_numeric(lengths),
        "top_terms": top_pairs(term_counter, top_k),
        "top_bigrams": top_pairs(bigram_counter, min(top_k, 10)),
    }


def summarize_numeric(values: list[int]) -> dict[str, Any]:
    if not values:
        return {}
    values = sorted(values)
    def percentile(ratio: float) -> int:
        index = int(round((len(values) - 1) * ratio))
        return values[index]
    return {
        "count": len(values),
        "min": values[0],
        "p25": percentile(0.25),
        "median": percentile(0.5),
        "p75": percentile(0.75),
        "max": values[-1],
        "mean": round(sum(values) / len(values), 2),
    }


def summarize_categorical(records: list[dict[str, Any]], top_k: int) -> dict[str, list[dict[str, Any]]]:
    field_counters: dict[str, Counter[str]] = {}
    for record in records:
        for key, value in record.items():
            if key in CATEGORICAL_FIELD_EXCLUDES:
                continue
            if isinstance(value, (str, int, float, bool)):
                normalized = str(value)
                if len(normalized) > 80:
                    continue
                field_counters.setdefault(key, Counter())[normalized] += 1
    summary: dict[str, list[dict[str, Any]]] = {}
    for key, counter in field_counters.items():
        if len(counter) <= 1:
            continue
        if len(counter) > 20:
            continue
        summary[key] = top_pairs(counter, top_k)
    return summary


def feature_type_map(dataset: Any) -> dict[str, str]:
    features = getattr(dataset, "features", None)
    if not features:
        return {}
    return {column: str(feature) for column, feature in features.items()}


def take_records(dataset: Any, limit: int, evenly_spaced: bool = False) -> list[dict[str, Any]]:
    length = len(dataset)
    indices = evenly_spaced_indices(length, limit) if evenly_spaced else list(range(min(length, limit)))
    return [dataset[index] for index in indices]


def choose_texts(records: list[dict[str, Any]], text_paths: list[str]) -> list[str]:
    texts: list[str] = []
    for record in records:
        for path in text_paths:
            text = extract_path_text(record, path)
            if text:
                texts.append(text[:2000])
    return texts


def structured_artifact_analysis(
    catalog: LocalDatasetCatalog,
    dataset_slug: str,
    artifact_name: str,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    handle = catalog.open(dataset_slug, artifact_name)
    loaded = handle.load_structured()

    split_datasets: dict[str, Any]
    if hasattr(loaded, "items"):
        split_datasets = dict(loaded.items())
    else:
        split_datasets = {"data": loaded}

    split_summary: dict[str, Any] = {}
    all_theme_rows: list[dict[str, Any]] = []
    primary_split = choose_split(split_datasets)
    primary_samples: list[dict[str, Any]] = []

    for split_name, dataset in split_datasets.items():
        sample_rows = take_records(dataset, sample_records, evenly_spaced=False)
        theme_rows = take_records(dataset, min(theme_sample_size, sample_records * 8), evenly_spaced=True)
        all_theme_rows.extend(theme_rows)
        split_summary[split_name] = {
            "row_count": len(dataset),
            "columns": list(getattr(dataset, "column_names", [])),
            "feature_types": feature_type_map(dataset),
        }
        if split_name == primary_split:
            primary_samples = sample_rows

    if not primary_samples and split_datasets:
        first_split = next(iter(split_datasets))
        primary_samples = take_records(split_datasets[first_split], sample_records, evenly_spaced=False)

    text_paths = detect_text_paths(primary_samples or all_theme_rows)
    theme_texts = choose_texts(all_theme_rows[:theme_sample_size], text_paths)
    categorical = summarize_categorical(all_theme_rows[:theme_sample_size], top_k)

    return {
        "analysis_mode": "structured",
        "primary_split": primary_split,
        "split_summary": split_summary,
        "selected_text_fields": text_paths,
        "theme_summary": {
            **term_summary(theme_texts, top_k),
            "top_categorical_fields": categorical,
        },
        "samples": [scrub_value(record) for record in primary_samples],
        "notes": [],
    }


def read_csv_head(
    file_path: Path,
    delimiter: str,
    sample_records: int,
    theme_sample_size: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    samples: list[dict[str, Any]] = []
    theme_rows: list[dict[str, Any]] = []
    headers: list[str] = []
    with file_path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        headers = list(reader.fieldnames or [])
        for index, row in enumerate(reader):
            cleaned = {key: value for key, value in row.items()}
            if index < sample_records:
                samples.append(cleaned)
            if index < theme_sample_size:
                theme_rows.append(cleaned)
            if index + 1 >= theme_sample_size:
                break
    return samples, theme_rows, headers


def analyze_list_rows(
    split_rows: dict[str, list[dict[str, Any]]],
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
    notes: list[str] | None = None,
    row_counts: dict[str, int] | None = None,
) -> dict[str, Any]:
    primary_split = choose_split(split_rows)
    primary_split = primary_split or (next(iter(split_rows)) if split_rows else None)
    primary_rows = split_rows.get(primary_split, []) if primary_split else []

    theme_rows: list[dict[str, Any]] = []
    split_summary: dict[str, Any] = {}
    for split_name, rows in split_rows.items():
        split_summary[split_name] = {
            "row_count": (row_counts or {}).get(split_name, len(rows)),
            "columns": list(rows[0].keys()) if rows else [],
        }
        theme_rows.extend(rows[: max(1, math.ceil(theme_sample_size / max(1, len(split_rows))))])

    detected = detect_text_paths(primary_rows[:sample_records] or theme_rows[:theme_sample_size])
    theme_texts = choose_texts(theme_rows[:theme_sample_size], detected)
    return {
        "analysis_mode": "local_rows",
        "primary_split": primary_split,
        "split_summary": split_summary,
        "selected_text_fields": detected,
        "theme_summary": {
            **term_summary(theme_texts, top_k),
            "top_categorical_fields": summarize_categorical(theme_rows[:theme_sample_size], top_k),
        },
        "samples": [scrub_value(row) for row in primary_rows[:sample_records]],
        "notes": notes or [],
    }


def analyze_housing_questions(
    artifact_dir: Path,
    artifact_name: str,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    zip_name = f"{artifact_name}.json.zip"
    zip_path = artifact_dir / "data" / zip_name
    with zipfile.ZipFile(zip_path) as archive:
        inner_name = archive.namelist()[0]
        with archive.open(inner_name) as handle:
            rows = json.load(handle)
    notes = [f"Loaded from archived JSON payload `{zip_name}`."]
    return analyze_list_rows(
        {"data": rows},
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
        top_k=top_k,
        notes=notes,
    )


def analyze_housing_statutes(
    artifact_dir: Path,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    file_path = artifact_dir / "data" / "statutes.tsv"
    samples, theme_rows, headers = read_csv_head(
        file_path,
        delimiter="\t",
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
    )
    return {
        "analysis_mode": "tsv_head",
        "primary_split": "corpus",
        "split_summary": {
            "corpus": {
                "row_count": None,
                "columns": headers,
                "row_count_note": "Not counted in this first-pass run; report uses head sampling for a large TSV corpus.",
            }
        },
        "selected_text_fields": detect_text_paths(theme_rows or samples),
        "theme_summary": {
            **term_summary(choose_texts(theme_rows, detect_text_paths(theme_rows or samples)), top_k),
            "top_categorical_fields": summarize_categorical(theme_rows, top_k),
        },
        "samples": [scrub_value(row) for row in samples],
        "notes": ["Sampled the first rows from `statutes.tsv` because this artifact is a very large raw TSV corpus."],
    }


def analyze_barexam(
    artifact_dir: Path,
    artifact_name: str,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    subdir = artifact_dir / "data" / artifact_name
    delimiter = "," if artifact_name == "qa" else "\t"
    split_rows: dict[str, list[dict[str, Any]]] = {}
    for file_path in sorted(subdir.glob("*")):
        if file_path.suffix.lower() not in {".csv", ".tsv"}:
            continue
        split_name = file_path.stem
        samples, theme_rows, _ = read_csv_head(
            file_path,
            delimiter=delimiter,
            sample_records=sample_records,
            theme_sample_size=theme_sample_size,
        )
        split_rows[split_name] = theme_rows
        if split_name == choose_split(split_rows) and len(samples) > len(split_rows.get(split_name, [])):
            split_rows[split_name] = samples
    analysis = analyze_list_rows(
        split_rows,
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
        top_k=top_k,
        notes=[f"Sampled from raw `{artifact_name}` files under `{subdir.relative_to(ROOT)}`."],
    )
    return analysis


def analyze_lc_quad(
    artifact_dir: Path,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    zip_path = artifact_dir / "data.zip"
    split_rows: dict[str, list[dict[str, Any]]] = {}
    row_counts: dict[str, int] = {}
    with zipfile.ZipFile(zip_path) as archive:
        for name in archive.namelist():
            if not name.endswith(".json"):
                continue
            split_name = Path(name).stem
            with archive.open(name) as handle:
                rows = json.load(handle)
            row_counts[split_name] = len(rows)
            split_rows[split_name] = rows[:theme_sample_size]
    return analyze_list_rows(
        split_rows,
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
        top_k=top_k,
        notes=["Loaded from archived `data.zip` and sampled JSON splits directly."],
        row_counts=row_counts,
    )


def analyze_finragbench(
    artifact_dir: Path,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    split_rows: dict[str, list[dict[str, Any]]] = {}
    row_counts: dict[str, int] = {}
    bundle_summary = {
        "query_files": [],
        "qrels_files": [],
        "corpus_dirs": [],
        "archive_files": [],
    }

    for query_path in sorted((artifact_dir / "queries").glob("*.json")):
        rows = json.loads(query_path.read_text(encoding="utf-8"))
        split_name = query_path.stem
        split_rows[split_name] = rows[:theme_sample_size]
        row_counts[split_name] = len(rows)
        bundle_summary["query_files"].append(str(query_path.relative_to(artifact_dir)))

    for qrels_path in sorted((artifact_dir / "qrels").glob("*.tsv")):
        bundle_summary["qrels_files"].append(str(qrels_path.relative_to(artifact_dir)))
    for corpus_dir in sorted((artifact_dir / "corpus").glob("*")):
        if corpus_dir.is_dir():
            bundle_summary["corpus_dirs"].append(str(corpus_dir.relative_to(artifact_dir)))
    for archive_path in sorted(artifact_dir.rglob("*.zip")) + sorted(artifact_dir.rglob("*.tar.gz")):
        bundle_summary["archive_files"].append(str(archive_path.relative_to(artifact_dir)))

    analysis = analyze_list_rows(
        split_rows,
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
        top_k=top_k,
        notes=["Theme observation is based on query JSON files; the artifact also includes qrels, corpus shards, and PDF archives."],
        row_counts=row_counts,
    )
    analysis["bundle_summary"] = bundle_summary
    return analysis


def analyze_spiqa(
    artifact_dir: Path,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    split_rows: dict[str, list[dict[str, Any]]] = {}
    row_counts: dict[str, int] = {}
    for json_path in sorted(artifact_dir.rglob("SPIQA_*.json")):
        split_name = json_path.stem.replace("SPIQA_", "")
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        flattened: list[dict[str, Any]] = []
        qa_count = 0
        for paper_id, paper_payload in payload.items():
            qa_items = paper_payload.get("qa", []) if isinstance(paper_payload, dict) else []
            qa_count += len(qa_items)
            for item in qa_items[: max(1, sample_records if len(flattened) < sample_records else 1)]:
                row = {"paper_id": paper_id}
                if isinstance(item, dict):
                    row.update(item)
                flattened.append(row)
            if len(flattened) >= theme_sample_size:
                break
        split_rows[split_name] = flattened[:theme_sample_size]
        row_counts[split_name] = qa_count

    analysis = analyze_list_rows(
        split_rows,
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
        top_k=top_k,
        notes=["Flattened nested SPIQA paper -> qa structure into QA-level samples for first-pass observation."],
        row_counts=row_counts,
    )
    return analysis


def iter_omnieval_json_rows(file_path: Path) -> Iterable[dict[str, Any]]:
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


def analyze_omnieval_qa(
    artifact_dir: Path,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    split_rows: dict[str, list[dict[str, Any]]] = {}
    row_counts: dict[str, int] = {}

    for file_path in sorted(artifact_dir.rglob("*.jsonl")):
        split_name = file_path.relative_to(artifact_dir).parts[0]
        rows = split_rows.setdefault(split_name, [])
        count = row_counts.setdefault(split_name, 0)
        for item in iter_omnieval_json_rows(file_path):
            count += 1
            if len(rows) < theme_sample_size:
                rows.append(
                    {
                        "question": item.get("question"),
                        "answer": item.get("answer"),
                        "relevant_passage": item.get("relevant_passage"),
                        "topic_name": item.get("topic_name"),
                        "task_name": item.get("task_name"),
                        "source_file": str(file_path.relative_to(artifact_dir)),
                    }
                )
        row_counts[split_name] = count

    return analyze_list_rows(
        split_rows,
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
        top_k=top_k,
        notes=["Parsed OmniEval QA `.jsonl` files directly because the local payload mixes line-delimited objects and conversation arrays."],
        row_counts=row_counts,
    )


def extract_pickle_text_fields(file_path: Path) -> dict[str, str]:
    with file_path.open("rb") as handle:
        payload = handle.read()

    strings: list[str] = []
    for opcode, arg, _ in pickletools.genops(payload):
        if opcode.name in {"SHORT_BINUNICODE", "BINUNICODE", "UNICODE"}:
            strings.append(str(arg))

    wanted_keys = {"file_name", "Title", "text", "creation_date", "last_modified_date"}
    extracted: dict[str, str] = {}
    for index, token in enumerate(strings[:-1]):
        if token in wanted_keys and token not in extracted:
            extracted[token] = strings[index + 1]
    return extracted


def analyze_omnieval_corpus(
    artifact_dir: Path,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    pkl_files = sorted(artifact_dir.rglob("*.pkl"))
    rows: list[dict[str, Any]] = []
    for file_path in pkl_files[:theme_sample_size]:
        extracted = extract_pickle_text_fields(file_path)
        rows.append(
            {
                "file_name": extracted.get("file_name", file_path.name),
                "title": extracted.get("Title"),
                "text": extracted.get("text"),
                "creation_date": extracted.get("creation_date"),
                "last_modified_date": extracted.get("last_modified_date"),
                "source_file": str(file_path.relative_to(artifact_dir)),
            }
        )

    analysis = analyze_list_rows(
        {"data": rows},
        sample_records=sample_records,
        theme_sample_size=theme_sample_size,
        top_k=top_k,
        notes=["Read OmniEval corpus pickle files via `pickletools` string extraction to avoid importing upstream `llama_index` classes."],
        row_counts={"data": len(pkl_files)},
    )
    analysis["bundle_summary"] = {
        "pkl_file_count": len(pkl_files),
        "sampled_pkl_files": [str(path.relative_to(artifact_dir)) for path in pkl_files[: min(10, len(pkl_files))]],
    }
    return analysis


def analyze_special_artifact(
    audit: Any,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any] | None:
    artifact_dir = Path(audit.path)
    if audit.dataset == "housing_qa" and audit.artifact in {"questions", "questions_aux"}:
        return analyze_housing_questions(artifact_dir, audit.artifact, sample_records, theme_sample_size, top_k)
    if audit.dataset == "housing_qa" and audit.artifact == "statutes":
        return analyze_housing_statutes(artifact_dir, sample_records, theme_sample_size, top_k)
    if audit.dataset == "barexam_qa" and audit.artifact in {"qa", "passages"}:
        return analyze_barexam(artifact_dir, audit.artifact, sample_records, theme_sample_size, top_k)
    if audit.dataset == "lc_quad_2" and audit.artifact == "qa":
        return analyze_lc_quad(artifact_dir, sample_records, theme_sample_size, top_k)
    if audit.dataset == "finragbench_v" and audit.artifact == "dataset_repo":
        return analyze_finragbench(artifact_dir, sample_records, theme_sample_size, top_k)
    if audit.dataset == "omnieval" and audit.artifact == "qa":
        return analyze_omnieval_qa(artifact_dir, sample_records, theme_sample_size, top_k)
    if audit.dataset == "omnieval" and audit.artifact == "corpus":
        return analyze_omnieval_corpus(artifact_dir, sample_records, theme_sample_size, top_k)
    if audit.dataset == "spiqa" and audit.artifact == "dataset_repo":
        return analyze_spiqa(artifact_dir, sample_records, theme_sample_size, top_k)
    return None


def artifact_targets(registry: DatasetRegistry, catalog: LocalDatasetCatalog, datasets: list[str]) -> list[Any]:
    dataset_slugs = datasets or [dataset.slug for dataset in registry.list()]
    reports: list[Any] = []
    for dataset_slug in dataset_slugs:
        for audit in catalog.audit_dataset(dataset_slug):
            if audit.status != "ready":
                continue
            if audit.completeness not in {"standardized", "raw"}:
                continue
            reports.append(audit)
    return reports


def build_report(
    registry: DatasetRegistry,
    catalog: LocalDatasetCatalog,
    audit: Any,
    sample_records: int,
    theme_sample_size: int,
    top_k: int,
) -> dict[str, Any]:
    dataset_spec = registry.get(audit.dataset)
    artifact_spec = dataset_spec.artifacts[audit.artifact]

    analysis = analyze_special_artifact(audit, sample_records, theme_sample_size, top_k)
    if analysis is None:
        analysis = structured_artifact_analysis(
            catalog,
            audit.dataset,
            audit.artifact,
            sample_records,
            theme_sample_size,
            top_k,
        )

    return {
        "dataset": {
            "slug": dataset_spec.slug,
            "display_name": dataset_spec.display_name,
            "group": dataset_spec.group,
            "domain": dataset_spec.domain,
            "modalities": dataset_spec.modalities,
            "summary": dataset_spec.summary,
            "notes": dataset_spec.notes,
        },
        "artifact": {
            "name": artifact_spec.name,
            "description": artifact_spec.description,
            "loader": artifact_spec.loader,
            "primary": artifact_spec.primary,
            "source": {
                "kind": artifact_spec.source.kind,
                "repo_id": artifact_spec.source.repo_id,
                "config_name": artifact_spec.source.config_name,
                "notes": artifact_spec.source.notes,
            },
        },
        "audit": audit.to_dict(),
        "analysis": analysis,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def report_markdown(report: dict[str, Any]) -> str:
    dataset = report["dataset"]
    artifact = report["artifact"]
    audit = report["audit"]
    analysis = report["analysis"]
    theme = analysis.get("theme_summary", {})

    lines = [
        f"# {dataset['display_name']} / {artifact['name']}",
        "",
        "## Overview",
        "",
        f"- Dataset slug: `{dataset['slug']}`",
        f"- Artifact: `{artifact['name']}`",
        f"- Group/domain: `{dataset['group']}` / `{dataset['domain']}`",
        f"- Modalities: `{', '.join(dataset['modalities'])}`",
        f"- Completeness: `{audit['completeness']}`",
        f"- Access/load mode: `{audit['access_mode']}` / `{audit['load_mode']}`",
        f"- Local size: `{audit['size_human']}`",
        f"- Analysis mode: `{analysis.get('analysis_mode')}`",
    ]

    if dataset.get("summary"):
        lines.extend(["", "## Registry Summary", "", dataset["summary"]])
    if dataset.get("notes"):
        lines.extend(["", "## Registry Notes", "", dataset["notes"]])

    lines.extend(["", "## Structure", ""])
    split_summary = analysis.get("split_summary", {})
    for split_name, summary in split_summary.items():
        row_count = summary.get("row_count")
        columns = summary.get("columns", [])
        lines.append(f"- `{split_name}`: rows={row_count if row_count is not None else 'n/a'}, columns={', '.join(columns) if columns else 'n/a'}")
        note = summary.get("row_count_note")
        if note:
            lines.append(f"  note: {note}")

    selected_fields = analysis.get("selected_text_fields", [])
    if selected_fields:
        lines.extend(["", "## Selected Text Fields", ""])
        for field in selected_fields:
            lines.append(f"- `{field}`")

    lines.extend(["", "## Theme Clues", ""])
    if theme.get("text_length_stats"):
        lines.append(f"- Text length stats: `{json.dumps(theme['text_length_stats'], ensure_ascii=False)}`")
    top_terms = theme.get("top_terms", [])
    if top_terms:
        lines.append("- Top terms: " + ", ".join(f"`{item['value']}`({item['count']})" for item in top_terms[:10]))
    top_bigrams = theme.get("top_bigrams", [])
    if top_bigrams:
        lines.append("- Top bigrams: " + ", ".join(f"`{item['value']}`({item['count']})" for item in top_bigrams[:8]))
    top_categorical = theme.get("top_categorical_fields", {})
    if top_categorical:
        for field_name, values in list(top_categorical.items())[:5]:
            rendered = ", ".join(f"`{item['value']}`({item['count']})" for item in values[:6])
            lines.append(f"- Field `{field_name}`: {rendered}")

    if analysis.get("bundle_summary"):
        lines.extend(["", "## Bundle Summary", "", "```json", json.dumps(analysis["bundle_summary"], indent=2, ensure_ascii=False), "```"])

    notes = analysis.get("notes", [])
    if notes:
        lines.extend(["", "## Notes", ""])
        for note in notes:
            lines.append(f"- {note}")

    samples = analysis.get("samples", [])
    if samples:
        lines.extend(["", "## Samples", ""])
        for index, sample in enumerate(samples, start=1):
            lines.extend([f"### Sample {index}", "", "```json", json.dumps(sample, indent=2, ensure_ascii=False, default=json_default), "```", ""])

    return "\n".join(lines).rstrip() + "\n"


def write_report(report: dict[str, Any], output_dir: Path) -> dict[str, Any]:
    dataset_slug = report["dataset"]["slug"]
    artifact_name = report["artifact"]["name"]
    artifact_dir = output_dir / dataset_slug / artifact_name
    artifact_dir.mkdir(parents=True, exist_ok=True)

    json_path = artifact_dir / "report.json"
    md_path = artifact_dir / "report.md"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=json_default), encoding="utf-8")
    md_path.write_text(report_markdown(report), encoding="utf-8")

    theme = report["analysis"].get("theme_summary", {})
    return {
        "dataset": dataset_slug,
        "artifact": artifact_name,
        "json_path": str(json_path),
        "md_path": str(md_path),
        "analysis_mode": report["analysis"].get("analysis_mode"),
        "selected_text_fields": report["analysis"].get("selected_text_fields", []),
        "top_terms": [item["value"] for item in theme.get("top_terms", [])[:6]],
    }


def write_index(entries: list[dict[str, Any]], output_dir: Path) -> None:
    index_json = output_dir / "INDEX.json"
    index_md = output_dir / "INDEX.md"
    index_json.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# First-Pass Dataset Analysis Index",
        "",
        f"Generated at `{datetime.now(timezone.utc).isoformat()}`",
        "",
        "| Dataset | Artifact | Analysis Mode | Text Fields | Top Terms | Report |",
        "|---|---|---|---|---|---|",
    ]
    for entry in entries:
        fields = ", ".join(f"`{field}`" for field in entry.get("selected_text_fields", [])[:3]) or "-"
        terms = ", ".join(f"`{term}`" for term in entry.get("top_terms", [])[:5]) or "-"
        report_rel = Path(entry["md_path"]).relative_to(output_dir)
        lines.append(
            f"| `{entry['dataset']}` | `{entry['artifact']}` | `{entry['analysis_mode']}` | {fields} | {terms} | `{report_rel}` |"
        )
    index_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    registry = DatasetRegistry()
    catalog = LocalDatasetCatalog(registry=registry)

    entries: list[dict[str, Any]] = []
    for audit in artifact_targets(registry, catalog, args.datasets):
        print(f"[run] {audit.dataset}:{audit.artifact}")
        try:
            report = build_report(
                registry=registry,
                catalog=catalog,
                audit=audit,
                sample_records=args.sample_records,
                theme_sample_size=args.theme_sample_size,
                top_k=args.top_k,
            )
        except Exception as exc:
            print(f"[error] {audit.dataset}:{audit.artifact} -> {exc}", file=sys.stderr)
            raise
        entries.append(write_report(report, output_dir))
        print(f"[ok] {audit.dataset}:{audit.artifact}")

    write_index(entries, output_dir)
    print(f"[done] wrote {len(entries)} artifact report(s) to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
