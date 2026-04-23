from __future__ import annotations

import hashlib
import json
import math
import random
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator, TypeVar

import yaml

from mmrag.boundary.filtering import READERS


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SELECTED_RESULTS_ROOT = ROOT / "outputs" / "query_context_independent_filtering_formal_complete_current"
DEFAULT_QUERY_ROUTING_MANIFEST_PATH = ROOT / "outputs" / "query_routing_filtering_complete_current" / "indices" / "manifest.json"
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "cross_dataset_relevance_pilot_v1"
DEFAULT_ENV_PATHS = [ROOT / ".env", ROOT / ".env.local"]
MULTISPACE_RE = re.compile(r"\s+")
LATIN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_/-]+")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
STOPWORDS_DIR = ROOT / "resources" / "stopwords"
GENERIC_STOPWORDS = {
    "what",
    "which",
    "who",
    "where",
    "when",
    "why",
    "how",
    "is",
    "are",
    "was",
    "were",
    "do",
    "does",
    "did",
    "can",
    "could",
    "would",
    "should",
    "may",
    "might",
    "the",
    "a",
    "an",
    "of",
    "to",
    "for",
    "in",
    "on",
    "and",
    "or",
    "with",
    "by",
    "from",
    "under",
    "law",
    "question",
    "questions",
    "please",
    "介绍",
    "说明",
    "分析",
    "比较",
    "影响",
    "哪些",
    "什么",
    "如何",
    "是否",
    "进行",
    "相关",
    "情况",
    "问题",
}


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return MULTISPACE_RE.sub(" ", value).strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return MULTISPACE_RE.sub(" ", " ".join(normalize_text(item) for item in value if item is not None)).strip()
    if isinstance(value, dict):
        try:
            return normalize_text(json.dumps(value, ensure_ascii=False, sort_keys=True))
        except Exception:
            return normalize_text(repr(value))
    return MULTISPACE_RE.sub(" ", str(value)).strip()


def short_hash(text: str, length: int = 12) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[: max(4, int(length))]


def load_stopwords(path: Path) -> set[str]:
    if not path.exists():
        return set()
    tokens: set[str] = set()
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        token = raw_line.strip().lower()
        if token and not token.startswith("#"):
            tokens.add(token)
    return tokens


STOPWORDS = load_stopwords(STOPWORDS_DIR / "en.txt") | load_stopwords(STOPWORDS_DIR / "zh.txt") | GENERIC_STOPWORDS


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=json_default), encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, default=json_default) + "\n")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def parse_env_value(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def load_env_file(path: Path, protected_keys: set[str] | None = None, override: bool = False) -> None:
    if not path.exists():
        return
    protected = protected_keys or set()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, raw_value = line.split("=", 1)
        env_key = key.strip()
        if not env_key or env_key in protected:
            continue
        env_value = parse_env_value(raw_value)
        if override or env_key not in __import__("os").environ:
            __import__("os").environ[env_key] = env_value


def load_default_env_files() -> list[str]:
    loaded: list[str] = []
    protected_keys = set(__import__("os").environ.keys())
    for index, path in enumerate(DEFAULT_ENV_PATHS):
        if not path.exists():
            continue
        load_env_file(path, protected_keys=protected_keys, override=index > 0)
        loaded.append(str(path))
    return loaded


def resolve_path(raw: str, base_dir: Path) -> Path:
    path = Path(raw)
    if path.is_absolute():
        return path
    config_candidate = (base_dir / path).resolve()
    project_candidate = (ROOT / path).resolve()
    if config_candidate.exists() and not project_candidate.exists():
        return config_candidate
    return project_candidate


def detect_language(text: str) -> str:
    normalized = normalize_text(text)
    if not normalized:
        return "unknown"
    if CJK_RE.search(normalized):
        latin_count = len(LATIN_TOKEN_RE.findall(normalized))
        cjk_count = len(CJK_RE.findall(normalized))
        return "zh" if cjk_count >= latin_count else "mixed"
    return "en"


def tokenize_text(text: str) -> list[str]:
    normalized = normalize_text(text).lower()
    latin_tokens = LATIN_TOKEN_RE.findall(normalized)
    cjk_spans = ["".join(match) for match in re.findall(r"[\u4e00-\u9fff]+", normalized)]
    cjk_tokens: list[str] = []
    for span in cjk_spans:
        if len(span) == 1:
            cjk_tokens.append(span)
            continue
        cjk_tokens.extend(span[index : index + 2] for index in range(len(span) - 1))
    number_tokens = NUMBER_RE.findall(normalized)
    base = latin_tokens + cjk_tokens + number_tokens
    bigrams = [f"{left}__{right}" for left, right in zip(base, base[1:])]
    return base + bigrams


def non_bigram_tokens(text: str) -> list[str]:
    return [token for token in tokenize_text(text) if "__" not in token]


def content_tokens(text: str) -> list[str]:
    tokens = []
    for token in non_bigram_tokens(text):
        if token in STOPWORDS:
            continue
        if token.isascii() and len(token) <= 2 and not token.isdigit():
            continue
        tokens.append(token)
    return tokens


def truncate_text(text: str, limit: int) -> str:
    normalized = normalize_text(text)
    if limit <= 0 or len(normalized) <= limit:
        return normalized
    return normalized[: limit - 3] + "..."


T = TypeVar("T")


def stable_sample(items: list[T], max_items: int | None, seed: int) -> list[T]:
    if max_items is None or max_items <= 0 or len(items) <= max_items:
        return list(items)
    rng = random.Random(seed)
    indices = list(range(len(items)))
    rng.shuffle(indices)
    chosen = sorted(indices[:max_items])
    return [items[index] for index in chosen]


@dataclass
class QuerySourceConfig:
    source_name: str
    max_items: int | None = None
    sample_seed: int = 42


@dataclass
class DocumentPoolConfig:
    source_name: str
    max_items: int | None = None
    sample_seed: int = 42
    dedupe: bool = True
    min_text_chars: int = 40
    text_mode: str = "title_document"


@dataclass
class RetrievalConfig:
    bm25_k1: float = 1.2
    bm25_b: float = 0.75
    top_k_lexical: int = 20
    top_k_dense: int = 20
    top_k_fused: int = 5
    rrf_k: int = 60
    dense_backend: str = "lexical_hash"
    lexical_hash_dim: int = 512
    embedding_model_path: str = "/home/model/bge-base-en-v1.5"
    embedding_batch_size: int = 32
    embedding_device: str = "cpu"


@dataclass
class ValidationConfig:
    mode: str = "heuristic"
    judge_top_k_per_query: int = 2
    max_doc_chars: int = 900
    llm_max_pairs_total: int = 100
    llm_max_pairs_per_pairing: int = 40
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: int = 120
    llm_temperature: float = 0.0
    llm_max_tokens: int = 500
    llm_request_retries: int = 1


@dataclass
class RuntimeConfig:
    output_root: Path = DEFAULT_OUTPUT_ROOT
    save_doc_pool_snapshots: bool = True
    save_review_markdown: bool = True


@dataclass
class PairingConfig:
    name: str
    source_query_set: str
    target_document_pool: str
    control_label: str = ""
    notes: str = ""


@dataclass
class ExperimentConfig:
    selected_results_root: Path
    query_routing_manifest_path: Path
    query_sets: dict[str, QuerySourceConfig]
    document_pools: dict[str, DocumentPoolConfig]
    pairings: list[PairingConfig]
    retrieval: RetrievalConfig
    validation: ValidationConfig
    runtime: RuntimeConfig
    loaded_env_files: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SelectedQueryRecord:
    source_name: str
    dataset: str
    artifact: str
    record_id: str
    split: str
    query: str
    selection_index: int
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "dataset": self.dataset,
            "artifact": self.artifact,
            "record_id": self.record_id,
            "split": self.split,
            "query": self.query,
            "selection_index": self.selection_index,
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class SelectedDocumentRecord:
    pool_name: str
    source_name: str
    dataset: str
    artifact: str
    record_id: str
    split: str
    title: str
    document: str
    origin_query: str
    origin_answer: str
    metadata: dict[str, Any]
    index_text: str
    dedupe_key: str
    language: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "pool_name": self.pool_name,
            "source_name": self.source_name,
            "dataset": self.dataset,
            "artifact": self.artifact,
            "record_id": self.record_id,
            "split": self.split,
            "title": self.title,
            "document": self.document,
            "origin_query": self.origin_query,
            "origin_answer": self.origin_answer,
            "metadata": self.metadata,
            "index_text": self.index_text,
            "dedupe_key": self.dedupe_key,
            "language": self.language,
        }


