#!/usr/bin/env python3
from __future__ import annotations

import argparse
import http.client
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.data.registry import DatasetRegistry


NCBI_EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Fetch PubMed metadata and abstracts for BioASQ document URLs, build a local corpus artifact, "
            "and enrich the BioASQ QA artifact with retrieved_documents."
        )
    )
    parser.add_argument(
        "--index-path",
        default=str(ROOT / "data" / "raw" / "bioasq" / "qa" / "derived" / "document_index.jsonl"),
        help="Path to the derived BioASQ document index jsonl.",
    )
    parser.add_argument(
        "--qa-dir",
        default=str(ROOT / "data" / "raw" / "bioasq" / "qa"),
        help="Directory containing the normalized BioASQ QA artifact.",
    )
    parser.add_argument(
        "--corpus-dir",
        default=str(ROOT / "data" / "raw" / "bioasq" / "corpus"),
        help="Output directory for the fetched BioASQ corpus artifact.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of PMIDs to fetch per EFetch request.",
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=0.4,
        help="Delay between requests to avoid hammering NCBI.",
    )
    parser.add_argument(
        "--email",
        default=None,
        help="Optional contact email for NCBI requests.",
    )
    parser.add_argument(
        "--tool",
        default="mmrag2-bioasq-fetcher",
        help="Tool name passed to NCBI.",
    )
    parser.add_argument(
        "--cache-path",
        default=None,
        help=(
            "Optional jsonl cache for fetched PMID records. Defaults to "
            "<qa-dir>/derived/pubmed_fetch_cache.jsonl."
        ),
    )
    return parser


def _xml_text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    text = "".join(element.itertext()).strip()
    return text or None


def _article_year(article: ET.Element) -> str | None:
    candidates = [
        article.find(".//JournalIssue/PubDate/Year"),
        article.find(".//ArticleDate/Year"),
        article.find(".//PubDate/MedlineDate"),
    ]
    for element in candidates:
        value = _xml_text(element)
        if value:
            return value
    return None


def _article_id(article: ET.Element, id_type: str) -> str | None:
    for element in article.findall(".//ArticleIdList/ArticleId"):
        if element.attrib.get("IdType") == id_type:
            return _xml_text(element)
    return None


def parse_pubmed_xml(xml_bytes: bytes) -> dict[str, dict[str, Any]]:
    root = ET.fromstring(xml_bytes)
    records: dict[str, dict[str, Any]] = {}
    for article in root.findall(".//PubmedArticle"):
        pmid = _xml_text(article.find(".//PMID"))
        if not pmid:
            continue
        title = _xml_text(article.find(".//ArticleTitle"))
        abstract_parts: list[str] = []
        for abstract_text in article.findall(".//Abstract/AbstractText"):
            label = abstract_text.attrib.get("Label")
            text = _xml_text(abstract_text)
            if not text:
                continue
            abstract_parts.append(f"{label}: {text}" if label else text)

        records[pmid] = {
            "pmid": pmid,
            "title": title,
            "abstract": "\n\n".join(abstract_parts) if abstract_parts else None,
            "journal": _xml_text(article.find(".//Journal/Title")),
            "year": _article_year(article),
            "doi": _article_id(article, "doi"),
            "pmc_id": _article_id(article, "pmc"),
        }
    return records


def fetch_pubmed_batch(pmids: list[str], tool: str, email: str | None) -> dict[str, dict[str, Any]]:
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml",
        "tool": tool,
    }
    if email:
        params["email"] = email
    url = f"{NCBI_EFETCH_URL}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": "mmrag2-bioasq-fetcher/1.0"})
    last_error: Exception | None = None
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = response.read()
            parsed = parse_pubmed_xml(payload)
            for pmid in pmids:
                parsed.setdefault(pmid, {"pmid": pmid, "_fetch_missing": True})
            return parsed
        except (urllib.error.URLError, TimeoutError, ET.ParseError, http.client.IncompleteRead) as exc:
            last_error = exc
            time.sleep(1.5 * attempt)
    assert last_error is not None
    raise last_error


