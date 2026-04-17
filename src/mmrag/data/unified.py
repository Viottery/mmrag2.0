from __future__ import annotations

import ast
import csv
import json
import pickletools
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from .access import DatasetHandle, LocalDatasetCatalog


QUERY_PATHS = [
    ("query",),
    ("question",),
    ("que",),
    ("question", "text"),
    ("claim",),
]
ANSWER_PATHS = [
    ("answer",),
    ("answers",),
    ("ans",),
    ("label",),
    ("annotations", "short_answers", "text"),
    ("short_answers", "text"),
    ("evidence_label",),
    ("boolean",),
    ("link",),
]
DOCUMENT_PATHS = [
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
DEFAULT_SPLIT_PREFERENCE = ("train", "validation", "test", "dev", "train_val", "queries", "data")


@dataclass(frozen=True)
class UnifiedRecord:
    dataset: str
    artifact: str
    split: str
    index: int
    query: str | None
    documents: list[dict[str, Any]]
    answer: Any
    native: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset": self.dataset,
            "artifact": self.artifact,
            "split": self.split,
            "index": self.index,
            "query": self.query,
            "documents": self.documents,
            "answer": self.answer,
            "native": self.native,
        }


@dataclass(frozen=True)
class UnifiedDatasetInfo:
    dataset: str
    artifact: str
    completeness: str
    access_mode: str
    load_mode: str
    available_splits: list[str]
    split_counts: dict[str, int]
    total_count: int
    native_structure: dict[str, Any]
    issues: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset": self.dataset,
            "artifact": self.artifact,
            "completeness": self.completeness,
            "access_mode": self.access_mode,
            "load_mode": self.load_mode,
            "available_splits": self.available_splits,
            "split_counts": self.split_counts,
            "total_count": self.total_count,
            "native_structure": self.native_structure,
            "issues": self.issues,
        }


def _flatten(value: Any) -> list[Any]:
    if isinstance(value, list):
        items: list[Any] = []
        for item in value:
            items.extend(_flatten(item))
        return items
    return [value]


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if value == "":
        return True
    if isinstance(value, list):
        return all(_is_empty(item) for item in value)
    return False


def _to_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        parts = [_to_text(item) for item in _flatten(value)]
        parts = [part for part in parts if part]
        if parts:
            return "\n".join(parts)
    return None


def _normalize_answer_value(value: Any) -> Any:
    if _is_empty(value):
        return []
    if isinstance(value, list):
        parts = [_to_text(item) for item in _flatten(value)]
        normalized = [part for part in parts if part]
        if not normalized:
            return []
        return normalized[0] if len(normalized) == 1 else normalized
    text = _to_text(value)
    if text is not None:
        return text
    return value