@dataclass
class DocumentPoolBuildResult:
    rows: list[SelectedDocumentRecord]
    selected_row_count: int
    matched_row_count: int
    usable_row_count: int
    deduped_row_count: int
    spec_path: Path
    reader_name: str

    def to_summary(self) -> dict[str, Any]:
        return {
            "selected_row_count": self.selected_row_count,
            "matched_row_count": self.matched_row_count,
            "usable_row_count": self.usable_row_count,
            "deduped_row_count": self.deduped_row_count,
            "spec_path": str(self.spec_path),
            "reader_name": self.reader_name,
        }


def load_config(config_path: Path, output_root_override: Path | None = None) -> ExperimentConfig:
    loaded_env_files = load_default_env_files()
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    base_dir = config_path.parent

    input_cfg = raw.get("input") or {}
    retrieval_cfg = raw.get("retrieval") or {}
    validation_cfg = raw.get("validation") or {}
    runtime_cfg = raw.get("runtime") or {}

    query_sets: dict[str, QuerySourceConfig] = {}
    for name, payload in (raw.get("query_sets") or {}).items():
        payload = payload or {}
        query_sets[str(name)] = QuerySourceConfig(
            source_name=str(payload["source_name"]),
            max_items=int(payload["max_items"]) if payload.get("max_items") not in (None, "") else None,
            sample_seed=int(payload.get("sample_seed", 42)),
        )

    document_pools: dict[str, DocumentPoolConfig] = {}
    for name, payload in (raw.get("document_pools") or {}).items():
        payload = payload or {}
        document_pools[str(name)] = DocumentPoolConfig(
            source_name=str(payload["source_name"]),
            max_items=int(payload["max_items"]) if payload.get("max_items") not in (None, "") else None,
            sample_seed=int(payload.get("sample_seed", 42)),
            dedupe=bool(payload.get("dedupe", True)),
            min_text_chars=int(payload.get("min_text_chars", 40)),
            text_mode=str(payload.get("text_mode", "title_document")),
        )

    pairings = [
        PairingConfig(
            name=str(item["name"]),
            source_query_set=str(item["source_query_set"]),
            target_document_pool=str(item["target_document_pool"]),
            control_label=str(item.get("control_label", "")),
            notes=str(item.get("notes", "")),
        )
        for item in (raw.get("pairings") or [])
    ]

    output_root = output_root_override or resolve_path(
        runtime_cfg.get("output_root", str(DEFAULT_OUTPUT_ROOT.relative_to(ROOT))),
        base_dir,
    )
    validation = ValidationConfig(
        mode=str(validation_cfg.get("mode", "heuristic")),
        judge_top_k_per_query=int(validation_cfg.get("judge_top_k_per_query", 2)),
        max_doc_chars=int(validation_cfg.get("max_doc_chars", 900)),
        llm_max_pairs_total=int(validation_cfg.get("llm_max_pairs_total", 100)),
        llm_max_pairs_per_pairing=int(validation_cfg.get("llm_max_pairs_per_pairing", 40)),
        llm_base_url=str(validation_cfg.get("llm_base_url") or __import__("os").environ.get("OPENAI_BASE_URL", "")),
        llm_api_key=str(validation_cfg.get("llm_api_key") or __import__("os").environ.get("OPENAI_API_KEY", "")),
        llm_model=str(validation_cfg.get("llm_model") or __import__("os").environ.get("OPENAI_MODEL", "")),
        llm_timeout_seconds=int(validation_cfg.get("llm_timeout_seconds", 120)),
        llm_temperature=float(validation_cfg.get("llm_temperature", 0.0)),
        llm_max_tokens=int(validation_cfg.get("llm_max_tokens", 500)),
        llm_request_retries=int(validation_cfg.get("llm_request_retries", 1)),
    )

    return ExperimentConfig(
        selected_results_root=resolve_path(
            input_cfg.get("selected_results_root", str(DEFAULT_SELECTED_RESULTS_ROOT.relative_to(ROOT))),
            base_dir,
        ),
        query_routing_manifest_path=resolve_path(
            input_cfg.get("query_routing_manifest_path", str(DEFAULT_QUERY_ROUTING_MANIFEST_PATH.relative_to(ROOT))),
            base_dir,
        ),
        query_sets=query_sets,
        document_pools=document_pools,
        pairings=pairings,
        retrieval=RetrievalConfig(
            bm25_k1=float(retrieval_cfg.get("bm25_k1", 1.2)),
            bm25_b=float(retrieval_cfg.get("bm25_b", 0.75)),
            top_k_lexical=int(retrieval_cfg.get("top_k_lexical", 20)),
            top_k_dense=int(retrieval_cfg.get("top_k_dense", 20)),
            top_k_fused=int(retrieval_cfg.get("top_k_fused", 5)),
            rrf_k=int(retrieval_cfg.get("rrf_k", 60)),
            dense_backend=str(retrieval_cfg.get("dense_backend", "lexical_hash")),
            lexical_hash_dim=int(retrieval_cfg.get("lexical_hash_dim", 512)),
            embedding_model_path=str(retrieval_cfg.get("embedding_model_path", "/home/model/bge-base-en-v1.5")),
            embedding_batch_size=int(retrieval_cfg.get("embedding_batch_size", 32)),
            embedding_device=str(retrieval_cfg.get("embedding_device", "cpu")),
        ),
        validation=validation,
        runtime=RuntimeConfig(
            output_root=output_root,
            save_doc_pool_snapshots=bool(runtime_cfg.get("save_doc_pool_snapshots", True)),
            save_review_markdown=bool(runtime_cfg.get("save_review_markdown", True)),
        ),
        loaded_env_files=loaded_env_files,
    )


