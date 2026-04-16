#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import json
import os
import shutil
import ssl
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data import DatasetDownloadManager, DatasetRegistry, LocalDatasetCatalog


DEFAULT_DATASETS = [
    "finragbench_v",
    "scifact",
    "spiqa",
    "wikitablequestions",
]
SCIFACT_URL = "https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz"
WIKITABLEQUESTIONS_URL = (
    "https://github.com/ppasupat/WikiTableQuestions/releases/download/v1.0.2/"
    "WikiTableQuestions-1.0.2-compact.zip"
)
WIKITABLEQUESTIONS_CONFIG = "random-split-1"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Repair incomplete dataset downloads and materialize missing benchmark payloads."
    )
    parser.add_argument("datasets", nargs="*", help="Optional dataset slugs to repair")
    parser.add_argument(
        "--hf-endpoint",
        default="https://hf-mirror.com",
        help="Preferred Hugging Face endpoint for snapshot downloads",
    )
    parser.add_argument(
        "--output-json",
        default=str(ROOT / "outputs" / "dataset_checks" / "repair_warning_report.json"),
        help="Path for the repair summary JSON",
    )
    parser.add_argument(
        "--force-rebuild",
        action="store_true",
        help="Rebuild local hf_saved materializations even if they already exist",
    )
    parser.add_argument(
        "--snapshot-downloader",
        choices=["aria2", "hf"],
        default="aria2",
        help="Downloader to use for incomplete hf_snapshot artifacts",
    )
    parser.add_argument(
        "--qald-languages",
        default="en",
        help=(
            "Comma-separated language whitelist for qald_9_plus normalization. "
            "Use '*' to keep every language."
        ),
    )
    return parser


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def remove_stale_markers(root: Path) -> int:
    removed = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.name.endswith(".lock") or path.name.endswith(".incomplete"):
            path.unlink(missing_ok=True)
            removed += 1
    return removed


def has_payload(path: Path) -> bool:
    if path.is_file():
        if path.with_name(path.name + ".aria2").exists():
            return False
        return path.stat().st_size > 0
    if path.is_dir():
        return any(has_payload(child) for child in path.rglob("*") if child.is_file())
    return False


def download_file(url: str, destination: Path) -> Path:
    ensure_parent(destination)
    last_error: Exception | None = None
    for attempt in range(4):
        tmp_path = destination.with_suffix(destination.suffix + ".part")
        tmp_path.unlink(missing_ok=True)
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "mmrag2-repair/1.0"})
            context = None if attempt < 3 else ssl._create_unverified_context()
            with urllib.request.urlopen(request, context=context) as response, tmp_path.open("wb") as handle:
                shutil.copyfileobj(response, handle)
            tmp_path.replace(destination)
            return destination
        except Exception as exc:
            last_error = exc
            tmp_path.unlink(missing_ok=True)
            time.sleep(min(2**attempt, 5))
    assert last_error is not None
    raise last_error


def parse_language_whitelist(raw_value: str) -> set[str] | None:
    text = (raw_value or "").strip()
    if not text or text == "*":
        return None
    return {token.strip() for token in text.split(",") if token.strip()}


def ensure_clean_hf_saved_dir(hf_saved_dir: Path, force_rebuild: bool) -> None:
    if hf_saved_dir.exists() and not force_rebuild:
        raise RuntimeError(
            f"Target already exists: {hf_saved_dir}. Re-run with --force-rebuild to overwrite it."
        )
    if hf_saved_dir.exists():
        shutil.rmtree(hf_saved_dir)


def flatten_text_values(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, bool):
        return [str(value).lower()]
    if isinstance(value, (int, float)):
        return [str(value)]
    if isinstance(value, str):
        text = value.strip()
        if not text or text.lower() in {"nan", "[nan]", "none", "null"}:
            return []
        return [text]
    if isinstance(value, (list, tuple, set)):
        items: list[str] = []
        for item in value:
            items.extend(flatten_text_values(item))
        return items
    if isinstance(value, dict):
        items: list[str] = []
        for item in value.values():
            items.extend(flatten_text_values(item))
        return items
    return [str(value)]


