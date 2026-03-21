from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ArtifactSource:
    kind: str
    repo_id: str | None = None
    config_name: str | None = None
    split: str | None = None
    revision: str | None = None
    repo_type: str = "dataset"
    url: str | None = None
    allow_patterns: list[str] = field(default_factory=list)
    ignore_patterns: list[str] = field(default_factory=list)
    trust_remote_code: bool = False
    requires_hf_token: bool = False
    requires_acceptance: bool = False
    notes: str = ""

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ArtifactSource":
        return cls(
            kind=payload["kind"],
            repo_id=payload.get("repo_id"),
            config_name=payload.get("config_name"),
            split=payload.get("split"),
            revision=payload.get("revision"),
            repo_type=payload.get("repo_type", "dataset"),
            url=payload.get("url"),
            allow_patterns=list(payload.get("allow_patterns", [])),
            ignore_patterns=list(payload.get("ignore_patterns", [])),
            trust_remote_code=bool(payload.get("trust_remote_code", False)),
            requires_hf_token=bool(payload.get("requires_hf_token", False)),
            requires_acceptance=bool(payload.get("requires_acceptance", False)),
            notes=payload.get("notes", ""),
        )


@dataclass(frozen=True)
class ArtifactSpec:
    name: str
    description: str
    loader: str
    primary: bool
    source: ArtifactSource

    @classmethod
    def from_dict(cls, name: str, payload: dict[str, Any]) -> "ArtifactSpec":
        return cls(
            name=name,
            description=payload.get("description", ""),
            loader=payload.get("loader", "path"),
            primary=bool(payload.get("primary", False)),
            source=ArtifactSource.from_dict(payload["source"]),
        )


@dataclass(frozen=True)
class DatasetSpec:
    slug: str
    display_name: str
    group: str
    domain: str
    modalities: list[str]
    summary: str = ""
    notes: str = ""
    artifacts: dict[str, ArtifactSpec] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "DatasetSpec":
        artifacts = {
            name: ArtifactSpec.from_dict(name, artifact_payload)
            for name, artifact_payload in payload.get("artifacts", {}).items()
        }
        return cls(
            slug=payload["slug"],
            display_name=payload["display_name"],
            group=payload["group"],
            domain=payload["domain"],
            modalities=list(payload.get("modalities", [])),
            summary=payload.get("summary", ""),
            notes=payload.get("notes", ""),
            artifacts=artifacts,
        )

    def primary_artifact(self) -> ArtifactSpec:
        for artifact in self.artifacts.values():
            if artifact.primary:
                return artifact
        if not self.artifacts:
            raise KeyError(f"Dataset '{self.slug}' has no artifacts configured.")
        first_key = next(iter(self.artifacts))
        return self.artifacts[first_key]
