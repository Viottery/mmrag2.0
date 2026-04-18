from __future__ import annotations

import heapq
import json
import math
import re
import statistics
import time
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator

import pyarrow.parquet as pq
import yaml

from .analysis_views import iter_analysis_view_rows


ROOT = Path(__file__).resolve().parents[3]
OUTPUT_ROOT = ROOT / "outputs" / "boundary_filtering"
STOPWORDS_DIR = ROOT / "resources" / "stopwords"
MULTISPACE_RE = re.compile(r"\s+")
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_/-]{1,}|[\u4e00-\u9fff]{2,}")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
GENERIC_SEMANTIC_STOPWORDS = {
    "what",
    "when",
    "where",
    "which",
    "who",
    "whom",
    "whose",
    "why",
    "how",
    "does",
    "did",
    "is",
    "are",
    "was",
    "were",
    "do",
    "can",
    "could",
    "would",
    "should",
    "law",
    "question",
    "questions",
    "state",
    "territory",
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


SEMANTIC_STOPWORDS = (
    load_stopwords(STOPWORDS_DIR / "en.txt")
    | load_stopwords(STOPWORDS_DIR / "zh.txt")
    | GENERIC_SEMANTIC_STOPWORDS
)


def normalize_whitespace(text: str) -> str:
    return MULTISPACE_RE.sub(" ", text).strip()


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return normalize_whitespace(value)
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return normalize_whitespace(" ".join(normalize_text(item) for item in value if item is not None))
    if isinstance(value, dict):
        parts: list[str] = []
        for key in sorted(value):
            text = normalize_text(value.get(key))
            if text:
                parts.append(f"{key}: {text}")
        return normalize_whitespace(" ".join(parts))
    return normalize_whitespace(str(value))


def truncate_text(text: str, limit: int) -> str:
    text = normalize_text(text)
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


@dataclass
class PrototypeScorer:
    idf: dict[str, float]
    positive_vectors: list[dict[str, float]]
    negative_vectors: list[dict[str, float]]

    def score(self, text: str) -> tuple[dict[str, float], dict[str, int]]:
        normalized = normalize_text(text)
        if not normalized:
            return (
                {
                    "positive_similarity": 0.0,
                    "negative_similarity": 0.0,
                    "margin": 0.0,
                },
                {
                    "input_tokens": 0,
                    "positive_comparisons": len(self.positive_vectors),
                    "negative_comparisons": len(self.negative_vectors),
                    "dot_iterations": 0,
                },
            )
        tokens = prototype_tokens(normalized)
        vector = tfidf_vector(tokens, self.idf)
        positive = 0.0
        negative = 0.0
        dot_iterations = 0
        for proto in self.positive_vectors:
            score, ops = cosine_dict(vector, proto)
            positive = max(positive, score)
            dot_iterations += ops
        for proto in self.negative_vectors:
            score, ops = cosine_dict(vector, proto)
            negative = max(negative, score)
            dot_iterations += ops
        return (
            {
                "positive_similarity": round(positive, 6),
                "negative_similarity": round(negative, 6),
                "margin": round(positive - negative, 6),
            },
            {
                "input_tokens": len(tokens),
                "positive_comparisons": len(self.positive_vectors),
                "negative_comparisons": len(self.negative_vectors),
                "dot_iterations": dot_iterations,
            },
        )


@dataclass
class RunMetrics:
    records_scanned: int = 0
    phrase_search_calls: int = 0
    phrase_term_checks: int = 0
    hard_rule_field_checks: int = 0
    positive_group_checks: int = 0
    negative_group_checks: int = 0
    hard_keep_hits: int = 0
    hard_drop_hits: int = 0
    prototype_records_scored: int = 0
    prototype_positive_comparisons: int = 0
    prototype_negative_comparisons: int = 0
    prototype_dot_iterations: int = 0
    prototype_input_tokens: int = 0
    lazy_document_materializations: int = 0
    output_rows_written: Counter[str] = field(default_factory=Counter)
    output_bytes_written: Counter[str] = field(default_factory=Counter)

    def to_dict(self) -> dict[str, Any]:
        return {
            "records_scanned": self.records_scanned,
            "phrase_search_calls": self.phrase_search_calls,
            "phrase_term_checks": self.phrase_term_checks,
            "hard_rule_field_checks": self.hard_rule_field_checks,
            "positive_group_checks": self.positive_group_checks,
            "negative_group_checks": self.negative_group_checks,
            "hard_keep_hits": self.hard_keep_hits,
            "hard_drop_hits": self.hard_drop_hits,
            "neural_model_calls": 0,
            "prototype_records_scored": self.prototype_records_scored,
            "prototype_positive_comparisons": self.prototype_positive_comparisons,
            "prototype_negative_comparisons": self.prototype_negative_comparisons,
            "prototype_dot_iterations": self.prototype_dot_iterations,
            "prototype_input_tokens": self.prototype_input_tokens,
            "lazy_document_materializations": self.lazy_document_materializations,
            "output_rows_written": dict(self.output_rows_written),
            "output_bytes_written": dict(self.output_bytes_written),
        }


def extract_nq_answer(record: dict[str, Any]) -> str:
    annotations = record.get("annotations") or {}
    short_answers = annotations.get("short_answers") or []
    for item in short_answers:
        texts = item.get("text") or []
        for text in texts:
            if text:
                return normalize_text(text)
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


def iter_housing_questions_aux(statute_limit: int = 3) -> Iterator[dict[str, Any]]:
    zip_path = ROOT / "data" / "raw" / "housing_qa" / "questions_aux" / "data" / "questions_aux.json.zip"
    with zipfile.ZipFile(zip_path) as archive:
        inner_name = archive.namelist()[0]
        with archive.open(inner_name) as handle:
            rows = json.load(handle)

    for row in rows:
        statutes = row.get("statutes") or []
        statute_bits: list[str] = []
        for item in statutes[:statute_limit]:
            excerpt = normalize_text(item.get("excerpt"))
            citation = normalize_text(item.get("citation"))
            if citation or excerpt:
                statute_bits.append(f"{citation}: {excerpt}".strip(": "))
        document = normalize_whitespace(" ".join(bit for bit in statute_bits if bit))
        yield {
            "record_id": f"housing_{row.get('idx')}",
            "dataset": "housing_qa",
            "artifact": "questions_aux",
            "split": "data",
            "query": normalize_text(row.get("question")),
            "template": normalize_text(row.get("original_question") or row.get("question")),
            "answer": normalize_text(row.get("answer")),
            "title": normalize_text(row.get("state")),
            "document": document,
            "metadata": {
                "state": row.get("state"),
                "question_group": row.get("question_group"),
                "caveats": row.get("caveats"),
            },
        }


def iter_natural_questions(
    include_train: bool = True,
    include_validation: bool = True,
    max_tokens: int = 120,
    document_mode: str = "none",
) -> Iterator[dict[str, Any]]:
    base = ROOT / "data" / "raw" / "natural_questions" / "qa"
    split_dirs: list[tuple[str, str]] = []
    if include_train:
        split_dirs.append(("default", "train"))
    if include_validation:
        split_dirs.append(("dev", "validation"))
    if document_mode not in {"none", "lazy_snippet", "eager_snippet"}:
        raise ValueError(f"Unsupported natural_questions document_mode: {document_mode}")

    for dir_name, split_name in split_dirs:
        for file_path in sorted((base / dir_name).glob("*.parquet")):
            parquet = pq.ParquetFile(file_path)
            batch_size = 1024 if document_mode == "none" else 64
            columns = (
                [
                    "id",
                    "document.title",
                    "document.url",
                    "question.text",
                    "annotations.short_answers",
                    "annotations.yes_no_answer",
                ]
                if document_mode == "none"
                else ["id", "document", "question", "long_answer_candidates", "annotations"]
            )
            for batch in parquet.iter_batches(batch_size=batch_size, columns=columns):
                for row in batch.to_pylist():
                    question = normalize_text(((row.get("question") or {}).get("text")) or "")
                    document = row.get("document") or {}
                    document_text = ""
                    lazy_document_row: dict[str, Any] | None = None
                    if document_mode == "eager_snippet":
                        document_text = extract_nq_document_snippet(row, max_tokens=max_tokens)
                    elif document_mode == "lazy_snippet":
                        lazy_document_row = row
                    yield {
                        "record_id": f"nq_{row.get('id')}",
                        "dataset": "natural_questions",
                        "artifact": "qa",
                        "split": split_name,
                        "query": question,
                        "template": "",
                        "answer": extract_nq_answer(row),
                        "title": normalize_text(document.get("title")),
                        "document": document_text,
                        "metadata": {
                            "source_file": file_path.name,
                            "url": document.get("url"),
                            "document_mode": document_mode,
                        },
                        "_lazy_document_row": lazy_document_row,
                        "_lazy_document_max_tokens": max_tokens,
                    }


def iter_generic_unified(
    dataset_slug: str,
    artifact_name: str | None = None,
    include_splits: list[str] | None = None,
    document_limit: int = 3,
    document_char_limit: int = 1600,
) -> Iterator[dict[str, Any]]:
    from mmrag.data import LocalDatasetCatalog

    catalog = LocalDatasetCatalog()
    view = catalog.open_unified(dataset_slug, artifact_name=artifact_name)
    split_names = view.split_names()
    if include_splits:
        wanted = set(include_splits)
        split_names = [split_name for split_name in split_names if split_name in wanted]

    for split_name in split_names:
        for record in view.iter_records(split=split_name):
            documents = list(record.documents or [])[: max(1, int(document_limit))]
            title_parts: list[str] = []
            document_parts: list[str] = []
            for doc in documents:
                title = normalize_text(doc.get("title") or doc.get("doc_id"))
                if title:
                    title_parts.append(title)
                text = normalize_text(doc.get("text"))
                if text:
                    document_parts.append(text)
                    continue
                metadata = doc.get("metadata") or {}
                fallback = normalize_text(
                    metadata.get("archive_member")
                    or metadata.get("path")
                    or metadata.get("source_file")
                    or metadata.get("citation")
                )
                if fallback:
                    document_parts.append(fallback)

            title = normalize_whitespace(" | ".join(part for part in title_parts if part))
            document = normalize_whitespace(" ".join(part for part in document_parts if part))
            if document_char_limit > 0 and len(document) > document_char_limit:
                document = document[: document_char_limit - 3] + "..."

            yield {
                "record_id": f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
                "dataset": record.dataset,
                "artifact": record.artifact,
                "split": record.split,
                "query": normalize_text(record.query),
                "template": "",
                "answer": normalize_text(record.answer),
                "title": title,
                "document": document,
                "metadata": {
                    "index": record.index,
                    "document_count": len(record.documents or []),
                },
            }


def iter_analysis_view(
    dataset_slug: str,
    artifact_name: str,
    include_splits: list[str] | None = None,
    document_char_limit: int = 1600,
    enable_visual_proxy: bool = False,
    visual_proxy_model: str = "openai/clip-vit-base-patch32",
    visual_proxy_top_k: int = 3,
) -> Iterator[dict[str, Any]]:
    for row in iter_analysis_view_rows(
        dataset_slug=dataset_slug,
        artifact_name=artifact_name,
        include_splits=include_splits,
        document_char_limit=document_char_limit,
        enable_visual_proxy=enable_visual_proxy,
        visual_proxy_model=visual_proxy_model,
        visual_proxy_top_k=visual_proxy_top_k,
    ):
        yield row


def iter_exported_boundary_records(
    path: str,
    include_splits: list[str] | None = None,
) -> Iterator[dict[str, Any]]:
    source_path = Path(path)
    if not source_path.is_absolute():
        source_path = ROOT / source_path
    if not source_path.exists():
        raise FileNotFoundError(f"Exported boundary-record path does not exist: {source_path}")

    raw_payload = json.loads(source_path.read_text(encoding="utf-8"))
    if not isinstance(raw_payload, list):
        raise ValueError(f"Exported boundary records must be a JSON array: {source_path}")

    allowed_splits = set(include_splits) if include_splits else None
    for index, row in enumerate(raw_payload):
        if not isinstance(row, dict):
            continue
        metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
        record_id = normalize_text(row.get("record_id")) or f"exported_row_{index}"
        split = normalize_text(metadata.get("split")) or normalize_text(row.get("split"))
        if not split:
            parts = record_id.split("_")
            if len(parts) >= 4:
                split = parts[-2]
        if allowed_splits and split not in allowed_splits:
            continue

        yield {
            "record_id": record_id,
            "dataset": normalize_text(row.get("dataset")),
            "artifact": normalize_text(row.get("artifact")),
            "split": split,
            "query": normalize_text(row.get("question") or row.get("query")),
            "template": normalize_text(row.get("template")),
            "answer": normalize_text(row.get("answer")),
            "title": normalize_text(row.get("document_title") or row.get("title")),
            "document": normalize_text(row.get("document_text") or row.get("document")),
            "metadata": metadata,
        }


def iter_scirgen_geo_queries(
    include_splits: list[str] | None = None,
    prefer_english: bool = True,
) -> Iterator[dict[str, Any]]:
    from mmrag.data import LocalDatasetCatalog

    catalog = LocalDatasetCatalog()
    view = catalog.open_unified("scirgen_geo", artifact_name="qa")
    split_names = view.split_names()
    if include_splits:
        wanted = set(include_splits)
        split_names = [split_name for split_name in split_names if split_name in wanted]

    def first_text(items: Any, *keys: str) -> str:
        if not isinstance(items, list):
            return ""
        for item in items:
            if not isinstance(item, dict):
                continue
            for key in keys:
                text = normalize_text(item.get(key))
                if text:
                    return text
        return ""

    for split_name in split_names:
        for record in view.iter_records(split=split_name):
            native = record.native or {}
            query_map = native.get("query") or {}
            if not isinstance(query_map, dict):
                continue
            context = native.get("context") or {}
            keyword_text = first_text(context.get("keywordStandList"), "nameEn", "nameCn")
            title_text = first_text(context.get("literatureList"), "titleEn", "titleCn", "referenceEn", "referenceCn")
            document_text = normalize_whitespace(" ".join(part for part in [keyword_text, title_text] if part))
            item_index = 0
            for category, items in query_map.items():
                if not isinstance(items, list):
                    continue
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    question = normalize_text(
                        item.get("QuestionEn") if prefer_english else item.get("QuestionCn")
                    ) or normalize_text(item.get("QuestionCn")) or normalize_text(item.get("QuestionEn"))
                    answer = normalize_text(
                        item.get("AnswerEn") if prefer_english else item.get("AnswerCn")
                    ) or normalize_text(item.get("AnswerCn")) or normalize_text(item.get("AnswerEn"))
                    if not question:
                        continue
                    yield {
                        "record_id": f"scirgen_geo_{split_name}_{record.index}_{item_index}",
                        "dataset": "scirgen_geo",
                        "artifact": "qa",
                        "split": split_name,
                        "query": question,
                        "template": normalize_text(category),
                        "answer": answer,
                        "title": title_text,
                        "document": document_text,
                        "metadata": {
                            "raw_record_id": native.get("id"),
                            "question_category": category,
                            "related_paper": native.get("relatedPaper"),
                        },
                    }
                    item_index += 1


READERS = {
    "housing_questions_aux": iter_housing_questions_aux,
    "natural_questions_qa": iter_natural_questions,
    "generic_unified": iter_generic_unified,
    "analysis_view": iter_analysis_view,
    "exported_boundary_records": iter_exported_boundary_records,
    "scirgen_geo_queries": iter_scirgen_geo_queries,
}


_PHRASE_CACHE: dict[str, re.Pattern[str]] = {}


def phrase_pattern(phrase: str) -> re.Pattern[str]:
    normalized = normalize_text(phrase).lower()
    if normalized not in _PHRASE_CACHE:
        escaped = re.escape(normalized).replace(r"\ ", r"\s+")
        _PHRASE_CACHE[normalized] = re.compile(rf"(?<!\w){escaped}(?!\w)", re.IGNORECASE)
    return _PHRASE_CACHE[normalized]


def prototype_tokens(text: str) -> list[str]:
    base_tokens = [token.lower() for token in TOKEN_RE.findall(normalize_text(text).lower())]
    bigrams = [f"{left}__{right}" for left, right in zip(base_tokens, base_tokens[1:])]
    return base_tokens + bigrams


def compute_idf(docs: list[list[str]]) -> dict[str, float]:
    document_frequency: Counter[str] = Counter()
    for doc in docs:
        document_frequency.update(set(doc))
    total_docs = len(docs)
    return {
        term: math.log((1.0 + total_docs) / (1.0 + frequency)) + 1.0
        for term, frequency in document_frequency.items()
    }


def tfidf_vector(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    if not tokens:
        return {}
    counts: Counter[str] = Counter(tokens)
    weights = {term: counts[term] * idf.get(term, 0.0) for term in counts if idf.get(term, 0.0) > 0.0}
    norm = math.sqrt(sum(value * value for value in weights.values()))
    if norm <= 0.0:
        return {}
    return {term: value / norm for term, value in weights.items()}


def cosine_dict(left: dict[str, float], right: dict[str, float]) -> tuple[float, int]:
    if not left or not right:
        return 0.0, 0
    if len(left) > len(right):
        left, right = right, left
    return sum(value * right.get(term, 0.0) for term, value in left.items()), len(left)


def match_rule_fields(
    field_texts: dict[str, str],
    rule_map: dict[str, list[str]],
    metrics: RunMetrics,
) -> dict[str, list[str]]:
    matches: dict[str, list[str]] = {}
    for field_name, terms in (rule_map or {}).items():
        metrics.hard_rule_field_checks += 1
        if field_name == "_any":
            combined = " ".join(field_texts.values())
            found = matched_terms(combined, terms, metrics)
            if found:
                matches[field_name] = found
            continue
        found = matched_terms(field_texts.get(field_name, ""), terms, metrics)
        if found:
            matches[field_name] = found
    return matches


def joined_record_text(record: dict[str, Any], fields: Iterable[str]) -> str:
    return normalize_whitespace(" ".join(record.get(field, "") for field in fields if record.get(field)))


def build_prototype_scorer(proto_cfg: dict[str, Any]) -> PrototypeScorer | None:
    if not proto_cfg or not proto_cfg.get("enabled", False):
        return None
    positive_texts = [normalize_text(text) for text in proto_cfg.get("positive_texts", []) if normalize_text(text)]
    negative_texts = [normalize_text(text) for text in proto_cfg.get("negative_texts", []) if normalize_text(text)]
    corpus = positive_texts + negative_texts
    if not corpus:
        return None
    docs = [prototype_tokens(text) for text in corpus]
    idf = compute_idf(docs)
    positive_count = len(positive_texts)
    return PrototypeScorer(
        idf=idf,
        positive_vectors=[tfidf_vector(tokens, idf) for tokens in docs[:positive_count]],
        negative_vectors=[tfidf_vector(tokens, idf) for tokens in docs[positive_count:]],
    )


def group_matches(
    field_texts: dict[str, str],
    groups: dict[str, dict[str, Any]],
    metrics: RunMetrics,
    group_kind: str,
) -> tuple[float, list[dict[str, Any]]]:
    total = 0.0
    details: list[dict[str, Any]] = []
    for group_name, group_cfg in (groups or {}).items():
        if group_kind == "positive":
            metrics.positive_group_checks += 1
        else:
            metrics.negative_group_checks += 1
        fields = group_cfg.get("fields") or ["query", "template", "title", "document", "answer"]
        terms = group_cfg.get("terms") or []
        matched_by_field: dict[str, list[str]] = {}
        for field_name in fields:
            found = matched_terms(field_texts.get(field_name, ""), terms, metrics)
            if found:
                matched_by_field[field_name] = found
        if not matched_by_field:
            continue
        weight = float(group_cfg.get("weight", 0.0))
        total += weight
        details.append(
            {
                "name": group_name,
                "role": normalize_text(group_cfg.get("role")) or "generic",
                "weight": weight,
                "matched_fields": matched_by_field,
                "matched_terms": sorted({term for values in matched_by_field.values() for term in values}),
            }
        )
    return total, details


def groups_matching_field(groups: list[dict[str, Any]], field_name: str) -> list[dict[str, Any]]:
    return [group for group in groups if field_name in (group.get("matched_fields") or {})]


def count_groups_by_role(groups: list[dict[str, Any]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for group in groups:
        counts[group.get("role") or "generic"] += 1
    return dict(counts)


def parse_role_thresholds(raw: Any) -> dict[str, int]:
    if not isinstance(raw, dict):
        return {}
    thresholds: dict[str, int] = {}
    for role, value in raw.items():
        thresholds[str(role)] = int(value)
    return thresholds


def role_thresholds_met(counts: dict[str, int], required: dict[str, int]) -> bool:
    for role, minimum in required.items():
        if counts.get(role, 0) < minimum:
            return False
    return True


def classify_record(
    record: dict[str, Any],
    spec: dict[str, Any],
    prototype_scorer: PrototypeScorer | None,
    metrics: RunMetrics,
) -> dict[str, Any]:
    scoring_cfg = spec.get("scoring", {})
    decision_cfg = scoring_cfg.get("decision", {})
    keep_min_score = float(decision_cfg.get("keep_min_score", 0.0))
    keep_min_positive_groups = int(decision_cfg.get("keep_min_positive_groups", 0))
    review_min_score = float(decision_cfg.get("review_min_score", keep_min_score))
    review_min_positive_groups = int(decision_cfg.get("review_min_positive_groups", max(0, keep_min_positive_groups - 1)))
    keep_min_query_positive_groups = int(decision_cfg.get("keep_min_query_positive_groups", 0))
    review_min_query_positive_groups = int(
        decision_cfg.get("review_min_query_positive_groups", max(0, keep_min_query_positive_groups - 1))
    )
    keep_min_positive_groups_by_role = parse_role_thresholds(decision_cfg.get("keep_min_positive_groups_by_role"))
    review_min_positive_groups_by_role = parse_role_thresholds(decision_cfg.get("review_min_positive_groups_by_role"))
    keep_min_query_positive_groups_by_role = parse_role_thresholds(
        decision_cfg.get("keep_min_query_positive_groups_by_role")
    )
    review_min_query_positive_groups_by_role = parse_role_thresholds(
        decision_cfg.get("review_min_query_positive_groups_by_role")
    )
    document_resolution_margin = float(scoring_cfg.get("document_resolution_margin", 1.0))

    def build_field_texts() -> dict[str, str]:
        return {
            "query": normalize_text(record.get("query")),
            "template": normalize_text(record.get("template")),
            "answer": normalize_text(record.get("answer")),
            "title": normalize_text(record.get("title")),
            "document": normalize_text(record.get("document")),
        }

    def evaluate(field_texts: dict[str, str]) -> dict[str, Any]:
        hard_drop_matches = match_rule_fields(field_texts, scoring_cfg.get("hard_drop", {}), metrics)
        hard_keep_matches = match_rule_fields(field_texts, scoring_cfg.get("hard_keep", {}), metrics)
        positive_score, positive_groups = group_matches(field_texts, scoring_cfg.get("positive_groups", {}), metrics, "positive")
        negative_score, negative_groups = group_matches(field_texts, scoring_cfg.get("negative_groups", {}), metrics, "negative")
        query_positive_groups = groups_matching_field(positive_groups, "query")
        query_negative_groups = groups_matching_field(negative_groups, "query")

        score = positive_score + negative_score
        score += float(scoring_cfg.get("positive_group_bonus", 0.0)) * len(positive_groups)
        score -= float(scoring_cfg.get("negative_group_penalty", 0.0)) * len(negative_groups)

        prototype_cfg = scoring_cfg.get("prototype", {})
        prototype_fields = prototype_cfg.get("fields") or ["query", "template", "title", "document"]
        prototype_input = joined_record_text(field_texts, prototype_fields)
        prototype = {"positive_similarity": 0.0, "negative_similarity": 0.0, "margin": 0.0}
        if prototype_scorer is not None:
            prototype, proto_ops = prototype_scorer.score(prototype_input)
            metrics.prototype_records_scored += 1
            metrics.prototype_positive_comparisons += proto_ops["positive_comparisons"]
            metrics.prototype_negative_comparisons += proto_ops["negative_comparisons"]
            metrics.prototype_dot_iterations += proto_ops["dot_iterations"]
            metrics.prototype_input_tokens += proto_ops["input_tokens"]
            score += float(prototype_cfg.get("weight", 0.0)) * prototype["margin"]
        return {
            "field_texts": field_texts,
            "hard_drop_matches": hard_drop_matches,
            "hard_keep_matches": hard_keep_matches,
            "positive_groups": positive_groups,
            "negative_groups": negative_groups,
            "query_positive_groups": query_positive_groups,
            "query_negative_groups": query_negative_groups,
            "positive_group_counts_by_role": count_groups_by_role(positive_groups),
            "negative_group_counts_by_role": count_groups_by_role(negative_groups),
            "query_positive_group_counts_by_role": count_groups_by_role(query_positive_groups),
            "query_negative_group_counts_by_role": count_groups_by_role(query_negative_groups),
            "prototype": prototype,
            "score": round(score, 6),
        }

    def meets_threshold(
        evaluation: dict[str, Any],
        min_score: float,
        min_positive_groups: int,
        min_query_positive_groups: int,
        min_positive_groups_by_role: dict[str, int],
        min_query_positive_groups_by_role: dict[str, int],
    ) -> bool:
        if evaluation["score"] < min_score:
            return False
        if len(evaluation["positive_groups"]) < min_positive_groups:
            return False
        if len(evaluation["query_positive_groups"]) < min_query_positive_groups:
            return False
        if not role_thresholds_met(evaluation["positive_group_counts_by_role"], min_positive_groups_by_role):
            return False
        if not role_thresholds_met(evaluation["query_positive_group_counts_by_role"], min_query_positive_groups_by_role):
            return False
        return True

    def decide(evaluation: dict[str, Any]) -> tuple[str, str]:
        if evaluation["hard_drop_matches"]:
            return "drop", "hard_drop"
        if evaluation["hard_keep_matches"]:
            return "keep", "hard_keep"
        if meets_threshold(
            evaluation,
            keep_min_score,
            keep_min_positive_groups,
            keep_min_query_positive_groups,
            keep_min_positive_groups_by_role,
            keep_min_query_positive_groups_by_role,
        ):
            return "keep", "score"
        if meets_threshold(
            evaluation,
            review_min_score,
            review_min_positive_groups,
            review_min_query_positive_groups,
            review_min_positive_groups_by_role,
            review_min_query_positive_groups_by_role,
        ):
            return "review", "score"
        return "drop", "score"

    evaluation = evaluate(build_field_texts())
    decision, decision_reason = decide(evaluation)

    lazy_row = record.get("_lazy_document_row")
    if lazy_row is not None:
        near_keep = abs(evaluation["score"] - keep_min_score) <= document_resolution_margin
        near_review = abs(evaluation["score"] - review_min_score) <= document_resolution_margin
        needs_document = (
            decision == "review"
            or near_keep
            or near_review
            or decision == "keep"
        )
        if needs_document:
            record["document"] = extract_nq_document_snippet(
                lazy_row,
                max_tokens=int(record.get("_lazy_document_max_tokens", 120)),
            )
            metrics.lazy_document_materializations += 1
            evaluation = evaluate(build_field_texts())
            decision, decision_reason = decide(evaluation)

    field_texts = evaluation["field_texts"]
    if decision_reason == "hard_keep":
        metrics.hard_keep_hits += 1
    elif decision_reason == "hard_drop":
        metrics.hard_drop_hits += 1

    return {
        "record_id": record.get("record_id"),
        "dataset": record.get("dataset"),
        "artifact": record.get("artifact"),
        "split": record.get("split"),
        "query": field_texts["query"],
        "template": field_texts["template"],
        "answer": field_texts["answer"],
        "title": field_texts["title"],
        "document": field_texts["document"],
        "metadata": record.get("metadata") or {},
        "decision": decision,
        "decision_reason": decision_reason,
        "score": evaluation["score"],
        "hard_keep_matches": evaluation["hard_keep_matches"],
        "hard_drop_matches": evaluation["hard_drop_matches"],
        "positive_groups": evaluation["positive_groups"],
        "negative_groups": evaluation["negative_groups"],
        "query_positive_groups": evaluation["query_positive_groups"],
        "query_negative_groups": evaluation["query_negative_groups"],
        "positive_group_counts_by_role": evaluation["positive_group_counts_by_role"],
        "negative_group_counts_by_role": evaluation["negative_group_counts_by_role"],
        "query_positive_group_counts_by_role": evaluation["query_positive_group_counts_by_role"],
        "query_negative_group_counts_by_role": evaluation["query_negative_group_counts_by_role"],
        "prototype": evaluation["prototype"],
    }


def reader_from_spec(spec: dict[str, Any]) -> Iterator[dict[str, Any]]:
    reader_cfg = spec.get("reader", {})
    reader_name = reader_cfg.get("name")
    reader = READERS.get(reader_name)
    if reader is None:
        raise KeyError(f"Unknown reader in boundary spec: {reader_name}")
    options = reader_cfg.get("options", {})
    return reader(**options)


def load_spec(spec_path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Boundary spec must be a mapping: {spec_path}")
    payload["_spec_path"] = str(spec_path)
    return payload


def make_summary_examples(results: list[dict[str, Any]], limit: int = 5) -> list[dict[str, Any]]:
    sample_rows = sorted(results, key=lambda item: abs(item["score"]), reverse=True)[:limit]
    examples: list[dict[str, Any]] = []
    for row in sample_rows:
        examples.append(
            {
                "record_id": row["record_id"],
                "split": row["split"],
                "decision": row["decision"],
                "score": row["score"],
                "query": truncate_text(row["query"], 220),
                "title": truncate_text(row["title"], 120),
                "answer": truncate_text(row["answer"], 120),
                "document_excerpt": truncate_text(row["document"], 180),
                "positive_groups": [group["name"] for group in row["positive_groups"]],
                "negative_groups": [group["name"] for group in row["negative_groups"]],
                "query_positive_groups": [group["name"] for group in row.get("query_positive_groups", [])],
                "prototype_margin": row["prototype"]["margin"],
            }
        )
    return examples


def write_jsonl_line(handle: Any, row: dict[str, Any]) -> int:
    line = json.dumps(row, ensure_ascii=False) + "\n"
    handle.write(line)
    return len(line.encode("utf-8"))


def stats_from_values(values: list[float]) -> dict[str, float]:
    if not values:
        return {"count": 0}
    ordered = sorted(values)
    return {
        "count": len(values),
        "min": round(ordered[0], 6),
        "p25": round(ordered[int((len(ordered) - 1) * 0.25)], 6),
        "median": round(statistics.median(ordered), 6),
        "p75": round(ordered[int((len(ordered) - 1) * 0.75)], 6),
        "max": round(ordered[-1], 6),
        "mean": round(statistics.fmean(values), 6),
    }


def render_report(summary: dict[str, Any]) -> str:
    lines: list[str] = [
        f"# {summary['name']} Boundary Filter",
        "",
        f"- Boundary: `{summary['boundary_description']}`",
        f"- Dataset/artifact: `{summary['dataset']}/{summary['artifact']}`",
        f"- Spec: `{summary['spec_path']}`",
        f"- Reader: `{json.dumps(summary.get('reader', {}), ensure_ascii=False)}`",
        f"- Decision mode: `{summary.get('analysis', {}).get('decision_mode', 'sample_boundary')}`",
        f"- Semantic view fields: `{json.dumps(summary.get('analysis', {}).get('semantic_view_fields', []), ensure_ascii=False)}`",
        f"- Total records: `{summary['total_records']}`",
        f"- Decisions: keep=`{summary['decisions'].get('keep', 0)}`, review=`{summary['decisions'].get('review', 0)}`, drop=`{summary['decisions'].get('drop', 0)}`",
        f"- Runtime: `{json.dumps(summary['runtime'], ensure_ascii=False)}`",
        f"- Compute: `{json.dumps(summary['compute'], ensure_ascii=False)}`",
        f"- Score stats: `{json.dumps(summary['score_stats'], ensure_ascii=False)}`",
        f"- Prototype margin stats: `{json.dumps(summary['prototype_margin_stats'], ensure_ascii=False)}`",
        "",
        "## Quality",
        "",
        f"- Decision ratios: `{json.dumps(summary['quality']['decision_ratios'], ensure_ascii=False)}`",
        f"- Hard rule hits: `{json.dumps(summary['quality']['hard_rule_hits'], ensure_ascii=False)}`",
        f"- Mean positive groups by decision: `{json.dumps(summary['quality']['mean_positive_groups_by_decision'], ensure_ascii=False)}`",
        f"- Mean query-positive groups by decision: `{json.dumps(summary['quality']['mean_query_positive_groups_by_decision'], ensure_ascii=False)}`",
        f"- Mean negative groups by decision: `{json.dumps(summary['quality']['mean_negative_groups_by_decision'], ensure_ascii=False)}`",
        "",
        "## Positive Group Hits",
        "",
    ]
    for group_name, count in summary["positive_group_hits"]:
        lines.append(f"- `{group_name}`: `{count}`")
    if summary.get("query_positive_group_hits"):
        lines.extend(["", "## Query Positive Group Hits", ""])
        for group_name, count in summary["query_positive_group_hits"]:
            lines.append(f"- `{group_name}`: `{count}`")
    lines.extend(["", "## Negative Group Hits", ""])
    for group_name, count in summary["negative_group_hits"]:
        lines.append(f"- `{group_name}`: `{count}`")
    lines.extend(["", "## Semantic View", ""])
    for decision in ("keep", "review", "drop"):
        top_terms = summary["semantic_views"]["top_terms_by_decision"].get(decision, [])
        if top_terms:
            lines.append(f"- Top terms for `{decision}`: " + ", ".join(f"`{term}`({count})" for term, count in top_terms[:15]))
        top_templates = summary["semantic_views"]["top_templates_by_decision"].get(decision, [])
        if top_templates:
            lines.append(
                f"- Top templates for `{decision}`: "
                + " | ".join(f"`{count}` x {template}" for template, count in top_templates[:10])
            )
    for decision in ("keep", "review", "drop"):
        lines.extend(["", f"## Sample {decision.capitalize()}", ""])
        for example in summary["examples"].get(decision, []):
            lines.append(f"### {example['record_id']}")
            lines.append(f"- Split: `{example['split']}`")
            lines.append(f"- Score: `{example['score']}`")
            lines.append(f"- Prototype margin: `{example['prototype_margin']}`")
            lines.append(f"- Positive groups: `{', '.join(example['positive_groups']) or 'none'}`")
            lines.append(f"- Query positive groups: `{', '.join(example.get('query_positive_groups', [])) or 'none'}`")
            lines.append(f"- Negative groups: `{', '.join(example['negative_groups']) or 'none'}`")
            lines.append(f"- Query: {example['query']}")
            if example.get("title"):
                lines.append(f"- Title: {example['title']}")
            if example.get("answer"):
                lines.append(f"- Answer: {example['answer']}")
            if example.get("document_excerpt"):
                lines.append(f"- Document excerpt: {example['document_excerpt']}")
            lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_comparison_report(summaries: list[dict[str, Any]]) -> str:
    def pct(value: float) -> str:
        return f"{value * 100:.2f}%"

    def top_pairs(items: list[list[Any]] | list[tuple[Any, Any]], limit: int = 5) -> str:
        if not items:
            return "无"
        return "，".join(f"{name} ({count})" for name, count in items[:limit])

    lines = [
        "# Boundary Filtering Demo Comparison",
        "",
        "## Overall",
        "",
        f"- Specs: `{len(summaries)}`",
        "- This report compares full-scan boundary filtering results from the current demo pipeline.",
        "",
    ]
    for summary in summaries:
        lines.extend(
            [
                f"## {summary['name']}",
                "",
                f"- Boundary: `{summary['boundary_description']}`",
                f"- Dataset/artifact: `{summary['dataset']}/{summary['artifact']}`",
                f"- Reader: `{json.dumps(summary.get('reader', {}), ensure_ascii=False)}`",
                f"- Decision mode: `{summary.get('analysis', {}).get('decision_mode', 'sample_boundary')}`",
                f"- Total records: `{summary['total_records']}`",
                f"- Decisions: `{json.dumps(summary['decisions'], ensure_ascii=False)}`",
                f"- Runtime: `{json.dumps(summary['runtime'], ensure_ascii=False)}`",
                f"- Compute: `{json.dumps(summary['compute'], ensure_ascii=False)}`",
                "",
                "### Quality",
                "",
                f"- Decision ratios: `{json.dumps(summary['quality']['decision_ratios'], ensure_ascii=False)}`",
                f"- Keep ratio: `{pct(summary['quality']['decision_ratios'].get('keep', 0.0))}`",
                f"- Review ratio: `{pct(summary['quality']['decision_ratios'].get('review', 0.0))}`",
                f"- Drop ratio: `{pct(summary['quality']['decision_ratios'].get('drop', 0.0))}`",
                f"- Mean positive groups by decision: `{json.dumps(summary['quality']['mean_positive_groups_by_decision'], ensure_ascii=False)}`",
                f"- Mean query-positive groups by decision: `{json.dumps(summary['quality']['mean_query_positive_groups_by_decision'], ensure_ascii=False)}`",
                f"- Mean negative groups by decision: `{json.dumps(summary['quality']['mean_negative_groups_by_decision'], ensure_ascii=False)}`",
                "",
                "### Semantic View",
                "",
                f"- Keep top terms: {top_pairs(summary['semantic_views']['top_terms_by_decision'].get('keep', []))}",
                f"- Review top terms: {top_pairs(summary['semantic_views']['top_terms_by_decision'].get('review', []))}",
                f"- Drop top terms: {top_pairs(summary['semantic_views']['top_terms_by_decision'].get('drop', []))}",
                f"- Positive group hits: {top_pairs(summary.get('positive_group_hits', []))}",
                f"- Negative group hits: {top_pairs(summary.get('negative_group_hits', []))}",
            ]
        )
        keep_templates = summary["semantic_views"].get("top_templates_by_decision", {}).get("keep", [])
        drop_templates = summary["semantic_views"].get("top_templates_by_decision", {}).get("drop", [])
        if keep_templates:
            lines.append(f"- Keep top templates: {top_pairs(keep_templates)}")
        if drop_templates:
            lines.append(f"- Drop top templates: {top_pairs(drop_templates)}")
        lines.extend(
            [
                "",
                "### Artifacts",
                "",
                f"- Summary: `{Path(summary['artifacts']['kept']).with_name('summary.json')}`",
                f"- Report: `{Path(summary['artifacts']['kept']).with_name('report.md')}`",
                f"- Kept: `{summary['artifacts']['kept']}`",
                f"- Review: `{summary['artifacts']['review']}`",
                f"- Drop: `{summary['artifacts']['drop']}`",
                "",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def matched_terms(text: str, terms: Iterable[str], metrics: RunMetrics) -> list[str]:
    normalized = normalize_text(text).lower()
    if not normalized:
        return []
    metrics.phrase_search_calls += 1
    terms_list = list(terms)
    metrics.phrase_term_checks += len(terms_list)
    matches: list[str] = []
    for term in terms_list:
        normalized_term = normalize_text(term).lower()
        if not normalized_term:
            continue
        # Chinese query text is often written without whitespace, so strict word
        # boundaries would miss phrases like "银行理财产品" when the term is "银行".
        if CJK_RE.search(normalized_term):
            if normalized_term in normalized:
                matches.append(term)
            continue
        if phrase_pattern(term).search(normalized):
            matches.append(term)
    return matches


def semantic_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(normalize_text(text).lower()):
        token = raw.strip()
        if len(token) <= 1:
            continue
        if token in SEMANTIC_STOPWORDS:
            continue
        if token.isdigit():
            continue
        tokens.append(token)
    return tokens


def push_top_example(heap: list[tuple[float, int, dict[str, Any]]], row: dict[str, Any], index: int, limit: int) -> None:
    item = (abs(float(row["score"])), index, row)
    if len(heap) < limit:
        heapq.heappush(heap, item)
        return
    if item[0] > heap[0][0]:
        heapq.heapreplace(heap, item)


def top_rows_from_heap(heap: list[tuple[float, int, dict[str, Any]]]) -> list[dict[str, Any]]:
    return [item[2] for item in sorted(heap, key=lambda value: value[0], reverse=True)]


def run_boundary_filter(
    spec_path: Path,
    output_root: Path = OUTPUT_ROOT,
    limit: int | None = None,
    example_limit: int = 8,
) -> dict[str, Any]:
    run_start = time.perf_counter()
    spec = load_spec(spec_path)
    spec_name = spec.get("name") or f"{spec.get('dataset')}_{spec.get('artifact')}"
    output_dir = output_root / spec_name
    output_dir.mkdir(parents=True, exist_ok=True)

    prototype_start = time.perf_counter()
    prototype_scorer = build_prototype_scorer(spec.get("scoring", {}).get("prototype", {}))
    prototype_build_seconds = round(time.perf_counter() - prototype_start, 3)
    metrics = RunMetrics()
    all_scores: list[float] = []
    all_margins: list[float] = []
    score_values_by_decision: dict[str, list[float]] = {"keep": [], "review": [], "drop": []}
    decisions: Counter[str] = Counter()
    positive_hit_counts: Counter[str] = Counter()
    negative_hit_counts: Counter[str] = Counter()
    split_counts_by_decision: dict[str, Counter[str]] = {decision: Counter() for decision in ("keep", "review", "drop")}
    semantic_term_counts: dict[str, Counter[str]] = {decision: Counter() for decision in ("keep", "review", "drop")}
    template_counts: dict[str, Counter[str]] = {decision: Counter() for decision in ("keep", "review", "drop")}
    positive_group_totals_by_decision: Counter[str] = Counter()
    query_positive_group_totals_by_decision: Counter[str] = Counter()
    negative_group_totals_by_decision: Counter[str] = Counter()
    example_heaps: dict[str, list[tuple[float, int, dict[str, Any]]]] = {decision: [] for decision in ("keep", "review", "drop")}
    query_positive_hit_counts: Counter[str] = Counter()
    decision_cfg = spec.get("scoring", {}).get("decision", {})
    analysis_cfg = spec.get("analysis", {})
    decision_mode = str(decision_cfg.get("mode", "sample_boundary"))
    semantic_view_fields = analysis_cfg.get("semantic_view_fields")
    if not semantic_view_fields:
        semantic_view_fields = ["query"] if decision_mode == "query_routing" else ["query", "template", "title"]

    kept_path = output_dir / "kept.jsonl"
    review_path = output_dir / "review.jsonl"
    drop_path = output_dir / "drop.jsonl"

    scan_start = time.perf_counter()
    with (
        kept_path.open("w", encoding="utf-8") as keep_handle,
        review_path.open("w", encoding="utf-8") as review_handle,
        drop_path.open("w", encoding="utf-8") as drop_handle,
    ):
        decision_handles = {
            "keep": keep_handle,
            "review": review_handle,
            "drop": drop_handle,
        }
        for index, record in enumerate(reader_from_spec(spec)):
            if limit is not None and index >= limit:
                break
            metrics.records_scanned += 1
            result = classify_record(record, spec, prototype_scorer, metrics)
            decision = result["decision"]
            decisions[decision] += 1
            all_scores.append(result["score"])
            all_margins.append(float(result["prototype"]["margin"]))
            score_values_by_decision[decision].append(result["score"])
            split_counts_by_decision[decision][result["split"]] += 1
            positive_group_totals_by_decision[decision] += len(result["positive_groups"])
            query_positive_group_totals_by_decision[decision] += len(result.get("query_positive_groups", []))
            negative_group_totals_by_decision[decision] += len(result["negative_groups"])

            semantic_text = joined_record_text(result, semantic_view_fields)
            semantic_term_counts[decision].update(set(semantic_tokens(semantic_text)))
            if result["template"]:
                template_counts[decision][result["template"]] += 1

            for group in result["positive_groups"]:
                positive_hit_counts[group["name"]] += 1
            for group in result.get("query_positive_groups", []):
                query_positive_hit_counts[group["name"]] += 1
            for group in result["negative_groups"]:
                negative_hit_counts[group["name"]] += 1

            bytes_written = write_jsonl_line(decision_handles[decision], result)
            metrics.output_rows_written[decision] += 1
            metrics.output_bytes_written[decision] += bytes_written
            push_top_example(example_heaps[decision], result, index, example_limit)

            if metrics.records_scanned % 50000 == 0:
                print(
                    f"[progress] {spec_name} scanned={metrics.records_scanned} "
                    f"keep={decisions['keep']} review={decisions['review']} drop={decisions['drop']}",
                    flush=True,
                )
    scan_seconds = round(time.perf_counter() - scan_start, 3)
    total_seconds = round(time.perf_counter() - run_start, 3)

    total_records = sum(decisions.values())
    decision_ratios = {
        decision: round((count / total_records), 6) if total_records else 0.0
        for decision, count in decisions.items()
    }
    mean_positive_groups = {
        decision: round((positive_group_totals_by_decision[decision] / decisions[decision]), 6) if decisions[decision] else 0.0
        for decision in ("keep", "review", "drop")
    }
    mean_query_positive_groups = {
        decision: round((query_positive_group_totals_by_decision[decision] / decisions[decision]), 6)
        if decisions[decision]
        else 0.0
        for decision in ("keep", "review", "drop")
    }
    mean_negative_groups = {
        decision: round((negative_group_totals_by_decision[decision] / decisions[decision]), 6) if decisions[decision] else 0.0
        for decision in ("keep", "review", "drop")
    }
    rows_per_second = round((metrics.records_scanned / scan_seconds), 3) if scan_seconds > 0 else 0.0

    summary = {
        "name": spec_name,
        "dataset": spec.get("dataset"),
        "artifact": spec.get("artifact"),
        "spec_path": spec["_spec_path"],
        "reader": {
            "name": spec.get("reader", {}).get("name"),
            "options": spec.get("reader", {}).get("options", {}),
        },
        "analysis": {
            "decision_mode": decision_mode,
            "semantic_view_fields": list(semantic_view_fields),
        },
        "boundary_description": spec.get("boundary", {}).get("description", ""),
        "total_records": total_records,
        "decisions": dict(decisions),
        "runtime": {
            "prototype_build_seconds": prototype_build_seconds,
            "scan_and_write_seconds": scan_seconds,
            "total_seconds": total_seconds,
            "rows_per_second": rows_per_second,
        },
        "compute": metrics.to_dict(),
        "score_stats": stats_from_values(all_scores),
        "prototype_margin_stats": stats_from_values(all_margins),
        "quality": {
            "decision_ratios": decision_ratios,
            "hard_rule_hits": {
                "hard_keep": metrics.hard_keep_hits,
                "hard_drop": metrics.hard_drop_hits,
            },
            "mean_positive_groups_by_decision": mean_positive_groups,
            "mean_query_positive_groups_by_decision": mean_query_positive_groups,
            "mean_negative_groups_by_decision": mean_negative_groups,
            "score_stats_by_decision": {
                decision: stats_from_values(values)
                for decision, values in score_values_by_decision.items()
            },
            "split_counts_by_decision": {
                decision: dict(counter)
                for decision, counter in split_counts_by_decision.items()
            },
        },
        "positive_group_hits": positive_hit_counts.most_common(),
        "query_positive_group_hits": query_positive_hit_counts.most_common(),
        "negative_group_hits": negative_hit_counts.most_common(),
        "semantic_views": {
            "top_terms_by_decision": {
                decision: semantic_term_counts[decision].most_common(20)
                for decision in ("keep", "review", "drop")
            },
            "top_templates_by_decision": {
                decision: template_counts[decision].most_common(15)
                for decision in ("keep", "review", "drop")
                if template_counts[decision]
            },
        },
        "examples": {
            "keep": make_summary_examples(top_rows_from_heap(example_heaps["keep"])),
            "review": make_summary_examples(top_rows_from_heap(example_heaps["review"])),
            "drop": make_summary_examples(top_rows_from_heap(example_heaps["drop"])),
        },
        "artifacts": {
            "kept": str(kept_path),
            "review": str(review_path),
            "drop": str(drop_path),
        },
    }

    summary_path = output_dir / "summary.json"
    report_path = output_dir / "report.md"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(render_report(summary), encoding="utf-8")
    return summary
