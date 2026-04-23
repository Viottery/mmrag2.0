from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from .access import LocalDatasetCatalog
from .unified import UnifiedRecord


DOCUMENT_SOURCE_PATHS = [
    ("retrieved_documents",),
    ("documents",),
    ("document",),
    ("context_list",),
    ("source",),
    ("table",),
    ("image",),
    ("context",),
    ("contexts",),
    ("passage",),
    ("passages",),
]

TRACE_ID_KEYS = (
    "id",
    "idx",
    "uid",
    "question_id",
    "query-id",
    "query_id",
    "doc_id",
    "document_id",
    "document_url",
    "paper_id",
    "paper_key",
    "reference",
    "image_file",
    "file_name",
    "source_file",
    "rid",
    "pid",
)


@dataclass(frozen=True)
class FilteredUnifiedRecord:
    qad_id: str
    qa_id: str
    dataset: str
    artifact: str
    split: str
    query: str | None
    answer: Any
    documents: list[dict[str, Any]]
    selection: dict[str, Any]
    provenance: dict[str, Any]
    native_record: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "qad_id": self.qad_id,
            "qa_id": self.qa_id,
            "dataset": self.dataset,
            "artifact": self.artifact,
            "split": self.split,
            "query": self.query,
            "answer": self.answer,
            "documents": self.documents,
            "selection": self.selection,
            "provenance": self.provenance,
            "native_record": self.native_record,
        }


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _to_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        return text or None
    if isinstance(value, (int, float, bool)):
        return str(value)
    return None


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if value == "":
        return True
    if isinstance(value, list):
        return all(_is_empty(item) for item in value)
    if isinstance(value, dict):
        return all(_is_empty(item) for item in value.values())
    return False


def _extract_path(payload: Any, path: tuple[str, ...]) -> Any:
    current = payload
    for key in path:
        if isinstance(current, dict):
            current = current.get(key)
            continue
        if isinstance(current, list):
            values = [_extract_path(item, (key,)) for item in current]
            return [value for value in values if not _is_empty(value)]
        return None
    return current


def _as_list(value: Any) -> list[Any]:
    if _is_empty(value):
        return []
    if isinstance(value, list):
        return value
    return [value]


