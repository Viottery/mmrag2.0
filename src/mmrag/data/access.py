from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .registry import DatasetRegistry, repo_root


STRUCTURED_SUFFIX_TO_LOAD_MODE = {
    ".parquet": "parquet",
    ".jsonl": "json",
    ".json": "json",
    ".csv": "csv",
    ".tsv": "tsv",
}
STRUCTURED_PRIORITY = ("parquet", "json", "csv", "tsv")
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".gz", ".bz2", ".xz")
METADATA_FILENAMES = {
    "README.md",
    ".gitattributes",
    "dataset_infos.json",
    "_mmrag_metadata.json",
    "MANUAL_SETUP_REQUIRED.json",
    "dataset_dict.json",
    "dataset_info.json",
    "state.json",
}
IGNORED_DIRNAMES = {".cache", "__pycache__", ".ipynb_checkpoints"}
IGNORED_FILENAMES = {".DS_Store"}
ASSET_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".bmp",
    ".tif",
    ".tiff",
    ".pdf",
    ".mp4",
    ".wav",
    ".txt",
    ".html",
    ".xml",
}
SPLIT_FILE_RE = re.compile(r"^(?P<split>[A-Za-z0-9_]+)-\d{1,5}(?:-of-\d{1,5})?\.[^.]+$")
PREVIEW_MAX_LIST_ITEMS = 24
SAFE_SPLIT_RE = re.compile(r"^\w+(?:\.\w+)*$")


def _require_load_from_disk():
    try:
        from datasets import load_from_disk
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional dependency 'datasets'. Install project dependencies first."
        ) from exc
    return load_from_disk


def _require_load_dataset():
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional dependency 'datasets'. Install project dependencies first."
        ) from exc
    return load_dataset


def _maybe_disable_image_decode(dataset_obj: Any) -> Any:
    try:
        from datasets import DatasetDict, Image
    except ImportError:
        return dataset_obj

    def _cast_single(dataset: Any) -> Any:
        features = getattr(dataset, "features", None)
        if not features:
            return dataset
        for column_name, feature in features.items():
            if isinstance(feature, Image) and getattr(feature, "decode", True):
                dataset = dataset.cast_column(column_name, Image(decode=False))
        return dataset

    if isinstance(dataset_obj, DatasetDict):
        return DatasetDict({split_name: _cast_single(split) for split_name, split in dataset_obj.items()})
    return _cast_single(dataset_obj)


def _human_size(size_bytes: int) -> str:
    units = ["B", "K", "M", "G", "T"]
    value = float(size_bytes)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)}{unit}"
            if value >= 10:
                return f"{value:.0f}{unit}"
            return f"{value:.1f}{unit}"
        value /= 1024
    return f"{size_bytes}B"


def _datasets_cache_dir() -> str:
    cache_dir = repo_root() / "data" / ".cache" / "huggingface"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return str(cache_dir)


def _truncate_preview_value(value: Any, max_chars: int | None) -> Any:
    if isinstance(value, str) and max_chars is not None and len(value) > max_chars:
        return f"{value[:max_chars]}..."
    if isinstance(value, list):
        trimmed = [_truncate_preview_value(item, max_chars) for item in value[:PREVIEW_MAX_LIST_ITEMS]]
        if len(value) > PREVIEW_MAX_LIST_ITEMS:
            trimmed.append(f"... ({len(value) - PREVIEW_MAX_LIST_ITEMS} more item(s))")
        return trimmed
    if isinstance(value, dict):
        return {key: _truncate_preview_value(item, max_chars) for key, item in value.items()}
    return value


def _looks_like_archive(path: Path) -> bool:
    return any(path.name.endswith(suffix) for suffix in ARCHIVE_SUFFIXES)


def _is_hidden_or_ignored(rel_path: Path) -> bool:
    return any(part in IGNORED_DIRNAMES for part in rel_path.parts)


