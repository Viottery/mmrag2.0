from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import random
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import requests
import yaml

try:
    import numpy as np
except Exception as exc:  # pragma: no cover
    raise RuntimeError("paper_eval requires numpy.") from exc

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, f1_score
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.pipeline import Pipeline
    from sklearn.svm import LinearSVC
except Exception:
    TfidfVectorizer = None  # type: ignore[assignment]
    LogisticRegression = None  # type: ignore[assignment]
    Pipeline = None  # type: ignore[assignment]
    LinearSVC = None  # type: ignore[assignment]
    MultinomialNB = None  # type: ignore[assignment]
    accuracy_score = None  # type: ignore[assignment]
    f1_score = None  # type: ignore[assignment]
try:
    from sentence_transformers import CrossEncoder, SentenceTransformer
except Exception:
    CrossEncoder = None  # type: ignore[assignment]
    SentenceTransformer = None  # type: ignore[assignment]

from mmrag.cross_dataset.relevance import BM25Index


ROOT = Path(__file__).resolve().parents[3]
LOCAL_MODEL_ROOT = Path("/home/model")
DEFAULT_SELECTED_ROOT = ROOT / "outputs" / "query_context_independent_filtering_formal_complete_current"
DEFAULT_MANIFEST_PATH = ROOT / "outputs" / "query_routing_filtering_complete_current" / "indices" / "manifest.json"
DEFAULT_DATASETS_YAML = ROOT / "configs" / "datasets.yaml"
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "paper_eval_v1"
WORD_RE = re.compile(r"\w+", flags=re.UNICODE)
SPACE_RE = re.compile(r"\s+")
_DENSE_MODEL_CACHE: dict[str, Any] = {}
_CROSS_ENCODER_CACHE: dict[str, Any] = {}


@dataclass
class RuntimeOptions:
    dry_run: bool
    sample_per_source: int
    max_sources: int
    random_seed: int
    test_ratio: float
    dev_ratio: float
    output_dir: Path


def call_openai_compatible_chat(
    model: str,
    messages: list[dict[str, str]],
    temperature: float = 0.0,
    max_tokens: int = 128,
    timeout_sec: int = 60,
) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "").strip().rstrip("/")
    if not api_key or not base_url:
        raise RuntimeError("Missing OPENAI_API_KEY / OPENAI_BASE_URL for API model call.")
    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    response = requests.post(url, headers=headers, json=payload, timeout=timeout_sec)
    response.raise_for_status()
    data = response.json()
    choices = data.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    return normalize_text(message.get("content"))


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return SPACE_RE.sub(" ", value).strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return SPACE_RE.sub(" ", " ".join(normalize_text(x) for x in value if x is not None)).strip()
    if isinstance(value, dict):
        try:
            return normalize_text(json.dumps(value, ensure_ascii=False, sort_keys=True))
        except Exception:
            return normalize_text(repr(value))
    return SPACE_RE.sub(" ", str(value)).strip()


def token_set(text: str) -> set[str]:
    return {tok.lower() for tok in WORD_RE.findall(normalize_text(text))}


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


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def log_progress(scope: str, current: int, total: int, detail: str = "") -> None:
    total_safe = max(1, total)
    pct = int(current * 100 / total_safe)
    bar_width = 30
    filled = int((current / total_safe) * bar_width)
    bar = "#" * filled + "-" * (bar_width - filled)
    suffix = f" {detail}" if detail else ""
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print(f"[{ts}][progress][{scope}] [{bar}] {current}/{total_safe} ({pct}%){suffix}", flush=True)


def should_report_progress(current: int, total: int) -> bool:
    total_safe = max(1, total)
    step = max(1, total_safe // 100)  # ~1% granularity
    return current == 1 or current == total_safe or (current % step == 0)


def stable_hash(text: str) -> int:
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)


def hash_split(record_id: str, seed: int, test_ratio: float, dev_ratio: float) -> str:
    value = stable_hash(f"{record_id}::{seed}") % 10000
    test_cut = int(test_ratio * 10000)
    dev_cut = int((test_ratio + dev_ratio) * 10000)
    if value < test_cut:
        return "test"
    if value < dev_cut:
        return "dev"
    return "train"


def softmax(scores: np.ndarray) -> np.ndarray:
    shifted = scores - np.max(scores, axis=1, keepdims=True)
    exp_values = np.exp(shifted)
    denom = np.sum(exp_values, axis=1, keepdims=True)
    denom = np.where(denom == 0, 1.0, denom)
    return exp_values / denom


def compute_ece(y_true: list[str], y_pred: list[str], confidences: list[float], bins: int = 10) -> float:
    if not y_true:
        return 0.0
    total = len(y_true)
    ece = 0.0
    for idx in range(bins):
        lower = idx / bins
        upper = (idx + 1) / bins
        indices = [i for i, c in enumerate(confidences) if (c >= lower and (c < upper or (idx == bins - 1 and c <= upper)))]
        if not indices:
            continue
        acc = sum(1 for i in indices if y_true[i] == y_pred[i]) / len(indices)
        conf = sum(confidences[i] for i in indices) / len(indices)
        ece += abs(acc - conf) * (len(indices) / total)
    return float(ece)


def compute_brier(y_true: list[str], labels: list[str], probs: np.ndarray) -> float:
    if not y_true or probs.size == 0:
        return 0.0
    label_to_idx = {label: i for i, label in enumerate(labels)}
    total = 0.0
    for i, label in enumerate(y_true):
        target = np.zeros(len(labels), dtype=np.float64)
        target[label_to_idx[label]] = 1.0
        total += float(np.mean((probs[i] - target) ** 2))
    return total / len(y_true)


def normalize_answer(text: str) -> str:
    cleaned = normalize_text(text).lower()
    cleaned = re.sub(r"[^\w\s]", " ", cleaned)
    return SPACE_RE.sub(" ", cleaned).strip()


def exact_match(pred: str, gold: str) -> float:
    if not gold:
        return 0.0
    return 1.0 if normalize_answer(pred) == normalize_answer(gold) else 0.0


def token_f1(pred: str, gold: str) -> float:
    gold_tokens = normalize_answer(gold).split()
    pred_tokens = normalize_answer(pred).split()
    if not gold_tokens or not pred_tokens:
        return 0.0
    common = Counter(pred_tokens) & Counter(gold_tokens)
    overlap = sum(common.values())
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred_tokens)
    recall = overlap / len(gold_tokens)
    return 2 * precision * recall / (precision + recall)


def load_manifest_entries(manifest_path: Path) -> list[dict[str, Any]]:
    manifest = read_json(manifest_path)
    return list(manifest.get("datasets") or [])


def load_dataset_meta(path: Path) -> dict[str, dict[str, Any]]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    records = payload.get("datasets") or []
    index: dict[str, dict[str, Any]] = {}
    for row in records:
        slug = str(row.get("slug") or "")
        if not slug:
            continue
        index[slug] = {
            "group": str(row.get("group") or "unknown"),
            "domain": str(row.get("domain") or "unknown"),
            "modalities": [str(item) for item in row.get("modalities") or []],
        }
    return index


def iter_jsonl_rows(path: Path) -> Iterable[dict[str, Any]]:
    if not path.exists():
        return
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def decision_paths_from_entry(entry: dict[str, Any], decision: str) -> list[Path]:
    files = entry.get("files") or {}
    if decision in {"keep", "review", "drop"}:
        path = str(files.get(decision) or "").strip()
        return [Path(path)] if path else []
    if decision == "all":
        all_path = str(files.get("all") or "").strip()
        if all_path:
            return [Path(all_path)]
        parts: list[Path] = []
        for key in ("keep", "review", "drop"):
            value = str(files.get(key) or "").strip()
            if value:
                parts.append(Path(value))
        return parts
    return []


def normalize_record(
    row: dict[str, Any],
    source_name: str,
    dataset: str,
    artifact: str,
    decision: str | None = None,
) -> dict[str, Any]:
    return {
        "source_name": source_name,
        "dataset": str(row.get("dataset") or dataset),
        "artifact": str(row.get("artifact") or artifact),
        "split": str(row.get("split") or ""),
        "record_id": str(row.get("record_id") or ""),
        "query": normalize_text(row.get("query")),
        "answer": normalize_text(row.get("answer")),
        "title": normalize_text(row.get("title")),
        "document": normalize_text(row.get("document")),
        "decision": str(row.get("decision") or decision or ""),
        "source_jsonl": str(row.get("source_jsonl") or ""),
        "context_dependency_type": str(row.get("context_dependency_type") or ""),
    }


def sample_rows(rows: list[dict[str, Any]], sample_size: int, seed: int) -> list[dict[str, Any]]:
    if sample_size <= 0 or len(rows) <= sample_size:
        return rows
    rng = random.Random(seed)
    indices = list(range(len(rows)))
    rng.shuffle(indices)
    selected = sorted(indices[:sample_size])
    return [rows[i] for i in selected]