def _maybe_literal(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not text:
        return value
    if text[0] not in "[{(":
        return value
    try:
        return ast.literal_eval(text)
    except Exception:
        return value


def _extract_path(payload: Any, path: tuple[str, ...]) -> Any:
    current = payload
    for key in path:
        if isinstance(current, dict):
            current = current.get(key)
            continue
        if isinstance(current, list):
            values = [_extract_path(item, (key,)) for item in current]
            current = [value for value in values if not _is_empty(value)]
            continue
        return None
    return current


def _first_non_empty(payload: dict[str, Any], paths: list[tuple[str, ...]]) -> Any:
    for path in paths:
        value = _extract_path(payload, path)
        if not _is_empty(value):
            return value
    return None


def _normalize_document(candidate: Any) -> list[dict[str, Any]]:
    if _is_empty(candidate):
        return []

    if isinstance(candidate, list):
        docs: list[dict[str, Any]] = []
        for item in candidate:
            docs.extend(_normalize_document(item))
        return docs

    if isinstance(candidate, str):
        return [{"text": candidate, "title": None, "doc_id": None, "metadata": {}}]

    if isinstance(candidate, dict):
        if set(candidate.keys()).issubset({"bytes", "path"}) and candidate:
            path = _to_text(candidate.get("path"))
            byte_length = len(candidate.get("bytes") or b"")
            return [
                {
                    "text": None,
                    "title": path,
                    "doc_id": path,
                    "metadata": {"path": path, "byte_length": byte_length},
                }
            ]
        text = (
            _to_text(candidate.get("text"))
            or _to_text(candidate.get("html"))
            or _to_text(candidate.get("caption"))
            or _to_text(candidate.get("abstract"))
            or _to_text(candidate.get("content"))
            or _to_text(candidate.get("Raw content"))
            or _to_text(candidate.get("content"))
        )
        if text is None and "header" in candidate and "rows" in candidate:
            header = candidate.get("header") or []
            rows = candidate.get("rows") or []
            header_line = "\t".join(str(item) for item in header)
            row_lines = ["\t".join(str(item) for item in row) for row in rows[:64]]
            text = "\n".join(line for line in [header_line, *row_lines] if line).strip() or None
        title = (
            _to_text(candidate.get("title"))
            or _to_text(candidate.get("name"))
            or _to_text(candidate.get("citation"))
        )
        doc_id = (
            _to_text(candidate.get("id"))
            or _to_text(candidate.get("doc_id"))
            or _to_text(candidate.get("version_id"))
            or _to_text(candidate.get("reference"))
            or _to_text(candidate.get("corpus-id"))
        )
        metadata = {
            key: value
            for key, value in candidate.items()
            if key not in {"text", "html", "caption", "abstract", "content", "title", "name", "citation", "id", "doc_id", "version_id", "reference", "corpus-id"}
        }
        if text is None and title is None and doc_id is None and metadata:
            try:
                text = json.dumps(candidate, ensure_ascii=False)
            except Exception:
                text = repr(candidate)
        return [{"text": text, "title": title, "doc_id": doc_id, "metadata": metadata}]

    return [{"text": str(candidate), "title": None, "doc_id": None, "metadata": {}}]


def _normalize_generic_record(
    dataset: str,
    artifact: str,
    split: str,
    index: int,
    row: dict[str, Any],
) -> UnifiedRecord:
    query = _to_text(_first_non_empty(row, QUERY_PATHS))

    answer = _first_non_empty(row, ANSWER_PATHS)
    if isinstance(answer, list):
        flat = [item for item in _flatten(answer) if not _is_empty(item)]
        answer = flat if len(flat) != 1 else flat[0]

    documents: list[dict[str, Any]] = []
    for path in DOCUMENT_PATHS:
        value = _extract_path(row, path)
        if _is_empty(value):
            continue
        documents = _normalize_document(value)
        if documents:
            break

    if not documents:
        row_as_document = {
            "text": _to_text(row.get("text")) or _to_text(row.get("abstract")) or _to_text(row.get("content")),
            "title": _to_text(row.get("title")) or _to_text(row.get("name")),
            "doc_id": _to_text(row.get("doc_id")) or _to_text(row.get("document_url")),
            "metadata": {
                key: value
                for key, value in row.items()
                if key
                not in {
                    "text",
                    "abstract",
                    "content",
                    "title",
                    "name",
                    "doc_id",
                    "document_url",
                    "query",
                    "question",
                    "answer",
                    "answers",
                    "documents",
                    "retrieved_documents",
                }
            },
        }
        if not _is_empty(row_as_document["text"]) or not _is_empty(row_as_document["title"]) or not _is_empty(row_as_document["doc_id"]):
            documents = [row_as_document]

    return UnifiedRecord(
        dataset=dataset,
        artifact=artifact,
        split=split,
        index=index,
        query=query,
        documents=documents,
        answer=answer,
        native=row,
    )


def _iter_omnieval_json_rows(file_path: Path) -> Iterator[dict[str, Any]]:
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


def _extract_pickle_text_fields(file_path: Path) -> dict[str, str]:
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


def _flatten_pdf_mvqa_document(
    document_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    page_info = payload.get("page_info") or {}
    ordered_pages = sorted(page_info.items(), key=lambda item: item[0])
    page_texts: list[str] = []
    page_object_counts: dict[str, int] = {}
    page_classes: dict[str, list[str]] = {}

    for page_no, page_payload in ordered_pages:
        objects = page_payload.get("objects") if isinstance(page_payload, dict) else None
        if not isinstance(objects, dict):
            continue
        page_object_counts[str(page_no)] = len(objects)
        class_names: list[str] = []
        object_texts: list[str] = []
        for object_id, obj_payload in sorted(objects.items(), key=lambda item: item[0]):
            if not isinstance(obj_payload, dict):
                continue
            class_name = _to_text(obj_payload.get("class"))
            if class_name:
                class_names.append(class_name)
            text = _to_text(obj_payload.get("text"))
            if text:
                object_texts.append(text)
        if class_names:
            page_classes[str(page_no)] = class_names
        if object_texts:
            page_texts.append(f"[Page {page_no}]\n" + "\n".join(object_texts))

    return {
        "document_id": document_id,
        "page_count": len(page_info),
        "page_numbers": [page_no for page_no, _ in ordered_pages],
        "page_object_counts": page_object_counts,
        "page_classes": page_classes,
        "text": "\n\n".join(page_texts),
    }


class UnifiedDatasetView:
    def __init__(self, handle: DatasetHandle) -> None:
        self.handle = handle
        self.audit = handle.audit
        self._split_cache: dict[str, Any] = {}
        self._count_cache: dict[str, int] = {}
        self._schema_cache: dict[str, dict[str, Any]] = {}
        self._info_cache: UnifiedDatasetInfo | None = None

    def _default_split(self) -> str:
        split_names = self.split_names()
        if not split_names:
            return "data"
        for preferred in DEFAULT_SPLIT_PREFERENCE:
            if preferred in split_names:
                return preferred
        return split_names[0]

    def split_names(self) -> list[str]:
        if self.audit.dataset == "pdf_mvqa" and self.audit.artifact == "structured_documents":
            split_dirs = [
                path.name
                for path in sorted(self.handle.path.iterdir())
                if path.is_dir() and not path.name.startswith(".")
            ]
            return split_dirs
        if self.audit.dataset == "finragbench_v":
            return ["queries"]
        if self.audit.dataset == "lc_quad_2":
            return ["train", "test"]
        if self.audit.dataset == "omnieval":
            if self.audit.artifact == "corpus":
                return ["data"]
            split_dirs = [
                path.name
                for path in sorted(self.handle.path.iterdir())
                if path.is_dir() and not path.name.startswith(".")
            ]
            return split_dirs
        split_names = self.handle.split_names()
        if split_names:
            return split_names
        if self.audit.load_mode == "path":
            return []
        return ["data"]

    def _load_generic_source(self) -> Any:
        if self.audit.can_load_structured or self.audit.data_files:
            return self.handle.load_structured()
        raise RuntimeError(
            f"Artifact '{self.audit.dataset}:{self.audit.artifact}' does not expose a structured source for unified access."
        )

    def _hf_saved_dataset_info(self, split: str) -> dict[str, Any] | None:
        info_path = self.handle.path / "hf_saved" / split / "dataset_info.json"
        if not info_path.exists():
            return None
        try:
            return json.loads(info_path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def _metadata_count(self, split: str) -> int | None:
        if self.audit.dataset == "pdf_mvqa" and self.audit.artifact == "structured_documents":
            return len(self._split_source(split))
        if self.audit.dataset == "finragbench_v":
            if split != "queries":
                return 0
            queries_files = self.audit.data_files.get("queries", [])
            total = 0
            for file_path in queries_files:
                with Path(file_path).open("r", encoding="utf-8") as handle:
                    payload = json.load(handle)
                if isinstance(payload, list):
                    total += len(payload)
            return total

        if self.audit.dataset == "omnieval":
            if self.audit.artifact == "corpus":
                return sum(1 for _ in self.handle.path.rglob("*.pkl"))
            if self.audit.artifact == "qa":
                total = 0
                for file_path in sorted((self.handle.path / split).rglob("*.jsonl")):
                    for _ in _iter_omnieval_json_rows(file_path):
                        total += 1
                return total

        if self.audit.load_mode == "hf_saved":
            info = self._hf_saved_dataset_info(split)
            if not info:
                return None
            split_meta = info.get("splits", {}).get(split)
            if isinstance(split_meta, dict) and isinstance(split_meta.get("num_examples"), int):
                return split_meta["num_examples"]
            return None

        paths = self.audit.data_files.get(split, [])
        if not paths:
            return None

        suffixes = {Path(path).suffix.lower() for path in paths}
        if suffixes == {".parquet"}:
            try:
                import pyarrow.parquet as pq
            except ImportError:
                return None
            total = 0
            for path in paths:
                total += pq.ParquetFile(path).metadata.num_rows
            return total

        if suffixes == {".jsonl"}:
            total = 0
            for path in paths:
                with Path(path).open("r", encoding="utf-8") as handle:
                    for line in handle:
                        if line.strip():
                            total += 1
            return total

        if suffixes == {".csv"} or suffixes == {".tsv"}:
            csv.field_size_limit(sys.maxsize)
            delimiter = "\t" if suffixes == {".tsv"} else ","
            total = 0
            for path in paths:
                with Path(path).open("r", encoding="utf-8", newline="") as handle:
                    reader = csv.reader(handle, delimiter=delimiter)
                    try:
                        next(reader)
                    except StopIteration:
                        continue
                    total += sum(1 for _ in reader)
            return total

        return None

    def _metadata_schema(self, split: str) -> dict[str, Any] | None:
        if self.audit.dataset == "pdf_mvqa":
            if self.audit.artifact == "qa_pairs":
                return {
                    "fields": [
                        "Unnamed: 0",
                        "id",
                        "question",
                        "answer_objt_id",
                        "document_id",
                        "page_rage",
                        "context",
                    ]
                }
            if self.audit.artifact == "structured_documents":
                return {
                    "fields": [
                        "document_id",
                        "page_count",
                        "page_numbers",
                        "page_object_counts",
                        "page_classes",
                        "text",
                    ]
                }
        if self.audit.dataset == "finragbench_v":
            return {
                "fields": [
                    "query-id",
                    "query",
                    "answer",
                    "category",
                    "answer_type",
                    "from_pages",
                    "language",
                    "qrels",
                ]
            }
        if self.audit.dataset == "omnieval":
            if self.audit.artifact == "corpus":
                return {
                    "fields": [
                        "file_name",
                        "title",
                        "text",
                        "creation_date",
                        "last_modified_date",
                        "source_file",
                    ]
                }
            return {
                "fields": [
                    "question",
                    "answer",
                    "relevant_passage",
                    "topic_name",
                    "task_name",
                    "source_file",
                ]
            }
        if self.audit.dataset == "barexam_qa":
            if self.audit.artifact == "passages":
                return {
                    "fields": [
                        "idx",
                        "source",
                        "faiss_id",
                        "case_id",
                        "absolute_paragraph_id",
                        "opinion_id",
                        "relative_paragraph_id",
                        "text",
                    ]
                }
            return {
                "fields": [
                    "idx",
                    "dataset",
                    "example_id",
                    "prompt_id",
                    "source",
                    "subject",
                    "question_number",
                    "prompt",
                    "question",
                    "choice_a",
                    "choice_b",
                    "choice_c",
                    "choice_d",
                    "answer",
                    "gold_passage",
                    "gold_idx",
                    "gold_passage_row",
                ]
            }
        if self.audit.dataset == "lc_quad_2":
            return {
                "fields": [
                    "id",
                    "question",
                    "question_variants",
                    "language",
                    "answers",
                    "answer_available",
                    "answer_source",
                    "sparql",
                    "kg_source",
                    "uid",
                    "subgraph",
                    "template",
                    "template_id",
                    "template_index",
                    "sparql_wikidata",
                    "sparql_dbpedia18",
                    "paraphrased_question",
                    "NNQT_question",
                ]
            }

        if self.audit.load_mode == "hf_saved":
            info = self._hf_saved_dataset_info(split)
            if info and isinstance(info.get("features"), dict):
                return info["features"]

        paths = self.audit.data_files.get(split, [])
        if not paths:
            return None

        suffixes = {Path(path).suffix.lower() for path in paths}
        first_path = Path(paths[0])

        if suffixes == {".parquet"}:
            try:
                import pyarrow.parquet as pq
            except ImportError:
                return None
            schema = pq.ParquetFile(first_path).schema_arrow
            return {"fields": [{"name": field.name, "type": str(field.type)} for field in schema]}

        if suffixes == {".csv"} or suffixes == {".tsv"}:
            csv.field_size_limit(sys.maxsize)
            delimiter = "\t" if suffixes == {".tsv"} else ","
            with first_path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.reader(handle, delimiter=delimiter)
                header = next(reader, [])
            return {"fields": header}

        if suffixes == {".jsonl"}:
            with first_path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    if isinstance(row, dict):
                        return {"fields": sorted(row.keys())}
                    return {"type": type(row).__name__}
            return {"fields": []}

        return None

    def _load_spiqa_split(self, split: str) -> list[dict[str, Any]]:
        files = self.audit.data_files.get(split, [])
        rows: list[dict[str, Any]] = []
        for file_path in files:
            with Path(file_path).open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
            if not isinstance(payload, dict):
                continue
            for paper_key, paper in payload.items():
                figures = paper.get("all_figures", {})
                paper_id = paper.get("paper_id", paper_key)
                for qa_index, qa in enumerate(paper.get("qa", [])):
                    rows.append(
                        {
                            "paper_id": paper_id,
                            "paper_key": paper_key,
                            "question": qa.get("question"),
                            "answer": qa.get("answer"),
                            "explanation": qa.get("explanation"),
                            "reference": qa.get("reference"),
                            "figure": figures.get(qa.get("reference")),
                            "qa_index": qa_index,
                        }
                    )
        return rows

    def _split_file_pairs(self, split: str) -> tuple[Path | None, Path | None]:
        paths = [Path(path) for path in self.audit.data_files.get(split, [])]
        qa_file = next((path for path in paths if path.suffix.lower() == ".csv"), None)
        passage_file = next((path for path in paths if path.suffix.lower() == ".tsv"), None)
        return qa_file, passage_file

    def _load_barexam_split(self, split: str) -> list[dict[str, Any]]:
        csv.field_size_limit(sys.maxsize)
        qa_file, passage_file = self._split_file_pairs(split)
        passages_by_idx: dict[str, dict[str, Any]] = {}
        rows: list[dict[str, Any]] = []

        if passage_file and passage_file.exists():
            with passage_file.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle, delimiter="\t")
                for row in reader:
                    item = dict(row)
                    key = _to_text(item.get("idx"))
                    if key:
                        passages_by_idx[key] = item

        if self.audit.artifact == "passages":
            return list(passages_by_idx.values())

        if qa_file and qa_file.exists():
            with qa_file.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    item = dict(row)
                    gold_idx = _to_text(item.get("gold_idx"))
                    item["gold_passage_row"] = passages_by_idx.get(gold_idx or "")
                    rows.append(item)
        return rows

    def _load_lc_quad_split(self, split: str) -> list[dict[str, Any]]:
        zip_path = self.handle.path / "data.zip"
        member_name = f"data/{split}.json"
        with zipfile.ZipFile(zip_path) as archive:
            with archive.open(member_name) as handle:
                return json.load(handle)

    def _load_scifact_corpus_index(self) -> dict[str, dict[str, Any]]:
        cache_key = "__scifact_corpus_index__"
        cached = self._split_cache.get(cache_key)
        if isinstance(cached, dict):
            return cached

        corpus_handle = self.handle.catalog.open("scifact", artifact_name="corpus")
        loaded = corpus_handle.load_structured()
        split_name = next(iter(loaded.keys())) if hasattr(loaded, "keys") else None
        source = loaded[split_name] if split_name is not None else loaded

        corpus_index: dict[str, dict[str, Any]] = {}
        for row in source:
            item = dict(row)
            corpus_index[str(item.get("doc_id"))] = item
        self._split_cache[cache_key] = corpus_index
        return corpus_index

    def _load_finragbench_queries(self) -> list[dict[str, Any]]:
        queries_files = self.audit.data_files.get("queries", [])
        qrel_files = self.audit.data_files.get("qrels", [])

        qrels_by_query: dict[str, list[dict[str, Any]]] = {}
        for qrel_file in qrel_files:
            with Path(qrel_file).open("r", encoding="utf-8") as handle:
                reader = csv.DictReader(handle, delimiter="\t")
                for row in reader:
                    qrels_by_query.setdefault(row["query-id"], []).append(row)

        rows: list[dict[str, Any]] = []
        for query_file in queries_files:
            language = "ch" if query_file.endswith("_ch.json") else "en"
            with Path(query_file).open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
            for row in payload:
                row = dict(row)
                row["language"] = language
                row["qrels"] = qrels_by_query.get(row.get("query-id", ""), [])
                rows.append(row)
        return rows

    def _load_omnieval_corpus_files(self) -> list[Path]:
        return sorted(self.handle.path.rglob("*.pkl"))

    def _load_omnieval_qa_split(self, split: str) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        split_dir = self.handle.path / split
        for file_path in sorted(split_dir.rglob("*.jsonl")):
            for row in _iter_omnieval_json_rows(file_path):
                item = dict(row)
                item["source_file"] = str(file_path.relative_to(self.handle.path))
                rows.append(item)
        return rows

    def _load_pdf_mvqa_document_split(self, split: str) -> list[dict[str, Any]]:
        split_dir = self.handle.path / split
        pkl_files = sorted(split_dir.glob("*.pkl"))
        if not pkl_files:
            return []

        import pickle

        with pkl_files[0].open("rb") as handle:
            payload = pickle.load(handle)

        rows: list[dict[str, Any]] = []
        for document_id, document_payload in payload.items():
            if not isinstance(document_payload, dict):
                continue
            rows.append(_flatten_pdf_mvqa_document(str(document_id), document_payload))
        return rows

    def _split_source(self, split: str) -> Any:
        if split in self._split_cache:
            return self._split_cache[split]

        if self.audit.dataset == "pdf_mvqa" and self.audit.artifact == "structured_documents":
            source = self._load_pdf_mvqa_document_split(split)
        elif self.audit.dataset == "spiqa":
            source = self._load_spiqa_split(split)
        elif self.audit.dataset == "barexam_qa":
            source = self._load_barexam_split(split)
        elif self.audit.dataset == "lc_quad_2":
            source = self._load_lc_quad_split(split)
        elif self.audit.dataset == "finragbench_v":
            source = self._load_finragbench_queries()
        elif self.audit.dataset == "omnieval" and self.audit.artifact == "corpus":
            source = self._load_omnieval_corpus_files()
        elif self.audit.dataset == "omnieval" and self.audit.artifact == "qa":
            source = self._load_omnieval_qa_split(split)
        else:
            loaded = self._load_generic_source()
            if hasattr(loaded, "items"):
                source = loaded[split]
            else:
                source = loaded
        self._split_cache[split] = source
        return source

    def count(self, split: str | None = None) -> int:
        if split is not None:
            if split not in self._count_cache:
                count = self._metadata_count(split)
                if count is None:
                    count = len(self._split_source(split))
                self._count_cache[split] = count
            return self._count_cache[split]
        return sum(self.count(split_name) for split_name in self.split_names())

    def native_schema(self, split: str | None = None) -> dict[str, Any]:
        target_split = split or self._default_split()
        if target_split in self._schema_cache:
            return self._schema_cache[target_split]

        schema = self._metadata_schema(target_split)
        if schema is None:
            source = self._split_source(target_split)
            features = getattr(source, "features", None)
            if features is not None:
                try:
                    schema = json.loads(features.to_json())
                except Exception:
                    try:
                        schema = features.to_dict()
                    except Exception:
                        schema = {"repr": repr(features)}
            elif len(source):
                row = source[0]
                if isinstance(row, dict):
                    schema = {"fields": sorted(row.keys())}
                else:
                    schema = {"type": type(row).__name__}
            else:
                schema = {"fields": []}

        self._schema_cache[target_split] = schema
        return schema

    def info(self) -> UnifiedDatasetInfo:
        if self._info_cache is not None:
            return self._info_cache
        split_names = self.split_names()
        split_counts = {split_name: self.count(split_name) for split_name in split_names}
        native_structure = {split_name: self.native_schema(split_name) for split_name in split_names}
        self._info_cache = UnifiedDatasetInfo(
            dataset=self.audit.dataset,
            artifact=self.audit.artifact,
            completeness=self.audit.completeness,
            access_mode=self.audit.access_mode,
            load_mode=self.audit.load_mode,
            available_splits=split_names,
            split_counts=split_counts,
            total_count=sum(split_counts.values()),
            native_structure=native_structure,
            issues=list(self.audit.issues),
        )
        return self._info_cache

    def get_native(self, index: int, split: str | None = None) -> dict[str, Any]:
        target_split = split or self._default_split()
        source = self._split_source(target_split)
        if self.audit.dataset == "omnieval" and self.audit.artifact == "corpus":
            file_path = source[index]
            extracted = _extract_pickle_text_fields(file_path)
            return {
                "file_name": extracted.get("file_name", file_path.name),
                "title": extracted.get("Title"),
                "text": extracted.get("text"),
                "creation_date": extracted.get("creation_date"),
                "last_modified_date": extracted.get("last_modified_date"),
                "source_file": str(file_path.relative_to(self.handle.path)),
            }
        return dict(source[index])

    def get(self, index: int, split: str | None = None) -> UnifiedRecord:
        target_split = split or self._default_split()
        row = self.get_native(index, split=target_split)

        if self.audit.dataset == "pdf_mvqa":
            if self.audit.artifact == "qa_pairs":
                answer_object_ids = _maybe_literal(row.get("answer_objt_id"))
                page_range = _maybe_literal(row.get("page_rage"))
                document_id = _to_text(row.get("document_id"))
                return UnifiedRecord(
                    dataset=self.audit.dataset,
                    artifact=self.audit.artifact,
                    split=target_split,
                    index=index,
                    query=_to_text(row.get("question")),
                    documents=[
                        {
                            "text": _to_text(row.get("context")),
                            "title": document_id,
                            "doc_id": document_id,
                            "metadata": {
                                "document_id": document_id,
                                "page_range": page_range,
                                "answer_object_ids": answer_object_ids,
                            },
                        }
                    ],
                    answer=answer_object_ids,
                    native=row,
                )

            if self.audit.artifact == "structured_documents":
                document_id = _to_text(row.get("document_id"))
                return UnifiedRecord(
                    dataset=self.audit.dataset,
                    artifact=self.audit.artifact,
                    split=target_split,
                    index=index,
                    query=None,
                    documents=[
                        {
                            "text": _to_text(row.get("text")),
                            "title": document_id,
                            "doc_id": document_id,
                            "metadata": {
                                "page_count": row.get("page_count"),
                                "page_numbers": row.get("page_numbers"),
                                "page_object_counts": row.get("page_object_counts"),
                                "page_classes": row.get("page_classes"),
                            },
                        }
                    ],
                    answer=None,
                    native=row,
                )

        if self.audit.dataset == "spiqa":
            figure = row.get("figure") or {}
            documents = []
            if figure or row.get("reference"):
                documents.append(
                    {
                        "text": figure.get("caption"),
                        "title": row.get("reference"),
                        "doc_id": row.get("reference"),
                        "metadata": {
                            "paper_id": row.get("paper_id"),
                            "figure": figure,
                        },
                    }
                )
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=_to_text(row.get("question")),
                documents=documents,
                answer=row.get("answer"),
                native=row,
            )

        if self.audit.dataset == "barexam_qa":
            if self.audit.artifact == "passages":
                return UnifiedRecord(
                    dataset=self.audit.dataset,
                    artifact=self.audit.artifact,
                    split=target_split,
                    index=index,
                    query=None,
                    documents=[
                        {
                            "text": _to_text(row.get("text")),
                            "title": _to_text(row.get("idx")),
                            "doc_id": _to_text(row.get("idx")),
                            "metadata": {
                                "source": row.get("source"),
                                "faiss_id": row.get("faiss_id"),
                                "case_id": row.get("case_id"),
                                "absolute_paragraph_id": row.get("absolute_paragraph_id"),
                                "opinion_id": row.get("opinion_id"),
                                "relative_paragraph_id": row.get("relative_paragraph_id"),
                            },
                        }
                    ],
                    answer=None,
                    native=row,
                )

            choices = {
                "A": _to_text(row.get("choice_a")),
                "B": _to_text(row.get("choice_b")),
                "C": _to_text(row.get("choice_c")),
                "D": _to_text(row.get("choice_d")),
            }
            choice_text = "\n".join(
                f"{label}. {text}" for label, text in choices.items() if text
            )
            query = "\n\n".join(
                part for part in [_to_text(row.get("prompt")), _to_text(row.get("question")), choice_text] if part
            )
            gold_passage_row = row.get("gold_passage_row") or {}
            passage_id = _to_text(row.get("gold_idx")) or _to_text(gold_passage_row.get("idx"))
            documents = []
            if _to_text(gold_passage_row.get("text")) or _to_text(row.get("gold_passage")) or passage_id:
                documents.append(
                    {
                        "text": _to_text(gold_passage_row.get("text")) or _to_text(row.get("gold_passage")),
                        "title": passage_id,
                        "doc_id": passage_id,
                        "metadata": {
                            "source": gold_passage_row.get("source"),
                            "faiss_id": gold_passage_row.get("faiss_id"),
                            "case_id": gold_passage_row.get("case_id"),
                        },
                    }
                )
            answer = _to_text(row.get("answer"))
            if answer in choices and choices[answer]:
                answer = f"{answer}. {choices[answer]}"
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=query,
                documents=documents,
                answer=answer,
                native=row,
            )

        if self.audit.dataset == "lc_quad_2":
            query = _to_text(row.get("question")) or _to_text(row.get("paraphrased_question")) or _to_text(row.get("NNQT_question"))
            answer = _normalize_answer_value(row.get("answers"))
            if _is_empty(answer):
                answer = _normalize_answer_value(row.get("answer"))
            documents = [
                {
                    "text": "\n".join(
                        part
                        for part in [
                            f"Primary SPARQL: {_to_text(row.get('sparql'))}" if _to_text(row.get("sparql")) else None,
                            f"Wikidata SPARQL: {_to_text(row.get('sparql_wikidata'))}" if _to_text(row.get("sparql_wikidata")) else None,
                            f"DBpedia SPARQL: {_to_text(row.get('sparql_dbpedia18'))}" if _to_text(row.get("sparql_dbpedia18")) else None,
                            f"Template: {_to_text(row.get('template'))}" if _to_text(row.get("template")) else None,
                        ]
                        if part
                    ),
                    "title": _to_text(row.get("subgraph")) or "lc_quad_query",
                    "doc_id": _to_text(row.get("id")) or _to_text(row.get("uid")),
                    "metadata": {
                        "language": row.get("language"),
                        "kg_source": row.get("kg_source"),
                        "answer_available": row.get("answer_available"),
                        "answer_source": row.get("answer_source"),
                        "template_id": row.get("template_id"),
                        "template_index": row.get("template_index"),
                    },
                }
            ]
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=query,
                documents=documents,
                answer=answer,
                native=row,
            )

        if self.audit.dataset == "finragbench_v":
            documents = [
                {
                    "text": None,
                    "title": qrel.get("corpus-id"),
                    "doc_id": qrel.get("corpus-id"),
                    "metadata": {
                        "score": qrel.get("score"),
                        "from_pages": row.get("from_pages"),
                        "reference_kind": "local_archive_member",
                        "archive_member": f"img/{qrel.get('corpus-id')}",
                        "archive_path": str(
                            self.handle.path / "pdfs_for_QA" / f"pdf_{row.get('language', 'en')}.tar.gz"
                        ),
                        "bundle_dir": str(self.handle.path / "corpus" / row.get("language", "en")),
                    },
                }
                for qrel in row.get("qrels", [])
            ]
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=_to_text(row.get("query")),
                documents=documents,
                answer=row.get("answer"),
                native=row,
            )

        if self.audit.dataset == "qald_9_plus":
            answer = _normalize_answer_value(row.get("answers"))
            if _is_empty(answer):
                answer = _to_text(row.get("link")) or _to_text(row.get("boolean")) or _to_text(row.get("result.query"))
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=_to_text(row.get("question")),
                documents=(
                    [
                        {
                            "text": _to_text(row.get("sparql")) or _to_text(row.get("query.sparql")),
                            "title": "sparql_query",
                            "doc_id": _to_text(row.get("id")),
                            "metadata": {
                                "language": row.get("language"),
                                "kg_source": row.get("kg_source"),
                                "answer_available": row.get("answer_available"),
                                "answer_source": row.get("answer_source"),
                                "type": row.get("types") or row.get("type"),
                            },
                        }
                    ]
                    if _to_text(row.get("sparql")) or _to_text(row.get("query.sparql"))
                    else []
                ),
                answer=answer,
                native=row,
            )

        if self.audit.dataset == "omnieval" and self.audit.artifact == "corpus":
            title = _to_text(row.get("title")) or _to_text(row.get("file_name"))
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=None,
                documents=[
                    {
                        "text": _to_text(row.get("text")),
                        "title": title,
                        "doc_id": _to_text(row.get("source_file")) or title,
                        "metadata": {
                            "file_name": row.get("file_name"),
                            "creation_date": row.get("creation_date"),
                            "last_modified_date": row.get("last_modified_date"),
                            "source_file": row.get("source_file"),
                        },
                    }
                ],
                answer=None,
                native=row,
            )

        if self.audit.dataset == "omnieval" and self.audit.artifact == "qa":
            document_text = _to_text(row.get("relevant_passage"))
            document_title = " / ".join(
                part for part in [_to_text(row.get("topic_name")), _to_text(row.get("task_name"))] if part
            ) or _to_text(row.get("source_file"))
            documents = []
            if document_text or document_title:
                documents.append(
                    {
                        "text": document_text,
                        "title": document_title,
                        "doc_id": _to_text(row.get("source_file")),
                        "metadata": {
                            "topic_name": row.get("topic_name"),
                            "task_name": row.get("task_name"),
                            "source_file": row.get("source_file"),
                        },
                    }
                )
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=_to_text(row.get("question")),
                documents=documents,
                answer=_to_text(row.get("answer")),
                native=row,
            )

        if self.audit.dataset == "scidqa":
            metadata_text = "\n".join(
                item
                for item in [
                    f"Venue: {_to_text(row.get('venue'))}" if _to_text(row.get("venue")) else None,
                    f"Year: {row.get('year')}" if row.get("year") is not None else None,
                    f"Decision: {_to_text(row.get('decision'))}" if _to_text(row.get("decision")) else None,
                    f"RID: {_to_text(row.get('rid'))}" if _to_text(row.get("rid")) else None,
                    f"PID: {_to_text(row.get('pid'))}" if _to_text(row.get("pid")) else None,
                    f"Version: {_to_text(row.get('version'))}" if _to_text(row.get("version")) else None,
                ]
                if item
            )
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=_to_text(row.get("que")),
                documents=[
                    {
                        "text": metadata_text,
                        "title": _to_text(row.get("pid")) or _to_text(row.get("rid")),
                        "doc_id": _to_text(row.get("id")),
                        "metadata": {
                            "venue": row.get("venue"),
                            "year": row.get("year"),
                            "decision": row.get("decision"),
                            "rid": row.get("rid"),
                            "pid": row.get("pid"),
                            "version": row.get("version"),
                        },
                    }
                ],
                answer=_to_text(row.get("ans")),
                native=row,
            )

        if self.audit.dataset == "scifact" and self.audit.artifact == "claims":
            corpus_index = self._load_scifact_corpus_index()
            doc_ids: list[str] = []
            evidence_doc_id = _to_text(row.get("evidence_doc_id"))
            if evidence_doc_id:
                doc_ids.append(evidence_doc_id)
            for doc_id in row.get("cited_doc_ids") or []:
                doc_id_text = _to_text(doc_id)
                if doc_id_text and doc_id_text not in doc_ids:
                    doc_ids.append(doc_id_text)
            documents: list[dict[str, Any]] = []
            for doc_id in doc_ids:
                corpus_row = corpus_index.get(doc_id)
                if not corpus_row:
                    continue
                abstract = corpus_row.get("abstract")
                text = "\n".join(str(item) for item in abstract if item) if isinstance(abstract, list) else _to_text(abstract)
                title = _to_text(corpus_row.get("title"))
                documents.append(
                    {
                        "text": "\n\n".join(part for part in [title, text] if part),
                        "title": title,
                        "doc_id": doc_id,
                        "metadata": {
                            "structured": corpus_row.get("structured"),
                            "evidence_sentences": row.get("evidence_sentences"),
                        },
                    }
                )
            if not documents:
                fallback_text = "\n".join(
                    item
                    for item in [
                        f"Claim: {_to_text(row.get('claim'))}" if _to_text(row.get("claim")) else None,
                        f"Cited doc ids: {', '.join(str(item) for item in (row.get('cited_doc_ids') or []))}"
                        if row.get("cited_doc_ids")
                        else None,
                        f"Evidence sentences: {', '.join(str(item) for item in (row.get('evidence_sentences') or []))}"
                        if row.get("evidence_sentences")
                        else None,
                    ]
                    if item
                )
                documents.append(
                    {
                        "text": fallback_text,
                        "title": "scifact_claim_metadata",
                        "doc_id": _to_text(row.get("id")),
                        "metadata": {
                            "cited_doc_ids": row.get("cited_doc_ids"),
                            "evidence_sentences": row.get("evidence_sentences"),
                        },
                    }
                )
            return UnifiedRecord(
                dataset=self.audit.dataset,
                artifact=self.audit.artifact,
                split=target_split,
                index=index,
                query=_to_text(row.get("claim")),
                documents=documents,
                answer=_to_text(row.get("evidence_label")),
                native=row,
            )

        return _normalize_generic_record(
            dataset=self.audit.dataset,
            artifact=self.audit.artifact,
            split=target_split,
            index=index,
            row=row,
        )

    def iter_records(
        self,
        split: str | None = None,
        start: int = 0,
        stop: int | None = None,
    ) -> Iterator[UnifiedRecord]:
        split_names = [split] if split is not None else self.split_names()
        for split_name in split_names:
            source = self._split_source(split_name)
            upper = len(source) if stop is None else min(stop, len(source))
            for index in range(start, upper):
                yield self.get(index, split=split_name)

    def __getitem__(self, index: int) -> UnifiedRecord:
        return self.get(index)

    def __iter__(self) -> Iterator[UnifiedRecord]:
        return self.iter_records()


def open_unified(
    catalog: LocalDatasetCatalog,
    dataset_slug: str,
    artifact_name: str | None = None,
) -> UnifiedDatasetView:
    return UnifiedDatasetView(catalog.open(dataset_slug, artifact_name=artifact_name))
