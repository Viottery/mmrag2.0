from __future__ import annotations

import io
import json
import os
import re
from dataclasses import dataclass
from typing import Any, Iterator


MULTISPACE_RE = re.compile(r"\s+")

DEFAULT_VISUAL_PROXY_MODEL = os.getenv("MMRAG_VISUAL_PROXY_MODEL", "openai/clip-vit-base-patch32")
SUPPORTED_ANALYSIS_VIEW_DATASETS = {
    ("docvqa", "qa"),
    ("chartqa", "qa"),
    ("scigraphqa", "qa"),
    ("mrag_bench", "qa_and_corpus"),
    ("spiqa", "dataset_repo"),
    ("finragbench_v", "dataset_repo"),
}
CHARTQA_PROMPT_BANK = [
    "bar chart",
    "stacked bar chart",
    "line chart",
    "pie chart",
    "scatter plot",
    "area chart",
    "histogram",
    "heatmap",
    "table",
    "document page",
    "scientific figure",
]
CHARTQA_QUERY_CUE_MAP = {
    "bar chart": ["bar chart", "bar graph", "bar ", " bars", "bars"],
    "line chart": ["line chart", "line graph", "line "],
    "pie chart": ["pie chart", "pie graph", "pie "],
    "scatter plot": ["scatter plot"],
    "histogram": ["histogram"],
    "chart": ["chart", "graph", "plot"],
    "axis labels": ["x-axis", "x axis", "y-axis", "y axis", "axis"],
    "legend": ["legend"],
    "ranked categories": ["most popular", "least popular", "largest", "smallest", "peak", "increase", "decrease"],
}


@dataclass(frozen=True)
class AnalysisViewOptions:
    include_splits: tuple[str, ...] | None = None
    document_char_limit: int = 1600
    enable_visual_proxy: bool = False
    visual_proxy_model: str = DEFAULT_VISUAL_PROXY_MODEL
    visual_proxy_top_k: int = 3


class OptionalClipAligner:
    def __init__(self, model_name_or_path: str) -> None:
        self.model_name_or_path = model_name_or_path
        self._loaded = False
        self._available = False
        self._error: str | None = None
        self._processor: Any = None
        self._model: Any = None
        self._torch: Any = None
        self._image_module: Any = None

    @property
    def error(self) -> str | None:
        return self._error

    def _ensure_loaded(self) -> bool:
        if self._loaded:
            return self._available
        self._loaded = True
        try:
            import torch
            from PIL import Image
            from transformers import AutoProcessor, CLIPModel
        except Exception as exc:  # pragma: no cover - optional dependency path
            self._error = f"dependency_missing:{type(exc).__name__}"
            return False

        try:
            self._processor = AutoProcessor.from_pretrained(self.model_name_or_path)
            self._model = CLIPModel.from_pretrained(self.model_name_or_path)
        except Exception as exc:  # pragma: no cover - optional dependency path
            self._error = f"model_load_failed:{type(exc).__name__}"
            return False

        self._torch = torch
        self._image_module = Image
        self._model.eval()
        self._available = True
        return True

    def rank_labels(self, image_bytes: bytes, labels: list[str], top_k: int = 3) -> tuple[list[str], str]:
        if not image_bytes:
            return [], "missing_image_bytes"
        if not self._ensure_loaded():
            return [], self._error or "unavailable"
        try:
            image = self._image_module.open(io.BytesIO(image_bytes)).convert("RGB")
            inputs = self._processor(text=labels, images=image, return_tensors="pt", padding=True)
            with self._torch.no_grad():
                outputs = self._model(**inputs)
                logits = outputs.logits_per_image[0]
            indices = logits.argsort(descending=True)[: max(1, int(top_k))].tolist()
            return [labels[index] for index in indices], "ok"
        except Exception as exc:  # pragma: no cover - optional dependency path
            return [], f"inference_failed:{type(exc).__name__}"


_ALIGNER_CACHE: dict[str, OptionalClipAligner] = {}


