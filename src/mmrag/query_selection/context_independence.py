from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = ROOT / "configs" / "query_context_independent_filtering_v1.yaml"
DEFAULT_ENV_PATHS = [ROOT / ".env", ROOT / ".env.local"]
MULTISPACE_RE = re.compile(r"\s+")
WORD_RE = re.compile(r"\w+", flags=re.UNICODE)

DEFAULT_FEWSHOT_EXAMPLES: list[dict[str, Any]] = [
    {
        "query": "人民币汇率市场化改革都经历了哪些重要步骤？",
        "cot": "问题主语和讨论对象完整明确，不依赖当前文档、表格或文档编号；即使不给原始材料，这仍然是一个客观成立的问题。",
        "pass": True,
        "context_dependency_type": "none",
    },
    {
        "query": "它们的远期结售汇签约情况怎样？",
        "cot": "问题中的“它们”没有独立指代对象，必须依赖前文或原始材料才能理解，因此脱离文档后问题本身不成立。",
        "pass": False,
        "context_dependency_type": "deictic_reference",
    },
    {
        "query": "How do transcriptome analysis and the identification of disease-specific proteins differ in addressing the molecular mechanisms of rheumatoid arthritis?",
        "cot": "比较对象和科学主题都明确，不需要依赖原始文档中的局部指代；这是一个独立成立的问题。",
        "pass": True,
        "context_dependency_type": "none",
    },
    {
        "query": "What is the main point of Table 1 in the given document?",
        "cot": "问题显式依赖给定文档中的 Table 1，脱离当前文档后无法确定所指对象，因此问题本身不独立成立。",
        "pass": False,
        "context_dependency_type": "table_reference",
    },
    {
        "query": "what is the name of the first french movie",
        "cot": "实体和关系都明确，虽然需要知识或检索才能回答，但问题本身独立成立，不依赖原始文档。",
        "pass": True,
        "context_dependency_type": "none",
    },
    {
        "query": "该公司在报告期内的这一项金额是多少？",
        "cot": "“该公司”“这一项”都依赖当前材料指代，离开文档无法知道具体问什么，因此应判为依赖上下文。",
        "pass": False,
        "context_dependency_type": "implicit_subject",
    },
]


@dataclass
class InputConfig:
    manifest_path: Path
    decision: str = "keep"
    sources: list[str] = field(default_factory=list)


@dataclass
class SelectionConfig:
    max_queries_per_dataset: int = 1000
    dedupe_queries: bool = True
    max_candidates_per_cluster: int = 8


@dataclass
class EmbeddingConfig:
    model_path: str = "/home/model/bge-base-en-v1.5"
    device: str = "auto"
    batch_size: int = 32
    normalize_embeddings: bool = True


@dataclass
class ClusteringConfig:
    algorithm: str = "minibatch_kmeans"
    max_clusters: int = 1000
    random_state: int = 42
    cluster_visit_order: str = "size_desc"
    representative_pool_size: int = 8


@dataclass
class PromptConfig:
    version: str = "context_independent_v1"
    cot_field: str = "cot"
    decision_field: str = "pass"
    confidence_field: str = "confidence"
    dependency_field: str = "context_dependency_type"
    fewshot_examples: list[dict[str, Any]] = field(default_factory=lambda: list(DEFAULT_FEWSHOT_EXAMPLES))


@dataclass
class LLMConfig:
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    timeout_seconds: int = 120
    temperature: float = 0.0
    max_tokens: int = 700
    request_retries: int = 1
    response_format: str = "json_object"
    max_concurrency: int = 1


@dataclass
class RuntimeConfig:
    output_root: Path
    prepare_only: bool = False
    limit_per_dataset: int | None = None
    save_prompt_preview: bool = True


@dataclass
class DatasetJob:
    name: str
    dataset: str
    artifact: str
    input_jsonl: Path
    spec_path: Path | None = None