def load_manifest_index(path: Path) -> dict[str, dict[str, Any]]:
    manifest = read_json(path)
    mapping: dict[str, dict[str, Any]] = {}
    for item in manifest.get("datasets") or []:
        name = str(item.get("name") or "")
        if name:
            mapping[name] = item
    return mapping


def load_selected_queries(results_root: Path, source_name: str) -> list[SelectedQueryRecord]:
    path = results_root / source_name / "selected_queries.jsonl"
    rows = read_jsonl(path)
    selected: list[SelectedQueryRecord] = []
    for row in rows:
        query = normalize_text(row.get("query"))
        if not query:
            continue
        selected.append(
            SelectedQueryRecord(
                source_name=str(row.get("source_name") or source_name),
                dataset=str(row.get("dataset") or ""),
                artifact=str(row.get("artifact") or ""),
                record_id=str(row.get("record_id") or ""),
                split=str(row.get("split") or ""),
                query=query,
                selection_index=int(row.get("selection_index", len(selected))),
                metadata={
                    "cluster_id": row.get("cluster_id"),
                    "representative_rank": row.get("representative_rank"),
                    "confidence": row.get("confidence"),
                    "context_dependency_type": row.get("context_dependency_type"),
                    "source_jsonl": row.get("source_jsonl"),
                    "selected_queries_path": str(path),
                },
            )
        )
    selected.sort(key=lambda item: (item.selection_index, item.record_id))
    return selected


def derive_kept_jsonl_candidates(selected_queries: list[SelectedQueryRecord], source_name: str) -> list[Path]:
    candidates: list[Path] = []
    seen: set[str] = set()
    for row in selected_queries:
        source_jsonl = row.metadata.get("source_jsonl")
        if not source_jsonl:
            continue
        source_path = Path(str(source_jsonl)).resolve()
        row_candidates: list[Path] = []

        if source_path.name == "kept.jsonl":
            row_candidates.append(source_path)

        if source_path.name in {"keep_index.jsonl", "all_index.jsonl"}:
            parts = source_path.parts
            if "indices" in parts:
                indices_pos = parts.index("indices")
                if indices_pos + 1 < len(parts):
                    inferred_source_name = parts[indices_pos + 1]
                    try:
                        root = Path(*parts[:indices_pos])
                    except TypeError:
                        root = None
                    if root is not None:
                        row_candidates.append(root / inferred_source_name / "kept.jsonl")
                        if inferred_source_name != source_name:
                            row_candidates.append(root / source_name / "kept.jsonl")

        if source_path.parent.name == source_name:
            row_candidates.append(source_path.parent / "kept.jsonl")

        for candidate in row_candidates:
            key = str(candidate)
            if key in seen:
                continue
            seen.add(key)
            candidates.append(candidate)
    return candidates


def build_document_record_from_boundary_row(
    *,
    pool_name: str,
    source_name: str,
    row: dict[str, Any],
    pool_cfg: DocumentPoolConfig,
) -> SelectedDocumentRecord | None:
    record_id = str(row.get("record_id") or "")
    title = normalize_text(row.get("title"))
    document = normalize_text(row.get("document"))
    index_text = build_index_text(title, document, pool_cfg.text_mode)
    if len(index_text) < max(0, int(pool_cfg.min_text_chars)):
        return None
    dedupe_key = normalize_text(title + "\n" + document) or record_id
    dedupe_key = short_hash(dedupe_key, length=16)
    return SelectedDocumentRecord(
        pool_name=pool_name,
        source_name=source_name,
        dataset=str(row.get("dataset") or ""),
        artifact=str(row.get("artifact") or ""),
        record_id=record_id,
        split=str(row.get("split") or ""),
        title=title,
        document=document,
        origin_query=normalize_text(row.get("query")),
        origin_answer=normalize_text(row.get("answer")),
        metadata=row.get("metadata") if isinstance(row.get("metadata"), dict) else {},
        index_text=index_text,
        dedupe_key=dedupe_key,
        language=detect_language(index_text),
    )