def supports_analysis_view(dataset_slug: str, artifact_name: str | None) -> bool:
    return (dataset_slug, artifact_name or "") in SUPPORTED_ANALYSIS_VIEW_DATASETS


def normalize_whitespace(text: str) -> str:
    return MULTISPACE_RE.sub(" ", text).strip()


def to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return normalize_whitespace(value)
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        parts = [to_text(item) for item in value]
        return normalize_whitespace(" ".join(part for part in parts if part))
    if isinstance(value, dict):
        try:
            return normalize_whitespace(json.dumps(value, ensure_ascii=False, sort_keys=True))
        except Exception:
            return normalize_whitespace(repr(value))
    return normalize_whitespace(str(value))


def truncate_text(text: str, limit: int) -> str:
    text = normalize_whitespace(text)
    if not text:
        return ""
    if limit <= 0 or len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def truncate_join(parts: list[str], limit: int) -> str:
    return truncate_text(" ".join(part for part in parts if part), limit)


def make_analysis_row(
    *,
    record_id: str,
    dataset: str,
    artifact: str,
    split: str,
    query: str,
    answer: str,
    title: str,
    document: str,
    template: str = "",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "record_id": record_id,
        "dataset": dataset,
        "artifact": artifact,
        "split": split,
        "query": normalize_whitespace(query),
        "template": normalize_whitespace(template),
        "answer": normalize_whitespace(answer),
        "title": normalize_whitespace(title),
        "document": normalize_whitespace(document),
        "metadata": metadata or {},
    }


def analysis_row_to_boundary_record(row: dict[str, Any]) -> dict[str, Any]:
    question = to_text(row.get("query"))
    answer = to_text(row.get("answer"))
    template = to_text(row.get("template"))
    document_title = to_text(row.get("title"))
    document_text = to_text(row.get("document"))
    bucket_parts = [question, answer, template, document_title, document_text[:700] if document_text else ""]
    joint_parts = [
        f"Question: {question}" if question else "",
        f"Answer: {answer}" if answer else "",
        f"Template: {template}" if template else "",
        f"Document title: {document_title}" if document_title else "",
        f"Document snippet: {document_text}" if document_text else "",
    ]
    return {
        "record_id": to_text(row.get("record_id")),
        "question": question,
        "answer": answer,
        "document_title": document_title,
        "document_text": document_text,
        "joint_text": normalize_whitespace("\n".join(part for part in joint_parts if part)),
        "bucket_text": normalize_whitespace(" ".join(part for part in bucket_parts if part)),
        "metadata": row.get("metadata") or {},
    }


def _chartqa_query_cues(query: str) -> list[str]:
    lowered = normalize_whitespace(query).lower()
    labels: list[str] = []
    for label, terms in CHARTQA_QUERY_CUE_MAP.items():
        if any(term in lowered for term in terms):
            labels.append(label)
    return labels


def _get_aligner(model_name_or_path: str) -> OptionalClipAligner:
    aligner = _ALIGNER_CACHE.get(model_name_or_path)
    if aligner is None:
        aligner = OptionalClipAligner(model_name_or_path)
        _ALIGNER_CACHE[model_name_or_path] = aligner
    return aligner


def _chartqa_visual_proxy(native: dict[str, Any], query: str, options: AnalysisViewOptions) -> tuple[str, dict[str, Any]]:
    metadata: dict[str, Any] = {
        "visual_proxy_model": options.visual_proxy_model,
        "visual_proxy_enabled": options.enable_visual_proxy,
    }
    cue_labels = _chartqa_query_cues(query)
    metadata["query_chart_cues"] = cue_labels

    prompt_labels: list[str] = []
    prompt_status = "disabled"
    image_payload = native.get("image") or {}
    image_bytes = image_payload.get("bytes")
    if options.enable_visual_proxy:
        aligner = _get_aligner(options.visual_proxy_model)
        prompt_labels, prompt_status = aligner.rank_labels(
            image_bytes or b"",
            CHARTQA_PROMPT_BANK,
            top_k=options.visual_proxy_top_k,
        )
    metadata["visual_proxy_status"] = prompt_status
    metadata["visual_proxy_labels"] = prompt_labels

    pieces: list[str] = []
    if prompt_labels:
        pieces.append("Predicted visual labels: " + ", ".join(prompt_labels))
    if cue_labels:
        pieces.append("Query chart cues: " + ", ".join(cue_labels))
    if not pieces:
        pieces.append("Visual proxy unavailable; current first-pass view relies on query-side chart cues only.")
    return truncate_join(pieces, options.document_char_limit), metadata