def parse_serialized_answers(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        if not text or text.lower() in {"nan", "[nan]", "none", "null"}:
            return []
        try:
            parsed = ast.literal_eval(text)
        except Exception:
            return [text]
        return flatten_text_values(parsed)
    return flatten_text_values(value)


def infer_kg_source(sparql: str | None) -> str:
    text = (sparql or "").lower()
    has_dbpedia = "dbpedia.org" in text
    has_wikidata = "wikidata.org" in text or "wd:" in text or "wdt:" in text
    if has_dbpedia and has_wikidata:
        return "dbpedia+wikidata"
    if has_wikidata:
        return "wikidata"
    if has_dbpedia:
        return "dbpedia"
    return "unknown"


def dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def build_hf_resolve_url(
    repo_id: str,
    repo_file: str,
    repo_type: str,
    revision: str | None,
    hf_endpoint: str,
) -> str:
    from huggingface_hub import hf_hub_url

    return hf_hub_url(
        repo_id=repo_id,
        filename=repo_file,
        repo_type=repo_type,
        revision=revision or "main",
        endpoint=hf_endpoint or None,
    )


def run_aria2_batch(
    dataset_slug: str,
    artifact_name: str,
    downloads: list[tuple[str, str, Path]],
    max_concurrent: int,
) -> Path:
    aria2_bin = shutil.which("aria2c")
    if not aria2_bin:
        raise RuntimeError("aria2c is required for bulk snapshot repair but was not found in PATH")

    manifest_dir = ROOT / "outputs" / "dataset_checks" / "aria2"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / f"{dataset_slug}_{artifact_name}.txt"

    lines: list[str] = []
    for repo_file, url, local_path in downloads:
        ensure_parent(local_path)
        lines.append(url)
        lines.append(f"  dir={local_path.parent}")
        lines.append(f"  out={local_path.name}")
        lines.append("  continue=true")
        lines.append("  auto-file-renaming=false")
        lines.append("")

    manifest_path.write_text("\n".join(lines), encoding="utf-8")
    command = [
        aria2_bin,
        f"--input-file={manifest_path}",
        "--continue=true",
        "--auto-file-renaming=false",
        "--allow-overwrite=false",
        "--file-allocation=none",
        "--max-tries=20",
        "--retry-wait=5",
        "--timeout=60",
        "--summary-interval=30",
        "--console-log-level=notice",
        "--download-result=full",
        "--max-connection-per-server=16",
        "--split=16",
        "--min-split-size=32M",
        f"--max-concurrent-downloads={max_concurrent}",
    ]
    print(
        f"  aria2 queue {len(downloads)} missing files "
        f"(concurrency={max_concurrent}, manifest={manifest_path})",
        flush=True,
    )
    env = os.environ.copy()
    if env.get("HTTP_PROXY") and not env.get("http_proxy"):
        env["http_proxy"] = env["HTTP_PROXY"]
    if env.get("HTTPS_PROXY") and not env.get("https_proxy"):
        env["https_proxy"] = env["HTTPS_PROXY"]
    if env.get("HTTPS_PROXY") and not env.get("all_proxy"):
        env["all_proxy"] = env["HTTPS_PROXY"]
    subprocess.run(command, check=True, env=env)
    return manifest_path


def repair_snapshot_artifact(
    registry: DatasetRegistry,
    manager: DatasetDownloadManager,
    dataset_slug: str,
    artifact_name: str,
    hf_endpoint: str,
    snapshot_downloader: str = "aria2",
) -> dict[str, Any]:
    from huggingface_hub import HfApi, hf_hub_download

    dataset = registry.get(dataset_slug)
    artifact = dataset.artifacts[artifact_name]
    target_dir = manager.artifact_dir(dataset.slug, artifact.name)
    target_dir.mkdir(parents=True, exist_ok=True)

    removed_markers = remove_stale_markers(target_dir / ".cache")
    if hf_endpoint:
        os.environ["HF_ENDPOINT"] = hf_endpoint

    source = artifact.source
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    api = HfApi(endpoint=hf_endpoint or None, token=token)
    repo_files = api.list_repo_files(
        repo_id=source.repo_id,
        repo_type=source.repo_type,
        revision=source.revision,
    )

    wanted_files = []
    for repo_file in repo_files:
        if source.allow_patterns and not any(Path(repo_file).match(pattern) for pattern in source.allow_patterns):
            continue
        if source.ignore_patterns and any(Path(repo_file).match(pattern) for pattern in source.ignore_patterns):
            continue
        wanted_files.append(repo_file)

    downloaded_files: list[str] = []
    manifest_path: Path | None = None
    missing_entries: list[tuple[str, str, Path]] = []
    for repo_file in wanted_files:
        local_path = target_dir / repo_file
        if has_payload(local_path):
            continue
        if snapshot_downloader == "hf":
            print(f"  downloading {dataset.slug}:{artifact.name}:{repo_file}", flush=True)
            hf_hub_download(
                repo_id=source.repo_id,
                repo_type=source.repo_type,
                revision=source.revision,
                filename=repo_file,
                local_dir=str(target_dir),
                local_dir_use_symlinks=False,
                token=token,
                endpoint=hf_endpoint or None,
            )
            downloaded_files.append(repo_file)
            continue

        download_url = build_hf_resolve_url(
            repo_id=source.repo_id,
            repo_file=repo_file,
            repo_type=source.repo_type,
            revision=source.revision,
            hf_endpoint=hf_endpoint,
        )
        missing_entries.append((repo_file, download_url, local_path))

    if snapshot_downloader == "aria2" and missing_entries:
        max_concurrent = 1 if dataset.slug == "spiqa" else 3
        manifest_path = run_aria2_batch(dataset.slug, artifact.name, missing_entries, max_concurrent)
        failed_files = [repo_file for repo_file, _, local_path in missing_entries if not has_payload(local_path)]
        if failed_files:
            preview = ", ".join(failed_files[:10])
            suffix = "" if len(failed_files) <= 10 else f" ... (+{len(failed_files) - 10} more)"
            raise RuntimeError(f"aria2 download incomplete: {preview}{suffix}")
        downloaded_files.extend(repo_file for repo_file, _, _ in missing_entries)

    removed_markers += remove_stale_markers(target_dir / ".cache")

    manager._write_metadata(target_dir, dataset, artifact)

    return {
        "dataset": dataset.slug,
        "artifact": artifact.name,
        "removed_markers": removed_markers,
        "downloaded_files": downloaded_files,
        "remote_file_count": len(wanted_files),
        "target_dir": str(target_dir),
        "snapshot_downloader": snapshot_downloader,
        "aria2_manifest": str(manifest_path) if manifest_path else None,
    }


def verify_finragbench_v(target_dir: Path) -> list[str]:
    required_paths = [
        "citation_labels",
        "corpus",
        "queries",
        "qrels",
    ]
    missing = [path for path in required_paths if not has_payload(target_dir / path)]
    pdf_candidates = [target_dir / "pdf_for_QA", target_dir / "pdfs_for_QA"]
    if not any(has_payload(path) for path in pdf_candidates):
        missing.append("pdf_for_QA|pdfs_for_QA")
    return missing


def verify_spiqa(target_dir: Path) -> list[str]:
    required_paths = [
        "SPIQA_train_val_test-A_extracted_paragraphs.zip",
        "SPIQA_train_val_test-A_raw_tex.zip",
        "train_val/SPIQA_train.json",
        "train_val/SPIQA_val.json",
        "train_val/SPIQA_train_val_Images.zip",
        "test-A/SPIQA_testA.json",
        "test-A/SPIQA_testA_Images.zip",
        "test-A/SPIQA_testA_Images_224px.zip",
        "test-B/SPIQA_testB.json",
        "test-B/SPIQA_testB_Images.zip",
        "test-B/SPIQA_testB_Images_224px.zip",
        "test-C/SPIQA_testC.json",
        "test-C/SPIQA_testC_Images.zip",
        "test-C/SPIQA_testC_Images_224px.zip",
    ]
    missing = [path for path in required_paths if not has_payload(target_dir / path)]
    return missing


def build_scifact(
    registry: DatasetRegistry,
    manager: DatasetDownloadManager,
    force_rebuild: bool = False,
) -> list[dict[str, Any]]:
    from datasets import Dataset, DatasetDict, Features, Sequence, Value

    cache_archive = ROOT / "data" / ".cache" / "external" / "scifact" / "data.tar.gz"
    if force_rebuild or not cache_archive.exists():
        download_file(SCIFACT_URL, cache_archive)

    with TemporaryDirectory(dir=str(cache_archive.parent)) as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        with tarfile.open(cache_archive, "r:gz") as archive:
            archive.extractall(tmp_dir)

        data_dir = tmp_dir / "data"
        corpus_rows = []
        with (data_dir / "corpus.jsonl").open("r", encoding="utf-8") as handle:
            for line in handle:
                payload = json.loads(line)
                corpus_rows.append(
                    {
                        "doc_id": int(payload["doc_id"]),
                        "title": payload["title"],
                        "abstract": payload["abstract"],
                        "structured": payload["structured"],
                    }
                )

        claims_splits: dict[str, list[dict[str, Any]]] = {
            "train": [],
            "validation": [],
            "test": [],
        }
        claims_files = {
            "train": data_dir / "claims_train.jsonl",
            "validation": data_dir / "claims_dev.jsonl",
            "test": data_dir / "claims_test.jsonl",
        }
        for split_name, claims_file in claims_files.items():
            with claims_file.open("r", encoding="utf-8") as handle:
                for line in handle:
                    payload = json.loads(line)
                    if split_name == "test":
                        claims_splits[split_name].append(
                            {
                                "id": int(payload["id"]),
                                "claim": payload["claim"],
                                "evidence_doc_id": "",
                                "evidence_label": "",
                                "evidence_sentences": [],
                                "cited_doc_ids": payload.get("cited_doc_ids", []),
                            }
                        )
                        continue

                    evidences = payload.get("evidence") or {}
                    if not evidences:
                        claims_splits[split_name].append(
                            {
                                "id": int(payload["id"]),
                                "claim": payload["claim"],
                                "evidence_doc_id": "",
                                "evidence_label": "",
                                "evidence_sentences": [],
                                "cited_doc_ids": payload.get("cited_doc_ids", []),
                            }
                        )
                        continue

                    for doc_id, evidence_groups in evidences.items():
                        for evidence in evidence_groups:
                            claims_splits[split_name].append(
                                {
                                    "id": int(payload["id"]),
                                    "claim": payload["claim"],
                                    "evidence_doc_id": doc_id,
                                    "evidence_label": evidence["label"],
                                    "evidence_sentences": evidence["sentences"],
                                    "cited_doc_ids": payload.get("cited_doc_ids", []),
                                }
                            )

    corpus_features = Features(
        {
            "doc_id": Value("int32"),
            "title": Value("string"),
            "abstract": Sequence(Value("string")),
            "structured": Value("bool"),
        }
    )
    claims_features = Features(
        {
            "id": Value("int32"),
            "claim": Value("string"),
            "evidence_doc_id": Value("string"),
            "evidence_label": Value("string"),
            "evidence_sentences": Sequence(Value("int32")),
            "cited_doc_ids": Sequence(Value("int32")),
        }
    )

    outputs = []
    corpus_dir = manager.artifact_dir("scifact", "corpus")
    claims_dir = manager.artifact_dir("scifact", "claims")
    for path in (corpus_dir / "hf_saved", claims_dir / "hf_saved"):
        if path.exists() and force_rebuild:
            shutil.rmtree(path)

    corpus_ds = Dataset.from_list(corpus_rows, features=corpus_features)
    DatasetDict({"train": corpus_ds}).save_to_disk(str(corpus_dir / "hf_saved"))
    manager._write_metadata(corpus_dir, registry.get("scifact"), registry.get("scifact").artifacts["corpus"])
    outputs.append(
        {
            "dataset": "scifact",
            "artifact": "corpus",
            "rows": len(corpus_rows),
            "target_dir": str(corpus_dir),
        }
    )

    claims_dd = DatasetDict(
        {
            split: Dataset.from_list(rows, features=claims_features)
            for split, rows in claims_splits.items()
        }
    )
    claims_dd.save_to_disk(str(claims_dir / "hf_saved"))
    manager._write_metadata(claims_dir, registry.get("scifact"), registry.get("scifact").artifacts["claims"])
    outputs.append(
        {
            "dataset": "scifact",
            "artifact": "claims",
            "rows": {split: len(rows) for split, rows in claims_splits.items()},
            "target_dir": str(claims_dir),
        }
    )
    return outputs


def build_lc_quad_2(
    registry: DatasetRegistry,
    manager: DatasetDownloadManager,
    force_rebuild: bool = False,
) -> dict[str, Any]:
    from datasets import Dataset, DatasetDict, Features, Sequence, Value

    artifact_dir = manager.artifact_dir("lc_quad_2", "qa")
    zip_path = artifact_dir / "data.zip"
    if not zip_path.exists():
        raise RuntimeError(f"Missing raw LC-QuAD archive: {zip_path}")

    features = Features(
        {
            "id": Value("string"),
            "question": Value("string"),
            "question_variants": Sequence(Value("string")),
            "language": Value("string"),
            "answers": Sequence(Value("string")),
            "answer_available": Value("bool"),
            "answer_source": Value("string"),
            "sparql": Value("string"),
            "kg_source": Value("string"),
            "source_dataset": Value("string"),
            "uid": Value("int32"),
            "subgraph": Value("string"),
            "template": Value("string"),
            "template_id": Value("string"),
            "template_index": Value("int32"),
            "sparql_wikidata": Value("string"),
            "sparql_dbpedia18": Value("string"),
            "paraphrased_question": Value("string"),
            "NNQT_question": Value("string"),
        }
    )

    split_rows: dict[str, list[dict[str, Any]]] = {}
    with zipfile.ZipFile(zip_path) as archive:
        for split_name in ("train", "test"):
            with archive.open(f"data/{split_name}.json") as handle:
                payload = json.load(handle)
            rows: list[dict[str, Any]] = []
            for row in payload:
                question = str(row.get("question") or "").strip()
                paraphrased = str(row.get("paraphrased_question") or "").strip()
                nnqt_question = str(row.get("NNQT_question") or "").strip()
                sparql_wikidata = str(row.get("sparql_wikidata") or "").strip()
                sparql_dbpedia = str(row.get("sparql_dbpedia18") or "").strip()
                primary_sparql = sparql_wikidata or sparql_dbpedia
                variants = dedupe_preserve_order(
                    [value for value in [question, paraphrased, nnqt_question] if value]
                )
                answers = dedupe_preserve_order(parse_serialized_answers(row.get("answer")))
                rows.append(
                    {
                        "id": str(row.get("uid")),
                        "question": question,
                        "question_variants": variants,
                        "language": "en",
                        "answers": answers,
                        "answer_available": bool(answers),
                        "answer_source": "raw_answer_field" if answers else "missing",
                        "sparql": primary_sparql,
                        "kg_source": infer_kg_source(
                            "\n".join(part for part in [sparql_wikidata, sparql_dbpedia] if part)
                        ),
                        "source_dataset": "lc_quad_2",
                        "uid": int(row.get("uid") or -1),
                        "subgraph": str(row.get("subgraph") or "").strip(),
                        "template": str(row.get("template") or "").strip(),
                        "template_id": str(row.get("template_id") or "").strip(),
                        "template_index": int(row.get("template_index") or -1),
                        "sparql_wikidata": sparql_wikidata,
                        "sparql_dbpedia18": sparql_dbpedia,
                        "paraphrased_question": paraphrased,
                        "NNQT_question": nnqt_question,
                    }
                )
            split_rows[split_name] = rows

    hf_saved_dir = artifact_dir / "hf_saved"
    ensure_clean_hf_saved_dir(hf_saved_dir, force_rebuild=force_rebuild)
    DatasetDict(
        {
            split: Dataset.from_list(rows, features=features)
            for split, rows in split_rows.items()
        }
    ).save_to_disk(str(hf_saved_dir))
    manager._write_metadata(
        artifact_dir,
        registry.get("lc_quad_2"),
        registry.get("lc_quad_2").artifacts["qa"],
    )
    return {
        "dataset": "lc_quad_2",
        "artifact": "qa",
        "rows": {split: len(rows) for split, rows in split_rows.items()},
        "target_dir": str(artifact_dir),
        "note": "Normalized raw data.zip into a shared graph-QA hf_saved schema.",
    }


def build_qald_9_plus(
    registry: DatasetRegistry,
    manager: DatasetDownloadManager,
    *,
    force_rebuild: bool = False,
    language_whitelist: set[str] | None = None,
) -> dict[str, Any]:
    from datasets import Dataset, DatasetDict, Features, Sequence, Value, load_from_disk

    artifact_dir = manager.artifact_dir("qald_9_plus", "qa")
    source_dir = artifact_dir / "hf_saved"
    if not source_dir.exists():
        raise RuntimeError(f"Missing local qald_9_plus hf_saved source: {source_dir}")

    loaded = load_from_disk(str(source_dir))
    source = loaded["train"] if hasattr(loaded, "keys") else loaded

    features = Features(
        {
            "id": Value("string"),
            "question": Value("string"),
            "question_variants": Sequence(Value("string")),
            "language": Value("string"),
            "answers": Sequence(Value("string")),
            "answer_available": Value("bool"),
            "answer_source": Value("string"),
            "sparql": Value("string"),
            "kg_source": Value("string"),
            "source_dataset": Value("string"),
            "result_query": Value("string"),
            "result_boolean": Sequence(Value("bool")),
            "result_links": Sequence(Value("string")),
            "types": Sequence(Value("string")),
        }
    )

    rows: list[dict[str, Any]] = []
    source_languages: set[str] = set()
    for row in source:
        item = dict(row)
        language = str(item.get("language") or "").strip()
        if not language:
            continue
        source_languages.add(language)
        if language_whitelist is not None and language not in language_whitelist:
            continue

        question = str(item.get("question") or "").strip()
        sparql = str(item.get("query.sparql") or "").strip()
        link_answers = dedupe_preserve_order(flatten_text_values(item.get("link")))
        boolean_answers = [entry for entry in (item.get("boolean") or []) if isinstance(entry, bool)]
        result_query = str(item.get("result.query") or "").strip()
        parsed_result_answers = dedupe_preserve_order(parse_serialized_answers(result_query))

        answers: list[str] = []
        answer_source = "missing"
        if link_answers:
            answers = link_answers
            answer_source = "link"
        elif boolean_answers:
            answers = [str(value).lower() for value in boolean_answers]
            answer_source = "boolean"
        elif parsed_result_answers:
            answers = parsed_result_answers
            answer_source = "result.query"

        rows.append(
            {
                "id": str(item.get("id") or "").strip(),
                "question": question,
                "question_variants": [question] if question else [],
                "language": language,
                "answers": answers,
                "answer_available": bool(answers),
                "answer_source": answer_source,
                "sparql": sparql,
                "kg_source": infer_kg_source(sparql),
                "source_dataset": "qald_9_plus",
                "result_query": result_query,
                "result_boolean": boolean_answers,
                "result_links": link_answers,
                "types": dedupe_preserve_order(flatten_text_values(item.get("type"))),
            }
        )

    hf_saved_dir = artifact_dir / "hf_saved"
    backup_dir = artifact_dir / "hf_saved.pre_graph_normalization_backup"
    if force_rebuild and hf_saved_dir.exists() and not backup_dir.exists():
        shutil.copytree(hf_saved_dir, backup_dir)
    ensure_clean_hf_saved_dir(hf_saved_dir, force_rebuild=force_rebuild)

    DatasetDict({"train": Dataset.from_list(rows, features=features)}).save_to_disk(str(hf_saved_dir))
    manager._write_metadata(
        artifact_dir,
        registry.get("qald_9_plus"),
        registry.get("qald_9_plus").artifacts["qa"],
    )
    return {
        "dataset": "qald_9_plus",
        "artifact": "qa",
        "rows": {"train": len(rows)},
        "target_dir": str(artifact_dir),
        "languages_kept": sorted(language_whitelist) if language_whitelist is not None else "*",
        "languages_seen": sorted(source_languages),
        "backup_dir": str(backup_dir) if backup_dir.exists() else None,
        "note": "Rebuilt qald_9_plus into the shared graph-QA hf_saved schema.",
    }


def build_wikitablequestions(
    registry: DatasetRegistry,
    manager: DatasetDownloadManager,
    force_rebuild: bool = False,
) -> dict[str, Any]:
    from datasets import Dataset, DatasetDict, Features, Sequence, Value

    cache_archive = ROOT / "data" / ".cache" / "external" / "wikitablequestions" / "WikiTableQuestions-1.0.2-compact.zip"
    if force_rebuild or not cache_archive.exists():
        download_file(WIKITABLEQUESTIONS_URL, cache_archive)

    with TemporaryDirectory(dir=str(cache_archive.parent)) as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        with zipfile.ZipFile(cache_archive) as archive:
            archive.extractall(tmp_dir)

        root_dir = tmp_dir / "WikiTableQuestions"
        data_dir = root_dir / "data"
        train_file = data_dir / f"{WIKITABLEQUESTIONS_CONFIG}-train.tsv"
        dev_file = data_dir / f"{WIKITABLEQUESTIONS_CONFIG}-dev.tsv"
        test_file = data_dir / "pristine-unseen-tables.tsv"

        def read_table(table_name: str) -> dict[str, Any]:
            table_path = root_dir / table_name.replace(".csv", ".tsv")
            rows: list[list[str]] = []
            with table_path.open("r", encoding="utf-8") as handle:
                lines = handle.readlines()
            header = [item.replace("\n", " ").strip() for item in lines[0].strip("\n").split("\t")]
            for line in lines[1:]:
                rows.append([item.replace("\n", " ").strip() for item in line.strip("\n").split("\t")])
            return {"header": header, "rows": rows, "name": table_path.relative_to(root_dir).as_posix()}

        def read_split(tsv_path: Path) -> list[dict[str, Any]]:
            rows: list[dict[str, Any]] = []
            with tsv_path.open("r", encoding="utf-8") as handle:
                next(handle)
                for line in handle:
                    example_id, question, table_name, answer = line.strip("\n").split("\t")
                    rows.append(
                        {
                            "id": example_id,
                            "question": question,
                            "answers": answer.split("|"),
                            "table": read_table(table_name),
                        }
                    )
            return rows

        train_rows = read_split(train_file)
        validation_rows = read_split(dev_file)
        test_rows = read_split(test_file)

    features = Features(
        {
            "id": Value("string"),
            "question": Value("string"),
            "answers": Sequence(Value("string")),
            "table": {
                "header": Sequence(Value("string")),
                "rows": Sequence(Sequence(Value("string"))),
                "name": Value("string"),
            },
        }
    )

    artifact_dir = manager.artifact_dir("wikitablequestions", "qa")
    hf_saved_dir = artifact_dir / "hf_saved"
    if hf_saved_dir.exists() and force_rebuild:
        shutil.rmtree(hf_saved_dir)

    dataset_dict = DatasetDict(
        {
            "train": Dataset.from_list(train_rows, features=features),
            "validation": Dataset.from_list(validation_rows, features=features),
            "test": Dataset.from_list(test_rows, features=features),
        }
    )
    dataset_dict.save_to_disk(str(hf_saved_dir))
    manager._write_metadata(
        artifact_dir,
        registry.get("wikitablequestions"),
        registry.get("wikitablequestions").artifacts["qa"],
    )
    return {
        "dataset": "wikitablequestions",
        "artifact": "qa",
        "rows": {
            "train": len(train_rows),
            "validation": len(validation_rows),
            "test": len(test_rows),
        },
        "config_name": WIKITABLEQUESTIONS_CONFIG,
        "target_dir": str(artifact_dir),
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    registry = DatasetRegistry()
    manager = DatasetDownloadManager(registry=registry)
    catalog = LocalDatasetCatalog(registry=registry)
    qald_language_whitelist = parse_language_whitelist(args.qald_languages)

    datasets_to_repair = args.datasets or DEFAULT_DATASETS
    report: dict[str, Any] = {
        "datasets": datasets_to_repair,
        "results": [],
    }

    for dataset_slug in datasets_to_repair:
        try:
            if dataset_slug == "finragbench_v":
                print("[finragbench_v] repairing snapshot...", flush=True)
                result = repair_snapshot_artifact(
                    registry,
                    manager,
                    "finragbench_v",
                    "dataset_repo",
                    hf_endpoint=args.hf_endpoint,
                    snapshot_downloader=args.snapshot_downloader,
                )
                result["missing_after_repair"] = verify_finragbench_v(Path(result["target_dir"]))
                result["audit"] = catalog.audit_artifact("finragbench_v", "dataset_repo").to_dict()
                report["results"].append(result)
                print(
                    f"[finragbench_v] missing_after_repair={result['missing_after_repair']} "
                    f"completeness={result['audit']['completeness']}",
                    flush=True,
                )
                continue

            if dataset_slug == "spiqa":
                print("[spiqa] repairing snapshot...", flush=True)
                result = repair_snapshot_artifact(
                    registry,
                    manager,
                    "spiqa",
                    "dataset_repo",
                    hf_endpoint=args.hf_endpoint,
                    snapshot_downloader=args.snapshot_downloader,
                )
                result["missing_after_repair"] = verify_spiqa(Path(result["target_dir"]))
                result["audit"] = catalog.audit_artifact("spiqa", "dataset_repo").to_dict()
                report["results"].append(result)
                print(
                    f"[spiqa] missing_after_repair={result['missing_after_repair']} "
                    f"completeness={result['audit']['completeness']}",
                    flush=True,
                )
                continue

            if dataset_slug == "scifact":
                print("[scifact] rebuilding from official archive...", flush=True)
                for result in build_scifact(registry, manager, force_rebuild=args.force_rebuild):
                    result["audit"] = catalog.audit_artifact("scifact", result["artifact"]).to_dict()
                    report["results"].append(result)
                    print(
                        f"[scifact] {result['artifact']} completeness={result['audit']['completeness']}",
                        flush=True,
                    )
                continue

            if dataset_slug == "wikitablequestions":
                print("[wikitablequestions] rebuilding from official archive...", flush=True)
                result = build_wikitablequestions(registry, manager, force_rebuild=args.force_rebuild)
                result["audit"] = catalog.audit_artifact("wikitablequestions", "qa").to_dict()
                report["results"].append(result)
                print(
                    f"[wikitablequestions] config={result['config_name']} "
                    f"completeness={result['audit']['completeness']}",
                    flush=True,
                )
                continue

            if dataset_slug == "lc_quad_2":
                print("[lc_quad_2] normalizing graph QA archive...", flush=True)
                result = build_lc_quad_2(registry, manager, force_rebuild=args.force_rebuild)
                result["audit"] = catalog.audit_artifact("lc_quad_2", "qa").to_dict()
                report["results"].append(result)
                print(
                    f"[lc_quad_2] rows={result['rows']} "
                    f"completeness={result['audit']['completeness']}",
                    flush=True,
                )
                continue

            if dataset_slug == "qald_9_plus":
                print("[qald_9_plus] normalizing graph QA dataset...", flush=True)
                result = build_qald_9_plus(
                    registry,
                    manager,
                    force_rebuild=args.force_rebuild,
                    language_whitelist=qald_language_whitelist,
                )
                result["audit"] = catalog.audit_artifact("qald_9_plus", "qa").to_dict()
                report["results"].append(result)
                print(
                    f"[qald_9_plus] rows={result['rows']} "
                    f"languages_kept={result['languages_kept']} "
                    f"completeness={result['audit']['completeness']}",
                    flush=True,
                )
                continue

            raise RuntimeError(f"Unsupported repair target: {dataset_slug}")
        except Exception as exc:
            report["results"].append(
                {
                    "dataset": dataset_slug,
                    "status": "error",
                    "error": str(exc),
                }
            )
            print(f"[{dataset_slug}] error: {exc}", flush=True)

    output_path = Path(args.output_json)
    ensure_parent(output_path)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved repair report to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
