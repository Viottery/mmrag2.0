#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import requests


REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_ROOT = REPO_ROOT / "data" / "raw" / "pdf_mvqa"
VIEW_URL = "https://drive.google.com/file/d/{file_id}/view"
CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class PdfMvqaFile:
    artifact: str
    split: str
    file_id: str
    filename: str
    size_bytes: int

    @property
    def target_path(self) -> Path:
        return RAW_ROOT / self.artifact / self.split / self.filename

    @property
    def source_url(self) -> str:
        return VIEW_URL.format(file_id=self.file_id)


FILES = [
    PdfMvqaFile(
        artifact="structured_documents",
        split="train",
        file_id="1AtZaq3M_tCVoTgyp7xxSvXwO0-cs_HFM",
        filename="train_doc_info_github_0910.pkl",
        size_bytes=70648366,
    ),
    PdfMvqaFile(
        artifact="structured_documents",
        split="validation",
        file_id="1-IkjobifE3khiJxh53AzGCPWTtCHdKyH",
        filename="val_doc_info_github_0910.pkl",
        size_bytes=9478450,
    ),
    PdfMvqaFile(
        artifact="qa_pairs",
        split="train",
        file_id="1-BVyeBf0E_9H9JZVupEgIwoGm_B-8YBR",
        filename="mmvqa_qa_pairs_train_github.csv",
        size_bytes=742941022,
    ),
    PdfMvqaFile(
        artifact="qa_pairs",
        split="validation",
        file_id="1tluQaTENTwWxy6m2Ut9NAWIW7Yn70Q1_",
        filename="mmvqa_qa_pairs_val_github.csv",
        size_bytes=94195861,
    ),
]

DOWNLOAD_URL_RE = re.compile(r'"(https://drive\.usercontent\.google\.com/uc\?id\\u003d[^"]+)"')
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.IGNORECASE | re.DOTALL)
FORM_ACTION_RE = re.compile(r'<form[^>]+action="([^"]+)"', re.IGNORECASE)
HIDDEN_INPUT_RE = re.compile(
    r'<input[^>]+type="hidden"[^>]+name="([^"]+)"[^>]+value="([^"]*)"',
    re.IGNORECASE,
)


def _human_size(size_bytes: int) -> str:
    units = ["B", "KiB", "MiB", "GiB", "TiB"]
    value = float(size_bytes)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size_bytes} B"


def _decode_embedded_url(raw_url: str) -> str:
    return (
        raw_url.replace("\\u003d", "=")
        .replace("\\u0026", "&")
        .replace("\\/", "/")
    )


def _resolve_download_url(session: requests.Session, file: PdfMvqaFile) -> tuple[str, str]:
    response = session.get(file.source_url, timeout=30)
    response.raise_for_status()
    match = DOWNLOAD_URL_RE.search(response.text)
    if not match:
        raise RuntimeError(f"Could not extract direct download URL for {file.filename}.")
    title_match = TITLE_RE.search(response.text)
    title = html.unescape(title_match.group(1)) if title_match else file.filename
    for suffix in (" - Google Drive", " - Google 雲端硬碟"):
        if title.endswith(suffix):
            title = title[: -len(suffix)]
    return _decode_embedded_url(match.group(1)), title


def _follow_drive_confirmation(
    session: requests.Session,
    response: requests.Response,
    *,
    file: PdfMvqaFile,
) -> requests.Response:
    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type:
        return response

    body = response.text
    if "Virus scan warning" not in body and "download-form" not in body:
        return response

    action_match = FORM_ACTION_RE.search(body)
    hidden_inputs = dict(HIDDEN_INPUT_RE.findall(body))
    if not action_match or not hidden_inputs:
        raise RuntimeError(f"Could not resolve Google Drive confirmation form for {file.filename}")

    response.close()
    confirmed = session.get(
        action_match.group(1),
        params=hidden_inputs,
        stream=True,
        timeout=30,
    )
    confirmed.raise_for_status()
    return confirmed


def _download_file(
    session: requests.Session,
    file: PdfMvqaFile,
    *,
    force: bool = False,
) -> dict[str, str | int]:
    target_path = file.target_path
    target_path.parent.mkdir(parents=True, exist_ok=True)

    if target_path.exists() and not force and target_path.stat().st_size == file.size_bytes:
        return {
            "status": "skipped",
            "path": str(target_path),
            "size_bytes": file.size_bytes,
        }

    download_url, resolved_title = _resolve_download_url(session, file)
    if resolved_title != file.filename:
        print(
            f"[warn] resolved title mismatch for {file.filename}: page title is {resolved_title}",
            file=sys.stderr,
        )

    with session.get(download_url, stream=True, timeout=30) as initial_response:
        initial_response.raise_for_status()
        response = _follow_drive_confirmation(session, initial_response, file=file)
        content_type = response.headers.get("content-type", "")
        if "text/html" in content_type:
            preview = response.text[:400]
            response.close()
            raise RuntimeError(
                f"Unexpected HTML response while downloading {file.filename}: {preview!r}"
            )

        response.raise_for_status()
        tmp_path = target_path.with_suffix(target_path.suffix + ".part")
        written = 0
        try:
            with tmp_path.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    if not chunk:
                        continue
                    handle.write(chunk)
                    written += len(chunk)
                    if file.size_bytes:
                        progress = written / file.size_bytes
                        if written == len(chunk) or progress >= 1 or written % (128 * CHUNK_SIZE) == 0:
                            print(
                                f"[download] {file.filename}: {written}/{file.size_bytes} bytes "
                                f"({progress:.1%})"
                            )
            tmp_size = tmp_path.stat().st_size
            if tmp_size != file.size_bytes:
                raise RuntimeError(
                    f"Size mismatch for {file.filename}: expected {file.size_bytes}, got {tmp_size}"
                )
            tmp_path.replace(target_path)
        finally:
            response.close()

    return {
        "status": "downloaded",
        "path": str(target_path),
        "size_bytes": file.size_bytes,
    }


def _write_manifest(selected_files: list[PdfMvqaFile]) -> None:
    manifest_path = RAW_ROOT / "download_manifest.json"
    payload = {
        "dataset": "pdf_mvqa",
        "files": [
            {
                **asdict(file),
                "target_path": str(file.target_path),
                "source_url": file.source_url,
                "size_human": _human_size(file.size_bytes),
            }
            for file in selected_files
        ],
    }
    manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download the official PDF-MVQA public release files.")
    parser.add_argument(
        "--artifacts",
        nargs="+",
        choices=["qa_pairs", "structured_documents"],
        default=["qa_pairs", "structured_documents"],
        help="Subset of PDF-MVQA artifacts to download.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download files even if a same-size local copy already exists.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    selected_files = [file for file in FILES if file.artifact in set(args.artifacts)]
    _write_manifest(selected_files)

    total_size = sum(file.size_bytes for file in selected_files)
    print(f"[plan] downloading {len(selected_files)} PDF-MVQA file(s)")
    print(f"[plan] target_root={RAW_ROOT}")
    print(f"[plan] total_size={total_size} bytes ({_human_size(total_size)})")
    for file in selected_files:
        print(
            f"[plan] {file.artifact}/{file.split}/{file.filename} "
            f"<- {file.source_url} ({_human_size(file.size_bytes)})"
        )

    session = requests.Session()
    results = []
    for file in selected_files:
        results.append(_download_file(session, file, force=args.force))

    print("[done] results")
    for result in results:
        print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