def build_analysis_rows_from_unified_record(
    record: Any,
    options: AnalysisViewOptions | None = None,
) -> list[dict[str, Any]]:
    opts = options or AnalysisViewOptions()
    key = (record.dataset, record.artifact)
    if key == ("docvqa", "qa"):
        return _build_docvqa_rows(record, opts)
    if key == ("chartqa", "qa"):
        return _build_chartqa_rows(record, opts)
    if key == ("scigraphqa", "qa"):
        return _build_scigraphqa_rows(record, opts)
    if key == ("mrag_bench", "qa_and_corpus"):
        return _build_mrag_bench_rows(record, opts)
    if key == ("spiqa", "dataset_repo"):
        return _build_spiqa_rows(record, opts)
    if key == ("finragbench_v", "dataset_repo"):
        return _build_finragbench_rows(record, opts)
    return _build_generic_rows(record, opts)


def iter_analysis_view_rows(
    dataset_slug: str,
    artifact_name: str,
    include_splits: list[str] | None = None,
    document_char_limit: int = 1600,
    enable_visual_proxy: bool = False,
    visual_proxy_model: str = DEFAULT_VISUAL_PROXY_MODEL,
    visual_proxy_top_k: int = 3,
) -> Iterator[dict[str, Any]]:
    from mmrag.data import LocalDatasetCatalog

    options = AnalysisViewOptions(
        include_splits=tuple(include_splits) if include_splits else None,
        document_char_limit=document_char_limit,
        enable_visual_proxy=enable_visual_proxy,
        visual_proxy_model=visual_proxy_model,
        visual_proxy_top_k=visual_proxy_top_k,
    )
    catalog = LocalDatasetCatalog()
    view = catalog.open_unified(dataset_slug, artifact_name=artifact_name)
    split_names = view.split_names()
    if include_splits:
        allowed = set(include_splits)
        split_names = [split_name for split_name in split_names if split_name in allowed]
    for split_name in split_names:
        for record in view.iter_records(split=split_name):
            yield from build_analysis_rows_from_unified_record(record, options)


def _build_generic_rows(record: Any, options: AnalysisViewOptions) -> list[dict[str, Any]]:
    documents = list(record.documents or [])
    title = truncate_join(
        [to_text(doc.get("title")) or to_text(doc.get("doc_id")) for doc in documents[:3]],
        220,
    )
    document = truncate_join(
        [
            to_text(doc.get("text"))
            or to_text((doc.get("metadata") or {}).get("archive_member"))
            or to_text((doc.get("metadata") or {}).get("path"))
            for doc in documents[:3]
        ],
        options.document_char_limit,
    )
    return [
        make_analysis_row(
            record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=to_text(record.query),
            answer=to_text(record.answer),
            title=title,
            document=document,
            metadata={
                "index": record.index,
                "analysis_profile": "generic_unified",
                "document_count": len(documents),
            },
        )
    ]