def _is_metadata_file(path: Path) -> bool:
    return path.name in METADATA_FILENAMES


def _infer_split_name(file_path: Path, artifact_root: Path) -> str:
    match = SPLIT_FILE_RE.match(file_path.name)
    if match:
        return match.group("split")

    stem = file_path.stem
    if stem in {"train", "test", "validation", "dev"}:
        return stem

    rel = file_path.relative_to(artifact_root)
    if len(rel.parts) >= 2:
        candidate = rel.parts[0]
        if candidate not in {".cache", "data", "hf_saved"}:
            return candidate

    return "data"


def _safe_split_alias(split_name: str, used: set[str]) -> str:
    if SAFE_SPLIT_RE.match(split_name) and split_name not in used:
        used.add(split_name)
        return split_name

    alias = re.sub(r"\W+", "_", split_name).strip("_") or "split"
    candidate = alias
    suffix = 2
    while candidate in used:
        candidate = f"{alias}_{suffix}"
        suffix += 1
    used.add(candidate)
    return candidate


@dataclass(frozen=True)
class ArtifactAudit:
    dataset: str
    artifact: str
    path: str
    source_kind: str
    loader: str
    status: str
    completeness: str
    access_mode: str
    load_mode: str
    size_bytes: int
    file_count: int
    structured_files: int
    archive_files: int
    asset_files: int
    data_files: dict[str, list[str]] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)

    @property
    def size_human(self) -> str:
        return _human_size(self.size_bytes)

    @property
    def can_load_structured(self) -> bool:
        return self.load_mode in {"hf_saved", "parquet", "json", "csv", "tsv"}

    def to_row(self) -> dict[str, str]:
        return {
            "dataset": self.dataset,
            "artifact": self.artifact,
            "status": self.status,
            "completeness": self.completeness,
            "access_mode": self.access_mode,
            "load_mode": self.load_mode,
            "size": self.size_human,
            "issues": "; ".join(self.issues),
            "path": self.path,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset": self.dataset,
            "artifact": self.artifact,
            "path": self.path,
            "source_kind": self.source_kind,
            "loader": self.loader,
            "status": self.status,
            "completeness": self.completeness,
            "access_mode": self.access_mode,
            "load_mode": self.load_mode,
            "size_bytes": self.size_bytes,
            "size_human": self.size_human,
            "file_count": self.file_count,
            "structured_files": self.structured_files,
            "archive_files": self.archive_files,
            "asset_files": self.asset_files,
            "data_files": self.data_files,
            "issues": self.issues,
            "examples": self.examples,
        }