def batched(items: list[str], batch_size: int) -> list[list[str]]:
    return [items[index : index + batch_size] for index in range(0, len(items), batch_size)]


def read_document_index(index_path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with index_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def load_fetch_cache(cache_path: Path) -> dict[str, dict[str, Any]]:
    fetched_by_pmid: dict[str, dict[str, Any]] = {}
    if not cache_path.exists():
        return fetched_by_pmid
    with cache_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            pmid = record.get("pmid")
            if pmid:
                fetched_by_pmid[pmid] = record
    return fetched_by_pmid


def append_fetch_cache(cache_path: Path, records: dict[str, dict[str, Any]]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with cache_path.open("a", encoding="utf-8") as handle:
        for pmid in sorted(records):
            handle.write(json.dumps(records[pmid], ensure_ascii=False) + "\n")


def write_metadata(output_dir: Path, artifact_name: str) -> None:
    registry = DatasetRegistry()
    dataset = registry.get("bioasq")
    artifact = dataset.artifacts[artifact_name]
    metadata = {
        "dataset_slug": dataset.slug,
        "artifact_name": artifact.name,
        "dataset_display_name": dataset.display_name,
        "group": dataset.group,
        "domain": dataset.domain,
        "modalities": dataset.modalities,
        "artifact": asdict(artifact),
    }
    (output_dir / "_mmrag_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def build_corpus_records(index_records: list[dict[str, Any]], fetched_by_pmid: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    corpus_rows: list[dict[str, Any]] = []
    for row in index_records:
        pmid = row.get("pmid")
        fetched = fetched_by_pmid.get(pmid, {})
        title = fetched.get("title")
        abstract = fetched.get("abstract")
        text = "\n\n".join(part for part in [title, abstract] if part) or None
        corpus_rows.append(
            {
                "doc_id": row.get("document_url"),
                "document_url": row.get("document_url"),
                "pmid": pmid,
                "title": title,
                "abstract": abstract,
                "text": text,
                "journal": fetched.get("journal"),
                "year": fetched.get("year"),
                "doi": fetched.get("doi"),
                "pmc_id": fetched.get("pmc_id"),
                "question_count": row.get("question_count"),
                "snippet_count": row.get("snippet_count"),
                "snippet_texts": row.get("snippet_texts") or [],
                "fetch_status": "ok" if fetched and not fetched.get("_fetch_missing") else "missing",
            }
        )
    return corpus_rows


def enrich_qa_rows(qa_rows_by_split: dict[str, list[dict[str, Any]]], corpus_by_url: dict[str, dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    enriched: dict[str, list[dict[str, Any]]] = {}
    for split_name, rows in qa_rows_by_split.items():
        split_rows: list[dict[str, Any]] = []
        for row in rows:
            row = dict(row)
            retrieved_documents: list[dict[str, Any]] = []
            seen_urls: set[str] = set()
            for document_url in row.get("document_urls") or []:
                corpus = corpus_by_url.get(document_url)
                if not corpus:
                    continue
                retrieved_documents.append(
                    {
                        "text": corpus.get("text") or corpus.get("abstract"),
                        "title": corpus.get("title") or document_url,
                        "doc_id": document_url,
                        "metadata": {
                            "pmid": corpus.get("pmid"),
                            "journal": corpus.get("journal"),
                            "year": corpus.get("year"),
                            "doi": corpus.get("doi"),
                            "pmc_id": corpus.get("pmc_id"),
                            "question_count": corpus.get("question_count"),
                            "snippet_count": corpus.get("snippet_count"),
                        },
                    }
                )
                seen_urls.add(document_url)

            for snippet_doc in row.get("documents") or []:
                document_url = snippet_doc.get("doc_id") or snippet_doc.get("title")
                if document_url in seen_urls:
                    continue
                corpus = corpus_by_url.get(document_url, {})
                retrieved_documents.append(
                    {
                        "text": corpus.get("text") or corpus.get("abstract") or snippet_doc.get("text"),
                        "title": corpus.get("title") or snippet_doc.get("title"),
                        "doc_id": document_url,
                        "metadata": {
                            "pmid": corpus.get("pmid"),
                            "journal": corpus.get("journal"),
                            "year": corpus.get("year"),
                            "doi": corpus.get("doi"),
                            "pmc_id": corpus.get("pmc_id"),
                            "snippet_text": snippet_doc.get("text"),
                            "begin_section": snippet_doc.get("begin_section"),
                            "end_section": snippet_doc.get("end_section"),
                            "offset_in_begin_section": snippet_doc.get("offset_in_begin_section"),
                            "offset_in_end_section": snippet_doc.get("offset_in_end_section"),
                        },
                    }
                )
                seen_urls.add(document_url)

            row["retrieved_documents"] = retrieved_documents
            split_rows.append(row)
        enriched[split_name] = split_rows
    return enriched


def main() -> int:
    args = build_parser().parse_args()

    index_path = Path(args.index_path).resolve()
    qa_dir = Path(args.qa_dir).resolve()
    corpus_dir = Path(args.corpus_dir).resolve()
    cache_path = (
        Path(args.cache_path).resolve()
        if args.cache_path
        else (qa_dir / "derived" / "pubmed_fetch_cache.jsonl").resolve()
    )
    if not index_path.exists():
        raise SystemExit(f"Missing BioASQ document index: {index_path}")
    if not (qa_dir / "hf_saved").exists():
        raise SystemExit(f"Missing normalized BioASQ QA artifact: {qa_dir / 'hf_saved'}")

    index_records = read_document_index(index_path)
    pmids = [row["pmid"] for row in index_records if row.get("pmid")]
    fetched_by_pmid = load_fetch_cache(cache_path)
    pending_pmids = [pmid for pmid in pmids if pmid not in fetched_by_pmid]

    if fetched_by_pmid:
        print(
            f"Loaded fetch cache with {len(fetched_by_pmid)} PMID records from {cache_path}",
            flush=True,
        )
    if not pending_pmids:
        print("All PMID records already present in fetch cache; rebuilding outputs only.", flush=True)

    total_batches = (len(pending_pmids) + args.batch_size - 1) // args.batch_size if pending_pmids else 0
    for batch_num, batch in enumerate(batched(pending_pmids, args.batch_size), start=1):
        fetched_batch = fetch_pubmed_batch(batch, tool=args.tool, email=args.email)
        fetched_by_pmid.update(fetched_batch)
        append_fetch_cache(cache_path, fetched_batch)
        print(
            f"Fetched batch {batch_num}/{total_batches} ({len(batch)} PMIDs)",
            flush=True,
        )
        time.sleep(args.sleep_seconds)

    try:
        from datasets import Dataset, DatasetDict, load_from_disk
    except ImportError as exc:
        raise SystemExit("Missing dependency 'datasets' in the current environment.") from exc

    corpus_rows = build_corpus_records(index_records, fetched_by_pmid)
    corpus_dir.mkdir(parents=True, exist_ok=True)
    corpus_dataset = Dataset.from_list(corpus_rows)
    DatasetDict({"train": corpus_dataset}).save_to_disk(str(corpus_dir / "hf_saved"))
    write_metadata(corpus_dir, "corpus")

    qa_dataset = load_from_disk(str(qa_dir / "hf_saved"))
    qa_rows_by_split = {split_name: [dict(row) for row in split_data] for split_name, split_data in qa_dataset.items()}
    corpus_by_url = {row["document_url"]: row for row in corpus_rows}
    enriched_rows = enrich_qa_rows(qa_rows_by_split, corpus_by_url)
    DatasetDict({split_name: Dataset.from_list(rows) for split_name, rows in enriched_rows.items()}).save_to_disk(
        str(qa_dir / "hf_saved")
    )

    print(f"Saved BioASQ corpus artifact to {corpus_dir / 'hf_saved'}", flush=True)
    print(f"Enriched BioASQ QA artifact at {qa_dir / 'hf_saved'} with retrieved_documents", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