def _build_docvqa_rows(record: Any, options: AnalysisViewOptions) -> list[dict[str, Any]]:
    native = record.native or {}
    ocr_results = native.get("ocr_results") or {}
    line_texts = [
        to_text(item.get("text"))
        for item in ocr_results.get("lines") or []
        if isinstance(item, dict) and to_text(item.get("text"))
    ]
    other_metadata = native.get("other_metadata") or {}
    title = (
        to_text(other_metadata.get("image"))
        or to_text(other_metadata.get("ucsf_document_id"))
        or f"{record.split}_{record.index}"
    )
    document = truncate_join(
        [
            "OCR snippet: " + " ".join(line_texts[:24]) if line_texts else "",
            f"Page: {to_text(ocr_results.get('page'))}" if ocr_results.get("page") is not None else "",
        ],
        options.document_char_limit,
    )
    return [
        make_analysis_row(
            record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=to_text(record.query),
            answer=to_text(record.answer),
            title=title,
            document=document,
            template="document_ocr_qa",
            metadata={
                "index": record.index,
                "analysis_profile": "docvqa_ocr",
                "ocr_line_count": len(line_texts),
                "image": other_metadata.get("image"),
            },
        )
    ]


def _build_chartqa_rows(record: Any, options: AnalysisViewOptions) -> list[dict[str, Any]]:
    native = record.native or {}
    query = to_text(record.query)
    answer = to_text(record.answer)
    visual_proxy, proxy_metadata = _chartqa_visual_proxy(native, query, options)
    template_labels = proxy_metadata.get("visual_proxy_labels") or proxy_metadata.get("query_chart_cues") or []
    template = template_labels[0] if template_labels else "chart_reasoning"
    return [
        make_analysis_row(
            record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=query,
            answer=answer,
            title=template,
            document=visual_proxy,
            template=template,
            metadata={
                "index": record.index,
                "analysis_profile": "chartqa_visual_proxy",
                **proxy_metadata,
            },
        )
    ]


def _build_scigraphqa_rows(record: Any, options: AnalysisViewOptions) -> list[dict[str, Any]]:
    native = record.native or {}
    caption = to_text(native.get("caption"))
    abstract = to_text(native.get("abstract"))
    response = to_text(native.get("response"))
    first_mention = to_text(native.get("first_mention"))
    image_file = to_text(native.get("image_file"))
    title = image_file or to_text(native.get("title")) or f"{record.split}_{record.index}"
    document = truncate_join(
        [
            f"Caption: {caption}" if caption else "",
            f"Abstract: {abstract}" if abstract else "",
            f"First mention: {first_mention}" if first_mention else "",
            f"Response: {response}" if response else "",
        ],
        options.document_char_limit,
    )

    rows: list[dict[str, Any]] = []
    qa_pairs = native.get("q_a_pairs") or []
    for qa_index, pair in enumerate(qa_pairs):
        question = ""
        answer = ""
        if isinstance(pair, (list, tuple)) and len(pair) >= 2:
            question = to_text(pair[0])
            answer = to_text(pair[1])
        elif isinstance(pair, dict):
            question = to_text(pair.get("question"))
            answer = to_text(pair.get("answer"))
        if not question:
            continue
        rows.append(
            make_analysis_row(
                record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}_qa_{qa_index}",
                dataset=record.dataset,
                artifact=record.artifact,
                split=record.split,
                query=question,
                answer=answer,
                title=title,
                document=document,
                template="scientific_figure_qa",
                metadata={
                    "index": record.index,
                    "qa_index": qa_index,
                    "analysis_profile": "scigraphqa_qa_pair",
                    "image_file": image_file,
                    "caption": caption,
                },
            )
        )
    if rows:
        return rows

    fallback_query = to_text(record.query)
    fallback_answer = to_text(record.answer)
    if not fallback_query and not fallback_answer:
        return []
    return [
        make_analysis_row(
            record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=fallback_query,
            answer=fallback_answer,
            title=title,
            document=document,
            template="scientific_figure_qa",
            metadata={
                "index": record.index,
                "analysis_profile": "scigraphqa_fallback",
                "image_file": image_file,
            },
        )
    ]


