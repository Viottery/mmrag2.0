from __future__ import annotations

from pathlib import Path

import yaml

from .models import DatasetSpec


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


class DatasetRegistry:
    def __init__(self, config_path: str | Path | None = None) -> None:
        self.config_path = Path(config_path) if config_path else repo_root() / "configs" / "datasets.yaml"
        payload = yaml.safe_load(self.config_path.read_text(encoding="utf-8"))
        datasets = payload.get("datasets", [])
        self._datasets = {
            dataset_payload["slug"]: DatasetSpec.from_dict(dataset_payload)
            for dataset_payload in datasets
        }

    def list(self) -> list[DatasetSpec]:
        return sorted(self._datasets.values(), key=lambda item: item.slug)

    def get(self, slug: str) -> DatasetSpec:
        try:
            return self._datasets[slug]
        except KeyError as exc:
            known = ", ".join(sorted(self._datasets))
            raise KeyError(f"Unknown dataset '{slug}'. Known datasets: {known}") from exc

    def exists(self, slug: str) -> bool:
        return slug in self._datasets