class DatasetHandle:
    def __init__(self, catalog: "LocalDatasetCatalog", audit: ArtifactAudit) -> None:
        self.catalog = catalog
        self.audit = audit
        self.path = Path(audit.path)

    def manifest(self) -> dict[str, Any]:
        manifest = self.audit.to_dict()
        manifest["available_splits"] = self.split_names()
        return manifest

    def _hf_saved_split_names(self) -> list[str]:
        manifest_path = self.path / "hf_saved" / "dataset_dict.json"
        if manifest_path.exists():
            try:
                data = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception:
                data = {}
            if isinstance(data, dict):
                if isinstance(data.get("splits"), list):
                    return sorted(str(name) for name in data["splits"])
                return sorted(str(name) for name in data.keys())
        return []

    def _load_data_files(self, data_files: dict[str, list[str]]) -> Any:
        load_dataset = _require_load_dataset()
        alias_to_split: dict[str, str] = {}
        safe_files: dict[str, list[str]] = {}
        used_aliases: set[str] = set()
        for split_name, paths in data_files.items():
            alias = _safe_split_alias(split_name, used_aliases)
            alias_to_split[alias] = split_name
            safe_files[alias] = paths

        if self.audit.load_mode == "tsv":
            loaded = load_dataset(
                "csv",
                data_files=safe_files,
                delimiter="\t",
                cache_dir=_datasets_cache_dir(),
            )
        else:
            loaded = load_dataset(
                self.audit.load_mode,
                data_files=safe_files,
                cache_dir=_datasets_cache_dir(),
            )

        loaded = _maybe_disable_image_decode(loaded)
        if not hasattr(loaded, "items"):
            return loaded

        try:
            from datasets import DatasetDict
        except ImportError:
            return loaded
        return DatasetDict({split_name: loaded[alias] for alias, split_name in alias_to_split.items()})

    def split_names(self) -> list[str]:
        if self.audit.data_files:
            return sorted(self.audit.data_files)
        if self.audit.load_mode == "hf_saved":
            return self._hf_saved_split_names()
        return []

    def local_files(self, limit: int | None = None) -> list[str]:
        files: list[str] = []
        for file_path in sorted(self.path.rglob("*")):
            if not file_path.is_file():
                continue
            rel_path = file_path.relative_to(self.path)
            if _is_hidden_or_ignored(rel_path):
                continue
            if file_path.name in IGNORED_FILENAMES:
                continue
            files.append(str(rel_path))
        if limit is not None:
            return files[:limit]
        return files

    def load_structured(self) -> Any:
        if self.audit.load_mode == "hf_saved":
            load_from_disk = _require_load_from_disk()
            return _maybe_disable_image_decode(load_from_disk(str(self.path / "hf_saved")))

        if not self.audit.data_files:
            raise RuntimeError(
                f"Artifact '{self.audit.dataset}:{self.audit.artifact}' does not expose direct structured files."
            )

        return self._load_data_files(self.audit.data_files)

    def _load_structured_preview_source(self, split: str | None = None) -> Any:
        if self.audit.load_mode == "hf_saved":
            return self.load_structured()

        if not self.audit.data_files:
            raise RuntimeError(
                f"Artifact '{self.audit.dataset}:{self.audit.artifact}' does not expose direct structured files."
            )

        if split is not None:
            if split not in self.audit.data_files:
                raise KeyError(f"Unknown split '{split}'")
            sample_files = {split: self.audit.data_files[split][:1]}
        else:
            sample_files = {
                split_name: paths[:1]
                for split_name, paths in self.audit.data_files.items()
                if paths
            }
        return self._load_data_files(sample_files)

    def load(self) -> Any:
        if self.audit.access_mode in {"hf_saved", "structured_snapshot"}:
            return self.load_structured()
        return self.path

    def head(self, split: str | None = None, limit: int = 3, truncate_chars: int | None = 240) -> Any:
        try:
            if self.audit.can_load_structured and (
                self.audit.access_mode in {"hf_saved", "structured_snapshot"} or self.audit.data_files
            ):
                loaded = self._load_structured_preview_source(split=split)
            else:
                loaded = self.load()
        except Exception as exc:
            return {
                "error": str(exc),
                "manifest": self.manifest(),
            }

        if isinstance(loaded, Path):
            files = self.local_files(limit=limit)
            return {
                "path": str(loaded),
                "files": files,
                "manifest": self.manifest(),
            }

        if hasattr(loaded, "items"):
            if split is not None:
                if split not in loaded:
                    return {
                        "error": f"Unknown split '{split}'. Available splits: {', '.join(self.split_names()) or 'none'}",
                        "manifest": self.manifest(),
                    }
                preview = [loaded[split][index] for index in range(min(limit, len(loaded[split])))]
                return _truncate_preview_value(preview, truncate_chars)

            preview: dict[str, list[Any]] = {}
            for split_name, split_data in loaded.items():
                preview[split_name] = [split_data[index] for index in range(min(limit, len(split_data)))]
            return _truncate_preview_value(preview, truncate_chars)

        if split is not None:
            return {
                "error": f"Split selection is not supported for artifact '{self.audit.dataset}:{self.audit.artifact}'.",
                "manifest": self.manifest(),
            }
        preview = [loaded[index] for index in range(min(limit, len(loaded)))]
        return _truncate_preview_value(preview, truncate_chars)

    def preview(self, limit: int = 3, split: str | None = None, truncate_chars: int | None = 240) -> Any:
        return self.head(split=split, limit=limit, truncate_chars=truncate_chars)


