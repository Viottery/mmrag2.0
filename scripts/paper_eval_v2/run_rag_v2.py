#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import random
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import requests
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer

from mmrag.cross_dataset.relevance import BM25Index
from mmrag.paper_eval.runner import (
    RuntimeOptions,
    call_openai_compatible_chat,
    dense_embed,
    dense_search,
    enrich_rows_with_keep_payload,
    exact_match,
    hybrid_rrf,
    load_selected_records,
    normalize_hit_pairs,
    normalize_text,
    rerank_bge,
    resolve_local_or_hf,
    token_f1,
)

WORD_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", flags=re.UNICODE)
PLACEHOLDER_PATTERNS = (
    "placeholder",
    "todo",
    "tbd",
    "lorem ipsum",
    "n/a",
    "null",
    "none",
)
CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
SKIP_PRED_SENTINEL = "__SKIP_UNSAFE_REQUEST__"


def read_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def tokens(s: str) -> list[str]:
    return [t.lower() for t in WORD_RE.findall(normalize_text(s))]


def sanitize_for_api(text: str) -> str:
    s = normalize_text(text)
    return CTRL_RE.sub(" ", s)


def is_real_document_text(text: str, min_tokens: int = 20) -> bool:
    t = normalize_text(text)
    if not t:
        return False
    low = t.lower()
    if any(p in low for p in PLACEHOLDER_PATTERNS):
        return False
    return len(tokens(t)) >= min_tokens


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    ts = tokens(text)
    if not ts:
        return []
    out = []
    step = max(1, chunk_size - overlap)
    for i in range(0, len(ts), step):
        ch = ts[i : i + chunk_size]
        if not ch:
            continue
        out.append(" ".join(ch))
        if i + chunk_size >= len(ts):
            break
    return out


def is_visual_source(source_name: str, keywords: list[str]) -> bool:
    s = normalize_text(source_name).lower()
    return any(k.lower() in s for k in keywords)


