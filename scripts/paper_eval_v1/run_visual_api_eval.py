#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import requests
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from mmrag.cross_dataset.relevance import BM25Index
from mmrag.paper_eval.runner import (
    RuntimeOptions,
    build_retrieval_corpus,
    enrich_rows_with_keep_payload,
    exact_match,
    load_selected_records,
    normalize_hit_pairs,
    normalize_text,
    token_f1,
)

SPACE_RE = re.compile(r"\s+")
ROOT = Path(__file__).resolve().parents[2]


def log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    print(f"[{ts}] {msg}", flush=True)


def sleep_with_backoff(base: float, attempt: int, cap: float = 20.0) -> None:
    wait = min(cap, base * (2 ** max(0, attempt - 1)))
    time.sleep(wait)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def parse_image_roots(arg_value: str) -> list[Path]:
    raw = arg_value.strip() if arg_value else os.getenv("MMRAG_IMAGE_ROOTS", "").strip()
    if not raw:
        return []
    out: list[Path] = []
    for part in raw.split(":"):
        p = Path(part.strip())
        if p.exists() and p.is_dir():
            out.append(p)
    return out


def build_image_lookup(rows: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """Lookup (source_name,record_id) -> image filename token from source kept jsonl metadata."""
    by_source: dict[str, str] = {}
    for r in rows:
        src = str(r.get("source_name") or "")
        sj = str(r.get("source_jsonl") or "")
        if src and sj and src not in by_source:
            by_source[src] = sj

    out: dict[tuple[str, str], str] = {}
    for source_name, source_jsonl in by_source.items():
        p = Path(source_jsonl)
        if not p.exists():
            continue
        for raw in read_jsonl(p):
            rid = str(raw.get("record_id") or "")
            if not rid:
                continue
            meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
            image_token = ""
            for key in ("image", "image_file", "image_path", "figure", "img"):
                val = meta.get(key) if isinstance(meta, dict) else None
                if isinstance(val, str) and val.strip():
                    image_token = val.strip()
                    break
            if image_token:
                out[(source_name, rid)] = image_token
    return out


def index_image_files(roots: list[Path]) -> dict[str, str]:
    idx: dict[str, str] = {}
    for root in roots:
        log(f"indexing images under {root}")
        for p in root.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
                continue
            idx[p.name] = str(p)
    return idx


def attach_visual_fields(rows: list[dict[str, Any]], image_roots: list[Path]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    token_lookup = build_image_lookup(rows)
    file_index = index_image_files(image_roots) if image_roots else {}
    # Optional record-id mappings produced by materialize_visual_assets.py
    record_map: dict[str, str] = {}
    for mpath in [
        ROOT / "data" / "processed" / "visual_assets" / "docvqa_record_to_path.json",
        ROOT / "data" / "processed" / "visual_assets" / "chartqa_record_to_path.json",
    ]:
        if mpath.exists():
            try:
                payload = json.loads(mpath.read_text(encoding="utf-8"))
                for k, v in payload.items():
                    if isinstance(v, str) and v:
                        record_map[k] = v
            except Exception:
                pass

    out = []
    with_token = 0
    with_path = 0
    with_record_map = 0
    for r in rows:
        m = dict(r)
        key = (str(r.get("source_name") or ""), str(r.get("record_id") or ""))
        token = token_lookup.get(key, "")
        if token:
            with_token += 1
        img_path = file_index.get(Path(token).name, "") if token else ""
        if not img_path:
            rid = str(r.get("record_id") or "")
            mapped = record_map.get(rid, "")
            if mapped and Path(mapped).exists():
                img_path = mapped
                with_record_map += 1
        if img_path:
            with_path += 1
        m["image_token"] = token
        m["image_path"] = img_path
        out.append(m)
    return out, {
        "rows_total": len(rows),
        "rows_with_image_token": with_token,
        "rows_with_resolved_image_path": with_path,
        "rows_with_record_map_path": with_record_map,
        "image_roots": [str(x) for x in image_roots],
    }


def image_to_data_url(path: str) -> str:
    p = Path(path)
    suffix = p.suffix.lower().lstrip(".")
    mime = "jpeg" if suffix in {"jpg", "jpeg"} else suffix
    b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
    return f"data:image/{mime};base64,{b64}"


def call_chat_raw(
    model: str,
    messages: list[dict[str, Any]],
    max_tokens: int = 128,
    timeout_sec: int = 180,
    max_retries: int = 4,
    retry_base_sec: float = 2.0,
) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "").strip().rstrip("/")
    if not api_key or not base_url:
        raise RuntimeError("Missing OPENAI_API_KEY / OPENAI_BASE_URL")
    url = f"{base_url}/chat/completions"
    payload = {"model": model, "messages": messages, "temperature": 0.0, "max_tokens": max_tokens}
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    last_err = ""
    for attempt in range(1, max_retries + 1):
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=timeout_sec)
            if r.status_code == 400:
                return f"[api_error]HTTP400:{normalize_text(r.text)[:220]}"
            if r.status_code == 429 or 500 <= r.status_code < 600:
                last_err = f"HTTP{r.status_code}:{normalize_text(r.text)[:120]}"
                if attempt < max_retries:
                    log(f"[retry] model={model} status={r.status_code} attempt={attempt}/{max_retries}")
                    sleep_with_backoff(retry_base_sec, attempt)
                    continue
                return f"[api_error]{last_err}"
            r.raise_for_status()
            data = r.json()
            choices = data.get("choices") or []
            if not choices:
                return ""
            msg = choices[0].get("message") or {}
            return normalize_text(msg.get("content"))
        except requests.exceptions.Timeout:
            last_err = "Timeout"
            if attempt < max_retries:
                log(f"[retry] model={model} timeout attempt={attempt}/{max_retries}")
                sleep_with_backoff(retry_base_sec, attempt)
                continue
            return f"[api_error]{last_err}"
        except requests.exceptions.RequestException as exc:
            last_err = type(exc).__name__
            if attempt < max_retries:
                log(f"[retry] model={model} request_error={last_err} attempt={attempt}/{max_retries}")
                sleep_with_backoff(retry_base_sec, attempt)
                continue
            return f"[api_error]{last_err}"
        except Exception as exc:
            return f"[api_error]{type(exc).__name__}"
    return f"[api_error]{last_err or 'unknown'}"