@dataclass
class PipelineConfig:
    input: InputConfig
    selection: SelectionConfig
    embedding: EmbeddingConfig
    clustering: ClusteringConfig
    prompt: PromptConfig
    llm: LLMConfig
    runtime: RuntimeConfig
    jobs: list[DatasetJob] = field(default_factory=list)
    loaded_env_files: list[str] = field(default_factory=list)


def normalize_text(text: str) -> str:
    return MULTISPACE_RE.sub(" ", text).strip()


def normalize_query_key(text: str) -> str:
    return normalize_text(text).lower()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=json_default),
        encoding="utf-8",
    )


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, default=json_default) + "\n")


def emit_progress(message: str) -> None:
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[progress {timestamp}] {message}", file=sys.stderr, flush=True)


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
        if not env_key:
            continue
        if env_key in protected:
            continue
        env_value = parse_env_value(raw_value)
        if override or env_key not in os.environ:
            os.environ[env_key] = env_value


def load_default_env_files() -> list[str]:
    loaded: list[str] = []
    protected_keys = set(os.environ.keys())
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
    project_candidate = (ROOT / path).resolve()
    config_candidate = (base_dir / path).resolve()
    if config_candidate.exists() and not project_candidate.exists():
        return config_candidate
    return project_candidate


def load_pipeline_config(config_path: Path, output_root_override: Path | None = None) -> PipelineConfig:
    loaded_env_files = load_default_env_files()
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    base_dir = config_path.parent

    input_cfg = raw.get("input") or {}
    runtime_cfg = raw.get("runtime") or {}
    llm_cfg = raw.get("llm") or {}
    prompt_cfg = raw.get("prompt") or {}

    output_root = output_root_override or resolve_path(
        runtime_cfg.get("output_root", "outputs/query_context_independent_filtering_v1"),
        base_dir,
    )

    config = PipelineConfig(
        input=InputConfig(
            manifest_path=resolve_path(input_cfg["manifest_path"], base_dir),
            decision=str(input_cfg.get("decision", "keep")),
            sources=[str(item) for item in input_cfg.get("sources") or []],
        ),
        selection=SelectionConfig(
            max_queries_per_dataset=int((raw.get("selection") or {}).get("max_queries_per_dataset", 1000)),
            dedupe_queries=bool((raw.get("selection") or {}).get("dedupe_queries", True)),
            max_candidates_per_cluster=int((raw.get("selection") or {}).get("max_candidates_per_cluster", 8)),
        ),
        embedding=EmbeddingConfig(
            model_path=str((raw.get("embedding") or {}).get("model_path", "/home/model/bge-base-en-v1.5")),
            device=str((raw.get("embedding") or {}).get("device", "auto")),
            batch_size=int((raw.get("embedding") or {}).get("batch_size", 32)),
            normalize_embeddings=bool((raw.get("embedding") or {}).get("normalize_embeddings", True)),
        ),
        clustering=ClusteringConfig(
            algorithm=str((raw.get("clustering") or {}).get("algorithm", "minibatch_kmeans")),
            max_clusters=int((raw.get("clustering") or {}).get("max_clusters", 1000)),
            random_state=int((raw.get("clustering") or {}).get("random_state", 42)),
            cluster_visit_order=str((raw.get("clustering") or {}).get("cluster_visit_order", "size_desc")),
            representative_pool_size=int((raw.get("clustering") or {}).get("representative_pool_size", 8)),
        ),
        prompt=PromptConfig(
            version=str(prompt_cfg.get("version", "context_independent_v1")),
            cot_field=str(prompt_cfg.get("cot_field", "cot")),
            decision_field=str(prompt_cfg.get("decision_field", "pass")),
            confidence_field=str(prompt_cfg.get("confidence_field", "confidence")),
            dependency_field=str(prompt_cfg.get("dependency_field", "context_dependency_type")),
            fewshot_examples=list(prompt_cfg.get("fewshot_examples") or list(DEFAULT_FEWSHOT_EXAMPLES)),
        ),
        llm=LLMConfig(
            base_url=str(llm_cfg.get("base_url") or os.getenv("OPENAI_BASE_URL", "")),
            api_key=str(llm_cfg.get("api_key") or os.getenv("OPENAI_API_KEY", "")),
            model=str(llm_cfg.get("model") or os.getenv("OPENAI_MODEL", "")),
            timeout_seconds=int(llm_cfg.get("timeout_seconds", 120)),
            temperature=float(llm_cfg.get("temperature", 0.0)),
            max_tokens=int(llm_cfg.get("max_tokens", 700)),
            request_retries=int(llm_cfg.get("request_retries", 1)),
            response_format=str(llm_cfg.get("response_format", "json_object")),
            max_concurrency=max(1, int(llm_cfg.get("max_concurrency", 1))),
        ),
        runtime=RuntimeConfig(
            output_root=Path(output_root),
            prepare_only=bool(runtime_cfg.get("prepare_only", False)),
            limit_per_dataset=(
                int(runtime_cfg["limit_per_dataset"])
                if runtime_cfg.get("limit_per_dataset") not in (None, "")
                else None
            ),
            save_prompt_preview=bool(runtime_cfg.get("save_prompt_preview", True)),
        ),
    )
    config.jobs = discover_jobs(config.input)
    config.loaded_env_files = loaded_env_files
    return config