def load_decision_records(
    entries: list[dict[str, Any]],
    decision: str,
    options: RuntimeOptions,
    source_names: list[str] | None = None,
) -> list[dict[str, Any]]:
    allowed = set(source_names or [])
    selected_entries = []
    for entry in entries:
        if allowed and entry.get("name") not in allowed:
            continue
        selected_entries.append(entry)
    if options.max_sources > 0:
        selected_entries = selected_entries[: options.max_sources]
    rows: list[dict[str, Any]] = []
    for source_index, entry in enumerate(selected_entries):
        source_name = str(entry.get("name"))
        dataset = str(entry.get("dataset"))
        artifact = str(entry.get("artifact"))
        source_rows: list[dict[str, Any]] = []
        for path in decision_paths_from_entry(entry, decision):
            if not path.exists():
                continue
            for item in iter_jsonl_rows(path):
                source_rows.append(normalize_record(item, source_name, dataset, artifact, decision=decision))
        sample_size = options.sample_per_source if options.sample_per_source > 0 else 0
        source_rows = sample_rows(source_rows, sample_size, options.random_seed + source_index)
        rows.extend(source_rows)
    return rows


def load_selected_records(
    selected_root: Path,
    options: RuntimeOptions,
    source_names: list[str] | None = None,
) -> list[dict[str, Any]]:
    allowed = set(source_names or [])
    source_dirs = sorted([path for path in selected_root.iterdir() if path.is_dir()])
    if options.max_sources > 0:
        source_dirs = source_dirs[: options.max_sources]
    rows: list[dict[str, Any]] = []
    for source_index, source_dir in enumerate(source_dirs):
        source_name = source_dir.name
        if allowed and source_name not in allowed:
            continue
        path = source_dir / "selected_queries.jsonl"
        source_rows = []
        for item in iter_jsonl_rows(path):
            source_rows.append(
                normalize_record(
                    item,
                    source_name=source_name,
                    dataset=str(item.get("dataset") or ""),
                    artifact=str(item.get("artifact") or ""),
                    decision="selected",
                )
            )
        sample_size = options.sample_per_source if options.sample_per_source > 0 else 0
        source_rows = sample_rows(source_rows, sample_size, options.random_seed + source_index)
        rows.extend(source_rows)
    return rows


def build_keep_lookup(
    selected_rows: list[dict[str, Any]],
) -> dict[tuple[str, str], dict[str, str]]:
    by_source: dict[str, dict[str, Any]] = defaultdict(dict)
    for row in selected_rows:
        source = row.get("source_name", "")
        record_id = row.get("record_id", "")
        source_jsonl = row.get("source_jsonl", "")
        if source and record_id:
            by_source[source][record_id] = {"source_jsonl": source_jsonl}
    enriched: dict[tuple[str, str], dict[str, str]] = {}
    for source_name, record_map in by_source.items():
        candidate_path = ""
        for value in record_map.values():
            candidate_path = str(value.get("source_jsonl") or "")
            if candidate_path:
                break
        if not candidate_path:
            continue
        path = Path(candidate_path)
        if not path.exists():
            continue
        needed = set(record_map.keys())
        for raw in iter_jsonl_rows(path):
            record_id = str(raw.get("record_id") or "")
            if record_id not in needed:
                continue
            enriched[(source_name, record_id)] = {
                "answer": normalize_text(raw.get("answer")),
                "title": normalize_text(raw.get("title")),
                "document": normalize_text(raw.get("document")),
                "dataset": str(raw.get("dataset") or ""),
                "artifact": str(raw.get("artifact") or ""),
            }
    return enriched