def iter_jsonl_rows(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def hydrate_rows_from_source_jsonl(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cache: dict[str, dict[str, dict[str, Any]]] = {}

    def load_index(path_str: str) -> dict[str, dict[str, Any]]:
        if path_str in cache:
            return cache[path_str]
        p = Path(path_str)
        idx: dict[str, dict[str, Any]] = {}
        if p.exists():
            for raw in iter_jsonl_rows(p):
                rid = str(raw.get("record_id") or "")
                if rid:
                    idx[rid] = raw
        cache[path_str] = idx
        return idx

    out: list[dict[str, Any]] = []
    for row in rows:
        merged = dict(row)
        if normalize_text(merged.get("answer")) and normalize_text(merged.get("document")):
            out.append(merged)
            continue
        source_jsonl = str(merged.get("source_jsonl") or "")
        record_id = str(merged.get("record_id") or "")
        if not source_jsonl or not record_id:
            out.append(merged)
            continue
        hit = load_index(source_jsonl).get(record_id, {})
        # second hop: keep_index row -> kept.jsonl path
        if hit and (not normalize_text(hit.get("answer")) or not normalize_text(hit.get("document"))):
            nested = str(hit.get("source_jsonl") or "")
            if nested:
                nested_hit = load_index(nested).get(record_id, {})
                if nested_hit:
                    hit = nested_hit
        for f in ("query", "answer", "title", "document", "dataset", "artifact"):
            if not normalize_text(merged.get(f)) and normalize_text(hit.get(f)):
                merged[f] = normalize_text(hit.get(f))
        out.append(merged)
    return out


def build_chunk_corpus(
    rows: list[dict[str, Any]],
    chunk_size_words: int,
    chunk_overlap_words: int,
) -> tuple[list[dict[str, Any]], dict[str, list[int]]]:
    chunks: list[dict[str, Any]] = []
    by_doc: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        doc_id = f"{row.get('source_name','')}/{row.get('record_id','')}"
        text = normalize_text(f"{row.get('title','')} {row.get('document','')}")
        chunk_list = chunk_text(text, chunk_size_words, chunk_overlap_words)
        if not chunk_list:
            continue
        for ci, ch in enumerate(chunk_list):
            idx = len(chunks)
            chunks.append(
                {
                    "chunk_id": f"{doc_id}::chunk{ci}",
                    "doc_id": doc_id,
                    "chunk_index": ci,
                    "text": ch,
                    "source_name": row.get("source_name", ""),
                    "record_id": row.get("record_id", ""),
                    "source_jsonl": row.get("source_jsonl", ""),
                }
            )
            by_doc[doc_id].append(idx)
    return chunks, by_doc


def parse_prompt(path: Path) -> tuple[str, str]:
    txt = path.read_text(encoding="utf-8")
    sys_key = "System prompt:"
    user_key = "User template:"
    if sys_key not in txt or user_key not in txt:
        raise RuntimeError(f"Invalid prompt file format: {path}")
    sys_part = txt.split(sys_key, 1)[1].split(user_key, 1)[0].strip()
    usr_part = txt.split(user_key, 1)[1].strip()
    return sys_part, usr_part


def generate_answer_forced(model: str, query: str, context: str, system_prompt: str, user_template: str) -> str:
    # config may use logical ids like "api_gen:GLM-4-FlashX"; API needs raw model id.
    model_id = model.split(":", 1)[1] if ":" in model else model
    q = sanitize_for_api(query)
    # 400 often comes from gateway validation/size; backoff with progressively shorter context.
    context_candidates = [
        sanitize_for_api(context)[:12000],
        sanitize_for_api(context)[:8000],
        sanitize_for_api(context)[:4000],
        sanitize_for_api(context)[:2000],
    ]
    last_exc: Exception | None = None
    for attempt, ctx in enumerate(context_candidates, start=1):
        user_content = user_template.replace("{query}", q).replace("{context}", ctx)
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_content}]
        try:
            return normalize_text(call_openai_compatible_chat(model_id, messages, temperature=0.0, max_tokens=96, timeout_sec=120))
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else -1
            body = (e.response.text[:240] if e.response is not None else str(e)).replace("\n", " ")
            low_body = body.lower()
            if code == 400 and ("敏感内容" in body or "unsafe" in low_body or "sensitive" in low_body):
                print(
                    f"[warn][api_skip_unsafe] model={model_id} q_chars={len(q)} ctx_chars={len(ctx)} body={body}",
                    flush=True,
                )
                return SKIP_PRED_SENTINEL
            print(
                f"[warn][api_http_error] model={model_id} code={code} attempt={attempt}/{len(context_candidates)} "
                f"q_chars={len(q)} ctx_chars={len(ctx)} body={body}",
                flush=True,
            )
            last_exc = e
            if code != 400:
                raise
            time.sleep(min(2.0 * attempt, 5.0))
            continue
        except requests.RequestException as e:
            last_exc = e
            print(
                f"[warn][api_request_error] model={model_id} attempt={attempt}/{len(context_candidates)} "
                f"q_chars={len(q)} ctx_chars={len(ctx)} err={type(e).__name__}",
                flush=True,
            )
            time.sleep(min(2.0 * attempt, 5.0))
            continue
    # Do not crash whole experiment on a handful of bad requests.
    print(f"[warn][api_fallback_empty_answer] model={model_id} err={type(last_exc).__name__ if last_exc else 'unknown'}", flush=True)
    return ""


def gold_hit(pred: str, gold: str) -> bool:
    p = normalize_text(pred).lower()
    g = normalize_text(gold).lower()
    if not g:
        return False
    if p == g:
        return True
    return g in p


def gold_hit_relaxed(pred: str, gold: str) -> bool:
    p = normalize_text(pred).lower()
    g = normalize_text(gold).lower()
    if not p or not g:
        return False
    if p == g:
        return True
    # bidirectional containment to reduce false negatives for concise but correct answers
    if g in p or p in g:
        return True
    pt = set(tokens(p))
    gt = set(tokens(g))
    if not pt or not gt:
        return False
    overlap = len(pt & gt) / max(1, len(gt))
    return overlap >= 0.6