def _build_mrag_bench_rows(record: Any, options: AnalysisViewOptions) -> list[dict[str, Any]]:
    native = record.native or {}
    answer_choices = [
        f"{label}. {to_text(native.get(label))}"
        for label in ("A", "B", "C", "D")
        if to_text(native.get(label))
    ]
    image_type = to_text(native.get("image_type"))
    scenario = to_text(native.get("scenario"))
    source = to_text(native.get("source"))
    aspect = to_text(native.get("aspect"))
    document = truncate_join(
        [
            f"Image type: {image_type}" if image_type else "",
            f"Scenario: {scenario}" if scenario else "",
            f"Source: {source}" if source else "",
            f"Aspect: {aspect}" if aspect else "",
            "Choices: " + " | ".join(answer_choices) if answer_choices else "",
        ],
        options.document_char_limit,
    )
    template = truncate_join([image_type, scenario], 120) or "visual_recognition"
    return [
        make_analysis_row(
            record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=to_text(record.query),
            answer=to_text(record.answer),
            title=image_type or "mrag_bench_image",
            document=document,
            template=template,
            metadata={
                "index": record.index,
                "analysis_profile": "mrag_bench_metadata",
                "image_type": image_type,
                "scenario": scenario,
                "source": source,
                "aspect": aspect,
            },
        )
    ]


def _build_spiqa_rows(record: Any, options: AnalysisViewOptions) -> list[dict[str, Any]]:
    native = record.native or {}
    figure = native.get("figure") or {}
    content_type = to_text(figure.get("content_type"))
    figure_type = to_text(figure.get("figure_type"))
    caption = to_text(figure.get("caption"))
    explanation = to_text(native.get("explanation"))
    reference = to_text(native.get("reference"))
    document = truncate_join(
        [
            f"Caption: {caption}" if caption else "",
            f"Content type: {content_type}" if content_type else "",
            f"Figure type: {figure_type}" if figure_type else "",
            f"Explanation: {explanation}" if explanation else "",
        ],
        options.document_char_limit,
    )
    template = truncate_join([content_type, figure_type], 120) or "scientific_visual_qa"
    return [
        make_analysis_row(
            record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=to_text(record.query),
            answer=to_text(record.answer),
            title=reference or to_text(native.get("paper_id")) or f"{record.split}_{record.index}",
            document=document,
            template=template,
            metadata={
                "index": record.index,
                "analysis_profile": "spiqa_caption_content_type",
                "paper_id": native.get("paper_id"),
                "reference": reference,
                "content_type": content_type,
                "figure_type": figure_type,
            },
        )
    ]


def _build_finragbench_rows(record: Any, options: AnalysisViewOptions) -> list[dict[str, Any]]:
    native = record.native or {}
    qrels = native.get("qrels") or []
    corpus_ids = [to_text(item.get("corpus-id")) for item in qrels if isinstance(item, dict) and to_text(item.get("corpus-id"))]
    category = to_text(native.get("category"))
    from_pages = to_text(native.get("from_pages"))
    language = to_text(native.get("language"))
    document = truncate_join(
        [
            f"Category: {category}" if category else "",
            f"From pages: {from_pages}" if from_pages else "",
            f"Language: {language}" if language else "",
            "Evidence ids: " + ", ".join(corpus_ids[:3]) if corpus_ids else "",
        ],
        options.document_char_limit,
    )
    title = corpus_ids[0] if corpus_ids else to_text(native.get("query-id")) or f"{record.split}_{record.index}"
    return [
        make_analysis_row(
            record_id=f"{record.dataset}_{record.artifact}_{record.split}_{record.index}",
            dataset=record.dataset,
            artifact=record.artifact,
            split=record.split,
            query=to_text(record.query),
            answer=to_text(record.answer),
            title=title,
            document=document,
            template=category or "financial_page_qa",
            metadata={
                "index": record.index,
                "analysis_profile": "finragbench_metadata_first",
                "category": category,
                "from_pages": from_pages,
                "language": language,
                "corpus_ids": corpus_ids[:5],
            },
        )
    ]