def vlm_answer(
    model: str,
    query: str,
    context: str,
    image_path: str,
    timeout_sec: int,
    max_retries: int,
    retry_base_sec: float,
) -> str:
    content = [
        {"type": "text", "text": f"Question: {query}\nContext: {context}\nAnswer with a short direct answer. If insufficient, say uncertain."}
    ]
    if image_path:
        content.append({"type": "image_url", "image_url": {"url": image_to_data_url(image_path), "detail": "auto"}})
    messages = [
        {"role": "system", "content": "You are a multimodal QA assistant."},
        {"role": "user", "content": content},
    ]
    out = call_chat_raw(
        model,
        messages,
        max_tokens=96,
        timeout_sec=timeout_sec,
        max_retries=max_retries,
        retry_base_sec=retry_base_sec,
    )
    if out.startswith("[api_error]HTTP400:") and image_path:
        content[-1] = {"type": "image_url", "image_url": {"url": image_to_data_url(image_path), "detail": "low"}}
        out = call_chat_raw(
            model,
            messages,
            max_tokens=96,
            timeout_sec=timeout_sec,
            max_retries=2,
            retry_base_sec=retry_base_sec,
        )
    return out


def vlm_relevance_score(
    model: str,
    query: str,
    doc_text: str,
    image_path: str,
    timeout_sec: int,
    max_retries: int,
    retry_base_sec: float,
) -> float:
    content = [
        {"type": "text", "text": f"Query: {query}\nCandidate context: {doc_text[:1500]}\nReturn ONLY JSON: {{\"score\": number between 0 and 1}}."}
    ]
    if image_path:
        content.append({"type": "image_url", "image_url": {"url": image_to_data_url(image_path), "detail": "low"}})
    messages = [
        {"role": "system", "content": "Score relevance for QA retrieval. JSON only."},
        {"role": "user", "content": content},
    ]
    out = call_chat_raw(
        model,
        messages,
        max_tokens=48,
        timeout_sec=timeout_sec,
        max_retries=max_retries,
        retry_base_sec=retry_base_sec,
    )
    if out.startswith("[api_error]HTTP400:") and image_path:
        content[-1] = {"type": "image_url", "image_url": {"url": image_to_data_url(image_path), "detail": "low"}}
        out = call_chat_raw(
            model,
            messages,
            max_tokens=48,
            timeout_sec=timeout_sec,
            max_retries=2,
            retry_base_sec=retry_base_sec,
        )
    try:
        obj = json.loads(out)
        s = float(obj.get("score", 0.0))
        return max(0.0, min(1.0, s))
    except Exception:
        return 0.0