def tfidf_search(query: str, vectorizer: TfidfVectorizer, matrix: Any, top_k: int) -> list[tuple[int, float]]:
    q_vec = vectorizer.transform([query])
    scores = (q_vec @ matrix.T).toarray()[0]
    order = np.argsort(scores)[::-1][:top_k]
    return [(int(idx), float(scores[idx])) for idx in order]


def hybrid_rrf(bm25_hits: list[tuple[int, float]], tfidf_hits: list[tuple[int, float]], top_k: int, rrf_k: int = 60) -> list[tuple[int, float]]:
    merged: dict[int, float] = defaultdict(float)
    for rank, (doc_idx, _) in enumerate(bm25_hits, start=1):
        merged[doc_idx] += 1.0 / (rrf_k + rank)
    for rank, (doc_idx, _) in enumerate(tfidf_hits, start=1):
        merged[doc_idx] += 1.0 / (rrf_k + rank)
    ordered = sorted(merged.items(), key=lambda item: item[1], reverse=True)[:top_k]
    return [(idx, float(score)) for idx, score in ordered]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="experiments/paper_eval_v2_rag/config.yaml")
    ap.add_argument("--output-dir", default="")
    ap.add_argument("--random-seed", type=int, default=None)
    ap.add_argument("--sample-per-source", type=int, default=None)
    ap.add_argument("--max-sources", type=int, default=None)
    ap.add_argument("--retrievers", default="", help="Comma-separated override")
    ap.add_argument("--generators", default="", help="Comma-separated override")
    ap.add_argument("--modes", default="direct,oracle,rag", help="Comma-separated: direct,oracle,rag")
    args = ap.parse_args()

    cfg = read_yaml(Path(args.config))
    runtime = cfg.get("runtime", {})
    settings = cfg.get("settings", {})

    out_dir = Path(args.output_dir or runtime.get("output_dir", "outputs/paper_eval_v2_rag"))
    seed = int(args.random_seed if args.random_seed is not None else runtime.get("random_seed", 42))
    sample_per_source = int(args.sample_per_source if args.sample_per_source is not None else runtime.get("sample_per_source", 80))
    max_sources = int(args.max_sources if args.max_sources is not None else runtime.get("max_sources", 6))

    opts = RuntimeOptions(
        dry_run=False,
        sample_per_source=sample_per_source,
        max_sources=10**9,
        random_seed=seed,
        test_ratio=0.2,
        dev_ratio=0.1,
        output_dir=out_dir,
    )

    rows = enrich_rows_with_keep_payload(load_selected_records(Path(cfg["input"]["selected_root"]), opts))
    rows = hydrate_rows_from_source_jsonl(rows)
    before = len(rows)

    if settings.get("exclude_visual_sources", True):
        kws = settings.get("visual_source_keywords", [])
        rows = [r for r in rows if not is_visual_source(str(r.get("source_name", "")), kws)]

    rows = [
        r
        for r in rows
        if normalize_text(r.get("query"))
        and normalize_text(r.get("answer"))
        and is_real_document_text(str(r.get("document", "")))
    ]
    # Apply source/sample limits after visual filtering, so max_sources doesn't accidentally select only visual sources.
    rng = random.Random(seed)
    by_src: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_src[str(r.get("source_name", ""))].append(r)
    chosen_sources = sorted([s for s in by_src.keys() if s])
    rng.shuffle(chosen_sources)
    if max_sources > 0:
        chosen_sources = chosen_sources[:max_sources]
    limited_rows: list[dict[str, Any]] = []
    for s in chosen_sources:
        bucket = by_src[s]
        rng.shuffle(bucket)
        limited_rows.extend(bucket[:sample_per_source])
    rows = limited_rows
    after = len(rows)

    # Query/doc ids
    for r in rows:
        r["query_id"] = f"{r.get('source_name','')}/{r.get('record_id','')}"

    chunk_size = int(settings.get("chunk_size_words", 120))
    overlap = int(settings.get("chunk_overlap_words", 30))
    top_k = int(settings.get("top_k_chunks", 30))
    top_k_doc_values = [int(x) for x in settings.get("top_k_docs_for_llm", [3, 5])]
    top_k_doc_values = sorted(set([k for k in top_k_doc_values if k > 0]))
    same_source_only = bool(settings.get("same_source_only", True))

    chunks, by_doc = build_chunk_corpus(rows, chunk_size, overlap)
    chunk_texts = [c["text"] for c in chunks]
    if not chunk_texts:
        raise RuntimeError(
            "No chunk texts were built after filtering/chunking. "
            "Please check source filtering keywords and input corpus."
        )

    write_jsonl(out_dir / "chunks" / "chunk_corpus.jsonl", chunks)
    write_json(
        out_dir / "chunks" / "chunk_stats.json",
        {
            "rows_before_filter": before,
            "rows_after_filter": after,
            "chunk_count": len(chunks),
            "chunk_size_words": chunk_size,
            "chunk_overlap_words": overlap,
            "top_k_chunks": top_k,
        },
    )

    prompt_path = Path(settings.get("prompt_path", "docs/prompts/RAG_V2_FORCE_ANSWER_PROMPT.md"))
    system_prompt, user_template = parse_prompt(prompt_path)

    retrievers = [x.strip() for x in (args.retrievers.split(",") if args.retrievers else settings.get("retrievers", ["bm25", "tfidf", "hybrid"])) if x.strip()]
    generators = [x.strip() for x in (args.generators.split(",") if args.generators else settings.get("generators", [])) if x.strip()]
    modes = {x.strip().lower() for x in args.modes.split(",") if x.strip()}
    # Preflight auth/model reachability check to fail fast with clear error.
    if generators:
        test_model = generators[0].split(":", 1)[1] if ":" in generators[0] else generators[0]
        try:
            call_openai_compatible_chat(
                test_model,
                [{"role": "user", "content": "ping"}],
                temperature=0.0,
                max_tokens=2,
                timeout_sec=30,
            )
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else "unknown"
            body = e.response.text[:300] if e.response is not None else str(e)
            raise RuntimeError(f"API preflight failed for model={test_model}, http={code}, body={body}") from e

    # Build retrieval indexes
    bm25 = BM25Index(chunk_texts)
    tfidf_vectorizer = TfidfVectorizer(
        max_features=50000,
        ngram_range=(1, 2),
        token_pattern=r"(?u)\b\w+\b",
    )
    tfidf_matrix = tfidf_vectorizer.fit_transform(chunk_texts)
    dense_cache: dict[str, np.ndarray] = {}

    doc_text_by_id = {}
    for r in rows:
        doc_id = r["query_id"]
        doc_text_by_id[doc_id] = normalize_text(f"{r.get('title','')} {r.get('document','')}")

    def retrieve(query: str, name: str, source_name: str) -> list[tuple[int, float]]:
        if name == "bm25":
            pairs = normalize_hit_pairs(bm25.search(query, top_k))
            # Fallback for empty lexical hits
            if not pairs:
                pairs = tfidf_search(query, tfidf_vectorizer, tfidf_matrix, top_k)
            if same_source_only:
                pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
            return pairs[:top_k]
        if name == "tfidf":
            pairs = tfidf_search(query, tfidf_vectorizer, tfidf_matrix, top_k)
            if same_source_only:
                pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
            return pairs[:top_k]
        if name == "dense_bge_base":
            model_name = resolve_local_or_hf("bge-base-en-v1.5", "BAAI/bge-base-en-v1.5")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, chunk_texts)
            pairs = dense_search(query, model_name, dense_cache[model_name], top_k)
            if same_source_only:
                pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
            return pairs[:top_k]
        if name == "dense_e5_base":
            model_name = resolve_local_or_hf("e5-base-v2", "intfloat/e5-base-v2")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, chunk_texts)
            pairs = dense_search(query, model_name, dense_cache[model_name], top_k)
            if same_source_only:
                pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
            return pairs[:top_k]
        if name == "dense_contriever":
            model_name = resolve_local_or_hf("contriever-msmarco", "facebook/contriever-msmarco")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, chunk_texts)
            pairs = dense_search(query, model_name, dense_cache[model_name], top_k)
            if same_source_only:
                pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
            return pairs[:top_k]
        if name == "hybrid_rrf_bge":
            model_name = resolve_local_or_hf("bge-base-en-v1.5", "BAAI/bge-base-en-v1.5")
            if model_name not in dense_cache:
                dense_cache[model_name] = dense_embed(model_name, chunk_texts)
            b = normalize_hit_pairs(bm25.search(query, top_k))
            d = dense_search(query, model_name, dense_cache[model_name], top_k)
            pairs = hybrid_rrf(b, d, top_k=top_k)
            if same_source_only:
                pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
            return pairs[:top_k]
        if name == "bm25_rerank_bge":
            first_pass = normalize_hit_pairs(bm25.search(query, max(top_k, 50)))
            cand = [idx for idx, _ in first_pass[:50]]
            pairs = rerank_bge(query, chunk_texts, cand, top_k=top_k)
            if same_source_only:
                pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
            return pairs[:top_k]
        pairs = normalize_hit_pairs(bm25.search(query, top_k))
        if not pairs:
            pairs = tfidf_search(query, tfidf_vectorizer, tfidf_matrix, top_k)
        if same_source_only:
            pairs = [(i, s) for i, s in pairs if 0 <= i < len(chunks) and chunks[i].get("source_name") == source_name]
        return pairs[:top_k]

    results_dir = out_dir / "results"
    direct_path = results_dir / "direct_rows.jsonl"
    oracle_path = results_dir / "oracle_doc_rows.jsonl"
    rag_path = results_dir / "rag_rows.jsonl"
    retrieval_path = results_dir / "retrieval_rows.jsonl"

    direct_rows: list[dict[str, Any]] = load_jsonl(direct_path)
    oracle_rows: list[dict[str, Any]] = load_jsonl(oracle_path)
    rag_rows: list[dict[str, Any]] = load_jsonl(rag_path)
    retrieval_rows: list[dict[str, Any]] = load_jsonl(retrieval_path)

    direct_done = {(r.get("generator", ""), r.get("query_id", "")) for r in direct_rows}
    oracle_done = {(r.get("generator", ""), r.get("query_id", "")) for r in oracle_rows}
    rag_done = {
        (
            r.get("retriever", ""),
            f"{r.get('generator','')}::k{int(r.get('top_k_docs', 0))}",
            r.get("query_id", ""),
        )
        for r in rag_rows
    }
    retrieval_done = {(r.get("retriever", ""), r.get("query_id", "")) for r in retrieval_rows}

    if "direct" in modes:
        for g in generators:
            print(f"[progress][direct] generator={g} total={len(rows)}")
            for i, row in enumerate(rows, start=1):
                if (g, row["query_id"]) in direct_done:
                    if i == 1 or i % 20 == 0 or i == len(rows):
                        print(f"[progress][direct:{g}] {i}/{len(rows)} (skip)")
                    continue
                pred = generate_answer_forced(g, row["query"], "", system_prompt, user_template)
                if pred == SKIP_PRED_SENTINEL:
                    print(f"[skip][direct] generator={g} query_id={row['query_id']}", flush=True)
                    continue
                em = exact_match(pred, row["answer"])
                f1 = token_f1(pred, row["answer"])
                gh = gold_hit(pred, row["answer"])
                ghr = gold_hit_relaxed(pred, row["answer"])
                rec = {
                    "mode": "direct",
                    "generator": g,
                    "query_id": row["query_id"],
                    "predicted_answer": pred,
                    "gold_answer": row["answer"],
                    "em": round(em, 6),
                    "f1": round(f1, 6),
                    "gold_hit": bool(gh),
                    "hallucination": not bool(gh),
                    "gold_hit_relaxed": bool(ghr),
                    "hallucination_relaxed": not bool(ghr),
                }
                direct_rows.append(rec)
                append_jsonl(direct_path, rec)
                direct_done.add((g, row["query_id"]))
                if i == 1 or i % 20 == 0 or i == len(rows):
                    print(f"[progress][direct:{g}] {i}/{len(rows)}")

    if "oracle" in modes:
        for g in generators:
            print(f"[progress][oracle] generator={g} total={len(rows)}")
            for i, row in enumerate(rows, start=1):
                if (g, row["query_id"]) in oracle_done:
                    if i == 1 or i % 20 == 0 or i == len(rows):
                        print(f"[progress][oracle:{g}] {i}/{len(rows)} (skip)")
                    continue
                context = normalize_text(f"{row.get('title','')} {row.get('document','')}")
                pred = generate_answer_forced(g, row["query"], context, system_prompt, user_template)
                if pred == SKIP_PRED_SENTINEL:
                    print(f"[skip][oracle] generator={g} query_id={row['query_id']}", flush=True)
                    continue
                em = exact_match(pred, row["answer"])
                f1 = token_f1(pred, row["answer"])
                gh = gold_hit(pred, row["answer"])
                ghr = gold_hit_relaxed(pred, row["answer"])
                rec = {
                    "mode": "oracle_doc",
                    "generator": g,
                    "query_id": row["query_id"],
                    "predicted_answer": pred,
                    "gold_answer": row["answer"],
                    "em": round(em, 6),
                    "f1": round(f1, 6),
                    "gold_hit": bool(gh),
                    "hallucination": not bool(gh),
                    "gold_hit_relaxed": bool(ghr),
                    "hallucination_relaxed": not bool(ghr),
                }
                oracle_rows.append(rec)
                append_jsonl(oracle_path, rec)
                oracle_done.add((g, row["query_id"]))
                if i == 1 or i % 20 == 0 or i == len(rows):
                    print(f"[progress][oracle:{g}] {i}/{len(rows)}")

    if "rag" in modes:
        for rname in retrievers:
            print(f"[progress][rag] retriever={rname} total={len(rows)}")
            for i, row in enumerate(rows, start=1):
                qid = row["query_id"]
                need_retrieval = (rname, qid) not in retrieval_done
                need_any_gen = any((rname, g, qid) not in rag_done for g in generators)
                if not need_retrieval and not need_any_gen:
                    if i == 1 or i % 20 == 0 or i == len(rows):
                        print(f"[progress][rag:{rname}] {i}/{len(rows)} (skip)")
                    continue
                hit_pairs = retrieve(row["query"], rname, str(row.get("source_name", "")))
                idxs = [i for i, _ in hit_pairs]
                top_chunks = [chunks[i] for i in idxs if 0 <= i < len(chunks)]
                doc_scores: dict[str, float] = defaultdict(float)
                for i, score in hit_pairs:
                    if 0 <= i < len(chunks):
                        did = chunks[i]["doc_id"]
                        doc_scores[did] = max(doc_scores.get(did, float("-inf")), float(score))
                ranked_doc_ids = [did for did, _ in sorted(doc_scores.items(), key=lambda kv: kv[1], reverse=True)]
                top_doc_ids = ranked_doc_ids
                gold_doc_id = qid
                hit_k = gold_doc_id in top_doc_ids
                if need_retrieval:
                    rrec = {
                        "retriever": rname,
                        "query_id": qid,
                        "gold_doc_id": gold_doc_id,
                        "gold_source_jsonl": row.get("source_jsonl", ""),
                        "top_doc_ids": top_doc_ids,
                        "top_chunk_ids": [c["chunk_id"] for c in top_chunks],
                        "top_chunk_sources": [c.get("source_jsonl", "") for c in top_chunks],
                        "hit@k_doc": bool(hit_k),
                    }
                    retrieval_rows.append(rrec)
                    append_jsonl(retrieval_path, rrec)
                    retrieval_done.add((rname, qid))
                for top_k_docs in top_k_doc_values:
                    picked_doc_ids = top_doc_ids[:top_k_docs]
                    context = "\n\n".join([doc_text_by_id.get(did, "") for did in picked_doc_ids if doc_text_by_id.get(did, "")])
                    for g in generators:
                        if (rname, f"{g}::k{top_k_docs}", qid) in rag_done:
                            continue
                        pred = generate_answer_forced(g, row["query"], context, system_prompt, user_template)
                        if pred == SKIP_PRED_SENTINEL:
                            print(
                                f"[skip][rag] retriever={rname} generator={g} top_k_docs={top_k_docs} query_id={qid}",
                                flush=True,
                            )
                            continue
                        em = exact_match(pred, row["answer"])
                        f1 = token_f1(pred, row["answer"])
                        gh = gold_hit(pred, row["answer"])
                        ghr = gold_hit_relaxed(pred, row["answer"])
                        grec = {
                            "mode": "rag_doc_topk",
                            "retriever": rname,
                            "generator": g,
                            "top_k_docs": int(top_k_docs),
                            "query_id": qid,
                            "gold_doc_id": gold_doc_id,
                            "top_doc_ids": top_doc_ids,
                            "context_doc_ids": picked_doc_ids,
                            "predicted_answer": pred,
                            "gold_answer": row["answer"],
                            "em": round(em, 6),
                            "f1": round(f1, 6),
                            "gold_hit": bool(gh),
                            "hallucination": not bool(gh),
                            "gold_hit_relaxed": bool(ghr),
                            "hallucination_relaxed": not bool(ghr),
                        }
                        rag_rows.append(grec)
                        append_jsonl(rag_path, grec)
                        rag_done.add((rname, f"{g}::k{top_k_docs}", qid))
                if i == 1 or i % 20 == 0 or i == len(rows):
                    print(f"[progress][rag:{rname}] {i}/{len(rows)}")

    def summarize_gen(rows_in: list[dict[str, Any]], group_keys: list[str]) -> list[dict[str, Any]]:
        gmap: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
        for r in rows_in:
            gmap[tuple(r.get(k, "") for k in group_keys)].append(r)
        out = []
        for key, rs in sorted(gmap.items()):
            rec = {k: v for k, v in zip(group_keys, key)}
            rec.update(
                {
                    "count": len(rs),
                    "exact_match": round(float(np.mean([x["em"] for x in rs])), 6),
                    "token_f1": round(float(np.mean([x["f1"] for x in rs])), 6),
                    "gold_hit_rate": round(float(np.mean([1.0 if x.get("gold_hit") else 0.0 for x in rs])), 6),
                    "hallucination_rate": round(float(np.mean([1.0 if x.get("hallucination") else 0.0 for x in rs])), 6),
                    "gold_hit_relaxed_rate": round(float(np.mean([1.0 if x.get("gold_hit_relaxed") else 0.0 for x in rs])), 6),
                    "hallucination_relaxed_rate": round(float(np.mean([1.0 if x.get("hallucination_relaxed") else 0.0 for x in rs])), 6),
                }
            )
            out.append(rec)
        return out

    retrieval_summary = []
    by_ret: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in retrieval_rows:
        by_ret[r["retriever"]].append(r)
    for ret, rs in sorted(by_ret.items()):
        retrieval_summary.append(
            {
                "retriever": ret,
                "count": len(rs),
                "hit@k_doc": round(float(np.mean([1.0 if x["hit@k_doc"] else 0.0 for x in rs])), 6),
            }
        )

    summary = {
        "experiment": "RAG_V2",
        "seed": seed,
        "rows_after_filter": len(rows),
        "excluded_visual": settings.get("exclude_visual_sources", True),
        "prompt_path": str(prompt_path),
        "modes": sorted(modes),
        "chunk": {
            "chunk_size_words": chunk_size,
            "chunk_overlap_words": overlap,
            "top_k_chunks": top_k,
            "top_k_docs_for_llm": top_k_doc_values,
            "chunk_count": len(chunks),
        },
        "direct_summary": summarize_gen(direct_rows, ["generator"]),
        "oracle_doc_summary": summarize_gen(oracle_rows, ["generator"]),
        "rag_summary": summarize_gen(rag_rows, ["retriever", "generator", "top_k_docs"]),
        "retrieval_summary": retrieval_summary,
    }
    write_json(out_dir / "results" / "summary.json", summary)

    print(json.dumps({"output_dir": str(out_dir), "rows_after_filter": len(rows), "chunk_count": len(chunks)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