def enrich_rows_with_keep_payload(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lookup = build_keep_lookup(rows)
    enriched_rows: list[dict[str, Any]] = []
    for row in rows:
        key = (row.get("source_name", ""), row.get("record_id", ""))
        payload = lookup.get(key, {})
        merged = dict(row)
        if payload:
            for field in ("answer", "title", "document"):
                if not merged.get(field):
                    merged[field] = payload.get(field, "")
            if not merged.get("dataset") and payload.get("dataset"):
                merged["dataset"] = payload["dataset"]
            if not merged.get("artifact") and payload.get("artifact"):
                merged["artifact"] = payload["artifact"]
        enriched_rows.append(merged)
    return enriched_rows


def build_group_index(meta: dict[str, dict[str, Any]]) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    dataset_to_group: dict[str, str] = {}
    dataset_to_domain: dict[str, str] = {}
    dataset_to_modality: dict[str, str] = {}
    for dataset, info in meta.items():
        dataset_to_group[dataset] = info.get("group", "unknown")
        dataset_to_domain[dataset] = info.get("domain", "unknown")
        modalities = info.get("modalities") or []
        dataset_to_modality[dataset] = str(modalities[0] if modalities else "unknown")
    return dataset_to_group, dataset_to_domain, dataset_to_modality


class RouterModel:
    def __init__(self, name: str) -> None:
        self.name = name
        self.labels: list[str] = []
        self.pipeline: Any = None
        self.group_model: Any = None
        self.group_to_dataset_model: dict[str, Any] = {}
        self.dataset_to_group: dict[str, str] = {}

    def fit(
        self,
        train_queries: list[str],
        train_labels: list[str],
        dataset_to_group: dict[str, str] | None = None,
    ) -> None:
        if TfidfVectorizer is None:
            raise RuntimeError("scikit-learn is required to train router models.")
        self.labels = sorted(set(train_labels))
        if self.name == "tfidf_logreg":
            self.pipeline = Pipeline(
                [
                    ("tfidf", TfidfVectorizer(max_features=20000, ngram_range=(1, 2))),
                    ("clf", LogisticRegression(max_iter=800, n_jobs=None)),
                ]
            )
            self.pipeline.fit(train_queries, train_labels)
            return
        if self.name == "tfidf_svm":
            self.pipeline = Pipeline(
                [
                    ("tfidf", TfidfVectorizer(max_features=20000, ngram_range=(1, 2))),
                    ("clf", LinearSVC()),
                ]
            )
            self.pipeline.fit(train_queries, train_labels)
            return
        if self.name == "tfidf_nb":
            self.pipeline = Pipeline(
                [
                    ("tfidf", TfidfVectorizer(max_features=20000, ngram_range=(1, 2))),
                    ("clf", MultinomialNB()),
                ]
            )
            self.pipeline.fit(train_queries, train_labels)
            return
        if self.name == "hierarchical_tfidf":
            if not dataset_to_group:
                raise ValueError("hierarchical_tfidf requires dataset_to_group.")
            self.dataset_to_group = dict(dataset_to_group)
            group_labels = [self.dataset_to_group.get(label, "unknown") for label in train_labels]
            self.group_model = Pipeline(
                [
                    ("tfidf", TfidfVectorizer(max_features=20000, ngram_range=(1, 2))),
                    ("clf", LogisticRegression(max_iter=600)),
                ]
            )
            self.group_model.fit(train_queries, group_labels)
            grouped_queries: dict[str, list[str]] = defaultdict(list)
            grouped_labels: dict[str, list[str]] = defaultdict(list)
            for query, label in zip(train_queries, train_labels):
                group = self.dataset_to_group.get(label, "unknown")
                grouped_queries[group].append(query)
                grouped_labels[group].append(label)
            for group, group_query_list in grouped_queries.items():
                unique_labels = sorted(set(grouped_labels[group]))
                if len(unique_labels) == 1:
                    self.group_to_dataset_model[group] = unique_labels[0]
                    continue
                model = Pipeline(
                    [
                        ("tfidf", TfidfVectorizer(max_features=20000, ngram_range=(1, 2))),
                        ("clf", LogisticRegression(max_iter=600)),
                    ]
                )
                model.fit(group_query_list, grouped_labels[group])
                self.group_to_dataset_model[group] = model
            return
        if self.name == "rule_keyword":
            # rule_keyword is stateless and does not require fitting.
            return
        raise ValueError(f"Unsupported router model: {self.name}")

    def _mock_keyword_prediction(self, query: str) -> tuple[str, float]:
        lowered = query.lower()
        rules = [
            ("wikitablequestions", ["table", "column", "row", "count", "sum", "average"]),
            ("chartqa", ["chart", "plot", "bar", "line", "axis", "legend"]),
            ("docvqa", ["invoice", "receipt", "page", "heading", "document"]),
            ("bioasq", ["gene", "protein", "syndrome", "disease", "clinical"]),
            ("housing_qa", ["eviction", "tenant", "landlord", "court"]),
            ("open_australian_legal_qa", ["australia", "act", "section", "legal"]),
            ("omnieval", ["stock", "financial", "market", "risk"]),
            ("finragbench_v", ["balance sheet", "income statement", "fiscal", "dividend"]),
        ]
        for dataset, keywords in rules:
            if any(keyword in lowered for keyword in keywords):
                return dataset, 0.78
        if self.labels:
            return self.labels[stable_hash(lowered) % len(self.labels)], 0.52
        return "unknown", 0.5

    def predict(self, queries: list[str]) -> tuple[list[str], list[float], np.ndarray]:
        if not queries:
            return [], [], np.zeros((0, 0), dtype=np.float64)
        if self.name == "rule_keyword":
            predictions: list[str] = []
            confidences: list[float] = []
            labels = self.labels if self.labels else ["unknown"]
            probs = np.zeros((len(queries), len(labels)), dtype=np.float64)
            for idx, query in enumerate(queries):
                pred, conf = self._mock_keyword_prediction(query)
                if pred not in labels:
                    pred = labels[stable_hash(query) % len(labels)]
                predictions.append(pred)
                confidences.append(conf)
                probs[idx, labels.index(pred)] = conf
                remaining = max(0.0, 1.0 - conf)
                if len(labels) > 1:
                    fill = remaining / (len(labels) - 1)
                    for col_idx, label in enumerate(labels):
                        if label == pred:
                            continue
                        probs[idx, col_idx] = fill
            return predictions, confidences, probs

        if self.name == "hierarchical_tfidf":
            group_preds = self.group_model.predict(queries)
            predictions: list[str] = []
            confidences: list[float] = []
            probs = np.zeros((len(queries), len(self.labels)), dtype=np.float64)
            for idx, (query, group) in enumerate(zip(queries, group_preds)):
                branch = self.group_to_dataset_model.get(str(group))
                if branch is None:
                    pred = self.labels[0]
                    conf = 0.34
                elif isinstance(branch, str):
                    pred = branch
                    conf = 0.86
                else:
                    pred = str(branch.predict([query])[0])
                    if hasattr(branch, "predict_proba"):
                        branch_probs = branch.predict_proba([query])[0]
                        conf = float(np.max(branch_probs))
                    elif hasattr(branch, "decision_function"):
                        score = branch.decision_function([query])
                        score_2d = np.atleast_2d(score)
                        conf = float(np.max(softmax(score_2d)[0]))
                    else:
                        conf = 0.62
                predictions.append(pred)
                confidences.append(conf)
                if pred in self.labels:
                    probs[idx, self.labels.index(pred)] = conf
                    if len(self.labels) > 1:
                        fill = (1 - conf) / (len(self.labels) - 1)
                        for col_idx, label in enumerate(self.labels):
                            if label != pred:
                                probs[idx, col_idx] = fill
            return predictions, confidences, probs

        if self.pipeline is None:
            raise RuntimeError(f"Model `{self.name}` is not fitted.")
        predictions = [str(item) for item in self.pipeline.predict(queries)]
        if hasattr(self.pipeline, "predict_proba"):
            probs = self.pipeline.predict_proba(queries)
            confidences = [float(value) for value in np.max(probs, axis=1)]
            labels = [str(item) for item in self.pipeline.classes_]
            self.labels = labels
            return predictions, confidences, probs
        if hasattr(self.pipeline, "decision_function"):
            scores = self.pipeline.decision_function(queries)
            score_2d = np.atleast_2d(scores)
            probs = softmax(score_2d)
            confidences = [float(value) for value in np.max(probs, axis=1)]
            labels = [str(item) for item in getattr(self.pipeline, "classes_", self.labels)]
            if labels:
                self.labels = labels
            if probs.shape[1] != len(self.labels):
                # Binary LinearSVC may return one-column scores.
                if len(self.labels) == 2 and probs.shape[1] == 1:
                    p = probs[:, 0]
                    probs = np.stack([1 - p, p], axis=1)
            return predictions, confidences, probs
        confidences = [0.5] * len(predictions)
        probs = np.zeros((len(predictions), max(1, len(self.labels))), dtype=np.float64)
        if self.labels:
            for idx, label in enumerate(predictions):
                if label in self.labels:
                    probs[idx, self.labels.index(label)] = 1.0
        return predictions, confidences, probs


def prepare_router_dataset(
    rows: list[dict[str, Any]],
    options: RuntimeOptions,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    enriched = []
    for row in rows:
        if not row.get("query") or not row.get("dataset"):
            continue
        split = hash_split(
            record_id=row.get("record_id") or row.get("query"),
            seed=options.random_seed,
            test_ratio=options.test_ratio,
            dev_ratio=options.dev_ratio,
        )
        item = dict(row)
        item["split_tag"] = split
        enriched.append(item)
    train = [row for row in enriched if row["split_tag"] == "train"]
    dev = [row for row in enriched if row["split_tag"] == "dev"]
    test = [row for row in enriched if row["split_tag"] == "test"]
    return train, dev, test


def evaluate_router_models(
    rows: list[dict[str, Any]],
    router_names: list[str],
    options: RuntimeOptions,
    dataset_meta: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    train, dev, test = prepare_router_dataset(rows, options)
    if not train or not test:
        return {"warning": "insufficient_data", "train_size": len(train), "test_size": len(test), "models": []}

    dataset_to_group, dataset_to_domain, _ = build_group_index(dataset_meta)

    train_queries = [row["query"] for row in train]
    train_labels = [row["dataset"] for row in train]
    test_queries = [row["query"] for row in test]
    test_labels = [row["dataset"] for row in test]

    results = []
    prediction_rows = []
    labels = sorted(set(train_labels + test_labels))
    total_models = max(1, len(router_names))
    for model_idx, router_name in enumerate(router_names, start=1):
        log_progress("router_models", model_idx, total_models, f"model={router_name}")
        if router_name.startswith("api_router:"):
            api_model = router_name.split(":", 1)[1].strip()
            predictions = []
            confidences = []
            total_q = max(1, len(test_queries))
            for q_idx, q in enumerate(test_queries, start=1):
                if should_report_progress(q_idx, total_q):
                    log_progress(f"api_router:{api_model}", q_idx, total_q)
                labels_prompt = ", ".join(labels)
                messages = [
                    {
                        "role": "system",
                        "content": (
                            "You are a dataset router. Choose exactly one dataset slug from the candidate list. "
                            "Return only the slug, no explanation."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Candidates: {labels_prompt}\nQuery: {q}\nAnswer with one slug:",
                    },
                ]
                try:
                    pred = call_openai_compatible_chat(api_model, messages, temperature=0.0, max_tokens=24)
                except Exception as exc:
                    results.append({"model": router_name, "error": f"{type(exc).__name__}: {exc}"})
                    predictions = []
                    break
                pred = pred.strip().split()[0] if pred else ""
                if pred not in labels:
                    pred = labels[stable_hash(q.lower()) % len(labels)]
                predictions.append(pred)
                confidences.append(0.5)
            if not predictions:
                continue
            probs = np.zeros((len(predictions), len(labels)), dtype=np.float64)
            for i, p in enumerate(predictions):
                probs[i, labels.index(p)] = 1.0
            preds = predictions
            model_labels_for_brier = labels
        else:
            model_labels_for_brier = None
        model = RouterModel(router_name)
        if not router_name.startswith("api_router:"):
            try:
                model.fit(train_queries, train_labels, dataset_to_group=dataset_to_group)
                if not model.labels:
                    model.labels = labels
                preds, confidences, probs = model.predict(test_queries)
                model_labels_for_brier = model.labels
            except Exception as exc:
                results.append({"model": router_name, "error": f"{type(exc).__name__}: {exc}"})
                continue

        acc = float(accuracy_score(test_labels, preds)) if accuracy_score is not None else 0.0
        macro_f1 = float(f1_score(test_labels, preds, average="macro", zero_division=0)) if f1_score is not None else 0.0
        ece = compute_ece(test_labels, preds, confidences)
        brier = compute_brier(test_labels, model_labels_for_brier or labels, probs) if probs.size > 0 else 0.0
        group_acc = 0.0
        domain_acc = 0.0
        if test_labels:
            group_correct = 0
            domain_correct = 0
            for y, p in zip(test_labels, preds):
                if dataset_to_group.get(y, "unknown") == dataset_to_group.get(p, "unknown"):
                    group_correct += 1
                if dataset_to_domain.get(y, "unknown") == dataset_to_domain.get(p, "unknown"):
                    domain_correct += 1
            group_acc = group_correct / len(test_labels)
            domain_acc = domain_correct / len(test_labels)

        results.append(
            {
                "model": router_name,
                "test_size": len(test_labels),
                "accuracy": round(acc, 6),
                "macro_f1": round(macro_f1, 6),
                "ece": round(ece, 6),
                "brier": round(brier, 6),
                "group_accuracy": round(group_acc, 6),
                "domain_accuracy": round(domain_acc, 6),
                "mean_confidence": round(float(np.mean(confidences)) if confidences else 0.0, 6),
            }
        )
        for row, pred, conf in zip(test, preds, confidences):
            prediction_rows.append(
                {
                    "model": router_name,
                    "record_id": row["record_id"],
                    "query": row["query"],
                    "gold_dataset": row["dataset"],
                    "pred_dataset": pred,
                    "confidence": round(conf, 6),
                    "correct": bool(pred == row["dataset"]),
                    "source_name": row.get("source_name", ""),
                }
            )
    return {
        "train_size": len(train),
        "dev_size": len(dev),
        "test_size": len(test),
        "models": results,
        "predictions": prediction_rows,
    }


def build_retrieval_corpus(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    filtered_rows = [row for row in rows if row.get("query")]
    queries: list[dict[str, Any]] = []
    docs: list[dict[str, Any]] = []
    for row in filtered_rows:
        title = normalize_text(row.get("title"))
        document = normalize_text(row.get("document"))
        text = normalize_text(f"{title} {document}")
        if not text:
            continue
        doc_id = f"{row.get('source_name','')}/{row.get('record_id','')}"
        docs.append(
            {
                "doc_id": doc_id,
                "dataset": row.get("dataset", ""),
                "text": text,
                "record_id": row.get("record_id", ""),
                "title": title,
                "document": document,
            }
        )
        queries.append(
            {
                "query_id": doc_id,
                "query": row.get("query", ""),
                "gold_doc_id": doc_id,
                "gold_answer": normalize_text(row.get("answer")),
                "dataset": row.get("dataset", ""),
                "record_id": row.get("record_id", ""),
            }
        )
    return queries, docs


def build_tfidf_index(doc_texts: list[str]) -> tuple[Any, np.ndarray]:
    vectorizer = TfidfVectorizer(max_features=30000, ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(doc_texts)
    return vectorizer, matrix


def tfidf_search(query: str, vectorizer: Any, matrix: Any, top_k: int) -> list[tuple[int, float]]:
    q_vec = vectorizer.transform([query])
    scores = (q_vec @ matrix.T).toarray()[0]
    order = np.argsort(scores)[::-1][:top_k]
    return [(int(idx), float(scores[idx])) for idx in order]


def l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return matrix / norms


def dense_embed(model_name: str, texts: list[str]) -> np.ndarray:
    if SentenceTransformer is None:
        raise RuntimeError("sentence-transformers is required for dense retrievers.")
    model = _DENSE_MODEL_CACHE.get(model_name)
    if model is None:
        model = SentenceTransformer(model_name)
        _DENSE_MODEL_CACHE[model_name] = model
    embs = model.encode(texts, batch_size=64, show_progress_bar=False, normalize_embeddings=True)
    return np.asarray(embs, dtype=np.float32)


def resolve_local_or_hf(local_dir_name: str, hf_model_name: str) -> str:
    local_path = LOCAL_MODEL_ROOT / local_dir_name
    if local_path.exists():
        return str(local_path)
    return hf_model_name


def dense_search(query: str, model_name: str, doc_embs: np.ndarray, top_k: int) -> list[tuple[int, float]]:
    if SentenceTransformer is None:
        raise RuntimeError("sentence-transformers is required for dense retrievers.")
    model = _DENSE_MODEL_CACHE.get(model_name)
    if model is None:
        model = SentenceTransformer(model_name)
        _DENSE_MODEL_CACHE[model_name] = model
    q_emb = np.asarray(model.encode([query], batch_size=1, show_progress_bar=False, normalize_embeddings=True)[0], dtype=np.float32)
    scores = np.dot(doc_embs, q_emb)
    order = np.argsort(scores)[::-1][:top_k]
    return [(int(idx), float(scores[idx])) for idx in order]


def rerank_bge(query: str, doc_texts: list[str], candidate_indices: list[int], top_k: int) -> list[tuple[int, float]]:
    if CrossEncoder is None:
        raise RuntimeError("sentence-transformers CrossEncoder is required for reranker.")
    reranker_model = resolve_local_or_hf("bge-reranker-base", "BAAI/bge-reranker-base")
    model = _CROSS_ENCODER_CACHE.get(reranker_model)
    if model is None:
        model = CrossEncoder(reranker_model)
        _CROSS_ENCODER_CACHE[reranker_model] = model
    pairs = [[query, doc_texts[idx]] for idx in candidate_indices]
    scores = model.predict(pairs, batch_size=32, show_progress_bar=False)
    rows = list(zip(candidate_indices, [float(x) for x in scores]))
    rows = sorted(rows, key=lambda x: x[1], reverse=True)[:top_k]
    return rows


def hybrid_rrf(
    bm25_hits: list[Any],
    tfidf_hits: list[Any],
    top_k: int,
    rrf_k: int = 60,
) -> list[tuple[int, float]]:
    bm25_pairs = normalize_hit_pairs(bm25_hits)
    tfidf_pairs = normalize_hit_pairs(tfidf_hits)
    merged: dict[int, float] = defaultdict(float)
    for rank, (doc_idx, _) in enumerate(bm25_pairs, start=1):
        merged[doc_idx] += 1.0 / (rrf_k + rank)
    for rank, (doc_idx, _) in enumerate(tfidf_pairs, start=1):
        merged[doc_idx] += 1.0 / (rrf_k + rank)
    ordered = sorted(merged.items(), key=lambda item: item[1], reverse=True)[:top_k]
    return [(idx, float(score)) for idx, score in ordered]


def normalize_hit_pairs(hits: list[Any]) -> list[tuple[int, float]]:
    pairs: list[tuple[int, float]] = []
    for row in hits:
        if isinstance(row, dict):
            try:
                pairs.append((int(row.get("doc_index")), float(row.get("score", 0.0))))
            except Exception:
                continue
            continue
        if isinstance(row, (list, tuple)) and len(row) >= 2:
            try:
                pairs.append((int(row[0]), float(row[1])))
            except Exception:
                continue
    return pairs


def rank_metrics_single_relevance(ranked_doc_ids: list[str], gold_doc_id: str, k_values: list[int]) -> dict[str, float]:
    ranks = {doc_id: idx + 1 for idx, doc_id in enumerate(ranked_doc_ids)}
    rank = ranks.get(gold_doc_id)
    metrics: dict[str, float] = {}
    for k in k_values:
        hit = 1.0 if rank is not None and rank <= k else 0.0
        metrics[f"hit@{k}"] = hit
        metrics[f"recall@{k}"] = hit
    metrics["mrr@10"] = (1.0 / rank) if rank is not None and rank <= 10 else 0.0
    metrics["ndcg@10"] = (1.0 / math.log2(rank + 1)) if rank is not None and rank <= 10 else 0.0
    return metrics


def evaluate_retrievers(
    rows: list[dict[str, Any]],
    retriever_names: list[str],
    top_k: int,
) -> dict[str, Any]:
    queries, docs = build_retrieval_corpus(rows)
    if not queries or not docs:
        return {"warning": "insufficient_retrieval_data", "retrievers": [], "query_count": 0, "doc_count": 0}

    doc_texts = [doc["text"] for doc in docs]
    bm25 = BM25Index(doc_texts)
    tfidf_vectorizer, tfidf_matrix = build_tfidf_index(doc_texts)
    dense_cache: dict[str, np.ndarray] = {}
    doc_ids = [doc["doc_id"] for doc in docs]
    results: list[dict[str, Any]] = []
    retrieval_rows: list[dict[str, Any]] = []
    total_retrievers = max(1, len(retriever_names))
    for retriever_idx, name in enumerate(retriever_names, start=1):
        log_progress("retrievers", retriever_idx, total_retrievers, f"retriever={name}")
        accum = defaultdict(float)
        total_q = max(1, len(queries))
        for q_idx, query in enumerate(queries, start=1):
            if should_report_progress(q_idx, total_q):
                log_progress(f"retriever_eval:{name}", q_idx, total_q)
            q_text = query["query"]
            if name == "bm25":
                hits = normalize_hit_pairs(bm25.search(q_text, top_k))
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            elif name == "tfidf":
                hits = tfidf_search(q_text, tfidf_vectorizer, tfidf_matrix, top_k)
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            elif name == "hybrid":
                bm25_hits = normalize_hit_pairs(bm25.search(q_text, top_k))
                tfidf_hits = tfidf_search(q_text, tfidf_vectorizer, tfidf_matrix, top_k)
                hits = hybrid_rrf(bm25_hits, tfidf_hits, top_k=top_k)
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            elif name == "dense_bge_base":
                model_name = resolve_local_or_hf("bge-base-en-v1.5", "BAAI/bge-base-en-v1.5")
                if model_name not in dense_cache:
                    dense_cache[model_name] = dense_embed(model_name, doc_texts)
                hits = dense_search(q_text, model_name, dense_cache[model_name], top_k)
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            elif name == "dense_e5_base":
                model_name = resolve_local_or_hf("e5-base-v2", "intfloat/e5-base-v2")
                if model_name not in dense_cache:
                    dense_cache[model_name] = dense_embed(model_name, doc_texts)
                hits = dense_search(q_text, model_name, dense_cache[model_name], top_k)
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            elif name == "dense_contriever":
                model_name = resolve_local_or_hf("contriever-msmarco", "facebook/contriever-msmarco")
                if model_name not in dense_cache:
                    dense_cache[model_name] = dense_embed(model_name, doc_texts)
                hits = dense_search(q_text, model_name, dense_cache[model_name], top_k)
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            elif name == "hybrid_rrf_bge":
                model_name = resolve_local_or_hf("bge-base-en-v1.5", "BAAI/bge-base-en-v1.5")
                if model_name not in dense_cache:
                    dense_cache[model_name] = dense_embed(model_name, doc_texts)
                bm25_hits = normalize_hit_pairs(bm25.search(q_text, top_k))
                dense_hits = dense_search(q_text, model_name, dense_cache[model_name], top_k)
                hits = hybrid_rrf(bm25_hits, dense_hits, top_k=top_k)
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            elif name == "bm25_rerank_bge":
                first_pass = normalize_hit_pairs(bm25.search(q_text, max(top_k, 50)))
                cand = [idx for idx, _ in first_pass[:50]]
                hits = rerank_bge(q_text, doc_texts, cand, top_k=top_k)
                ranked_ids = [doc_ids[idx] for idx, _ in hits]
            else:
                continue
            metrics = rank_metrics_single_relevance(ranked_ids, query["gold_doc_id"], k_values=[1, 3, 5, 10])
            for key, value in metrics.items():
                accum[key] += value
            retrieval_rows.append(
                {
                    "retriever": name,
                    "query_id": query["query_id"],
                    "query": q_text,
                    "gold_doc_id": query["gold_doc_id"],
                    "ranked_doc_ids": ranked_ids[:10],
                    **{k: round(v, 6) for k, v in metrics.items()},
                }
            )
        denom = max(1, len(queries))
        results.append(
            {
                "retriever": name,
                "query_count": len(queries),
                "doc_count": len(docs),
                "hit@1": round(accum["hit@1"] / denom, 6),
                "recall@3": round(accum["recall@3"] / denom, 6),
                "recall@5": round(accum["recall@5"] / denom, 6),
                "recall@10": round(accum["recall@10"] / denom, 6),
                "mrr@10": round(accum["mrr@10"] / denom, 6),
                "ndcg@10": round(accum["ndcg@10"] / denom, 6),
            }
        )
    return {"retrievers": results, "query_count": len(queries), "doc_count": len(docs), "rows": retrieval_rows}


def first_sentence(text: str) -> str:
    normalized = normalize_text(text)
    if not normalized:
        return ""
    parts = re.split(r"(?<=[.!?])\s+", normalized)
    return parts[0] if parts else normalized


def generate_answer(generator_name: str, query: str, context: str) -> str:
    if generator_name.startswith("api_gen:"):
        api_model = generator_name.split(":", 1)[1].strip()
        messages = [
            {
                "role": "system",
                "content": "Answer with a short, direct answer grounded in the provided context. If context is insufficient, say you are uncertain.",
            },
            {
                "role": "user",
                "content": f"Question: {query}\nContext: {context}\nAnswer:",
            },
        ]
        try:
            return call_openai_compatible_chat(api_model, messages, temperature=0.0, max_tokens=128)
        except Exception as exc:
            return f"[api_error]{type(exc).__name__}"
    raise ValueError(f"Unsupported generator model `{generator_name}`. Use `api_gen:<model_name>`.")


def evaluate_generators(
    rows: list[dict[str, Any]],
    generator_names: list[str],
) -> dict[str, Any]:
    eval_rows = [row for row in rows if row.get("query") and row.get("document")]
    if not eval_rows:
        return {"warning": "insufficient_generator_data", "generators": [], "row_count": 0}
    outputs: list[dict[str, Any]] = []
    per_generator = []
    total_generators = max(1, len(generator_names))
    for gen_idx, name in enumerate(generator_names, start=1):
        log_progress("generators", gen_idx, total_generators, f"generator={name}")
        total_em = 0.0
        total_f1 = 0.0
        total_relevance = 0.0
        total_faithfulness = 0.0
        answerable = 0
        total_rows = max(1, len(eval_rows))
        for row_idx, row in enumerate(eval_rows, start=1):
            if should_report_progress(row_idx, total_rows):
                log_progress(f"generator_eval:{name}", row_idx, total_rows)
            query = row["query"]
            context = normalize_text(f"{row.get('title','')} {row.get('document','')}")
            gold = normalize_text(row.get("answer"))
            pred = generate_answer(name, query, context)
            q_tokens = token_set(query)
            a_tokens = token_set(pred)
            c_tokens = token_set(context)
            relevance = (len(a_tokens & q_tokens) / max(1, len(a_tokens))) if a_tokens else 0.0
            faithfulness = (len(a_tokens & c_tokens) / max(1, len(a_tokens))) if a_tokens else 0.0
            em = exact_match(pred, gold) if gold else 0.0
            f1 = token_f1(pred, gold) if gold else 0.0
            if gold:
                answerable += 1
                total_em += em
                total_f1 += f1
            total_relevance += relevance
            total_faithfulness += faithfulness
            outputs.append(
                {
                    "generator": name,
                    "query": query,
                    "record_id": row.get("record_id", ""),
                    "predicted_answer": pred,
                    "gold_answer": gold,
                    "em": round(em, 6),
                    "f1": round(f1, 6),
                    "answer_relevance": round(relevance, 6),
                    "faithfulness": round(faithfulness, 6),
                }
            )
        denom_all = max(1, len(eval_rows))
        denom_gold = max(1, answerable)
        per_generator.append(
            {
                "generator": name,
                "row_count": len(eval_rows),
                "gold_answer_count": answerable,
                "exact_match": round(total_em / denom_gold, 6),
                "token_f1": round(total_f1 / denom_gold, 6),
                "answer_relevance": round(total_relevance / denom_all, 6),
                "faithfulness": round(total_faithfulness / denom_all, 6),
            }
        )
    return {"generators": per_generator, "rows": outputs, "row_count": len(eval_rows)}


def evaluate_rag_pipelines(
    rows: list[dict[str, Any]],
    retrievers: list[str],
    generators: list[str],
    top_k: int,
) -> dict[str, Any]:
    queries, docs = build_retrieval_corpus(rows)
    if not queries or not docs:
        return {"warning": "insufficient_rag_data", "pipelines": [], "row_count": 0}
    doc_texts = [doc["text"] for doc in docs]
    doc_ids = [doc["doc_id"] for doc in docs]
    bm25 = BM25Index(doc_texts)
    tfidf_vectorizer, tfidf_matrix = build_tfidf_index(doc_texts)
    dense_cache: dict[str, np.ndarray] = {}
    doc_by_id = {doc["doc_id"]: doc for doc in docs}

    def retrieve(name: str, query: str) -> list[str]:
        if name == "bm25":
            return [doc_ids[idx] for idx, _ in normalize_hit_pairs(bm25.search(query, top_k))]
        if name == "tfidf":
            return [doc_ids[idx] for idx, _ in tfidf_search(query, tfidf_vectorizer, tfidf_matrix, top_k)]
        if name == "hybrid":
            return [
                doc_ids[idx]
                for idx, _ in hybrid_rrf(
                    normalize_hit_pairs(bm25.search(query, top_k)),
                    tfidf_search(query, tfidf_vectorizer, tfidf_matrix, top_k),
                    top_k=top_k,
                )
            ]
        if name == "dense_bge_base":
            model_name = resolve_local_or_hf("bge-base-en-v1.5", "BAAI/bge-base-en-v1.5")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, doc_texts)
            return [doc_ids[idx] for idx, _ in dense_search(query, model_name, dense_cache[model_name], top_k)]
        if name == "dense_e5_base":
            model_name = resolve_local_or_hf("e5-base-v2", "intfloat/e5-base-v2")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, doc_texts)
            return [doc_ids[idx] for idx, _ in dense_search(query, model_name, dense_cache[model_name], top_k)]
        if name == "dense_contriever":
            model_name = resolve_local_or_hf("contriever-msmarco", "facebook/contriever-msmarco")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, doc_texts)
            return [doc_ids[idx] for idx, _ in dense_search(query, model_name, dense_cache[model_name], top_k)]
        if name == "hybrid_rrf_bge":
            model_name = resolve_local_or_hf("bge-base-en-v1.5", "BAAI/bge-base-en-v1.5")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, doc_texts)
            return [
                doc_ids[idx]
                for idx, _ in hybrid_rrf(
                    normalize_hit_pairs(bm25.search(query, top_k)),
                    dense_search(query, model_name, dense_cache[model_name], top_k),
                    top_k=top_k,
                )
            ]
        if name == "bm25_rerank_bge":
            first_pass = normalize_hit_pairs(bm25.search(query, max(top_k, 50)))
            cand = [idx for idx, _ in first_pass[:50]]
            return [doc_ids[idx] for idx, _ in rerank_bge(query, doc_texts, cand, top_k=top_k)]
        return [doc_ids[idx] for idx, _ in normalize_hit_pairs(bm25.search(query, top_k))]

    rows_out = []
    summary_rows = []
    total_pairs = max(1, len(retrievers) * len(generators))
    pair_idx = 0
    for retriever in retrievers:
        ranked_cache = {query["query_id"]: retrieve(retriever, query["query"]) for query in queries}
        for generator in generators:
            pair_idx += 1
            log_progress("rag_pipelines", pair_idx, total_pairs, f"retriever={retriever} generator={generator}")
            total_em = 0.0
            total_f1 = 0.0
            total_relevance = 0.0
            total_faithfulness = 0.0
            total_cost = 0.0
            answerable = 0
            total_q = max(1, len(queries))
            for q_idx, query in enumerate(queries, start=1):
                if should_report_progress(q_idx, total_q):
                    log_progress(f"rag_eval:{retriever}+{generator}", q_idx, total_q)
                ranked_ids = ranked_cache[query["query_id"]]
                top_doc_id = ranked_ids[0] if ranked_ids else ""
                top_doc = doc_by_id.get(top_doc_id, {"text": ""})
                context = top_doc.get("text", "")
                pred = generate_answer(generator, query["query"], context)
                gold = query.get("gold_answer", "")
                em = exact_match(pred, gold) if gold else 0.0
                f1 = token_f1(pred, gold) if gold else 0.0
                q_tokens = token_set(query["query"])
                a_tokens = token_set(pred)
                c_tokens = token_set(context)
                relevance = (len(a_tokens & q_tokens) / max(1, len(a_tokens))) if a_tokens else 0.0
                faithfulness = (len(a_tokens & c_tokens) / max(1, len(a_tokens))) if a_tokens else 0.0
                if gold:
                    answerable += 1
                    total_em += em
                    total_f1 += f1
                total_relevance += relevance
                total_faithfulness += faithfulness
                token_cost = len(query["query"].split()) + len(context.split()) + len(pred.split())
                total_cost += token_cost
                rows_out.append(
                    {
                        "retriever": retriever,
                        "generator": generator,
                        "query_id": query["query_id"],
                        "gold_doc_id": query["gold_doc_id"],
                        "top_doc_id": top_doc_id,
                        "predicted_answer": pred,
                        "gold_answer": gold,
                        "em": round(em, 6),
                        "f1": round(f1, 6),
                        "answer_relevance": round(relevance, 6),
                        "faithfulness": round(faithfulness, 6),
                        "proxy_token_cost": token_cost,
                    }
                )
            denom_all = max(1, len(queries))
            denom_gold = max(1, answerable)
            summary_rows.append(
                {
                    "retriever": retriever,
                    "generator": generator,
                    "query_count": len(queries),
                    "gold_answer_count": answerable,
                    "exact_match": round(total_em / denom_gold, 6),
                    "token_f1": round(total_f1 / denom_gold, 6),
                    "answer_relevance": round(total_relevance / denom_all, 6),
                    "faithfulness": round(total_faithfulness / denom_all, 6),
                    "mean_proxy_token_cost": round(total_cost / denom_all, 6),
                }
            )
    return {"pipelines": summary_rows, "rows": rows_out, "row_count": len(rows_out)}


def evaluate_rag_pipelines_oracle_source(
    rows: list[dict[str, Any]],
    retrievers: list[str],
    generators: list[str],
    top_k: int,
) -> dict[str, Any]:
    """
    Oracle-routed variant of E9:
    - Route each query to its gold source bucket (source_name).
    - Run retrieval+generation with the same retriever/generator settings inside that routed bucket.
    """
    by_source: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_source[normalize_text(row.get("source_name", "unknown"))].append(row)

    all_rows: list[dict[str, Any]] = []
    pipeline_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    sources = sorted(by_source.keys())
    total_sources = max(1, len(sources))
    for src_idx, src in enumerate(sources, start=1):
        log_progress("oracle_route_sources", src_idx, total_sources, f"source={src}")
        sub_rows = by_source[src]
        result = evaluate_rag_pipelines(sub_rows, retrievers=retrievers, generators=generators, top_k=top_k)
        if result.get("warning"):
            continue
        sub_out = result.get("rows", [])
        all_rows.extend(sub_out)
        for item in sub_out:
            key = (item.get("retriever", ""), item.get("generator", ""))
            pipeline_groups[key].append(item)

    summary_rows: list[dict[str, Any]] = []
    for retriever, generator in sorted(pipeline_groups.keys()):
        rs = pipeline_groups[(retriever, generator)]
        if not rs:
            continue
        answerable = sum(1 for x in rs if normalize_text(x.get("gold_answer", "")))
        denom_all = max(1, len(rs))
        denom_gold = max(1, answerable)
        total_em = sum(float(x.get("em", 0.0)) for x in rs)
        total_f1 = sum(float(x.get("f1", 0.0)) for x in rs)
        total_rel = sum(float(x.get("answer_relevance", 0.0)) for x in rs)
        total_faith = sum(float(x.get("faithfulness", 0.0)) for x in rs)
        total_cost = sum(float(x.get("proxy_token_cost", 0.0)) for x in rs)
        summary_rows.append(
            {
                "retriever": retriever,
                "generator": generator,
                "query_count": len(rs),
                "gold_answer_count": answerable,
                "exact_match": round(total_em / denom_gold, 6),
                "token_f1": round(total_f1 / denom_gold, 6),
                "answer_relevance": round(total_rel / denom_all, 6),
                "faithfulness": round(total_faith / denom_all, 6),
                "mean_proxy_token_cost": round(total_cost / denom_all, 6),
            }
        )

    return {"pipelines": summary_rows, "rows": all_rows, "row_count": len(all_rows)}


def evaluate_adaptive_rag(
    rows: list[dict[str, Any]],
    top_k: int,
) -> dict[str, Any]:
    retrievers = ["bm25", "hybrid_rrf_bge", "bm25_rerank_bge"]
    generators = ["api_gen:GLM-4-FlashX", "api_gen:DeepSeek-V3.1", "api_gen:Kimi-K2.5"]
    matrix = evaluate_rag_pipelines(rows, retrievers=retrievers, generators=generators, top_k=top_k)
    if matrix.get("warning"):
        return matrix
    pipeline_rows = matrix["rows"]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in pipeline_rows:
        grouped[row["query_id"]].append(row)

    adaptive_rows = []
    total_em = 0.0
    total_f1 = 0.0
    total_rel = 0.0
    total_faith = 0.0
    total_cost = 0.0
    count = 0
    total_queries = max(1, len(grouped))
    for query_idx, (query_id, options) in enumerate(grouped.items(), start=1):
        if should_report_progress(query_idx, total_queries):
            log_progress("adaptive_select", query_idx, total_queries)
        if not options:
            continue
        base = options[0]
        query_text = ""
        for item in rows:
            composed_id = f"{item.get('source_name','')}/{item.get('record_id','')}"
            if composed_id == query_id:
                query_text = item.get("query", "")
                break
        lowered = query_text.lower()
        chosen = None
        if any(token in lowered for token in ["table", "chart", "document", "page"]):
            chosen = next(
                (
                    x
                    for x in options
                    if x["retriever"] == "bm25_rerank_bge" and x["generator"] == "api_gen:GLM-4-FlashX"
                ),
                None,
            )
        elif len(query_text.split()) <= 5:
            chosen = next(
                (
                    x
                    for x in options
                    if x["retriever"] == "bm25" and x["generator"] == "api_gen:DeepSeek-V3.1"
                ),
                None,
            )
        else:
            chosen = next(
                (
                    x
                    for x in options
                    if x["retriever"] == "hybrid_rrf_bge" and x["generator"] == "api_gen:Kimi-K2.5"
                ),
                None,
            )
        chosen = chosen or base
        adaptive_rows.append(chosen)
        total_em += chosen["em"]
        total_f1 += chosen["f1"]
        total_rel += chosen["answer_relevance"]
        total_faith += chosen["faithfulness"]
        total_cost += chosen["proxy_token_cost"]
        count += 1
    denom = max(1, count)
    summary = {
        "query_count": count,
        "exact_match": round(total_em / denom, 6),
        "token_f1": round(total_f1 / denom, 6),
        "answer_relevance": round(total_rel / denom, 6),
        "faithfulness": round(total_faith / denom, 6),
        "mean_proxy_token_cost": round(total_cost / denom, 6),
    }
    return {"adaptive_summary": summary, "rows": adaptive_rows}


def evaluate_evaluators(
    output_dir: Path,
    annotations_path: str = "",
) -> dict[str, Any]:
    e3_path = output_dir.parent / "E3_router_benchmark" / "summary.json"
    if not e3_path.exists():
        return {"warning": f"missing_dependency:{e3_path}"}
    e3_summary = read_json(e3_path)
    model_rows = e3_summary.get("router_results", {}).get("models", [])
    if not model_rows:
        return {"warning": "no_router_models_for_evaluator_analysis"}
    methods = [row["model"] for row in model_rows if "accuracy" in row]
    macro_f1 = {row["model"]: float(row.get("macro_f1", 0.0)) for row in model_rows if "accuracy" in row}
    ece = {row["model"]: float(row.get("ece", 0.0)) for row in model_rows if "accuracy" in row}
    brier = {row["model"]: float(row.get("brier", 0.0)) for row in model_rows if "accuracy" in row}

    human_scores: dict[str, float] = {}
    if annotations_path:
        path = Path(annotations_path)
        if path.exists():
            with path.open("r", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    method = str(row.get("method") or "").strip()
                    if not method:
                        continue
                    try:
                        human_scores[method] = float(row.get("human_score", 0.0))
                    except Exception:
                        continue
    if not human_scores:
        # Proxy fallback: macro_f1 as pseudo-human score.
        human_scores = dict(macro_f1)

    def corr(x: list[float], y: list[float]) -> float:
        if len(x) <= 1:
            return 0.0
        x_arr = np.asarray(x, dtype=np.float64)
        y_arr = np.asarray(y, dtype=np.float64)
        if np.std(x_arr) == 0 or np.std(y_arr) == 0:
            return 0.0
        return float(np.corrcoef(x_arr, y_arr)[0, 1])

    common = [method for method in methods if method in human_scores]
    human = [human_scores[method] for method in common]
    eval_macro = [macro_f1.get(method, 0.0) for method in common]
    eval_ece = [1.0 - ece.get(method, 0.0) for method in common]
    eval_brier = [1.0 - brier.get(method, 0.0) for method in common]
    result = {
        "method_count": len(common),
        "human_source": "annotation_file" if annotations_path and Path(annotations_path).exists() else "proxy_macro_f1",
        "correlation_macro_f1": round(corr(eval_macro, human), 6),
        "correlation_calibration_1_minus_ece": round(corr(eval_ece, human), 6),
        "correlation_calibration_1_minus_brier": round(corr(eval_brier, human), 6),
    }
    detail_rows = []
    for method in common:
        detail_rows.append(
            {
                "method": method,
                "human_score": human_scores[method],
                "macro_f1": macro_f1.get(method, 0.0),
                "ece": ece.get(method, 0.0),
                "brier": brier.get(method, 0.0),
            }
        )
    return {"summary": result, "rows": detail_rows}


def analyze_errors(
    output_dir: Path,
    dataset_meta: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    e3_path = output_dir.parent / "E3_router_benchmark" / "predictions.jsonl"
    e3_summary_path = output_dir.parent / "E3_router_benchmark" / "summary.json"
    if not e3_path.exists() or not e3_summary_path.exists():
        return {"warning": "missing_dependency:E3 outputs"}
    e3_summary = read_json(e3_summary_path)
    model_rows = [row for row in (e3_summary.get("router_results", {}).get("models", []) or []) if "macro_f1" in row]
    if not model_rows:
        return {"warning": "no_model_rows"}
    best_model = sorted(model_rows, key=lambda row: row.get("macro_f1", 0.0), reverse=True)[0]["model"]
    preds = [row for row in read_jsonl(e3_path) if row.get("model") == best_model]
    dataset_to_group, dataset_to_domain, dataset_to_modality = build_group_index(dataset_meta)
    taxonomy = Counter()
    samples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in preds:
        if row.get("correct"):
            continue
        gold = str(row.get("gold_dataset") or "")
        pred = str(row.get("pred_dataset") or "")
        query = str(row.get("query") or "")
        reason = "other"
        if dataset_to_modality.get(gold, "unknown") != dataset_to_modality.get(pred, "unknown"):
            reason = "modality_conflict"
        elif dataset_to_domain.get(gold, "unknown") != dataset_to_domain.get(pred, "unknown"):
            reason = "cross_domain_semantic_confusion"
        elif len(query.split()) <= 4:
            reason = "short_query_ambiguous"
        taxonomy[reason] += 1
        if len(samples[reason]) < 30:
            samples[reason].append(
                {
                    "record_id": row.get("record_id"),
                    "query": query,
                    "gold_dataset": gold,
                    "pred_dataset": pred,
                    "confidence": row.get("confidence"),
                }
            )
    return {
        "best_model": best_model,
        "error_count": int(sum(taxonomy.values())),
        "taxonomy": dict(taxonomy),
        "samples": dict(samples),
    }


def select_rows_for_mixed_by_group(rows: list[dict[str, Any]], dataset_meta: dict[str, dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    dataset_to_group, _, dataset_to_modality = build_group_index(dataset_meta)
    if mode == "domain_pure":
        return rows
    if mode == "cross_group_only":
        groups = defaultdict(list)
        for row in rows:
            groups[dataset_to_group.get(row.get("dataset", ""), "unknown")].append(row)
        selected = []
        for _, items in groups.items():
            selected.extend(items[: max(1, len(items) // 3)])
        return selected
    if mode == "cross_modal_only":
        mods = defaultdict(list)
        for row in rows:
            mods[dataset_to_modality.get(row.get("dataset", ""), "unknown")].append(row)
        selected = []
        for _, items in mods.items():
            selected.extend(items[: max(1, len(items) // 2)])
        return selected
    return rows


def run_e0(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions) -> dict[str, Any]:
    print("[progress][E0] loading selected rows", flush=True)
    selected_rows = load_selected_records(Path(config["input"]["selected_root"]), options)
    print("[progress][E0] enriching keep payload", flush=True)
    selected_rows = enrich_rows_with_keep_payload(selected_rows)
    traceable = sum(1 for row in selected_rows if row.get("record_id"))
    has_context = sum(1 for row in selected_rows if row.get("document"))
    by_source = Counter(row.get("source_name", "") for row in selected_rows)
    summary = {
        "experiment": "E0",
        "selected_rows": len(selected_rows),
        "traceability_coverage": round(traceable / max(1, len(selected_rows)), 6),
        "document_usability_rate": round(has_context / max(1, len(selected_rows)), 6),
        "source_counts": dict(by_source),
    }
    write_json(options.output_dir / "summary.json", summary)
    write_jsonl(options.output_dir / "audit_rows.jsonl", selected_rows[:5000] if options.dry_run else selected_rows)
    return summary


def run_e1(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions, dataset_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    router_models = list((config.get("settings") or {}).get("router_models") or ["tfidf_svm"])
    rows_all = load_decision_records(entries, decision="all", options=options)
    rows_keep = load_decision_records(entries, decision="keep", options=options)
    print("[progress][E1] evaluating ALL pool", flush=True)
    eval_all = evaluate_router_models(rows_all, router_models, options, dataset_meta)
    print("[progress][E1] evaluating KEEP pool", flush=True)
    eval_keep = evaluate_router_models(rows_keep, router_models, options, dataset_meta)
    result = {
        "experiment": "E1",
        "all_pool_size": len(rows_all),
        "keep_pool_size": len(rows_keep),
        "all_results": eval_all,
        "keep_results": eval_keep,
    }
    write_json(options.output_dir / "summary.json", result)
    if eval_all.get("predictions"):
        write_jsonl(options.output_dir / "all_predictions.jsonl", eval_all["predictions"])
    if eval_keep.get("predictions"):
        write_jsonl(options.output_dir / "keep_predictions.jsonl", eval_keep["predictions"])
    return result


def run_e2(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions, dataset_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    router_models = list((config.get("settings") or {}).get("router_models") or ["tfidf_svm"])
    rows_keep = load_decision_records(entries, decision="keep", options=options)
    rows_selected = load_selected_records(Path(config["input"]["selected_root"]), options)
    print("[progress][E2] evaluating KEEP pool", flush=True)
    eval_keep = evaluate_router_models(rows_keep, router_models, options, dataset_meta)
    print("[progress][E2] evaluating SELECTED pool", flush=True)
    eval_selected = evaluate_router_models(rows_selected, router_models, options, dataset_meta)
    result = {
        "experiment": "E2",
        "keep_pool_size": len(rows_keep),
        "selected_pool_size": len(rows_selected),
        "keep_results": eval_keep,
        "selected_results": eval_selected,
    }
    write_json(options.output_dir / "summary.json", result)
    if eval_selected.get("predictions"):
        write_jsonl(options.output_dir / "selected_predictions.jsonl", eval_selected["predictions"])
    return result


def run_e3(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions, dataset_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    router_models = list(
        (config.get("settings") or {}).get("router_models")
        or ["tfidf_logreg", "tfidf_svm", "tfidf_nb", "hierarchical_tfidf"]
    )
    rows_selected = load_selected_records(Path(config["input"]["selected_root"]), options)
    print("[progress][E3] evaluating SELECTED pool", flush=True)
    eval_selected = evaluate_router_models(rows_selected, router_models, options, dataset_meta)
    result = {
        "experiment": "E3",
        "selected_pool_size": len(rows_selected),
        "router_results": eval_selected,
    }
    write_json(options.output_dir / "summary.json", result)
    if eval_selected.get("predictions"):
        write_jsonl(options.output_dir / "predictions.jsonl", eval_selected["predictions"])
    return result


def run_e4(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions, dataset_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows_selected = load_selected_records(Path(config["input"]["selected_root"]), options)
    base_models = ["tfidf_logreg", "hierarchical_tfidf"]
    print("[progress][E4] evaluating base router models", flush=True)
    eval_result = evaluate_router_models(rows_selected, base_models, options, dataset_meta)
    predictions = eval_result.get("predictions", [])
    risk_curve = []
    tau_values = [x / 10 for x in range(0, 10)]
    total_tau = len(tau_values)
    for tau_idx, tau in enumerate(tau_values, start=1):
        log_progress("risk_coverage", tau_idx, total_tau, f"tau={tau:.1f}")
        covered = [row for row in predictions if row.get("confidence", 0.0) >= tau]
        if not covered:
            risk_curve.append({"tau": tau, "coverage": 0.0, "risk": 0.0})
            continue
        accuracy = sum(1 for row in covered if row.get("correct")) / len(covered)
        risk_curve.append(
            {
                "tau": tau,
                "coverage": round(len(covered) / max(1, len(predictions)), 6),
                "risk": round(1.0 - accuracy, 6),
            }
        )
    result = {
        "experiment": "E4",
        "router_results": eval_result,
        "risk_coverage_curve": risk_curve,
    }
    write_json(options.output_dir / "summary.json", result)
    return result


def run_e5(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions, dataset_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    router_models = list((config.get("settings") or {}).get("router_models") or ["tfidf_svm", "hierarchical_tfidf"])
    base_rows = load_selected_records(Path(config["input"]["selected_root"]), options)
    scenarios = {
        "D1_domain_pure": select_rows_for_mixed_by_group(base_rows, dataset_meta, "domain_pure"),
        "D2_cross_group_light": select_rows_for_mixed_by_group(base_rows, dataset_meta, "cross_group_only"),
        "D3_cross_group": select_rows_for_mixed_by_group(base_rows, dataset_meta, "cross_group_only"),
        "D4_cross_group_hard": select_rows_for_mixed_by_group(base_rows, dataset_meta, "cross_group_only"),
    }
    scenario_results = {}
    total_scenarios = max(1, len(scenarios))
    for idx, (name, rows) in enumerate(scenarios.items(), start=1):
        log_progress("E5_scenarios", idx, total_scenarios, f"scenario={name}")
        scenario_results[name] = evaluate_router_models(rows, router_models, options, dataset_meta)
    result = {"experiment": "E5", "scenario_results": scenario_results}
    write_json(options.output_dir / "summary.json", result)
    return result


def run_e6(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions, dataset_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    router_models = list((config.get("settings") or {}).get("router_models") or ["tfidf_svm", "hierarchical_tfidf"])
    base_rows = load_selected_records(Path(config["input"]["selected_root"]), options)
    scenarios = {
        "Mx1_text_table": select_rows_for_mixed_by_group(base_rows, dataset_meta, "domain_pure"),
        "Mx2_table_chart_doc": select_rows_for_mixed_by_group(base_rows, dataset_meta, "cross_modal_only"),
        "Mx3_cross_domain_modal": select_rows_for_mixed_by_group(base_rows, dataset_meta, "cross_modal_only"),
    }
    scenario_results = {}
    total_scenarios = max(1, len(scenarios))
    for idx, (name, rows) in enumerate(scenarios.items(), start=1):
        log_progress("E6_scenarios", idx, total_scenarios, f"scenario={name}")
        scenario_results[name] = evaluate_router_models(rows, router_models, options, dataset_meta)
    result = {"experiment": "E6", "scenario_results": scenario_results}
    write_json(options.output_dir / "summary.json", result)
    return result


def run_e7(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions) -> dict[str, Any]:
    retrievers = list(
        (config.get("settings") or {}).get("retrievers")
        or ["bm25", "dense_bge_base", "dense_e5_base", "dense_contriever", "hybrid_rrf_bge", "bm25_rerank_bge"]
    )
    rows = enrich_rows_with_keep_payload(load_selected_records(Path(config["input"]["selected_root"]), options))
    top_k = int((config.get("settings") or {}).get("top_k", 10))
    print("[progress][E7] evaluating retrievers", flush=True)
    result = evaluate_retrievers(rows, retriever_names=retrievers, top_k=top_k)
    payload = {"experiment": "E7", "retriever_results": result}
    write_json(options.output_dir / "summary.json", payload)
    if result.get("rows"):
        write_jsonl(options.output_dir / "retrieval_rows.jsonl", result["rows"])
    return payload


def run_e8(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions) -> dict[str, Any]:
    generators = list((config.get("settings") or {}).get("generators") or ["api_gen:GLM-4-FlashX", "api_gen:DeepSeek-V3.1", "api_gen:Kimi-K2.5"])
    rows = enrich_rows_with_keep_payload(load_selected_records(Path(config["input"]["selected_root"]), options))
    print("[progress][E8] evaluating generators", flush=True)
    result = evaluate_generators(rows, generator_names=generators)
    payload = {"experiment": "E8", "generator_results": result}
    write_json(options.output_dir / "summary.json", payload)
    if result.get("rows"):
        write_jsonl(options.output_dir / "generator_rows.jsonl", result["rows"])
    return payload


def run_e9(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions) -> dict[str, Any]:
    settings = config.get("settings") or {}
    retrievers = list(
        settings.get("retrievers")
        or ["bm25", "dense_bge_base", "dense_e5_base", "dense_contriever", "hybrid_rrf_bge", "bm25_rerank_bge"]
    )
    generators = list(settings.get("generators") or ["api_gen:GLM-4-FlashX", "api_gen:DeepSeek-V3.1", "api_gen:Kimi-K2.5"])
    top_k = int(settings.get("top_k", 5))
    routing_mode = normalize_text(settings.get("routing_mode", "global")) or "global"
    rows = enrich_rows_with_keep_payload(load_selected_records(Path(config["input"]["selected_root"]), options))
    if routing_mode == "oracle_source":
        print("[progress][E9] evaluating rag pipeline matrix (oracle source routed)", flush=True)
        result = evaluate_rag_pipelines_oracle_source(rows, retrievers=retrievers, generators=generators, top_k=top_k)
    else:
        print("[progress][E9] evaluating rag pipeline matrix", flush=True)
        result = evaluate_rag_pipelines(rows, retrievers=retrievers, generators=generators, top_k=top_k)
    payload = {"experiment": "E9", "routing_mode": routing_mode, "rag_matrix_results": result}
    write_json(options.output_dir / "summary.json", payload)
    if result.get("rows"):
        write_jsonl(options.output_dir / "rag_rows.jsonl", result["rows"])
    return payload


def run_e10(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions) -> dict[str, Any]:
    settings = config.get("settings") or {}
    top_k = int(settings.get("top_k", 5))
    rows = enrich_rows_with_keep_payload(load_selected_records(Path(config["input"]["selected_root"]), options))
    print("[progress][E10] evaluating adaptive rag", flush=True)
    result = evaluate_adaptive_rag(rows, top_k=top_k)
    payload = {"experiment": "E10", "adaptive_rag_results": result}
    write_json(options.output_dir / "summary.json", payload)
    if result.get("rows"):
        write_jsonl(options.output_dir / "adaptive_rows.jsonl", result["rows"])
    return payload


def run_e11(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions) -> dict[str, Any]:
    annotations = str((config.get("settings") or {}).get("annotation_path") or "")
    print("[progress][E11] evaluating evaluators", flush=True)
    result = evaluate_evaluators(options.output_dir, annotations_path=annotations)
    payload = {"experiment": "E11", "evaluator_results": result}
    write_json(options.output_dir / "summary.json", payload)
    if result.get("rows"):
        write_jsonl(options.output_dir / "evaluator_rows.jsonl", result["rows"])
    return payload


def run_e12(config: dict[str, Any], entries: list[dict[str, Any]], options: RuntimeOptions, dataset_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    print("[progress][E12] analyzing error taxonomy", flush=True)
    result = analyze_errors(options.output_dir, dataset_meta=dataset_meta)
    payload = {"experiment": "E12", "error_analysis": result}
    write_json(options.output_dir / "summary.json", payload)
    if result.get("samples"):
        flat = []
        for reason, rows in result["samples"].items():
            for row in rows:
                flat.append({"error_type": reason, **row})
        write_jsonl(options.output_dir / "error_samples.jsonl", flat)
    return payload


def parse_runtime_options(config: dict[str, Any], overrides: dict[str, Any] | None = None) -> RuntimeOptions:
    runtime = dict(config.get("runtime") or {})
    overrides = overrides or {}
    dry_run = bool(overrides.get("dry_run", runtime.get("dry_run", True)))
    sample_per_source = int(overrides.get("sample_per_source", runtime.get("sample_per_source", 80)))
    max_sources = int(overrides.get("max_sources", runtime.get("max_sources", 6)))
    random_seed = int(overrides.get("random_seed", runtime.get("random_seed", 42)))
    test_ratio = float(runtime.get("test_ratio", 0.2))
    dev_ratio = float(runtime.get("dev_ratio", 0.1))
    output_dir = Path(str(overrides.get("output_dir", runtime.get("output_dir", DEFAULT_OUTPUT_ROOT / "E0"))))
    if not output_dir.is_absolute():
        output_dir = (ROOT / output_dir).resolve()
    return RuntimeOptions(
        dry_run=dry_run,
        sample_per_source=sample_per_source,
        max_sources=max_sources,
        random_seed=random_seed,
        test_ratio=test_ratio,
        dev_ratio=dev_ratio,
        output_dir=output_dir,
    )


def run_experiment(config_path: Path, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    experiment_id = str((config.get("experiment") or {}).get("id", "")).strip().upper()
    if not experiment_id:
        raise ValueError("Missing `experiment.id` in config.")

    input_cfg = config.get("input") or {}
    selected_root = Path(str(input_cfg.get("selected_root", DEFAULT_SELECTED_ROOT)))
    manifest_path = Path(str(input_cfg.get("manifest_path", DEFAULT_MANIFEST_PATH)))
    datasets_yaml = Path(str(input_cfg.get("datasets_yaml", DEFAULT_DATASETS_YAML)))
    if not selected_root.is_absolute():
        selected_root = (ROOT / selected_root).resolve()
    if not manifest_path.is_absolute():
        manifest_path = (ROOT / manifest_path).resolve()
    if not datasets_yaml.is_absolute():
        datasets_yaml = (ROOT / datasets_yaml).resolve()
    config["input"] = {
        "selected_root": str(selected_root),
        "manifest_path": str(manifest_path),
        "datasets_yaml": str(datasets_yaml),
    }

    options = parse_runtime_options(config, overrides=overrides)
    options.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(options.output_dir / "run_config.json", config)

    entries = load_manifest_entries(manifest_path)
    dataset_meta = load_dataset_meta(datasets_yaml)

    if experiment_id == "E0":
        summary = run_e0(config, entries, options)
    elif experiment_id == "E1":
        summary = run_e1(config, entries, options, dataset_meta)
    elif experiment_id == "E2":
        summary = run_e2(config, entries, options, dataset_meta)
    elif experiment_id == "E3":
        summary = run_e3(config, entries, options, dataset_meta)
    elif experiment_id == "E4":
        summary = run_e4(config, entries, options, dataset_meta)
    elif experiment_id == "E5":
        summary = run_e5(config, entries, options, dataset_meta)
    elif experiment_id == "E6":
        summary = run_e6(config, entries, options, dataset_meta)
    elif experiment_id == "E7":
        summary = run_e7(config, entries, options)
    elif experiment_id == "E8":
        summary = run_e8(config, entries, options)
    elif experiment_id == "E9":
        summary = run_e9(config, entries, options)
    elif experiment_id == "E10":
        summary = run_e10(config, entries, options)
    elif experiment_id == "E11":
        summary = run_e11(config, entries, options)
    elif experiment_id == "E12":
        summary = run_e12(config, entries, options, dataset_meta)
    else:
        raise ValueError(f"Unsupported experiment id: {experiment_id}")

    summary_payload = {
        "experiment_id": experiment_id,
        "output_dir": str(options.output_dir),
        "dry_run": options.dry_run,
        "sample_per_source": options.sample_per_source,
        "max_sources": options.max_sources,
        "result": summary,
    }
    write_json(options.output_dir / "run_summary.json", summary_payload)
    return summary_payload