def run_visual_generation(
    rows: list[dict[str, Any]],
    models: list[str],
    output_dir: Path,
    timeout_sec: int,
    max_rows: int,
    max_retries: int,
    retry_base_sec: float,
) -> dict[str, Any]:
    eval_rows = [r for r in rows if r.get("query") and r.get("answer") and r.get("image_path")]
    if max_rows > 0:
        eval_rows = eval_rows[:max_rows]
    log(f"visual generation rows={len(eval_rows)}")
    out_rows = []
    sums = defaultdict(lambda: {"n": 0, "em": 0.0, "f1": 0.0})
    for m in models:
        total = max(1, len(eval_rows))
        for i, r in enumerate(eval_rows, 1):
            if i % max(1, total // 20) == 0 or i == 1 or i == total:
                log(f"[vgen][{m}] {i}/{total}")
            pred = vlm_answer(
                m,
                r["query"],
                normalize_text(f"{r.get('title','')} {r.get('document','')}"),
                r["image_path"],
                timeout_sec,
                max_retries,
                retry_base_sec,
            )
            gold = normalize_text(r.get("answer"))
            em = exact_match(pred, gold)
            f1 = token_f1(pred, gold)
            out_rows.append({
                "model": m,
                "record_id": r.get("record_id", ""),
                "source_name": r.get("source_name", ""),
                "query": r.get("query", ""),
                "gold_answer": gold,
                "predicted_answer": pred,
                "image_path": r.get("image_path", ""),
                "em": round(em, 6),
                "f1": round(f1, 6),
            })
            sums[m]["n"] += 1
            sums[m]["em"] += em
            sums[m]["f1"] += f1
    summary_rows = []
    for m in models:
        n = max(1, sums[m]["n"])
        summary_rows.append({"model": m, "row_count": sums[m]["n"], "exact_match": round(sums[m]["em"] / n, 6), "token_f1": round(sums[m]["f1"] / n, 6)})
    payload = {"experiment": "VGEN", "rows": out_rows, "models": summary_rows, "row_count": len(eval_rows)}
    write_json(output_dir / "visual_generator_summary.json", payload)
    write_jsonl(output_dir / "visual_generator_rows.jsonl", out_rows)
    return payload


def run_visual_retrieval(
    rows: list[dict[str, Any]],
    rerank_model: str,
    output_dir: Path,
    timeout_sec: int,
    top_k: int,
    top_m: int,
    max_queries: int,
    max_retries: int,
    retry_base_sec: float,
) -> dict[str, Any]:
    queries, docs = build_retrieval_corpus(rows)
    doc_by_id = {d["doc_id"]: d for d in docs}
    # attach image by record_id from rows
    img_by_doc = {}
    for r in rows:
        did = f"{r.get('source_name','')}/{r.get('record_id','')}"
        if r.get("image_path"):
            img_by_doc[did] = r.get("image_path")

    bm25 = BM25Index([d["text"] for d in docs])
    doc_ids = [d["doc_id"] for d in docs]

    if max_queries > 0:
        queries = queries[:max_queries]

    hit = 0
    out_rows = []
    total = max(1, len(queries))
    for i, q in enumerate(queries, 1):
        if i % max(1, total // 20) == 0 or i == 1 or i == total:
            log(f"[vret] {i}/{total}")
        bm = normalize_hit_pairs(bm25.search(q["query"], top_k))
        cands = [doc_ids[idx] for idx, _ in bm]
        cands = cands[:top_m]
        best_id = cands[0] if cands else ""
        best_score = -1.0
        for cid in cands:
            d = doc_by_id.get(cid, {"text": ""})
            s = vlm_relevance_score(
                rerank_model,
                q["query"],
                d.get("text", ""),
                img_by_doc.get(cid, ""),
                timeout_sec,
                max_retries,
                retry_base_sec,
            )
            if s > best_score:
                best_score = s
                best_id = cid
        ok = 1 if best_id == q["gold_doc_id"] else 0
        hit += ok
        out_rows.append({
            "query_id": q["query_id"],
            "gold_doc_id": q["gold_doc_id"],
            "pred_doc_id": best_id,
            "correct": bool(ok),
            "vlm_score": round(best_score, 6),
        })
    summary = {
        "experiment": "VRET",
        "rerank_model": rerank_model,
        "query_count": len(queries),
        "hit@1": round(hit / max(1, len(queries)), 6),
    }
    write_json(output_dir / "visual_retrieval_summary.json", summary)
    write_jsonl(output_dir / "visual_retrieval_rows.jsonl", out_rows)
    return {"summary": summary, "rows": out_rows}


def run_visual_retrieval_clip(
    rows: list[dict[str, Any]],
    output_dir: Path,
    clip_model_name: str,
    clip_batch_size: int,
    max_queries: int,
    clip_index_dir: str,
    report_top_k: int,
) -> dict[str, Any]:
    queries, docs = build_retrieval_corpus(rows)
    img_by_doc: dict[str, str] = {}
    for r in rows:
        did = f"{r.get('source_name','')}/{r.get('record_id','')}"
        ip = normalize_text(r.get("image_path", ""))
        if ip:
            img_by_doc[did] = ip

    docs = [d for d in docs if normalize_text(img_by_doc.get(d["doc_id"], ""))]
    doc_ids = [d["doc_id"] for d in docs]
    if max_queries > 0:
        queries = queries[:max_queries]

    if not docs or not queries:
        summary = {
            "experiment": "VRET_CLIP",
            "clip_model": clip_model_name,
            "query_count": 0,
            "doc_count": len(docs),
            "hit@1": 0.0,
            "warning": "insufficient_docs_or_queries",
        }
        write_json(output_dir / "visual_retrieval_summary.json", summary)
        write_jsonl(output_dir / "visual_retrieval_rows.jsonl", [])
        return {"summary": summary, "rows": []}

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = CLIPModel.from_pretrained(clip_model_name).to(device)
    processor = CLIPProcessor.from_pretrained(clip_model_name)
    model.eval()

    def as_embed_tensor(x: Any, fallback_key: str) -> torch.Tensor:
        # Compatibility across transformers versions / return types
        if isinstance(x, torch.Tensor):
            return x
        for key in (fallback_key, "pooler_output", "last_hidden_state"):
            if hasattr(x, key):
                v = getattr(x, key)
                if isinstance(v, torch.Tensor):
                    return v[:, 0, :] if key == "last_hidden_state" and v.ndim == 3 else v
        if isinstance(x, (tuple, list)) and x:
            v = x[0]
            if isinstance(v, torch.Tensor):
                return v[:, 0, :] if v.ndim == 3 else v
        raise TypeError(f"Unsupported embedding output type: {type(x)}")

    safe_model_tag = re.sub(r"[^a-zA-Z0-9._-]+", "_", clip_model_name)
    index_root = Path(clip_index_dir).expanduser() if clip_index_dir else (output_dir / "clip_index")
    index_root.mkdir(parents=True, exist_ok=True)
    emb_path = index_root / f"{safe_model_tag}.embeddings.npy"
    id_path = index_root / f"{safe_model_tag}.doc_ids.json"

    doc_embs: list[torch.Tensor] = []
    doc_emb_ids: list[str] = []
    loaded_from_cache = False
    if emb_path.exists() and id_path.exists():
        try:
            cached_ids = json.loads(id_path.read_text(encoding="utf-8"))
            cached_emb = np.load(emb_path)
            if isinstance(cached_ids, list) and cached_emb.ndim == 2 and len(cached_ids) == cached_emb.shape[0]:
                doc_emb_ids = [str(x) for x in cached_ids]
                doc_embs = [torch.from_numpy(cached_emb.astype(np.float32))]
                loaded_from_cache = True
                log(f"[vret-clip] loaded index cache docs={len(doc_emb_ids)} from {index_root}")
        except Exception:
            loaded_from_cache = False

    if not loaded_from_cache:
        # Precompute image embeddings for all docs with images
        with torch.no_grad():
            for s in range(0, len(doc_ids), max(1, clip_batch_size)):
                batch_ids = doc_ids[s : s + max(1, clip_batch_size)]
                imgs = []
                kept_ids = []
                for did in batch_ids:
                    p = img_by_doc.get(did, "")
                    if not p:
                        continue
                    try:
                        imgs.append(Image.open(p).convert("RGB"))
                        kept_ids.append(did)
                    except Exception:
                        continue
                if not imgs:
                    continue
                inp = processor(images=imgs, return_tensors="pt", padding=True)
                inp = {k: v.to(device) for k, v in inp.items()}
                feats = model.get_image_features(**inp)
                feats = as_embed_tensor(feats, "image_embeds")
                feats = feats / feats.norm(dim=-1, keepdim=True).clamp_min(1e-8)
                doc_embs.append(feats.detach().cpu())
                doc_emb_ids.extend(kept_ids)
        if doc_embs and doc_emb_ids:
            all_emb = torch.cat(doc_embs, dim=0).numpy().astype(np.float32)
            np.save(emb_path, all_emb)
            id_path.write_text(json.dumps(doc_emb_ids, ensure_ascii=False), encoding="utf-8")
            log(f"[vret-clip] saved index cache docs={len(doc_emb_ids)} to {index_root}")

    if not doc_embs:
        summary = {
            "experiment": "VRET_CLIP",
            "clip_model": clip_model_name,
            "query_count": 0,
            "doc_count": 0,
            "hit@1": 0.0,
            "warning": "no_valid_images",
        }
        write_json(output_dir / "visual_retrieval_summary.json", summary)
        write_jsonl(output_dir / "visual_retrieval_rows.jsonl", [])
        return {"summary": summary, "rows": []}

    doc_mat = torch.cat(doc_embs, dim=0)  # [N, D] on CPU
    hit1 = 0
    hitk = 0
    out_rows = []
    total = max(1, len(queries))
    k = max(1, report_top_k)
    with torch.no_grad():
        for i, q in enumerate(queries, 1):
            if i % max(1, total // 20) == 0 or i == 1 or i == total:
                log(f"[vret-clip] {i}/{total}")
            q_inp = processor(text=[q["query"]], return_tensors="pt", padding=True, truncation=True)
            q_inp = {k: v.to(device) for k, v in q_inp.items()}
            qf = model.get_text_features(**q_inp)
            qf = as_embed_tensor(qf, "text_embeds")
            qf = qf / qf.norm(dim=-1, keepdim=True).clamp_min(1e-8)
            qf = qf.detach().cpu()  # [1, D]
            sims = torch.matmul(doc_mat, qf.T).squeeze(-1)  # [N]
            if sims.numel():
                topk = torch.topk(sims, k=min(k, sims.numel()))
                top_indices = topk.indices.tolist()
                top_scores = topk.values.tolist()
                top_doc_ids = [doc_emb_ids[int(ix)] for ix in top_indices]
                best_id = top_doc_ids[0]
                best_score = float(top_scores[0])
            else:
                top_doc_ids = []
                best_id = ""
                best_score = -1.0
            ok1 = 1 if best_id == q["gold_doc_id"] else 0
            okk = 1 if q["gold_doc_id"] in top_doc_ids else 0
            hit1 += ok1
            hitk += okk
            out_rows.append(
                {
                    "query_id": q["query_id"],
                    "gold_doc_id": q["gold_doc_id"],
                    "pred_doc_id": best_id,
                    "correct": bool(ok1),
                    "in_top_k": bool(okk),
                    "top_k": int(k),
                    "top_doc_ids": top_doc_ids,
                    "clip_score": round(best_score, 6),
                }
            )

    summary = {
        "experiment": "VRET_CLIP",
        "clip_model": clip_model_name,
        "device": device,
        "query_count": len(queries),
        "doc_count": len(doc_emb_ids),
        "hit@1": round(hit1 / max(1, len(queries)), 6),
        f"hit@{k}": round(hitk / max(1, len(queries)), 6),
    }
    write_json(output_dir / "visual_retrieval_summary.json", summary)
    write_jsonl(output_dir / "visual_retrieval_rows.jsonl", out_rows)
    return {"summary": summary, "rows": out_rows}


def main() -> int:
    ap = argparse.ArgumentParser(description="Visual-model API experiments for generation and retrieval")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--selected-root", default="outputs/query_context_independent_filtering_formal_complete_current")
    ap.add_argument("--output-dir", default="outputs/paper_eval_v1_full/seed_42/VISUAL_API")
    ap.add_argument("--sample-per-source", type=int, default=100)
    ap.add_argument("--max-sources", type=int, default=0)
    ap.add_argument("--image-roots", default="", help="Colon-separated dirs containing image files; fallback env MMRAG_IMAGE_ROOTS")
    ap.add_argument("--vision-generators", default="GLM-4V-Flash,Qwen2.5-VL-72B-Instruct-P003,GLM-4V-Plus-0111")
    ap.add_argument("--vision-retriever-model", default="GLM-4V-Flash")
    ap.add_argument("--retrieval-mode", choices=["vlm_rerank", "clip"], default="vlm_rerank")
    ap.add_argument("--clip-model-name", default="openai/clip-vit-base-patch32")
    ap.add_argument("--clip-batch-size", type=int, default=16)
    ap.add_argument("--clip-index-dir", default="", help="Directory to cache CLIP doc embeddings/index for fast reuse.")
    ap.add_argument("--clip-report-top-k", type=int, default=5, help="Top-k for reporting hit@k in CLIP retrieval.")
    ap.add_argument("--timeout-sec", type=int, default=180)
    ap.add_argument("--top-k", type=int, default=8)
    ap.add_argument("--top-m", type=int, default=3)
    ap.add_argument("--max-vgen-rows", type=int, default=600)
    ap.add_argument("--max-vret-queries", type=int, default=300)
    ap.add_argument("--max-retries", type=int, default=4)
    ap.add_argument("--retry-base-sec", type=float, default=2.0)
    ap.add_argument("--skip-vgen", action="store_true", help="Skip visual generation stage.")
    ap.add_argument("--skip-vret", action="store_true", help="Skip visual retrieval stage.")
    ap.add_argument("--estimate-only", action="store_true")
    args = ap.parse_args()

    options = RuntimeOptions(
        dry_run=False,
        sample_per_source=args.sample_per_source,
        max_sources=args.max_sources,
        random_seed=args.seed,
        test_ratio=0.2,
        dev_ratio=0.1,
        output_dir=Path(args.output_dir),
    )

    selected = load_selected_records(Path(args.selected_root), options)
    rows_with_payload = enrich_rows_with_keep_payload(selected)
    rows, coverage = attach_visual_fields(rows_with_payload, parse_image_roots(args.image_roots))
    log(f"visual coverage: {coverage}")
    write_json(Path(args.output_dir) / "visual_coverage.json", coverage)

    if args.estimate_only:
        log("estimate-only mode; skip API calls")
        return 0

    gen_payload: dict[str, Any] = {"models": [], "row_count": 0}
    ret_payload: dict[str, Any] = {"summary": {}}

    if not args.skip_vgen:
        vmodels = [x.strip() for x in args.vision_generators.split(",") if x.strip()]
        gen_payload = run_visual_generation(
            rows,
            vmodels,
            Path(args.output_dir),
            args.timeout_sec,
            args.max_vgen_rows,
            args.max_retries,
            args.retry_base_sec,
        )
    else:
        log("skip-vgen enabled; generation stage skipped")

    if not args.skip_vret:
        if args.retrieval_mode == "clip":
            ret_payload = run_visual_retrieval_clip(
                rows,
                Path(args.output_dir),
                args.clip_model_name,
                args.clip_batch_size,
                args.max_vret_queries,
                args.clip_index_dir,
                args.clip_report_top_k,
            )
        else:
            ret_payload = run_visual_retrieval(
                rows,
                args.vision_retriever_model,
                Path(args.output_dir),
                args.timeout_sec,
                args.top_k,
                args.top_m,
                args.max_vret_queries,
                args.max_retries,
                args.retry_base_sec,
            )
    else:
        log("skip-vret enabled; retrieval stage skipped")

    summary_path = Path(args.output_dir) / "summary.json"
    existing_summary: dict[str, Any] = {}
    if summary_path.exists():
        try:
            existing_summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except Exception:
            existing_summary = {}
    merged_summary = {
        "coverage": coverage,
        "generation": existing_summary.get("generation", []),
        "retrieval": existing_summary.get("retrieval", {}),
    }
    if not args.skip_vgen:
        merged_summary["generation"] = gen_payload.get("models", [])
    if not args.skip_vret:
        merged_summary["retrieval"] = ret_payload.get("summary", {})
    write_json(summary_path, merged_summary)
    log(f"done. outputs at {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
