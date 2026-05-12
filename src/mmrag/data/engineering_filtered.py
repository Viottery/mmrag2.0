from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .filtered_unified import (
    SelectedQueryUnifiedExporter,
    _align_original_documents,
    _build_document_access,
    _read_jsonl,
    _safe_json_value,
    _to_text,
    _write_jsonl,
    _infer_document_modality,
)


@dataclass(frozen=True)
class EngineeringQADRecord:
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
        }


@dataclass(frozen=True)
class EngineeringDocumentRecord:
    document_uid: str
    document_id: str
    dataset: str
    artifact: str
    split: str
    source_name: str
    record_index: int
    document_index: int
    modality_hint: str
    access: dict[str, Any]
    raw_storage: dict[str, Any]
    linked_qad_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_uid": self.document_uid,
            "document_id": self.document_id,
            "dataset": self.dataset,
            "artifact": self.artifact,
            "split": self.split,
            "source_name": self.source_name,
            "record_index": self.record_index,
            "document_index": self.document_index,
            "modality_hint": self.modality_hint,
            "access": self.access,
            "raw_storage": self.raw_storage,
            "linked_qad_ids": self.linked_qad_ids,
            "linked_qad_count": len(self.linked_qad_ids),
        }


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _relative_posix(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


class _RawPayloadWriter:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.blob_count = 0
        self.has_bytes = False

    def materialize(self, value: Any) -> Any:
        if isinstance(value, bytes):
            self.has_bytes = True
            blob_name = f"blob_{self.blob_count:04d}.bin"
            self.blob_count += 1
            blob_path = self.base_dir / "blobs" / blob_name
            blob_path.parent.mkdir(parents=True, exist_ok=True)
            blob_path.write_bytes(value)
            return {
                "__type__": "bytes_file",
                "path": str(Path("blobs") / blob_name),
                "byte_length": len(value),
            }
        if isinstance(value, Path):
            return str(value)
        if isinstance(value, dict):
            return {str(key): self.materialize(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.materialize(item) for item in value]
        if isinstance(value, tuple):
            return [self.materialize(item) for item in value]
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        return repr(value)


class EngineeringFilteredDatasetExporter(SelectedQueryUnifiedExporter):
    def _document_uid(self, dataset: str, artifact: str, split: str, record_index: int, document_index: int) -> str:
        return f"{dataset}:{artifact}:{split}:{record_index}:doc:{document_index}"

    def _materialize_payload(
        self,
        output_dir: Path,
        raw_documents_root: Path,
        dataset: str,
        artifact: str,
        split: str,
        record_index: int,
        document_index: int,
        original: Any,
    ) -> dict[str, Any]:
        payload_dir = (
            raw_documents_root
            / dataset
            / artifact
            / split
            / f"record_{record_index}"
            / f"doc_{document_index:03d}"
        )
        writer = _RawPayloadWriter(payload_dir)
        payload = writer.materialize(original)
        payload_path = payload_dir / "payload.json"
        _write_json(payload_path, payload)
        return {
            "kind": "materialized_payload",
            "payload_format": "json",
            "payload_path": _relative_posix(payload_path, output_dir),
            "contains_external_blobs": writer.has_bytes,
            "blob_count": writer.blob_count,
        }

    def _build_raw_storage(
        self,
        output_dir: Path,
        raw_documents_root: Path,
        dataset: str,
        artifact: str,
        split: str,
        record_index: int,
        document_index: int,
        original: Any,
        access: dict[str, Any],
    ) -> dict[str, Any]:
        access_kind = str(access.get("kind"))
        if access_kind == "file_path":
            return {
                "kind": "external_file",
                "path": access.get("path"),
            }
        if access_kind == "archive_member":
            return {
                "kind": "archive_member",
                "archive_path": access.get("archive_path"),
                "archive_member": access.get("archive_member"),
            }
        if access_kind == "programmatic_fallback":
            return {
                "kind": "programmatic_fallback",
                "program": access.get("program"),
            }
        return self._materialize_payload(
            output_dir=output_dir,
            raw_documents_root=raw_documents_root,
            dataset=dataset,
            artifact=artifact,
            split=split,
            record_index=record_index,
            document_index=document_index,
            original=original,
        )

    def build_engineering_record(
        self,
        selected_row: dict[str, Any],
        *,
        output_dir: Path,
    ) -> tuple[EngineeringQADRecord, list[EngineeringDocumentRecord]]:
        record, _resolved = self.resolve_selected_row(selected_row)
        filtered = self.build_record(selected_row)
        source_name = str(selected_row.get("source_name") or f"{record.dataset}_{record.artifact}")
        raw_documents_root = output_dir / "raw_documents"

        normalized_docs = list(record.documents or [])
        if not normalized_docs:
            normalized_docs = [{"text": None, "title": None, "doc_id": None, "metadata": {}}]
        originals = _align_original_documents(record)

        document_refs: list[dict[str, Any]] = []
        document_records: list[EngineeringDocumentRecord] = []
        for index, normalized in enumerate(normalized_docs):
            original = originals[index] if index < len(originals) else None
            document_uid = self._document_uid(record.dataset, record.artifact, record.split, record.index, index)
            document_id = _to_text(normalized.get("doc_id")) or document_uid
            modality_hint = _infer_document_modality(original, normalized)
            access = _safe_json_value(_build_document_access(record, normalized, original, index))
            raw_storage = _safe_json_value(
                self._build_raw_storage(
                    output_dir=output_dir,
                    raw_documents_root=raw_documents_root,
                    dataset=record.dataset,
                    artifact=record.artifact,
                    split=record.split,
                    record_index=record.index,
                    document_index=index,
                    original=original,
                    access=access,
                )
            )

            document_refs.append(
                {
                    "document_uid": document_uid,
                    "document_id": document_id,
                    "modality_hint": modality_hint,
                    "access_kind": access.get("kind"),
                    "raw_storage_kind": raw_storage.get("kind"),
                }
            )
            document_records.append(
                EngineeringDocumentRecord(
                    document_uid=document_uid,
                    document_id=document_id,
                    dataset=record.dataset,
                    artifact=record.artifact,
                    split=record.split,
                    source_name=source_name,
                    record_index=record.index,
                    document_index=index,
                    modality_hint=modality_hint,
                    access=access,
                    raw_storage=raw_storage,
                    linked_qad_ids=[filtered.qad_id],
                )
            )

        qad_record = EngineeringQADRecord(
            qad_id=filtered.qad_id,
            qa_id=filtered.qa_id,
            dataset=filtered.dataset,
            artifact=filtered.artifact,
            split=filtered.split,
            query=filtered.query,
            answer=_safe_json_value(filtered.answer),
            documents=document_refs,
            selection=filtered.selection,
            provenance=filtered.provenance,
        )
        return qad_record, document_records


def export_engineering_filtered_dataset(
    results_root: str | Path,
    output_dir: str | Path,
    *,
    include_sources: set[str] | None = None,
    limit_per_source: int | None = None,
) -> dict[str, Any]:
    results_root = Path(results_root).resolve()
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    qads_root = output_dir / "qads"
    documents_root = output_dir / "documents"
    raw_documents_root = output_dir / "raw_documents"
    qads_root.mkdir(parents=True, exist_ok=True)
    documents_root.mkdir(parents=True, exist_ok=True)
    raw_documents_root.mkdir(parents=True, exist_ok=True)

    exporter = EngineeringFilteredDatasetExporter()
    selected_paths = sorted(results_root.glob("*/selected_queries.jsonl"))
    if include_sources:
        selected_paths = [path for path in selected_paths if path.parent.name in include_sources]

    manifest: dict[str, Any] = {
        "results_root": str(results_root),
        "output_dir": str(output_dir),
        "schema_version": "engineering_filtered_v1",
        "qad_fields": [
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
        ],
        "document_fields": [
            "document_uid",
            "document_id",
            "dataset",
            "artifact",
            "split",
            "source_name",
            "record_index",
            "document_index",
            "modality_hint",
            "access",
            "raw_storage",
            "linked_qad_ids",
            "linked_qad_count",
        ],
        "layout": {
            "qads_root": _relative_posix(qads_root, output_dir),
            "documents_root": _relative_posix(documents_root, output_dir),
            "raw_documents_root": _relative_posix(raw_documents_root, output_dir),
        },
        "datasets": [],
    }

    all_qad_rows: list[dict[str, Any]] = []
    global_documents: dict[str, dict[str, Any]] = {}
    documents_by_source: dict[str, dict[str, dict[str, Any]]] = {}

    for selected_path in selected_paths:
        source_name = selected_path.parent.name
        summary_path = selected_path.parent / "summary.json"
        summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
        selected_rows = _read_jsonl(selected_path)
        if limit_per_source is not None:
            selected_rows = selected_rows[:limit_per_source]
        exporter.prime_selected_rows(selected_rows)

        source_qads: list[dict[str, Any]] = []
        source_documents = documents_by_source.setdefault(source_name, {})
        for row in selected_rows:
            qad_record, document_records = exporter.build_engineering_record(row, output_dir=output_dir)
            qad_payload = qad_record.to_dict()
            source_qads.append(qad_payload)
            all_qad_rows.append(qad_payload)

            for document_record in document_records:
                doc_payload = document_record.to_dict()
                document_uid = document_record.document_uid
                existing = global_documents.get(document_uid)
                if existing is None:
                    global_documents[document_uid] = doc_payload
                else:
                    linked_qad_ids = set(existing.get("linked_qad_ids") or [])
                    linked_qad_ids.update(doc_payload.get("linked_qad_ids") or [])
                    existing["linked_qad_ids"] = sorted(linked_qad_ids)
                    existing["linked_qad_count"] = len(existing["linked_qad_ids"])
                source_existing = source_documents.get(document_uid)
                if source_existing is None:
                    source_documents[document_uid] = global_documents[document_uid]
                else:
                    linked_qad_ids = set(source_existing.get("linked_qad_ids") or [])
                    linked_qad_ids.update(doc_payload.get("linked_qad_ids") or [])
                    source_existing["linked_qad_ids"] = sorted(linked_qad_ids)
                    source_existing["linked_qad_count"] = len(source_existing["linked_qad_ids"])

        qads_output = qads_root / "datasets" / f"{source_name}.jsonl"
        _write_jsonl(qads_output, source_qads)
        documents_output = documents_root / "datasets" / f"{source_name}.jsonl"
        _write_jsonl(documents_output, list(source_documents.values()))

        manifest["datasets"].append(
            {
                "source_name": source_name,
                "dataset": summary.get("dataset") or (selected_rows[0].get("dataset") if selected_rows else None),
                "artifact": summary.get("artifact") or (selected_rows[0].get("artifact") if selected_rows else None),
                "selected_queries_path": str(selected_path),
                "summary_path": str(summary_path) if summary_path.exists() else None,
                "selected_count": len(selected_rows),
                "qad_count": len(source_qads),
                "unique_document_count": len(source_documents),
                "qads_jsonl": str(qads_output),
                "documents_jsonl": str(documents_output),
            }
        )

    all_qads_output = qads_root / "all_qads.jsonl"
    _write_jsonl(all_qads_output, all_qad_rows)
    all_documents_rows = list(global_documents.values())
    all_documents_output = documents_root / "all_documents.jsonl"
    _write_jsonl(all_documents_output, all_documents_rows)

    manifest["all_qads_jsonl"] = str(all_qads_output)
    manifest["all_documents_jsonl"] = str(all_documents_output)
    manifest["total_qads"] = len(all_qad_rows)
    manifest["total_unique_documents"] = len(all_documents_rows)
    manifest["materialized_payload_documents"] = sum(
        1 for row in all_documents_rows if (row.get("raw_storage") or {}).get("kind") == "materialized_payload"
    )
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
