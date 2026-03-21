from __future__ import annotations

import json
import os
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .models import ArtifactSpec, DatasetSpec
from .registry import DatasetRegistry, repo_root


def _get_hf_token() -> str | None:
    for key in ("HF_TOKEN", "HUGGINGFACE_HUB_TOKEN"):
        value = os.environ.get(key)
        if value:
            return value
    return None


def _get_snapshot_max_workers(requires_auth: bool) -> int:
    for key in ("MMRAG_HF_MAX_WORKERS", "HF_SNAPSHOT_MAX_WORKERS"):
        value = os.environ.get(key)
        if not value:
            continue
        try:
            workers = int(value)
        except ValueError:
            continue
        if workers >= 1:
            return workers
    if requires_auth:
        return 1
    return 8


def _require_datasets():
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional dependency 'datasets'. Install project dependencies first."
        ) from exc
    return load_dataset


def _require_hf_hub():
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional dependency 'huggingface_hub'. Install project dependencies first."
        ) from exc
    return snapshot_download


@dataclass
class DownloadResult:
    dataset: str
    artifact: str
    status: str
    path: str
    message: str


class DatasetDownloadManager:
    def __init__(
        self,
        registry: DatasetRegistry | None = None,
        raw_root: str | Path | None = None,
    ) -> None:
        self.registry = registry or DatasetRegistry()
        self.raw_root = Path(raw_root) if raw_root else repo_root() / "data" / "raw"
        self.raw_root.mkdir(parents=True, exist_ok=True)

    def dataset_dir(self, dataset_slug: str) -> Path:
        return self.raw_root / dataset_slug

    def artifact_dir(self, dataset_slug: str, artifact_name: str) -> Path:
        return self.dataset_dir(dataset_slug) / artifact_name

    def download_dataset(
        self,
        dataset_slug: str,
        artifacts: list[str] | None = None,
        *,
        force: bool = False,
        allow_remote_code: bool = False,
        skip_gated: bool = False,
        skip_manual: bool = False,
    ) -> list[DownloadResult]:
        dataset = self.registry.get(dataset_slug)
        artifact_names = artifacts or list(dataset.artifacts)
        results: list[DownloadResult] = []
        for artifact_name in artifact_names:
            try:
                artifact = dataset.artifacts[artifact_name]
            except KeyError:
                results.append(
                    DownloadResult(
                        dataset=dataset.slug,
                        artifact=artifact_name,
                        status="error",
                        path=str(self.artifact_dir(dataset.slug, artifact_name)),
                        message=f"Unknown artifact '{artifact_name}'.",
                    )
                )
                continue
            results.append(
                self.download_artifact(
                    dataset,
                    artifact,
                    force=force,
                    allow_remote_code=allow_remote_code,
                    skip_gated=skip_gated,
                    skip_manual=skip_manual,
                )
            )
        return results

    def download_artifact(
        self,
        dataset: DatasetSpec,
        artifact: ArtifactSpec,
        *,
        force: bool = False,
        allow_remote_code: bool = False,
        skip_gated: bool = False,
        skip_manual: bool = False,
    ) -> DownloadResult:
        target_dir = self.artifact_dir(dataset.slug, artifact.name)
        if target_dir.exists() and force:
            shutil.rmtree(target_dir)
        if target_dir.exists() and not force:
            return DownloadResult(
                dataset=dataset.slug,
                artifact=artifact.name,
                status="skipped",
                path=str(target_dir),
                message="Already downloaded.",
            )

        target_dir.parent.mkdir(parents=True, exist_ok=True)
        source = artifact.source
        if skip_manual and source.kind == "manual":
            return DownloadResult(
                dataset=dataset.slug,
                artifact=artifact.name,
                status="skipped",
                path=str(target_dir),
                message="Skipped manual placeholder.",
            )

        if skip_gated and (source.requires_hf_token or source.requires_acceptance):
            return DownloadResult(
                dataset=dataset.slug,
                artifact=artifact.name,
                status="skipped",
                path=str(target_dir),
                message="Skipped gated artifact.",
            )

        try:
            if source.kind == "hf_dataset":
                if source.trust_remote_code and not allow_remote_code:
                    return DownloadResult(
                        dataset=dataset.slug,
                        artifact=artifact.name,
                        status="blocked",
                        path=str(target_dir),
                        message="Requires trust_remote_code. Re-run with --allow-remote-code.",
                    )
                mode = self._download_hf_dataset_or_snapshot(target_dir, artifact)
            elif source.kind == "hf_snapshot":
                self._download_hf_snapshot(target_dir, artifact)
                mode = "snapshot"
            elif source.kind == "git_repo":
                self._download_git_repo(target_dir, artifact)
                mode = "git_repo"
            elif source.kind == "url_archive":
                self._download_url_archive(target_dir, artifact)
                mode = "archive"
            elif source.kind == "manual":
                self._materialize_manual_stub(target_dir, dataset, artifact)
                mode = "manual"
            else:
                raise ValueError(f"Unsupported source kind: {source.kind}")

            self._write_metadata(target_dir, dataset, artifact)
            if source.kind == "manual":
                message = "Manual setup stub created."
            elif source.kind == "hf_dataset" and mode == "snapshot":
                message = "Downloaded via repo snapshot fallback."
            else:
                message = "Downloaded."
            return DownloadResult(
                dataset=dataset.slug,
                artifact=artifact.name,
                status="ok",
                path=str(target_dir),
                message=message,
            )
        except Exception as exc:
            return DownloadResult(
                dataset=dataset.slug,
                artifact=artifact.name,
                status="error",
                path=str(target_dir),
                message=str(exc),
            )

    def _download_hf_dataset(self, target_dir: Path, artifact: ArtifactSpec) -> None:
        load_dataset = _require_datasets()
        source = artifact.source
        kwargs = {
            "path": source.repo_id,
        }
        if source.config_name:
            kwargs["name"] = source.config_name
        if source.revision:
            kwargs["revision"] = source.revision
        if source.trust_remote_code:
            kwargs["trust_remote_code"] = True

        token = _get_hf_token()
        if source.requires_hf_token and not token:
            raise RuntimeError(
                f"{source.repo_id} requires a Hugging Face token. Set HF_TOKEN first."
            )
        if token:
            kwargs["token"] = token

        dataset = load_dataset(split=source.split, **kwargs) if source.split else load_dataset(**kwargs)
        target_dir.mkdir(parents=True, exist_ok=True)
        dataset.save_to_disk(str(target_dir / "hf_saved"))

    def _download_hf_dataset_or_snapshot(self, target_dir: Path, artifact: ArtifactSpec) -> str:
        try:
            self._download_hf_dataset(target_dir, artifact)
            return "hf_saved"
        except Exception as exc:
            message = str(exc)
            fallback_markers = (
                "Dataset scripts are no longer supported",
                "`trust_remote_code` is not supported anymore",
            )
            if not any(marker in message for marker in fallback_markers):
                raise
            self._download_hf_snapshot(target_dir, artifact)
            return "snapshot"

    def _download_hf_snapshot(self, target_dir: Path, artifact: ArtifactSpec) -> None:
        snapshot_download = _require_hf_hub()
        source = artifact.source
        token = _get_hf_token()
        if source.requires_hf_token and not token:
            raise RuntimeError(
                f"{source.repo_id} requires a Hugging Face token. Set HF_TOKEN first."
            )

        snapshot_download(
            repo_id=source.repo_id,
            repo_type=source.repo_type,
            revision=source.revision,
            local_dir=str(target_dir),
            local_dir_use_symlinks=False,
            allow_patterns=source.allow_patterns or None,
            ignore_patterns=source.ignore_patterns or None,
            token=token,
            max_workers=_get_snapshot_max_workers(
                requires_auth=bool(source.requires_hf_token or source.requires_acceptance)
            ),
        )

    def _download_git_repo(self, target_dir: Path, artifact: ArtifactSpec) -> None:
        source = artifact.source
        clone_cmd = ["git", "clone", "--depth", "1"]
        if source.revision:
            clone_cmd.extend(["--branch", source.revision])
        clone_cmd.extend([source.url, str(target_dir)])
        subprocess.run(clone_cmd, check=True)

    def _download_url_archive(self, target_dir: Path, artifact: ArtifactSpec) -> None:
        source = artifact.source
        target_dir.mkdir(parents=True, exist_ok=True)
        archive_path = target_dir / "downloaded_archive"
        urllib.request.urlretrieve(source.url, archive_path)

        if zipfile.is_zipfile(archive_path):
            with zipfile.ZipFile(archive_path) as handle:
                handle.extractall(target_dir)
            archive_path.unlink()
            return

        if tarfile.is_tarfile(archive_path):
            with tarfile.open(archive_path) as handle:
                handle.extractall(target_dir)
            archive_path.unlink()

    def _materialize_manual_stub(
        self,
        target_dir: Path,
        dataset: DatasetSpec,
        artifact: ArtifactSpec,
    ) -> None:
        target_dir.mkdir(parents=True, exist_ok=True)
        stub = {
            "dataset": dataset.display_name,
            "artifact": artifact.name,
            "summary": dataset.summary,
            "notes": dataset.notes,
            "artifact_description": artifact.description,
            "source_notes": artifact.source.notes,
        }
        (target_dir / "MANUAL_SETUP_REQUIRED.json").write_text(
            json.dumps(stub, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _write_metadata(self, target_dir: Path, dataset: DatasetSpec, artifact: ArtifactSpec) -> None:
        metadata = {
            "dataset_slug": dataset.slug,
            "artifact_name": artifact.name,
            "dataset_display_name": dataset.display_name,
            "group": dataset.group,
            "domain": dataset.domain,
            "modalities": dataset.modalities,
            "artifact": asdict(artifact),
        }
        (target_dir / "_mmrag_metadata.json").write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