def build_document_pool_from_kept_jsonl(
    *,
    pool_name: str,
    pool_cfg: DocumentPoolConfig,
    selected_queries: list[SelectedQueryRecord],
) -> DocumentPoolBuildResult | None:
    candidates = derive_kept_jsonl_candidates(selected_queries, pool_cfg.source_name)
    if not candidates:
        return None
    selected_record_ids = {row.record_id for row in selected_queries}
    matched_row_count = 0
    usable_row_count = 0
    matched_rows: list[SelectedDocumentRecord] = []
    seen_keys: set[str] = set()
    used_path: Path | None = None

    for candidate in candidates:
        if not candidate.exists():
            continue
        used_path = candidate
        for row in read_jsonl(candidate):
            record_id = str(row.get("record_id") or "")
            if record_id not in selected_record_ids:
                continue
            matched_row_count += 1
            doc_row = build_document_record_from_boundary_row(
                pool_name=pool_name,
                source_name=pool_cfg.source_name,
                row=row,
                pool_cfg=pool_cfg,
            )
            if doc_row is None:
                continue
            usable_row_count += 1
            if pool_cfg.dedupe and doc_row.dedupe_key in seen_keys:
                continue
            seen_keys.add(doc_row.dedupe_key)
            matched_rows.append(doc_row)
        break

    if used_path is None:
        return None

    sampled_rows = stable_sample(matched_rows, pool_cfg.max_items, pool_cfg.sample_seed)
    sampled_rows.sort(key=lambda item: (item.dataset, item.artifact, item.record_id))
    return DocumentPoolBuildResult(
        rows=sampled_rows,
        selected_row_count=len(selected_queries),
        matched_row_count=matched_row_count,
        usable_row_count=usable_row_count,
        deduped_row_count=len(sampled_rows),
        spec_path=used_path,
        reader_name="query_routing_kept_jsonl",
    )


def iter_reader_rows_for_spec(spec_path: Path) -> Iterator[dict[str, Any]]:
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
    reader_cfg = spec.get("reader") or {}
    reader_name = str(reader_cfg.get("name") or "")
    reader_options = reader_cfg.get("options") or {}
    if reader_name not in READERS:
        raise KeyError(f"Unknown boundary reader `{reader_name}` in {spec_path}")
    reader = READERS[reader_name]
    yield from reader(**reader_options)


def build_index_text(title: str, document: str, text_mode: str) -> str:
    title_text = normalize_text(title)
    document_text = normalize_text(document)
    if text_mode == "document":
        return document_text
    if text_mode == "title_only":
        return title_text
    return normalize_text("\n\n".join(part for part in [title_text, document_text] if part))


def build_document_pool(
    *,
    pool_name: str,
    pool_cfg: DocumentPoolConfig,
    results_root: Path,
    manifest_index: dict[str, dict[str, Any]],
) -> DocumentPoolBuildResult:
    selected_queries = load_selected_queries(results_root, pool_cfg.source_name)
    kept_jsonl_result = build_document_pool_from_kept_jsonl(
        pool_name=pool_name,
        pool_cfg=pool_cfg,
        selected_queries=selected_queries,
    )
    if kept_jsonl_result is not None:
        return kept_jsonl_result
    selected_record_ids = {row.record_id for row in selected_queries}
    manifest_entry = manifest_index.get(pool_cfg.source_name)
    if not manifest_entry:
        raise KeyError(f"Missing source_name `{pool_cfg.source_name}` in query-routing manifest.")
    spec_path = Path(str(manifest_entry["spec_path"])).resolve()
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
    reader_name = str(((spec.get("reader") or {}).get("name")) or "")

    matched_rows: list[SelectedDocumentRecord] = []
    matched_row_count = 0
    usable_row_count = 0
    seen_keys: set[str] = set()

    for row in iter_reader_rows_for_spec(spec_path):
        record_id = str(row.get("record_id") or "")
        if record_id not in selected_record_ids:
            continue
        matched_row_count += 1
        doc_row = build_document_record_from_boundary_row(
            pool_name=pool_name,
            source_name=pool_cfg.source_name,
            row=row,
            pool_cfg=pool_cfg,
        )
        if doc_row is None:
            continue
        usable_row_count += 1
        if pool_cfg.dedupe and doc_row.dedupe_key in seen_keys:
            continue
        seen_keys.add(doc_row.dedupe_key)
        matched_rows.append(doc_row)

    sampled_rows = stable_sample(matched_rows, pool_cfg.max_items, pool_cfg.sample_seed)
    sampled_rows.sort(key=lambda item: (item.dataset, item.artifact, item.record_id))
    return DocumentPoolBuildResult(
        rows=sampled_rows,
        selected_row_count=len(selected_queries),
        matched_row_count=matched_row_count,
        usable_row_count=usable_row_count,
        deduped_row_count=len(sampled_rows),
        spec_path=spec_path,
        reader_name=reader_name,
    )


class BM25Index:
    def __init__(self, docs: list[str], *, k1: float = 1.2, b: float = 0.75):
        self.docs = docs
        self.k1 = float(k1)
        self.b = float(b)
        self.tokens_by_doc = [content_tokens(text) for text in docs]
        self.doc_lengths = [len(tokens) for tokens in self.tokens_by_doc]
        self.avg_doc_len = (sum(self.doc_lengths) / len(self.doc_lengths)) if self.doc_lengths else 0.0
        self.postings: dict[str, list[tuple[int, int]]] = {}
        self.idf: dict[str, float] = {}
        self._build()

    def _build(self) -> None:
        document_frequency: dict[str, int] = {}
        for doc_index, tokens in enumerate(self.tokens_by_doc):
            counts: dict[str, int] = {}
            for token in tokens:
                counts[token] = counts.get(token, 0) + 1
            for token, count in counts.items():
                self.postings.setdefault(token, []).append((doc_index, count))
            for token in counts:
                document_frequency[token] = document_frequency.get(token, 0) + 1
        total_docs = len(self.tokens_by_doc)
        for token, df in document_frequency.items():
            self.idf[token] = math.log(1.0 + (total_docs - df + 0.5) / (df + 0.5))

    def search(self, query: str, top_k: int) -> list[dict[str, Any]]:
        query_tokens = [token for token in content_tokens(query) if token in self.postings]
        if not query_tokens:
            return []
        scores: dict[int, float] = {}
        for token in query_tokens:
            postings = self.postings.get(token) or []
            idf = self.idf.get(token, 0.0)
            for doc_index, tf in postings:
                doc_len = self.doc_lengths[doc_index]
                denom = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avg_doc_len if self.avg_doc_len else 0.0))
                score = idf * ((tf * (self.k1 + 1.0)) / denom) if denom else 0.0
                scores[doc_index] = scores.get(doc_index, 0.0) + score
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)[: max(0, int(top_k))]
        return [
            {"doc_index": doc_index, "score": round(score, 8), "rank": rank}
            for rank, (doc_index, score) in enumerate(ranked, start=1)
            if score > 0.0
        ]