class LocalDatasetCatalog:
    def __init__(
        self,
        registry: DatasetRegistry | None = None,
        raw_root: str | Path | None = None,
    ) -> None:
        self.registry = registry or DatasetRegistry()
        self.raw_root = Path(raw_root) if raw_root else repo_root() / "data" / "raw"

    def dataset_dir(self, dataset_slug: str) -> Path:
        return self.raw_root / dataset_slug

    def artifact_dir(self, dataset_slug: str, artifact_name: str) -> Path:
        return self.dataset_dir(dataset_slug) / artifact_name

    def _scan_artifact_tree(self, artifact_dir: Path) -> dict[str, Any]:
        size_bytes = 0
        file_count = 0
        data_files: dict[str, list[str]] = defaultdict(list)
        structured_files = 0
        archive_files = 0
        asset_files = 0
        payload_files = 0
        script_files = 0
        metadata_files = 0
        incomplete_markers = 0
        examples: list[str] = []

        for file_path in artifact_dir.rglob("*"):
            if not file_path.is_file():
                continue
            try:
                stat = file_path.stat()
            except FileNotFoundError:
                continue

            size_bytes += stat.st_size
            file_count += 1
            rel_path = file_path.relative_to(artifact_dir)

            if len(examples) < 6 and not _is_hidden_or_ignored(rel_path):
                examples.append(str(rel_path))

            if (
                file_path.name.endswith(".incomplete")
                or file_path.name.endswith(".lock")
                or file_path.name.endswith(".aria2")
            ):
                incomplete_markers += 1
                continue

            if _is_hidden_or_ignored(rel_path):
                continue

            if file_path.name in IGNORED_FILENAMES:
                continue

            if _is_metadata_file(file_path):
                metadata_files += 1
                continue

            if file_path.suffix == ".py":
                script_files += 1
                continue

            if _looks_like_archive(file_path):
                archive_files += 1
                payload_files += 1
                continue

            suffix = file_path.suffix.lower()
            if suffix in STRUCTURED_SUFFIX_TO_LOAD_MODE:
                structured_files += 1
                payload_files += 1
                split_name = _infer_split_name(file_path, artifact_dir)
                data_files[split_name].append(str(file_path))
                continue

            if suffix in ASSET_SUFFIXES or suffix == "":
                asset_files += 1
                payload_files += 1
                continue

            payload_files += 1

        return {
            "size_bytes": size_bytes,
            "file_count": file_count,
            "structured_files": structured_files,
            "archive_files": archive_files,
            "asset_files": asset_files,
            "payload_files": payload_files,
            "script_files": script_files,
            "metadata_files": metadata_files,
            "incomplete_markers": incomplete_markers,
            "data_files": {split: sorted(paths) for split, paths in data_files.items()},
            "examples": examples,
        }

    def _choose_load_mode(self, data_files: dict[str, list[str]]) -> str:
        loaders_present: set[str] = set()
        for paths in data_files.values():
            for path_str in paths:
                suffix = Path(path_str).suffix.lower()
                loaders_present.add(STRUCTURED_SUFFIX_TO_LOAD_MODE[suffix])

        if len(loaders_present) != 1:
            return "path"

        loader = next(iter(loaders_present))
        for preferred in STRUCTURED_PRIORITY:
            if loader == preferred:
                return loader
        return "path"

    def audit_artifact(self, dataset_slug: str, artifact_name: str) -> ArtifactAudit:
        dataset = self.registry.get(dataset_slug)
        artifact = dataset.artifacts[artifact_name]
        artifact_dir = self.artifact_dir(dataset_slug, artifact_name)

        if not artifact_dir.exists():
            status = "manual" if artifact.source.kind == "manual" else "missing"
            completeness = "missing"
            issues = []
            if artifact.source.kind == "manual":
                issues.append("Manual source has not been provided locally.")
            elif artifact.source.requires_hf_token or artifact.source.requires_acceptance:
                issues.append("Access is gated and requires authorization or a token.")
            else:
                issues.append("Artifact directory is absent.")
            return ArtifactAudit(
                dataset=dataset_slug,
                artifact=artifact_name,
                path=str(artifact_dir),
                source_kind=artifact.source.kind,
                loader=artifact.loader,
                status=status,
                completeness=completeness,
                access_mode="missing",
                load_mode="path",
                size_bytes=0,
                file_count=0,
                structured_files=0,
                archive_files=0,
                asset_files=0,
                issues=issues,
            )

        if artifact.loader == "hf_saved" and (artifact_dir / "hf_saved").exists():
            scan = self._scan_artifact_tree(artifact_dir)
            return ArtifactAudit(
                dataset=dataset_slug,
                artifact=artifact_name,
                path=str(artifact_dir),
                source_kind=artifact.source.kind,
                loader=artifact.loader,
                status="ready",
                completeness="standardized",
                access_mode="hf_saved",
                load_mode="hf_saved",
                size_bytes=scan["size_bytes"],
                file_count=scan["file_count"],
                structured_files=scan["structured_files"],
                archive_files=scan["archive_files"],
                asset_files=scan["asset_files"],
                issues=[],
                examples=scan["examples"],
            )

        if artifact.source.kind == "manual":
            issues = ["Manual placeholder exists. The real upstream data still needs to be supplied."]
            return ArtifactAudit(
                dataset=dataset_slug,
                artifact=artifact_name,
                path=str(artifact_dir),
                source_kind=artifact.source.kind,
                loader=artifact.loader,
                status="ready",
                completeness="placeholder",
                access_mode="placeholder",
                load_mode="path",
                size_bytes=sum(path.stat().st_size for path in artifact_dir.rglob("*") if path.is_file()),
                file_count=sum(1 for path in artifact_dir.rglob("*") if path.is_file()),
                structured_files=0,
                archive_files=0,
                asset_files=0,
                issues=issues,
                examples=[path.name for path in sorted(artifact_dir.iterdir())[:6]],
            )

        if artifact.source.kind == "git_repo":
            scan = self._scan_artifact_tree(artifact_dir)
            return ArtifactAudit(
                dataset=dataset_slug,
                artifact=artifact_name,
                path=str(artifact_dir),
                source_kind=artifact.source.kind,
                loader=artifact.loader,
                status="ready",
                completeness="repo_only",
                access_mode="git_repo",
                load_mode="path",
                size_bytes=scan["size_bytes"],
                file_count=scan["file_count"],
                structured_files=scan["structured_files"],
                archive_files=scan["archive_files"],
                asset_files=scan["asset_files"],
                issues=["Repository is available locally, but this is not yet a normalized benchmark payload."],
                examples=scan["examples"],
            )

        scan = self._scan_artifact_tree(artifact_dir)
        issues: list[str] = []
        access_mode = "path"
        load_mode = "path"
        completeness = "partial"

        if scan["incomplete_markers"]:
            issues.append(
                f"Detected {scan['incomplete_markers']} incomplete download marker(s) under the artifact tree."
            )

        if scan["structured_files"]:
            load_mode = self._choose_load_mode(scan["data_files"])
            if scan["archive_files"] or scan["asset_files"]:
                access_mode = "file_bundle"
            else:
                access_mode = "structured_snapshot"
            completeness = "raw" if not scan["incomplete_markers"] else "partial"
        elif scan["archive_files"] or scan["asset_files"] or scan["payload_files"]:
            access_mode = "archive_bundle" if scan["archive_files"] else "file_bundle"
            completeness = "raw" if not scan["incomplete_markers"] else "partial"
        elif scan["script_files"] or scan["metadata_files"]:
            access_mode = "repo_snapshot"
            completeness = "partial"
            issues.append("Only loader scripts, metadata, or cache files were detected; concrete data payload is missing.")
        else:
            issues.append("Artifact directory exists, but no recognizable data payload was detected.")

        return ArtifactAudit(
            dataset=dataset_slug,
            artifact=artifact_name,
            path=str(artifact_dir),
            source_kind=artifact.source.kind,
            loader=artifact.loader,
            status="ready",
            completeness=completeness,
            access_mode=access_mode,
            load_mode=load_mode,
            size_bytes=scan["size_bytes"],
            file_count=scan["file_count"],
            structured_files=scan["structured_files"],
            archive_files=scan["archive_files"],
            asset_files=scan["asset_files"],
            data_files=scan["data_files"],
            issues=issues,
            examples=scan["examples"],
        )

    def audit_dataset(self, dataset_slug: str) -> list[ArtifactAudit]:
        dataset = self.registry.get(dataset_slug)
        return [self.audit_artifact(dataset.slug, artifact_name) for artifact_name in dataset.artifacts]

    def audit_rows(self) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        for dataset in self.registry.list():
            for artifact_name in dataset.artifacts:
                rows.append(self.audit_artifact(dataset.slug, artifact_name).to_row())
        return rows

    def status_rows(self) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        for dataset in self.registry.list():
            for artifact_name, artifact in dataset.artifacts.items():
                artifact_dir = self.artifact_dir(dataset.slug, artifact_name)
                if artifact_dir.exists():
                    status = "ready"
                elif artifact.source.kind == "manual":
                    status = "manual"
                else:
                    status = "missing"
                rows.append(
                    {
                        "dataset": dataset.slug,
                        "artifact": artifact_name,
                        "status": status,
                        "path": str(artifact_dir),
                    }
                )
        return rows

    def open(self, dataset_slug: str, artifact_name: str | None = None) -> DatasetHandle:
        dataset = self.registry.get(dataset_slug)
        artifact = dataset.primary_artifact() if artifact_name is None else dataset.artifacts[artifact_name]
        audit = self.audit_artifact(dataset.slug, artifact.name)
        return DatasetHandle(self, audit)

    def load(self, dataset_slug: str, artifact_name: str | None = None) -> Any:
        return self.open(dataset_slug, artifact_name=artifact_name).load()

    def preview(
        self,
        dataset_slug: str,
        artifact_name: str | None = None,
        limit: int = 3,
        split: str | None = None,
        truncate_chars: int | None = 240,
    ) -> Any:
        return self.open(dataset_slug, artifact_name=artifact_name).preview(
            limit=limit,
            split=split,
            truncate_chars=truncate_chars,
        )

    def open_unified(self, dataset_slug: str, artifact_name: str | None = None) -> Any:
        from .unified import UnifiedDatasetView

        return UnifiedDatasetView(self.open(dataset_slug, artifact_name=artifact_name))

    def describe(self, dataset_slug: str) -> dict[str, Any]:
        dataset = self.registry.get(dataset_slug)
        artifact_reports = {
            artifact_name: self.audit_artifact(dataset.slug, artifact_name).to_dict()
            for artifact_name in dataset.artifacts
        }
        return {
            "slug": dataset.slug,
            "display_name": dataset.display_name,
            "group": dataset.group,
            "domain": dataset.domain,
            "modalities": dataset.modalities,
            "summary": dataset.summary,
            "notes": dataset.notes,
            "artifacts": artifact_reports,
        }

    def describe_json(self, dataset_slug: str) -> str:
        return json.dumps(self.describe(dataset_slug), indent=2, ensure_ascii=False)