def discover_jobs(input_config: InputConfig) -> list[DatasetJob]:
    manifest = read_json(input_config.manifest_path)
    allowed = set(input_config.sources)
    jobs: list[DatasetJob] = []
    for item in manifest.get("datasets") or []:
        source_name = str(item["name"])
        if allowed and source_name not in allowed:
            continue
        decision_files = item.get("files") or {}
        input_file = decision_files.get(input_config.decision)
        if not input_file:
            continue
        jobs.append(
            DatasetJob(
                name=source_name,
                dataset=str(item["dataset"]),
                artifact=str(item["artifact"]),
                input_jsonl=Path(input_file).resolve(),
                spec_path=Path(item["spec_path"]).resolve() if item.get("spec_path") else None,
            )
        )
    return jobs


def load_candidates(job: DatasetJob, dedupe_queries: bool, limit: int | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    with job.input_jsonl.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            row = json.loads(raw_line)
            query = normalize_text(str(row.get("query") or ""))
            if not query:
                continue
            if dedupe_queries:
                key = normalize_query_key(query)
                if key in seen:
                    continue
                seen.add(key)
            row["query"] = query
            rows.append(row)
            if limit is not None and len(rows) >= limit:
                break
    return rows


def resolve_embedding_device(raw: str) -> str:
    if raw != "auto":
        return raw
    try:
        import torch
    except Exception:
        return "cpu"
    return "cuda" if torch.cuda.is_available() else "cpu"


def query_feature_tokens(text: str) -> list[str]:
    normalized = normalize_query_key(text)
    compact = normalized.replace(" ", "")
    tokens = [f"w:{token}" for token in WORD_RE.findall(normalized)]
    for n in (2, 3):
        if len(compact) < n:
            continue
        for start in range(len(compact) - n + 1):
            tokens.append(f"c{n}:{compact[start:start + n]}")
    if not tokens and normalized:
        tokens.append(f"raw:{normalized}")
    return tokens


def lexical_hash_embeddings(queries: list[str], dimension: int = 384) -> Any:
    try:
        import numpy as np
    except Exception as exc:
        raise RuntimeError("numpy is required for lexical-hash query embedding.") from exc

    matrix = np.zeros((len(queries), dimension), dtype=np.float32)
    for row_index, query in enumerate(queries):
        features = query_feature_tokens(query)
        if not features:
            continue
        for feature in features:
            digest = hashlib.md5(feature.encode("utf-8")).digest()
            slot = int.from_bytes(digest[:4], byteorder="little", signed=False) % dimension
            sign = -1.0 if digest[4] % 2 else 1.0
            matrix[row_index, slot] += sign
        norm = float(np.linalg.norm(matrix[row_index]))
        if norm > 0:
            matrix[row_index] /= norm
    return matrix


def embed_queries(queries: list[str], config: EmbeddingConfig) -> tuple[Any, str]:
    try:
        from sentence_transformers import SentenceTransformer
    except Exception as exc:
        if not queries:
            return lexical_hash_embeddings(queries), "lexical_hash_fallback"
        return lexical_hash_embeddings(queries), "lexical_hash_fallback"

    model = SentenceTransformer(config.model_path, device=resolve_embedding_device(config.device))
    embeddings = model.encode(
        queries,
        batch_size=config.batch_size,
        convert_to_numpy=True,
        normalize_embeddings=config.normalize_embeddings,
        show_progress_bar=False,
    )
    return embeddings, "sentence_transformers"


def hash_bucket_labels(embeddings: Any, cluster_count: int) -> list[int]:
    try:
        import numpy as np
    except Exception as exc:
        raise RuntimeError("numpy is required for lexical-hash clustering fallback.") from exc

    labels: list[int] = []
    for row in embeddings:
        vector = np.asarray(row, dtype=np.float32).ravel()
        digest = hashlib.md5(vector.tobytes()).digest()
        labels.append(int.from_bytes(digest[:4], byteorder="little", signed=False) % cluster_count)
    return labels


def cluster_embeddings(embeddings: Any, config: ClusteringConfig) -> tuple[list[int], str]:
    count = int(len(embeddings))
    if count == 0:
        return [], "none"
    if count == 1:
        return [0], "singleton"
    cluster_count = min(config.max_clusters, count)
    if cluster_count <= 1:
        return [0] * count, "singleton"
    if config.algorithm != "minibatch_kmeans":
        raise ValueError(f"Unsupported clustering algorithm: {config.algorithm}")
    try:
        from sklearn.cluster import MiniBatchKMeans
    except Exception as exc:
        return hash_bucket_labels(embeddings, cluster_count), "hash_bucket_fallback"
    model = MiniBatchKMeans(
        n_clusters=cluster_count,
        random_state=config.random_state,
        batch_size=min(max(64, cluster_count * 2), max(256, count)),
        n_init=10,
    )
    labels = model.fit_predict(embeddings)
    return [int(item) for item in labels.tolist()], "minibatch_kmeans"


def build_cluster_members(labels: list[int]) -> dict[int, list[int]]:
    cluster_members: dict[int, list[int]] = {}
    for index, label in enumerate(labels):
        cluster_members.setdefault(int(label), []).append(index)
    return cluster_members


def order_cluster_ids(cluster_members: dict[int, list[int]], visit_order: str) -> list[int]:
    cluster_ids = list(cluster_members.keys())
    if visit_order == "size_desc":
        cluster_ids.sort(key=lambda cid: (-len(cluster_members[cid]), cid))
        return cluster_ids
    cluster_ids.sort()
    return cluster_ids


def representative_indices(
    embeddings: Any,
    cluster_members: dict[int, list[int]],
    cluster_id: int,
    top_k: int,
) -> list[int]:
    try:
        import numpy as np
    except Exception as exc:
        raise RuntimeError("numpy is required for representative selection.") from exc
    positions = cluster_members[cluster_id]
    if len(positions) <= top_k:
        return list(positions)
    cluster_vectors = embeddings[positions]
    centroid = np.mean(cluster_vectors, axis=0)
    if cluster_vectors.ndim != 2:
        return list(positions[:top_k])
    scores = cluster_vectors @ centroid
    order = np.argsort(scores)[::-1]
    return [int(positions[idx]) for idx in order[:top_k]]


def build_prompt_messages(query: str, config: PromptConfig) -> list[dict[str, str]]:
    examples: list[str] = []
    for idx, example in enumerate(config.fewshot_examples, start=1):
        examples.append(
            "\n".join(
                [
                    f"Example {idx}",
                    f"Query: {example['query']}",
                    "JSON:",
                    json.dumps(
                        {
                            config.cot_field: example["cot"],
                            config.decision_field: example["pass"],
                            config.dependency_field: example.get("context_dependency_type", "none"),
                        },
                        ensure_ascii=False,
                    ),
                ]
            )
        )
    user_prompt = "\n\n".join(
        [
            "You are judging whether a query is context-independent.",
            "Judge the query using the query alone. Do not assume any hidden document, answer, or title.",
            "A query passes if the question itself still makes sense without the original document.",
            "A query fails if it depends on document-local references such as 文档1, 表1, 图2, 它们, 该公司, 这一项, the given document, this table, or similar context-bound references.",
            f"Return strict JSON with fields `{config.cot_field}` and `{config.decision_field}`.",
            f"`{config.cot_field}` must be a concise reasoning process.",
            f"`{config.decision_field}` must be a boolean.",
            f"Optional field: `{config.dependency_field}`.",
            "Few-shot examples:",
            *examples,
            "Now judge this query:",
            query,
        ]
    )
    return [
        {
            "role": "system",
            "content": "You are a strict evaluator. Output JSON only.",
        },
        {
            "role": "user",
            "content": user_prompt,
        },
    ]


def build_prompt_preview(config: PipelineConfig, sample_query: str) -> dict[str, Any]:
    return {
        "prompt_version": config.prompt.version,
        "messages": build_prompt_messages(sample_query, config.prompt),
    }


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


def parse_llm_judgment(text: str, prompt_config: PromptConfig) -> dict[str, Any]:
    payload = json.loads(strip_code_fences(text))
    cot = payload.get(prompt_config.cot_field)
    decision = payload.get(prompt_config.decision_field)
    if not isinstance(cot, str) or not cot.strip():
        raise ValueError(f"Missing or invalid `{prompt_config.cot_field}` in model output.")
    if not isinstance(decision, bool):
        raise ValueError(f"Missing or invalid `{prompt_config.decision_field}` in model output.")
    confidence = payload.get(prompt_config.confidence_field)
    if confidence is not None:
        try:
            confidence = float(confidence)
        except Exception as exc:
            raise ValueError(f"Invalid `{prompt_config.confidence_field}` in model output.") from exc
    dependency_type = payload.get(prompt_config.dependency_field)
    return {
        "cot": cot.strip(),
        "pass": decision,
        "confidence": confidence,
        "context_dependency_type": dependency_type or ("none" if decision else "other"),
        "raw": payload,
    }


class OpenAICompatibleClient:
    def __init__(self, config: LLMConfig):
        self.config = config

    def validate_ready(self) -> None:
        missing = []
        if not self.config.base_url:
            missing.append("base_url")
        if not self.config.api_key:
            missing.append("api_key")
        if not self.config.model:
            missing.append("model")
        if missing:
            raise RuntimeError(
                "LLM configuration is incomplete: missing "
                + ", ".join(missing)
                + ". Fill these fields in the config or environment before running without --prepare-only."
            )

    def _endpoint(self) -> str:
        base = self.config.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return base + "/chat/completions"

    def chat_json(self, messages: list[dict[str, str]]) -> str:
        self.validate_ready()
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        if self.config.response_format == "json_object":
            payload["response_format"] = {"type": "json_object"}
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        request = urllib.request.Request(self._endpoint(), data=body, headers=headers, method="POST")
        attempts = max(1, self.config.request_retries + 1)
        last_error: Exception | None = None
        for _ in range(attempts):
            try:
                with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                    return extract_chat_content(payload)
            except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as exc:
                last_error = exc
                time.sleep(0.5)
        raise RuntimeError("LLM request failed.") from last_error


def extract_chat_content(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        raise ValueError("LLM response does not contain choices.")
    first = choices[0]
    message = first.get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        chunks = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                chunks.append(str(item.get("text") or ""))
        if chunks:
            return "".join(chunks)
    raise ValueError("Unable to extract text content from LLM response.")


def judge_cluster_candidates(
    *,
    client: OpenAICompatibleClient,
    job: DatasetJob,
    prompt_config: PromptConfig,
    candidates: list[dict[str, Any]],
    cluster_id: int,
    representative_indices: list[int],
) -> dict[str, Any]:
    judgment_rows: list[dict[str, Any]] = []
    selected_row: dict[str, Any] | None = None
    attempts_used = 0

    for attempt_index, candidate_index in enumerate(representative_indices, start=1):
        candidate = candidates[candidate_index]
        messages = build_prompt_messages(candidate["query"], prompt_config)
        raw_text = client.chat_json(messages)
        judgment = parse_llm_judgment(raw_text, prompt_config)
        attempts_used = attempt_index
        log_row = {
            "cluster_id": int(cluster_id),
            "attempt_index": attempt_index,
            "dataset": job.dataset,
            "artifact": job.artifact,
            "record_id": candidate["record_id"],
            "query": candidate["query"],
            "pass": judgment["pass"],
            "cot": judgment["cot"],
            "confidence": judgment["confidence"],
            "context_dependency_type": judgment["context_dependency_type"],
            "raw_response_text": raw_text,
        }
        judgment_rows.append(log_row)
        if judgment["pass"]:
            selected_row = {
                "selection_index": None,
                "cluster_id": int(cluster_id),
                "representative_rank": attempt_index - 1,
                "dataset": job.dataset,
                "artifact": job.artifact,
                "source_name": job.name,
                "record_id": candidate["record_id"],
                "split": candidate.get("split"),
                "query": candidate["query"],
                "cot": judgment["cot"],
                "pass": True,
                "confidence": judgment["confidence"],
                "context_dependency_type": judgment["context_dependency_type"],
                "source_jsonl": str(job.input_jsonl),
            }
            break

    return {
        "cluster_id": int(cluster_id),
        "attempts_used": attempts_used,
        "judgment_rows": judgment_rows,
        "selected_row": selected_row,
    }


def run_dataset_job(job: DatasetJob, config: PipelineConfig) -> dict[str, Any]:
    output_dir = config.runtime.output_root / job.name
    output_dir.mkdir(parents=True, exist_ok=True)
    emit_progress(
        f"[{job.name}] loading candidates from {job.input_jsonl}"
    )
    candidates = load_candidates(
        job=job,
        dedupe_queries=config.selection.dedupe_queries,
        limit=config.runtime.limit_per_dataset,
    )
    run_config_payload = asdict(config)
    run_config_payload["runtime"]["output_root"] = str(config.runtime.output_root)
    run_config_payload["input"]["manifest_path"] = str(config.input.manifest_path)
    run_config_payload["llm"]["api_key"] = "<redacted>" if config.llm.api_key else ""
    run_config_payload["jobs"] = [
        {
            "name": job.name,
            "dataset": job.dataset,
            "artifact": job.artifact,
            "input_jsonl": str(job.input_jsonl),
            "spec_path": str(job.spec_path) if job.spec_path else None,
        }
    ]
    run_config_payload["loaded_env_files"] = list(config.loaded_env_files)
    write_json(output_dir / "run_config.json", run_config_payload)

    if not candidates:
        emit_progress(f"[{job.name}] no candidate queries found; writing empty summary")
        summary = {
            "name": job.name,
            "dataset": job.dataset,
            "artifact": job.artifact,
            "candidate_count": 0,
            "selected_count": 0,
            "cluster_count": 0,
            "prepare_only": config.runtime.prepare_only,
        }
        write_json(output_dir / "summary.json", summary)
        return summary

    if config.runtime.save_prompt_preview:
        write_json(output_dir / "prompt_preview.json", build_prompt_preview(config, candidates[0]["query"]))

    queries = [row["query"] for row in candidates]
    emit_progress(f"[{job.name}] loaded {len(candidates)} candidate queries; building embeddings")
    embeddings, embedding_backend = embed_queries(queries, config.embedding)
    emit_progress(f"[{job.name}] embeddings ready via `{embedding_backend}`; clustering queries")
    labels, clustering_backend = cluster_embeddings(embeddings, config.clustering)
    cluster_members = build_cluster_members(labels)
    cluster_ids = order_cluster_ids(cluster_members, config.clustering.cluster_visit_order)
    emit_progress(
        f"[{job.name}] clustering ready via `{clustering_backend}`; "
        f"{len(cluster_ids)} clusters from {len(candidates)} candidates"
    )

    representative_plan_rows: list[dict[str, Any]] = []
    cluster_summaries: list[dict[str, Any]] = []
    cluster_representatives: dict[int, list[int]] = {}
    for cluster_id in cluster_ids:
        rep_indices = representative_indices(
            embeddings=embeddings,
            cluster_members=cluster_members,
            cluster_id=cluster_id,
            top_k=min(config.clustering.representative_pool_size, config.selection.max_candidates_per_cluster),
        )
        cluster_representatives[cluster_id] = rep_indices
        cluster_summaries.append(
            {
                "cluster_id": int(cluster_id),
                "size": len(cluster_members[cluster_id]),
                "representative_record_ids": [candidates[idx]["record_id"] for idx in rep_indices],
                "selected_record_id": None,
                "attempts_used": 0,
            }
        )
        for rank, idx in enumerate(rep_indices):
            representative_plan_rows.append(
                {
                    "cluster_id": int(cluster_id),
                    "representative_rank": rank,
                    "record_id": candidates[idx]["record_id"],
                    "query": candidates[idx]["query"],
                    "dataset": job.dataset,
                    "artifact": job.artifact,
                }
            )

    write_jsonl(output_dir / "representative_plan.jsonl", representative_plan_rows)
    emit_progress(
        f"[{job.name}] representative plan written with {len(representative_plan_rows)} candidate judgments"
    )

    selected_rows: list[dict[str, Any]] = []
    selection_index_rows: list[dict[str, Any]] = []
    judgment_rows: list[dict[str, Any]] = []

    if not config.runtime.prepare_only:
        client = OpenAICompatibleClient(config.llm)
        selected_limit = config.selection.max_queries_per_dataset
        cluster_summary_map = {row["cluster_id"]: row for row in cluster_summaries}
        max_workers = min(max(1, config.llm.max_concurrency), max(1, len(cluster_ids)))
        emit_progress(
            f"[{job.name}] starting LLM judgments; target up to {selected_limit} selected queries "
            f"with max_concurrency={max_workers}"
        )
        cluster_results: dict[int, dict[str, Any]] = {}
        completed_clusters = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_map = {
                executor.submit(
                    judge_cluster_candidates,
                    client=client,
                    job=job,
                    prompt_config=config.prompt,
                    candidates=candidates,
                    cluster_id=cluster_id,
                    representative_indices=cluster_representatives[cluster_id][
                        : config.selection.max_candidates_per_cluster
                    ],
                ): cluster_id
                for cluster_id in cluster_ids
            }
            for future in concurrent.futures.as_completed(future_map):
                cluster_id = future_map[future]
                cluster_results[cluster_id] = future.result()
                completed_clusters += 1
                if completed_clusters == 1 or completed_clusters % 25 == 0 or completed_clusters == len(cluster_ids):
                    completed_judgments = sum(
                        len(item["judgment_rows"]) for item in cluster_results.values()
                    )
                    completed_selected = sum(
                        1 for item in cluster_results.values() if item.get("selected_row") is not None
                    )
                    emit_progress(
                        f"[{job.name}] completed cluster judgments {completed_clusters}/{len(cluster_ids)} "
                        f"({completed_selected} pass clusters, {completed_judgments} judgments)"
                    )

        for cluster_id in cluster_ids:
            if len(selected_rows) >= selected_limit:
                break
            cluster_result = cluster_results[cluster_id]
            judgment_rows.extend(cluster_result["judgment_rows"])
            cluster_summary_map[cluster_id]["attempts_used"] = cluster_result["attempts_used"]
            selected_row = cluster_result.get("selected_row")
            if selected_row is not None:
                cluster_summary_map[cluster_id]["selected_record_id"] = selected_row["record_id"]
                selected_row["selection_index"] = len(selected_rows)
                selected_rows.append(selected_row)
                selection_index_rows.append(selected_row)
                emit_progress(
                    f"[{job.name}] selected query {len(selected_rows)}/{selected_limit} "
                    f"from cluster {cluster_id}"
                )
    else:
        emit_progress(f"[{job.name}] prepare-only mode; skipping LLM judgments")

    write_jsonl(output_dir / "selected_queries.jsonl", selected_rows)
    write_jsonl(output_dir / "selection_index.jsonl", selection_index_rows)
    write_jsonl(output_dir / "llm_judgments.jsonl", judgment_rows)
    write_json(output_dir / "cluster_summary.json", cluster_summaries)

    summary = {
        "name": job.name,
        "dataset": job.dataset,
        "artifact": job.artifact,
        "candidate_count": len(candidates),
        "cluster_count": len(cluster_ids),
        "selected_count": len(selected_rows),
        "judgment_count": len(judgment_rows),
        "prepare_only": config.runtime.prepare_only,
        "embedding_backend": embedding_backend,
        "clustering_backend": clustering_backend,
        "artifacts": {
            "run_config": str(output_dir / "run_config.json"),
            "prompt_preview": str(output_dir / "prompt_preview.json") if config.runtime.save_prompt_preview else None,
            "representative_plan": str(output_dir / "representative_plan.jsonl"),
            "cluster_summary": str(output_dir / "cluster_summary.json"),
            "selected_queries": str(output_dir / "selected_queries.jsonl"),
            "selection_index": str(output_dir / "selection_index.jsonl"),
            "llm_judgments": str(output_dir / "llm_judgments.jsonl"),
        },
    }
    write_json(output_dir / "summary.json", summary)
    emit_progress(
        f"[{job.name}] completed with {summary['selected_count']} selected, "
        f"{summary['judgment_count']} judgments, {summary['cluster_count']} clusters"
    )
    return summary


def run_context_independence_pipeline(config: PipelineConfig) -> list[dict[str, Any]]:
    config.runtime.output_root.mkdir(parents=True, exist_ok=True)
    summaries = []
    total_jobs = len(config.jobs)
    emit_progress(
        f"starting context-independence pipeline for {total_jobs} dataset(s); "
        f"prepare_only={config.runtime.prepare_only}"
    )
    for job_index, job in enumerate(config.jobs, start=1):
        emit_progress(f"dataset {job_index}/{total_jobs}: {job.name}")
        summaries.append(run_dataset_job(job, config))
    write_json(config.runtime.output_root / "all_summaries.json", summaries)
    emit_progress(f"pipeline finished; wrote {len(summaries)} dataset summaries")
    return summaries


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Cluster query-routing keep pools and run LLM-based context-independence filtering."
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="YAML config for context-independent query filtering.",
    )
    parser.add_argument(
        "--output-root",
        default=None,
        help="Optional override for the pipeline output root.",
    )
    parser.add_argument(
        "--sources",
        nargs="*",
        default=None,
        help="Optional source names from the manifest to run.",
    )
    parser.add_argument(
        "--prepare-only",
        action="store_true",
        help="Skip LLM calls and only prepare clusters, representatives, and prompt preview files.",
    )
    parser.add_argument(
        "--limit-per-dataset",
        type=int,
        default=None,
        help="Optional cap on loaded candidate queries per dataset for smoke tests.",
    )
    return parser


def apply_cli_overrides(config: PipelineConfig, args: argparse.Namespace) -> PipelineConfig:
    if args.sources:
        config.input.sources = [str(item) for item in args.sources]
        config.jobs = discover_jobs(config.input)
    if args.prepare_only:
        config.runtime.prepare_only = True
    if args.limit_per_dataset is not None:
        config.runtime.limit_per_dataset = int(args.limit_per_dataset)
    return config