def _safe_json_value(value: Any) -> Any:
    if isinstance(value, bytes):
        return {"__type__": "bytes", "byte_length": len(value)}
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _safe_json_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_safe_json_value(item) for item in value]
    if isinstance(value, tuple):
        return [_safe_json_value(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return repr(value)


def _extract_generic_original_documents(native: dict[str, Any]) -> list[Any]:
    for path in DOCUMENT_SOURCE_PATHS:
        value = _extract_path(native, path)
        if not _is_empty(value):
            return _as_list(value)
    return []


def _extract_original_documents(record: UnifiedRecord) -> list[Any]:
    native = record.native or {}
    generic = _extract_generic_original_documents(native)
    if generic:
        return generic

    if record.dataset == "docvqa":
        return [
            {
                "ocr_results": native.get("ocr_results"),
                "other_metadata": native.get("other_metadata"),
            }
        ]
    if record.dataset == "chartqa":
        return [
            {
                "table": native.get("table"),
                "image": native.get("image"),
                "imgname": native.get("imgname"),
                "type": native.get("type"),
            }
        ]
    if record.dataset == "scigraphqa":
        return [
            {
                "image_file": native.get("image_file"),
                "caption": native.get("caption"),
                "abstract": native.get("abstract"),
                "first_mention": native.get("first_mention"),
                "response": native.get("response"),
            }
        ]
    if record.dataset == "scirgen_geo":
        return [native.get("context")]
    if record.dataset == "mrag_bench":
        return [
            {
                "image_type": native.get("image_type"),
                "scenario": native.get("scenario"),
                "source": native.get("source"),
                "aspect": native.get("aspect"),
                "image": native.get("image"),
            }
        ]
    if record.dataset == "spiqa":
        return [native.get("figure")]
    if record.dataset == "finragbench_v":
        return _as_list(native.get("qrels"))
    return []


def _align_original_documents(record: UnifiedRecord) -> list[Any]:
    originals = _extract_original_documents(record)
    count = max(len(record.documents), 1)
    if not originals:
        return [None] * count
    if len(originals) == len(record.documents):
        return originals
    if len(originals) == 1:
        return originals * count
    if len(originals) < count:
        return originals + [None] * (count - len(originals))
    return originals[:count]


def _infer_document_modality(original: Any, normalized: dict[str, Any]) -> str:
    metadata = normalized.get("metadata") or {}
    if isinstance(original, dict):
        keys = set(original.keys())
        if "ocr_results" in keys or "image" in keys:
            return "image"
        if "table" in keys or {"header", "rows"}.issubset(keys):
            return "table"
        if "qrels" in keys:
            return "reference"
    if metadata.get("archive_member") or metadata.get("archive_path"):
        return "archive_reference"
    if metadata.get("path"):
        return "file_reference"
    if normalized.get("text"):
        return "text"
    return "unknown"


def _build_program_access(record: UnifiedRecord) -> dict[str, Any]:
    return {
        "module": "mmrag.data",
        "call": "LocalDatasetCatalog().open_unified(dataset, artifact_name=artifact).get(index, split=split)",
        "arguments": {
            "dataset": record.dataset,
            "artifact": record.artifact,
            "split": record.split,
            "index": record.index,
        },
    }


def _build_document_access(
    record: UnifiedRecord,
    normalized: dict[str, Any],
    original: Any,
    document_index: int,
) -> dict[str, Any]:
    metadata = normalized.get("metadata") or {}
    access: dict[str, Any] = {
        "kind": "embedded",
        "dataset": record.dataset,
        "artifact": record.artifact,
        "split": record.split,
        "record_index": record.index,
        "document_index": document_index,
        "doc_id": normalized.get("doc_id"),
    }
    if metadata.get("archive_path") or metadata.get("archive_member"):
        access["kind"] = "archive_member"
        access["archive_path"] = metadata.get("archive_path")
        access["archive_member"] = metadata.get("archive_member")
    elif metadata.get("path"):
        access["kind"] = "file_path"
        access["path"] = metadata.get("path")
    elif original is None and not normalized.get("text"):
        access["kind"] = "programmatic_fallback"
        access["program"] = _build_program_access(record)
    return access


def _build_documents(record: UnifiedRecord) -> list[dict[str, Any]]:
    normalized_docs = list(record.documents or [])
    if not normalized_docs:
        normalized_docs = [{"text": None, "title": None, "doc_id": None, "metadata": {}}]
    originals = _align_original_documents(record)
    documents: list[dict[str, Any]] = []
    for index, normalized in enumerate(normalized_docs):
        original = originals[index] if index < len(originals) else None
        document_uid = f"{record.dataset}:{record.artifact}:{record.split}:{record.index}:doc:{index}"
        documents.append(
            {
                "document_uid": document_uid,
                "document_id": normalized.get("doc_id") or document_uid,
                "document_index": index,
                "modality_hint": _infer_document_modality(original, normalized),
                "normalized": _safe_json_value(normalized),
                "original": _safe_json_value(original),
                "access": _build_document_access(record, normalized, original, index),
            }
        )
    return documents


def _collect_trace_ids(
    native: dict[str, Any],
    selected_row: dict[str, Any],
    documents: list[dict[str, Any]],
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    trace_ids: dict[str, Any] = {
        "selected_record_id": selected_row.get("record_id"),
    }
    for key in TRACE_ID_KEYS:
        value = native.get(key)
        if not _is_empty(value):
            trace_ids[key] = _safe_json_value(value)
    other_metadata = native.get("other_metadata")
    if isinstance(other_metadata, dict):
        for key in ("doc_id", "image", "ucsf_document_id"):
            value = other_metadata.get(key)
            if not _is_empty(value):
                trace_ids[f"other_metadata.{key}"] = _safe_json_value(value)
    doc_ids = [doc.get("document_id") for doc in documents if doc.get("document_id")]
    if doc_ids:
        trace_ids["document_ids"] = doc_ids
    if extra:
        for key, value in extra.items():
            if not _is_empty(value):
                trace_ids[key] = _safe_json_value(value)
    return trace_ids


def _parse_int(text: str) -> int:
    return int(text.strip())


class SelectedQueryUnifiedExporter:
    def __init__(self, catalog: LocalDatasetCatalog | None = None) -> None:
        self.catalog = catalog or LocalDatasetCatalog()
        self._view_cache: dict[tuple[str, str], Any] = {}
        self._native_key_index_cache: dict[tuple[str, str, str, str], dict[str, int]] = {}
        self._resolved_record_cache: dict[tuple[str, str, str, str], tuple[UnifiedRecord, dict[str, Any]]] = {}

    @staticmethod
    def _project_root() -> Path:
        return Path(__file__).resolve().parents[3]

    @staticmethod
    def _normalize_whitespace(value: str) -> str:
        return " ".join(str(value).split())

    def _detokenize(self, tokens: list[str]) -> str:
        if not tokens:
            return ""
        text = " ".join(tokens)
        text = re.sub(r"\s+([,.;:!?%])", r"\1", text)
        text = re.sub(r"([\(\[\{])\s+", r"\1", text)
        text = re.sub(r"\s+([\)\]\}])", r"\1", text)
        text = re.sub(r"\s+'\s+", "'", text)
        return self._normalize_whitespace(text)

    def _extract_nq_answer(self, row: dict[str, Any]) -> str:
        annotations = row.get("annotations") or {}
        short_answers = annotations.get("short_answers") or []
        for item in short_answers:
            texts = item.get("text") or []
            for text in texts:
                answer = _to_text(text)
                if answer:
                    return answer
        yes_no = annotations.get("yes_no_answer") or []
        for item in yes_no:
            if item in (0, "NO"):
                return "No"
            if item in (1, "YES"):
                return "Yes"
        return ""

    def _extract_nq_document_snippet(self, row: dict[str, Any], max_tokens: int = 120) -> str:
        document = row.get("document") or {}
        token_block = document.get("tokens") or {}
        tokens = token_block.get("token") or []
        is_html = token_block.get("is_html") or [False] * len(tokens)
        long_candidates = row.get("long_answer_candidates") or {}
        start_tokens = long_candidates.get("start_token") or []
        end_tokens = long_candidates.get("end_token") or []
        top_level = long_candidates.get("top_level") or []

        candidate_index = None
        annotations = row.get("annotations") or {}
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
            return self._detokenize(selected[:max_tokens])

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
        return self._detokenize(selected_tokens)

    def _prime_natural_questions(self, split: str, record_ids: set[str]) -> None:
        missing = {
            record_id
            for record_id in record_ids
            if ("natural_questions", "qa", split, record_id) not in self._resolved_record_cache
        }
        if not missing:
            return

        try:
            import pyarrow.dataset as ds
        except ImportError as exc:
            raise RuntimeError("pyarrow is required for Natural Questions filtered export.") from exc

        split_dir_name = "default" if split == "train" else "dev"
        split_dir = self._project_root() / "data" / "raw" / "natural_questions" / "qa" / split_dir_name
        dataset = ds.dataset(str(split_dir), format="parquet")
        native_id_to_record_id = {record_id[len("nq_") :]: record_id for record_id in missing}
        table = dataset.to_table(
            filter=ds.field("id").isin(sorted(native_id_to_record_id)),
            columns=["id", "document", "question", "long_answer_candidates", "annotations"],
        )
        for row in table.to_pylist():
            native_id = str(row.get("id"))
            record_id = native_id_to_record_id.get(native_id)
            if record_id is None:
                continue
            document = row.get("document") or {}
            stable_index = int(hashlib.sha1(native_id.encode("utf-8")).hexdigest()[:12], 16)
            record = UnifiedRecord(
                dataset="natural_questions",
                artifact="qa",
                split=split,
                index=stable_index,
                query=_to_text((row.get("question") or {}).get("text")),
                documents=[
                    {
                        "text": self._extract_nq_document_snippet(row),
                        "title": _to_text(document.get("title")),
                        "doc_id": _to_text(document.get("url")) or native_id,
                        "metadata": {
                            "url": document.get("url"),
                            "source_file": None,
                            "native_id": native_id,
                        },
                    }
                ],
                answer=self._extract_nq_answer(row),
                native=row,
            )
            self._resolved_record_cache[("natural_questions", "qa", split, record_id)] = (
                record,
                {
                    "resolution_method": "native_id_filter",
                    "native_id": native_id,
                },
            )
            missing.remove(record_id)

        if missing:
            missing_text = ", ".join(sorted(missing)[:5])
            raise KeyError(f"Natural Questions record ids not found: {missing_text}")

    def prime_selected_rows(self, selected_rows: list[dict[str, Any]]) -> None:
        natural_questions_by_split: dict[str, set[str]] = {}
        for row in selected_rows:
            if row.get("dataset") != "natural_questions" or row.get("artifact") != "qa":
                continue
            split = str(row.get("split"))
            record_id = str(row.get("record_id"))
            natural_questions_by_split.setdefault(split, set()).add(record_id)
        for split, record_ids in natural_questions_by_split.items():
            self._prime_natural_questions(split, record_ids)

    def _view(self, dataset: str, artifact: str) -> Any:
        key = (dataset, artifact)
        if key not in self._view_cache:
            self._view_cache[key] = self.catalog.open_unified(dataset, artifact_name=artifact)
        return self._view_cache[key]

    def _build_native_lookup(
        self,
        dataset: str,
        artifact: str,
        split: str,
        native_key: str,
    ) -> dict[str, int]:
        cache_key = (dataset, artifact, split, native_key)
        cached = self._native_key_index_cache.get(cache_key)
        if cached is not None:
            return cached
        view = self._view(dataset, artifact)
        lookup: dict[str, int] = {}
        for record in view.iter_records(split=split):
            native = record.native or {}
            value = native.get(native_key)
            text = _to_text(value)
            if text is not None:
                lookup[text] = record.index
        self._native_key_index_cache[cache_key] = lookup
        return lookup

    def _resolve_generic_record(self, dataset: str, artifact: str, split: str, record_id: str) -> tuple[UnifiedRecord, dict[str, Any]]:
        prefix = f"{dataset}_{artifact}_{split}_"
        if not record_id.startswith(prefix):
            raise KeyError(record_id)
        suffix = record_id[len(prefix) :]
        record = self._view(dataset, artifact).get(_parse_int(suffix), split=split)
        return record, {"resolution_method": "generic_record_index"}

    def _resolve_natural_questions(self, split: str, record_id: str) -> tuple[UnifiedRecord, dict[str, Any]]:
        native_id = record_id[len("nq_") :]
        index = self._build_native_lookup("natural_questions", "qa", split, "id")[native_id]
        record = self._view("natural_questions", "qa").get(index, split=split)
        return record, {"resolution_method": "native_id_lookup", "native_id": native_id}

    def _resolve_housing_questions(self, split: str, record_id: str) -> tuple[UnifiedRecord, dict[str, Any]]:
        native_idx = record_id[len("housing_") :]
        index = self._build_native_lookup("housing_qa", "questions_aux", split, "idx")[native_idx]
        record = self._view("housing_qa", "questions_aux").get(index, split=split)
        return record, {"resolution_method": "native_idx_lookup", "native_idx": native_idx}

    def _resolve_scigraphqa(
        self,
        dataset: str,
        artifact: str,
        split: str,
        record_id: str,
    ) -> tuple[UnifiedRecord, dict[str, Any]]:
        prefix = f"{dataset}_{artifact}_{split}_"
        if not record_id.startswith(prefix) or "_qa_" not in record_id:
            raise KeyError(record_id)
        base_suffix = record_id[len(prefix) :]
        index_text, qa_index_text = base_suffix.rsplit("_qa_", 1)
        record = self._view(dataset, artifact).get(_parse_int(index_text), split=split)
        qa_index = _parse_int(qa_index_text)
        qa_pairs = record.native.get("q_a_pairs") or []
        if qa_index >= len(qa_pairs):
            raise IndexError(f"scigraphqa qa_index out of range: {record_id}")
        pair = qa_pairs[qa_index]
        question = None
        answer = None
        if isinstance(pair, dict):
            question = _to_text(pair.get("question"))
            answer = _to_text(pair.get("answer"))
        elif isinstance(pair, (list, tuple)) and len(pair) >= 2:
            question = _to_text(pair[0])
            answer = _to_text(pair[1])
        return record, {
            "resolution_method": "scigraphqa_qa_pair",
            "qa_index": qa_index,
            "resolved_query": question,
            "resolved_answer": answer,
            "native_target": _safe_json_value(pair),
        }

    def _resolve_scirgen_geo(
        self,
        dataset: str,
        artifact: str,
        split: str,
        record_id: str,
    ) -> tuple[UnifiedRecord, dict[str, Any]]:
        prefix = f"{dataset}_{split}_"
        if not record_id.startswith(prefix):
            raise KeyError(record_id)
        suffix = record_id[len(prefix) :]
        index_text, item_index_text = suffix.rsplit("_", 1)
        record = self._view(dataset, artifact).get(_parse_int(index_text), split=split)
        target_index = _parse_int(item_index_text)
        native = record.native or {}
        query_map = native.get("query") or {}
        current_index = 0
        for category, items in query_map.items():
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                if current_index == target_index:
                    question = _to_text(item.get("QuestionEn")) or _to_text(item.get("QuestionCn"))
                    answer = _to_text(item.get("AnswerEn")) or _to_text(item.get("AnswerCn"))
                    return record, {
                        "resolution_method": "scirgen_geo_query_item",
                        "item_index": target_index,
                        "question_category": category,
                        "resolved_query": question,
                        "resolved_answer": answer,
                        "native_target": _safe_json_value(item),
                    }
                current_index += 1
        raise IndexError(f"scirgen_geo item_index out of range: {record_id}")

    def resolve_selected_row(self, selected_row: dict[str, Any]) -> tuple[UnifiedRecord, dict[str, Any]]:
        dataset = str(selected_row["dataset"])
        artifact = str(selected_row["artifact"])
        split = str(selected_row["split"])
        record_id = str(selected_row["record_id"])
        cache_key = (dataset, artifact, split, record_id)
        cached = self._resolved_record_cache.get(cache_key)
        if cached is not None:
            return cached

        if dataset == "natural_questions" and record_id.startswith("nq_"):
            return self._resolve_natural_questions(split, record_id)
        if dataset == "housing_qa" and artifact == "questions_aux" and record_id.startswith("housing_"):
            return self._resolve_housing_questions(split, record_id)
        if dataset == "scigraphqa" and "_qa_" in record_id:
            return self._resolve_scigraphqa(dataset, artifact, split, record_id)
        if dataset == "scirgen_geo":
            return self._resolve_scirgen_geo(dataset, artifact, split, record_id)
        return self._resolve_generic_record(dataset, artifact, split, record_id)

    def build_record(self, selected_row: dict[str, Any]) -> FilteredUnifiedRecord:
        record, resolved = self.resolve_selected_row(selected_row)
        resolved_query = resolved.get("resolved_query")
        resolved_answer = resolved.get("resolved_answer", record.answer)
        selected_query = _to_text(selected_row.get("query"))
        query = resolved_query if resolved_query is not None else (record.query or selected_query)
        documents = _build_documents(record)
        source_name = str(selected_row.get("source_name") or f"{record.dataset}_{record.artifact}")
        selection_index = int(selected_row.get("selection_index", -1))
        qad_id = f"qad::{source_name}::{selection_index:06d}"
        qa_id = f"qa::{record.dataset}::{record.artifact}::{record.split}::{selected_row['record_id']}"

        native = _safe_json_value(record.native or {})
        trace_ids = _collect_trace_ids(
            record.native or {},
            selected_row=selected_row,
            documents=documents,
            extra={
                "record_index": record.index,
                "selection_index": selection_index,
                "native_id": resolved.get("native_id"),
                "native_idx": resolved.get("native_idx"),
                "qa_index": resolved.get("qa_index"),
                "item_index": resolved.get("item_index"),
            },
        )

        selection = {
            "source_name": source_name,
            "selection_index": selection_index,
            "cluster_id": selected_row.get("cluster_id"),
            "representative_rank": selected_row.get("representative_rank"),
            "pass": selected_row.get("pass"),
            "confidence": selected_row.get("confidence"),
            "context_dependency_type": selected_row.get("context_dependency_type"),
            "cot": selected_row.get("cot"),
            "source_jsonl": selected_row.get("source_jsonl"),
        }
        provenance = {
            "source_record_id": selected_row.get("record_id"),
            "resolution_method": resolved.get("resolution_method"),
            "unified_record": {
                "dataset": record.dataset,
                "artifact": record.artifact,
                "split": record.split,
                "index": record.index,
            },
            "sub_record": {
                "qa_index": resolved.get("qa_index"),
                "item_index": resolved.get("item_index"),
                "question_category": resolved.get("question_category"),
            },
            "trace_ids": trace_ids,
            "native_target": resolved.get("native_target"),
        }

        return FilteredUnifiedRecord(
            qad_id=qad_id,
            qa_id=qa_id,
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=query,
            answer=resolved_answer,
            documents=documents,
            selection=_safe_json_value(selection),
            provenance=_safe_json_value(provenance),
            native_record=native,
        )


def export_selected_query_unified_dataset(
    results_root: str | Path,
    output_dir: str | Path,
    *,
    include_sources: set[str] | None = None,
    limit_per_source: int | None = None,
) -> dict[str, Any]:
    results_root = Path(results_root).resolve()
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    exporter = SelectedQueryUnifiedExporter()
    selected_paths = sorted(results_root.glob("*/selected_queries.jsonl"))
    if include_sources:
        selected_paths = [path for path in selected_paths if path.parent.name in include_sources]

    manifest: dict[str, Any] = {
        "results_root": str(results_root),
        "output_dir": str(output_dir),
        "schema_version": "filtered_unified_v1",
        "record_fields": [
            "qad_id",
            "qa_id",
            "dataset",
            "artifact",
            "split",
            "query",
            "answer",
            "documents",
            "selection",
            "provenance",
            "native_record",
        ],
        "document_fields": [
            "document_uid",
            "document_id",
            "document_index",
            "modality_hint",
            "normalized",
            "original",
            "access",
        ],
        "datasets": [],
    }

    all_rows: list[dict[str, Any]] = []
    for selected_path in selected_paths:
        source_name = selected_path.parent.name
        summary_path = selected_path.parent / "summary.json"
        summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
        selected_rows = _read_jsonl(selected_path)
        if limit_per_source is not None:
            selected_rows = selected_rows[:limit_per_source]
        exporter.prime_selected_rows(selected_rows)

        exported_rows = [exporter.build_record(row).to_dict() for row in selected_rows]
        dataset_output = output_dir / "datasets" / f"{source_name}.jsonl"
        _write_jsonl(dataset_output, exported_rows)

        dataset_manifest = {
            "source_name": source_name,
            "dataset": summary.get("dataset") or (selected_rows[0].get("dataset") if selected_rows else None),
            "artifact": summary.get("artifact") or (selected_rows[0].get("artifact") if selected_rows else None),
            "selected_queries_path": str(selected_path),
            "summary_path": str(summary_path) if summary_path.exists() else None,
            "selected_count": len(selected_rows),
            "exported_count": len(exported_rows),
            "output_jsonl": str(dataset_output),
        }
        manifest["datasets"].append(dataset_manifest)
        all_rows.extend(exported_rows)

    all_output = output_dir / "all_records.jsonl"
    _write_jsonl(all_output, all_rows)
    manifest["all_records_jsonl"] = str(all_output)
    manifest["total_records"] = len(all_rows)
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def finalize_selected_query_unified_dataset(
    output_dir: str | Path,
    *,
    results_root: str | Path | None = None,
) -> dict[str, Any]:
    output_dir = Path(output_dir).resolve()
    datasets_dir = output_dir / "datasets"
    if not datasets_dir.exists():
        raise FileNotFoundError(f"Missing datasets directory: {datasets_dir}")

    resolved_results_root = Path(results_root).resolve() if results_root is not None else None
    dataset_paths = sorted(datasets_dir.glob("*.jsonl"))
    manifest: dict[str, Any] = {
        "results_root": str(resolved_results_root) if resolved_results_root is not None else None,
        "output_dir": str(output_dir),
        "schema_version": "filtered_unified_v1",
        "record_fields": [
            "qad_id",
            "qa_id",
            "dataset",
            "artifact",
            "split",
            "query",
            "answer",
            "documents",
            "selection",
            "provenance",
            "native_record",
        ],
        "document_fields": [
            "document_uid",
            "document_id",
            "document_index",
            "modality_hint",
            "normalized",
            "original",
            "access",
        ],
        "datasets": [],
    }

    all_records_path = output_dir / "all_records.jsonl"
    total_records = 0
    with all_records_path.open("w", encoding="utf-8") as all_handle:
        for dataset_path in dataset_paths:
            source_name = dataset_path.stem
            exported_count = 0
            first_row: dict[str, Any] | None = None
            with dataset_path.open("r", encoding="utf-8") as dataset_handle:
                for line in dataset_handle:
                    if not line.strip():
                        continue
                    all_handle.write(line)
                    exported_count += 1
                    if first_row is None:
                        first_row = json.loads(line)

            dataset_slug = first_row.get("dataset") if first_row else None
            artifact_name = first_row.get("artifact") if first_row else None
            selected_path = (
                resolved_results_root / source_name / "selected_queries.jsonl"
                if resolved_results_root is not None
                else None
            )
            summary_path = (
                resolved_results_root / source_name / "summary.json"
                if resolved_results_root is not None
                else None
            )
            selected_count = None
            if selected_path is not None and selected_path.exists():
                with selected_path.open("r", encoding="utf-8") as handle:
                    selected_count = sum(1 for line in handle if line.strip())
            if summary_path is not None and summary_path.exists():
                summary = json.loads(summary_path.read_text(encoding="utf-8"))
                dataset_slug = dataset_slug or summary.get("dataset")
                artifact_name = artifact_name or summary.get("artifact")

            manifest["datasets"].append(
                {
                    "source_name": source_name,
                    "dataset": dataset_slug,
                    "artifact": artifact_name,
                    "selected_queries_path": str(selected_path) if selected_path is not None else None,
                    "summary_path": str(summary_path) if summary_path is not None and summary_path.exists() else None,
                    "selected_count": selected_count,
                    "exported_count": exported_count,
                    "output_jsonl": str(dataset_path),
                    "counts_match": selected_count == exported_count if selected_count is not None else None,
                    "sample_qad_id": first_row.get("qad_id") if first_row else None,
                }
            )
            total_records += exported_count

    manifest["all_records_jsonl"] = str(all_records_path)
    manifest["total_records"] = total_records
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