def dot(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm <= 0.0:
        return vector
    return [value / norm for value in vector]


class LexicalHashEncoder:
    def __init__(self, dim: int = 512):
        self.dim = max(32, int(dim))

    def encode(self, texts: list[str]) -> list[list[float]]:
        rows: list[list[float]] = []
        for text in texts:
            vector = [0.0] * self.dim
            for token in tokenize_text(text):
                digest = hashlib.sha1(token.encode("utf-8")).digest()
                bucket = int.from_bytes(digest[:4], "big") % self.dim
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vector[bucket] += sign
            rows.append(l2_normalize(vector))
        return rows


class SentenceTransformerEncoder:
    def __init__(self, model_path: str, *, device: str = "cpu", batch_size: int = 32):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("sentence-transformers is required for dense_backend=sentence_transformer") from exc
        self.model_path = model_path
        self.device = device
        self.batch_size = batch_size
        self.model = SentenceTransformer(model_path, device=device)

    def encode(self, texts: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return embeddings.tolist()


def build_dense_encoder(config: RetrievalConfig) -> Any | None:
    backend = config.dense_backend.lower().strip()
    if backend in {"", "none"}:
        return None
    if backend == "lexical_hash":
        return LexicalHashEncoder(dim=config.lexical_hash_dim)
    if backend == "sentence_transformer":
        model_path = config.embedding_model_path
        if not model_path:
            raise RuntimeError("embedding_model_path is required for dense_backend=sentence_transformer")
        return SentenceTransformerEncoder(
            model_path=model_path,
            device=config.embedding_device,
            batch_size=config.embedding_batch_size,
        )
    raise ValueError(f"Unsupported dense backend: {config.dense_backend}")


def cosine_search(
    *,
    encoder: Any | None,
    query: str,
    doc_embeddings: list[list[float]] | None,
    top_k: int,
) -> list[dict[str, Any]]:
    if encoder is None or not doc_embeddings:
        return []
    query_embedding = encoder.encode([query])[0]
    scores = [(index, dot(query_embedding, doc_embedding)) for index, doc_embedding in enumerate(doc_embeddings)]
    scores.sort(key=lambda item: item[1], reverse=True)
    return [
        {"doc_index": doc_index, "score": round(score, 8), "rank": rank}
        for rank, (doc_index, score) in enumerate(scores[: max(0, int(top_k))], start=1)
    ]


def reciprocal_rank_fusion(
    *,
    lexical_hits: list[dict[str, Any]],
    dense_hits: list[dict[str, Any]],
    top_k: int,
    rrf_k: int,
) -> list[dict[str, Any]]:
    merged: dict[int, dict[str, Any]] = {}
    for hit_type, hits in (("lexical", lexical_hits), ("dense", dense_hits)):
        for hit in hits:
            doc_index = int(hit["doc_index"])
            row = merged.setdefault(
                doc_index,
                {
                    "doc_index": doc_index,
                    "rrf_score": 0.0,
                    "lexical_score": None,
                    "lexical_rank": None,
                    "dense_score": None,
                    "dense_rank": None,
                },
            )
            rank = int(hit["rank"])
            row["rrf_score"] += 1.0 / (rrf_k + rank)
            row[f"{hit_type}_score"] = float(hit["score"])
            row[f"{hit_type}_rank"] = rank
    ranked = sorted(merged.values(), key=lambda item: item["rrf_score"], reverse=True)[: max(0, int(top_k))]
    for rank, row in enumerate(ranked, start=1):
        row["fused_rank"] = rank
        row["rrf_score"] = round(row["rrf_score"], 8)
    return ranked


def token_overlap_features(query: str, document: str) -> dict[str, Any]:
    query_tokens = set(content_tokens(query))
    document_tokens = set(content_tokens(document))
    overlap = query_tokens & document_tokens
    number_overlap = set(NUMBER_RE.findall(query)) & set(NUMBER_RE.findall(document))
    query_token_ratio = (len(overlap) / len(query_tokens)) if query_tokens else 0.0
    document_token_ratio = (len(overlap) / len(document_tokens)) if document_tokens else 0.0
    return {
        "query_tokens": sorted(query_tokens),
        "document_tokens": sorted(document_tokens),
        "overlap_tokens": sorted(overlap),
        "number_overlap": sorted(number_overlap),
        "query_token_overlap_ratio": round(query_token_ratio, 6),
        "document_token_overlap_ratio": round(document_token_ratio, 6),
    }


def heuristic_validate(query: str, document: str, hit: dict[str, Any]) -> dict[str, Any]:
    features = token_overlap_features(query, document)
    lexical_rank = hit.get("lexical_rank")
    dense_rank = hit.get("dense_rank")
    query_ratio = float(features["query_token_overlap_ratio"])
    number_overlap = len(features["number_overlap"])
    strong_rank = (lexical_rank is not None and lexical_rank <= 3) or (dense_rank is not None and dense_rank <= 3)
    if query_ratio >= 0.55 and strong_rank:
        label = "direct_relevant"
    elif query_ratio >= 0.30 or (query_ratio >= 0.20 and number_overlap > 0):
        label = "partial_relevant"
    elif query_ratio >= 0.12 or number_overlap > 0:
        label = "background_related"
    else:
        label = "not_relevant"
    rationale = (
        f"heuristic overlap ratio={features['query_token_overlap_ratio']}, "
        f"number_overlap={number_overlap}, lexical_rank={lexical_rank}, dense_rank={dense_rank}"
    )
    return {
        "label": label,
        "positive": label in {"direct_relevant", "partial_relevant"},
        "confidence": None,
        "rationale": rationale,
        "features": features,
        "validator": "heuristic",
    }


def build_llm_messages(query: str, document_title: str, document: str) -> list[dict[str, str]]:
    title_text = truncate_text(document_title, 200)
    document_text = truncate_text(document, 1200)
    user_prompt = "\n\n".join(
        [
            "Judge whether the document is relevant for answering the query.",
            "Use only the query and the document excerpt below.",
            "Return strict JSON with fields: `label`, `positive`, `rationale`, `confidence`.",
            "Allowed labels: `direct_relevant`, `partial_relevant`, `background_related`, `not_relevant`, `uncertain`.",
            "`positive` must be true only for `direct_relevant` or `partial_relevant`.",
            "Document title:",
            title_text or "<empty>",
            "Document excerpt:",
            document_text or "<empty>",
            "Query:",
            query,
        ]
    )
    return [
        {"role": "system", "content": "You are a careful relevance judge. Output JSON only."},
        {"role": "user", "content": user_prompt},
    ]


def strip_code_fences(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines:
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    return stripped


def extract_chat_content(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        raise ValueError("LLM response does not contain choices.")
    message = (choices[0] or {}).get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        pieces = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                pieces.append(str(item.get("text") or ""))
        if pieces:
            return "".join(pieces)
    raise ValueError("Unable to extract text from LLM response.")


class OpenAICompatibleClient:
    def __init__(self, config: ValidationConfig):
        self.config = config

    def validate_ready(self) -> None:
        missing = []
        if not self.config.llm_base_url:
            missing.append("llm_base_url")
        if not self.config.llm_api_key:
            missing.append("llm_api_key")
        if not self.config.llm_model:
            missing.append("llm_model")
        if missing:
            raise RuntimeError("LLM validation is not configured: missing " + ", ".join(missing))

    def _endpoint(self) -> str:
        base = self.config.llm_base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return base + "/chat/completions"

    def chat_json(self, messages: list[dict[str, str]]) -> str:
        self.validate_ready()
        payload = {
            "model": self.config.llm_model,
            "messages": messages,
            "temperature": self.config.llm_temperature,
            "max_tokens": self.config.llm_max_tokens,
            "response_format": {"type": "json_object"},
        }
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.config.llm_api_key}",
            "Content-Type": "application/json",
        }
        request = urllib.request.Request(self._endpoint(), data=body, headers=headers, method="POST")
        attempts = max(1, self.config.llm_request_retries + 1)
        last_error: Exception | None = None
        for _ in range(attempts):
            try:
                with urllib.request.urlopen(request, timeout=self.config.llm_timeout_seconds) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                return extract_chat_content(payload)
            except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as exc:
                last_error = exc
                time.sleep(0.5)
        raise RuntimeError("LLM request failed.") from last_error


def parse_llm_validation(text: str) -> dict[str, Any]:
    payload = json.loads(strip_code_fences(text))
    label = str(payload.get("label") or "").strip()
    if label not in {"direct_relevant", "partial_relevant", "background_related", "not_relevant", "uncertain"}:
        raise ValueError("Invalid or missing `label` in LLM output.")
    positive = payload.get("positive")
    if not isinstance(positive, bool):
        raise ValueError("Invalid or missing `positive` in LLM output.")
    rationale = str(payload.get("rationale") or "").strip()
    if not rationale:
        raise ValueError("Invalid or missing `rationale` in LLM output.")
    confidence = payload.get("confidence")
    if confidence is not None:
        confidence = float(confidence)
    return {
        "label": label,
        "positive": positive,
        "rationale": rationale,
        "confidence": confidence,
        "validator": "llm_json",
        "raw": payload,
    }


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total <= 0:
        return (0.0, 0.0)
    phat = successes / total
    denom = 1.0 + (z * z) / total
    center = (phat + (z * z) / (2 * total)) / denom
    margin = (z * math.sqrt((phat * (1.0 - phat) / total) + ((z * z) / (4 * total * total)))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def format_ratio(value: float) -> str:
    return f"{value:.3f}"


def build_pairing_review_rows(
    *,
    pairing_name: str,
    pairing: PairingConfig,
    queries: list[SelectedQueryRecord],
    doc_rows: list[SelectedDocumentRecord],
    fused_hits_by_query: dict[str, list[dict[str, Any]]],
    validation: ValidationConfig,
) -> list[dict[str, Any]]:
    interleaved: list[dict[str, Any]] = []
    max_rank = max((len(hits) for hits in fused_hits_by_query.values()), default=0)
    query_by_id = {query.record_id: query for query in queries}
    for rank_index in range(min(validation.judge_top_k_per_query, max_rank)):
        for query in queries:
            hits = fused_hits_by_query.get(query.record_id) or []
            if rank_index >= len(hits):
                continue
            hit = dict(hits[rank_index])
            doc = doc_rows[int(hit["doc_index"])]
            interleaved.append(
                {
                    "pairing_name": pairing_name,
                    "control_label": pairing.control_label,
                    "query_record_id": query.record_id,
                    "query_dataset": query.dataset,
                    "query_artifact": query.artifact,
                    "query": query.query,
                    "target_pool": doc.pool_name,
                    "target_source_name": doc.source_name,
                    "target_dataset": doc.dataset,
                    "target_artifact": doc.artifact,
                    "target_record_id": doc.record_id,
                    "target_title": doc.title,
                    "target_document": doc.document,
                    "target_origin_query": doc.origin_query,
                    "target_origin_answer": doc.origin_answer,
                    "lexical_score": hit.get("lexical_score"),
                    "lexical_rank": hit.get("lexical_rank"),
                    "dense_score": hit.get("dense_score"),
                    "dense_rank": hit.get("dense_rank"),
                    "rrf_score": hit.get("rrf_score"),
                    "fused_rank": hit.get("fused_rank"),
                    "validation_label": None,
                    "validation_positive": None,
                    "validation_rationale": None,
                }
            )
    return interleaved


def render_review_markdown(path: Path, rows: list[dict[str, Any]], max_examples: int = 30) -> None:
    lines = [
        "# Cross-Dataset Relevance Review Sample",
        "",
        f"- Candidate pairs: `{len(rows)}`",
        f"- Preview examples: `{min(len(rows), max_examples)}`",
        "",
    ]
    for index, row in enumerate(rows[:max_examples], start=1):
        lines.extend(
            [
                f"## Example {index}",
                "",
                f"- Pairing: `{row['pairing_name']}`",
                f"- Query dataset: `{row['query_dataset']}/{row['query_artifact']}`",
                f"- Target dataset: `{row['target_dataset']}/{row['target_artifact']}`",
                f"- Query record: `{row['query_record_id']}`",
                f"- Target record: `{row['target_record_id']}`",
                f"- Fused rank: `{row['fused_rank']}`",
                f"- Lexical score/rank: `{row['lexical_score']}` / `{row['lexical_rank']}`",
                f"- Dense score/rank: `{row['dense_score']}` / `{row['dense_rank']}`",
                "",
                f"Query: {row['query']}",
                "",
                f"Target title: {row['target_title'] or '<empty>'}",
                "",
                f"Target document: {truncate_text(row['target_document'], 800) or '<empty>'}",
                "",
                f"Target origin query: {row['target_origin_query'] or '<empty>'}",
                "",
            ]
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def summarize_pairing_results(
    *,
    pairing: PairingConfig,
    queries: list[SelectedQueryRecord],
    doc_pool_result: DocumentPoolBuildResult,
    fused_hits_by_query: dict[str, list[dict[str, Any]]],
    validation_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    validated_positive_by_query: set[str] = set()
    validated_direct_by_query: set[str] = set()
    validated_rows_by_query: dict[str, list[dict[str, Any]]] = {}
    for row in validation_rows:
        query_id = str(row["query_record_id"])
        validated_rows_by_query.setdefault(query_id, []).append(row)
        if row.get("validation_positive") is True:
            validated_positive_by_query.add(query_id)
        if row.get("validation_label") == "direct_relevant":
            validated_direct_by_query.add(query_id)

    query_count = len(queries)
    weak_hits = len(validated_positive_by_query)
    strong_hits = len(validated_direct_by_query)
    weak_interval = wilson_interval(weak_hits, query_count)
    strong_interval = wilson_interval(strong_hits, query_count)

    positive_examples = [
        row
        for row in validation_rows
        if row.get("validation_positive") is True
    ][:10]

    return {
        "pairing_name": pairing.name,
        "control_label": pairing.control_label,
        "notes": pairing.notes,
        "query_count": query_count,
        "document_pool_size": len(doc_pool_result.rows),
        "document_pool_coverage": doc_pool_result.to_summary(),
        "validated_pair_count": len(validation_rows),
        "validated_query_coverage": len(validated_rows_by_query),
        "weak_positive_query_hits": weak_hits,
        "weak_positive_query_rate": round(weak_hits / query_count, 6) if query_count else 0.0,
        "weak_positive_query_rate_ci95": [round(weak_interval[0], 6), round(weak_interval[1], 6)],
        "strong_positive_query_hits": strong_hits,
        "strong_positive_query_rate": round(strong_hits / query_count, 6) if query_count else 0.0,
        "strong_positive_query_rate_ci95": [round(strong_interval[0], 6), round(strong_interval[1], 6)],
        "positive_examples": positive_examples,
    }


def build_summary_markdown(
    *,
    config: ExperimentConfig,
    query_set_sizes: dict[str, int],
    doc_pool_summaries: dict[str, dict[str, Any]],
    pairing_summaries: list[dict[str, Any]],
) -> str:
    lines = [
        "# Cross-Dataset Relevance Pilot",
        "",
        "## Scope",
        "",
        "- 本实验的文档池不是原始完整 corpus，而是“已通过第二阶段筛选的 query 所对应的文档集合”。",
        "- 因此结果衡量的是当前 benchmark 资产内部的跨数据集相关性信号，而不是原始数据宇宙中的真实上限。",
        "- 检索层使用 `BM25` 与可选 dense scoring；验证层默认只做低成本 heuristic/LLM 抽样，不进行大规模逐对标注。",
        "",
        "## Query Sets",
        "",
    ]
    for name, count in sorted(query_set_sizes.items()):
        lines.append(f"- `{name}`: `{count}` queries")
    lines.extend(["", "## Document Pools", ""])
    for name, summary in sorted(doc_pool_summaries.items()):
        lines.append(
            f"- `{name}`: deduped=`{summary['deduped_row_count']}` matched=`{summary['matched_row_count']}` usable=`{summary['usable_row_count']}` reader=`{summary['reader_name']}`"
        )
    lines.extend(["", "## Pairing Results", ""])
    for summary in pairing_summaries:
        lines.extend(
            [
                f"### {summary['pairing_name']}",
                "",
                f"- Control label: `{summary['control_label'] or 'n/a'}`",
                f"- Query count: `{summary['query_count']}`",
                f"- Document pool size: `{summary['document_pool_size']}`",
                f"- Validated pairs: `{summary['validated_pair_count']}`",
                f"- Weak positive query rate: `{format_ratio(summary['weak_positive_query_rate'])}` "
                f"(95% CI `{format_ratio(summary['weak_positive_query_rate_ci95'][0])}`-`{format_ratio(summary['weak_positive_query_rate_ci95'][1])}`)",
                f"- Strong positive query rate: `{format_ratio(summary['strong_positive_query_rate'])}` "
                f"(95% CI `{format_ratio(summary['strong_positive_query_rate_ci95'][0])}`-`{format_ratio(summary['strong_positive_query_rate_ci95'][1])}`)",
                "",
            ]
        )
        if summary.get("positive_examples"):
            lines.append("Top positive examples:")
            for example in summary["positive_examples"][:3]:
                lines.append(
                    f"- `{example['query_record_id']}` -> `{example['target_record_id']}` "
                    f"label=`{example['validation_label']}` query=`{truncate_text(example['query'], 120)}`"
                )
            lines.append("")
    lines.extend(
        [
            "## Notes",
            "",
            "- 若同域 pairings 的 weak/strong positive rate 仍接近 0，说明至少在当前已选资产里，跨数据集相关性标注的收益可能有限。",
            "- 若相关性集中出现在少数 pairings，应优先做局部 pairing 标注，而不是全量笛卡尔积标注。",
            "- 若自对照 pairings 都很弱，优先排查的是文档池覆盖率、reader 重建、以及检索参数，而不是直接下业务结论。",
        ]
    )
    return "\n".join(lines)


def run_experiment(config: ExperimentConfig) -> dict[str, Any]:
    output_root = config.runtime.output_root
    output_root.mkdir(parents=True, exist_ok=True)

    manifest_index = load_manifest_index(config.query_routing_manifest_path)

    query_sets: dict[str, list[SelectedQueryRecord]] = {}
    for name, query_cfg in config.query_sets.items():
        rows = load_selected_queries(config.selected_results_root, query_cfg.source_name)
        rows = stable_sample(rows, query_cfg.max_items, query_cfg.sample_seed)
        query_sets[name] = rows

    doc_pools: dict[str, DocumentPoolBuildResult] = {}
    for name, doc_cfg in config.document_pools.items():
        result = build_document_pool(
            pool_name=name,
            pool_cfg=doc_cfg,
            results_root=config.selected_results_root,
            manifest_index=manifest_index,
        )
        doc_pools[name] = result
        if config.runtime.save_doc_pool_snapshots:
            write_jsonl(output_root / "doc_pools" / f"{name}.jsonl", [row.to_dict() for row in result.rows])
            write_json(output_root / "doc_pools" / f"{name}.summary.json", result.to_summary())

    query_set_sizes = {name: len(rows) for name, rows in query_sets.items()}
    doc_pool_summaries = {name: result.to_summary() for name, result in doc_pools.items()}

    dense_encoder = build_dense_encoder(config.retrieval)
    pairing_summaries: list[dict[str, Any]] = []
    all_validation_rows: list[dict[str, Any]] = []
    run_config_payload = asdict(config)
    run_config_payload["selected_results_root"] = str(config.selected_results_root)
    run_config_payload["query_routing_manifest_path"] = str(config.query_routing_manifest_path)
    run_config_payload["runtime"]["output_root"] = str(config.runtime.output_root)
    if run_config_payload["validation"]["llm_api_key"]:
        run_config_payload["validation"]["llm_api_key"] = "<redacted>"
    run_config_payload["loaded_env_files"] = list(config.loaded_env_files)
    write_json(output_root / "run_config.json", run_config_payload)

    client = OpenAICompatibleClient(config.validation) if config.validation.mode == "llm_json" else None
    total_llm_budget_used = 0

    for pairing in config.pairings:
        queries = query_sets[pairing.source_query_set]
        doc_pool_result = doc_pools[pairing.target_document_pool]
        docs = doc_pool_result.rows
        doc_texts = [row.index_text for row in docs]
        bm25 = BM25Index(doc_texts, k1=config.retrieval.bm25_k1, b=config.retrieval.bm25_b)
        doc_embeddings = dense_encoder.encode(doc_texts) if dense_encoder is not None and doc_texts else None

        candidate_rows: list[dict[str, Any]] = []
        fused_hits_by_query: dict[str, list[dict[str, Any]]] = {}
        for query in queries:
            lexical_hits = bm25.search(query.query, config.retrieval.top_k_lexical)
            dense_hits = cosine_search(
                encoder=dense_encoder,
                query=query.query,
                doc_embeddings=doc_embeddings,
                top_k=config.retrieval.top_k_dense,
            )
            fused_hits = reciprocal_rank_fusion(
                lexical_hits=lexical_hits,
                dense_hits=dense_hits,
                top_k=config.retrieval.top_k_fused,
                rrf_k=config.retrieval.rrf_k,
            )
            fused_hits_by_query[query.record_id] = fused_hits
            for hit in fused_hits:
                doc = docs[int(hit["doc_index"])]
                candidate_rows.append(
                    {
                        "pairing_name": pairing.name,
                        "query_record_id": query.record_id,
                        "query_dataset": query.dataset,
                        "query_artifact": query.artifact,
                        "query": query.query,
                        "target_record_id": doc.record_id,
                        "target_dataset": doc.dataset,
                        "target_artifact": doc.artifact,
                        "target_pool": doc.pool_name,
                        "target_source_name": doc.source_name,
                        "target_title": doc.title,
                        "target_document": doc.document,
                        "target_origin_query": doc.origin_query,
                        "target_origin_answer": doc.origin_answer,
                        **hit,
                    }
                )

        write_jsonl(output_root / "retrieval" / f"{pairing.name}.jsonl", candidate_rows)
        review_rows = build_pairing_review_rows(
            pairing_name=pairing.name,
            pairing=pairing,
            queries=queries,
            doc_rows=docs,
            fused_hits_by_query=fused_hits_by_query,
            validation=config.validation,
        )

        validation_rows: list[dict[str, Any]] = []
        if config.validation.mode == "heuristic":
            for row in review_rows:
                result = heuristic_validate(row["query"], row["target_title"] + "\n" + row["target_document"], row)
                row.update(
                    {
                        "validation_label": result["label"],
                        "validation_positive": result["positive"],
                        "validation_rationale": result["rationale"],
                        "validation_confidence": result["confidence"],
                        "validation_features": result["features"],
                        "validation_method": result["validator"],
                    }
                )
                validation_rows.append(row)
        elif config.validation.mode == "llm_json":
            assert client is not None
            pairing_budget_remaining = max(0, config.validation.llm_max_pairs_per_pairing)
            global_budget_remaining = max(0, config.validation.llm_max_pairs_total - total_llm_budget_used)
            for row in review_rows:
                if pairing_budget_remaining <= 0 or global_budget_remaining <= 0:
                    break
                messages = build_llm_messages(row["query"], row["target_title"], truncate_text(row["target_document"], config.validation.max_doc_chars))
                raw_text = client.chat_json(messages)
                result = parse_llm_validation(raw_text)
                row.update(
                    {
                        "validation_label": result["label"],
                        "validation_positive": result["positive"],
                        "validation_rationale": result["rationale"],
                        "validation_confidence": result["confidence"],
                        "validation_method": result["validator"],
                        "validation_raw_response_text": raw_text,
                    }
                )
                validation_rows.append(row)
                pairing_budget_remaining -= 1
                global_budget_remaining -= 1
                total_llm_budget_used += 1
        else:
            validation_rows = list(review_rows)

        write_jsonl(output_root / "validation" / f"{pairing.name}.jsonl", validation_rows)
        if config.runtime.save_review_markdown:
            render_review_markdown(output_root / "validation" / f"{pairing.name}.md", validation_rows)

        pairing_summary = summarize_pairing_results(
            pairing=pairing,
            queries=queries,
            doc_pool_result=doc_pool_result,
            fused_hits_by_query=fused_hits_by_query,
            validation_rows=validation_rows,
        )
        write_json(output_root / "summaries" / f"{pairing.name}.json", pairing_summary)
        pairing_summaries.append(pairing_summary)
        all_validation_rows.extend(validation_rows)

    summary_payload = {
        "selected_results_root": str(config.selected_results_root),
        "query_routing_manifest_path": str(config.query_routing_manifest_path),
        "query_set_sizes": query_set_sizes,
        "document_pools": doc_pool_summaries,
        "pairings": pairing_summaries,
        "validation_mode": config.validation.mode,
        "llm_pairs_used": total_llm_budget_used,
    }
    write_json(output_root / "summary.json", summary_payload)
    summary_markdown = build_summary_markdown(
        config=config,
        query_set_sizes=query_set_sizes,
        doc_pool_summaries=doc_pool_summaries,
        pairing_summaries=pairing_summaries,
    )
    (output_root / "summary.md").write_text(summary_markdown, encoding="utf-8")
    if all_validation_rows:
        write_jsonl(output_root / "validation" / "all_validation_rows.jsonl", all_validation_rows)
    return summary_payload
