#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import requests

from mmrag.paper_eval.runner import (
    RuntimeOptions,
    enrich_rows_with_keep_payload,
    load_selected_records,
    normalize_text,
)

PROMPT_VERSION = "v2_with_gold_doc_and_evidence"
FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", flags=re.IGNORECASE | re.MULTILINE)
FENCED_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", flags=re.IGNORECASE | re.DOTALL)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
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


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def safe_model_tag(model: str) -> str:
    tag = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in model.strip())
    return tag or "unknown_model"


def stable_pick(rows: list[dict[str, Any]], cap: int) -> list[dict[str, Any]]:
    if cap <= 0 or len(rows) <= cap:
        return rows

    def key_of(row: dict[str, Any]) -> str:
        s = "||".join(
            [
                normalize_text(row.get("query_id", "")),
                normalize_text(row.get("retriever", "")),
                normalize_text(row.get("generator", "")),
                str(row.get("top_k_docs", "")),
                normalize_text(row.get("predicted_answer", "")),
            ]
        )
        return hashlib.sha256(s.encode("utf-8")).hexdigest()

    return sorted(rows, key=key_of)[:cap]


def _extract_first_json_object(text: str) -> str:
    s = text.strip()
    # 1) Prefer fenced json block if present anywhere.
    m = FENCED_JSON_BLOCK_RE.search(s)
    if m:
        return m.group(1).strip()
    # 2) Strip leading/trailing fence markers if whole response is fenced.
    if s.startswith("```"):
        s = FENCE_RE.sub("", s).strip()
    # 3) Fallback: extract first balanced bare JSON object from mixed text.
    start = s.find("{")
    if start < 0:
        return s
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(s)):
        ch = s[i]
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return s[start : i + 1]
    return s[start:]


def _json_light_repair(candidate: str) -> str:
    s = candidate.strip()
    # trailing commas: {"a":1,}
    s = re.sub(r",\s*([}\]])", r"\1", s)
    # common non-json booleans/null in some model outputs
    s = re.sub(r"\bTrue\b", "true", s)
    s = re.sub(r"\bFalse\b", "false", s)
    s = re.sub(r"\bNone\b", "null", s)
    return s


def parse_score(raw: str) -> tuple[float, float, str]:
    txt = normalize_text(raw)
    txt = _extract_first_json_object(txt)
    txt = _json_light_repair(txt)
    try:
        obj = json.loads(txt)
    except Exception:
        return 0.0, 0.0, f"parse_error:{txt[:160]}"
    score = obj.get("score", 0)
    evidence = obj.get("evidence_consistency", 0)
    reason = normalize_text(obj.get("reason", ""))
    try:
        s = float(score)
    except Exception:
        s = 0.0
    try:
        e = float(evidence)
    except Exception:
        e = 0.0
    s = min(1.0, max(0.0, s))
    e = min(1.0, max(0.0, e))
    return s, e, reason


def judge_once(
    judge_model: str,
    question: str,
    gold_answer: str,
    model_answer: str,
    gold_doc: str,
    timeout_sec: int,
    max_retries: int,
    retry_base_sec: float,
) -> tuple[float, float, str, str]:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a strict but fair QA evaluator. "
                "Judge answer correctness using BOTH reference answer and gold supporting document. "
                "Think briefly, then output JSON only. "
                "Keep reason concise (one sentence, <= 30 words). "
                "Output keys in this exact order: "
                "{\"reason\":\"...\", \"score\": <0|0.5|1>, \"evidence_consistency\": <0|0.5|1>}."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Question: {question}\n\n"
                f"Reference Answer: {gold_answer}\n\n"
                f"Gold Supporting Document:\n{gold_doc}\n\n"
                f"Model Answer: {model_answer}\n\n"
                "Rubric:\n"
                "- score=1 if model answer is semantically correct w.r.t. question + reference answer.\n"
                "- score=0.5 if partially correct / underspecified but not contradictory.\n"
                "- score=0 if incorrect / contradictory / irrelevant.\n"
                "- evidence_consistency=1 if answer is fully supported by gold document.\n"
                "- evidence_consistency=0.5 if partly supported or weakly grounded.\n"
                "- evidence_consistency=0 if unsupported / contradicted by gold document.\n"
                "Output format requirements:\n"
                "1) JSON only (no markdown, no code fence).\n"
                "2) Keys order: reason -> score -> evidence_consistency.\n"
                "3) reason must be one short sentence (<=30 words).\n"
                "4) Then give score and evidence_consistency."
            ),
        },
    ]
    last_exc: Exception | None = None
    for attempt in range(1, max(1, max_retries) + 1):
        try:
            api_key = os.getenv("OPENAI_API_KEY", "").strip()
            base_url = os.getenv("OPENAI_BASE_URL", "").strip().rstrip("/")
            if not api_key or not base_url:
                raise RuntimeError("Missing OPENAI_API_KEY / OPENAI_BASE_URL")
            url = f"{base_url}/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            # Intentionally omit max_tokens to avoid truncating JSON output.
            payload = {
                "model": judge_model,
                "messages": messages,
                "temperature": 0.0,
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout_sec)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            message = (choices[0].get("message") if choices else {}) or {}
            out = normalize_text(message.get("content", ""))
            s, e, r = parse_score(out)
            return s, e, r, normalize_text(out)
        except requests.RequestException as exc:
            last_exc = exc
            if attempt >= max_retries:
                break
            sleep_s = retry_base_sec * (2 ** (attempt - 1))
            print(f"[judge][retry] attempt={attempt}/{max_retries} sleep={sleep_s:.1f}s", flush=True)
            time.sleep(sleep_s)
        except Exception as exc:
            last_exc = exc
            if attempt >= max_retries:
                break
            sleep_s = retry_base_sec * (2 ** (attempt - 1))
            print(f"[judge][retry-other] attempt={attempt}/{max_retries} sleep={sleep_s:.1f}s", flush=True)
            time.sleep(sleep_s)
    return 0.0, 0.0, f"judge_error:{type(last_exc).__name__ if last_exc else 'unknown'}", ""


def build_gold_doc_map(selected_root: Path, seed: int, sample_per_source: int, max_sources: int) -> dict[str, str]:
    opts = RuntimeOptions(
        dry_run=False,
        sample_per_source=sample_per_source,
        max_sources=max_sources,
        random_seed=seed,
        test_ratio=0.2,
        dev_ratio=0.1,
        output_dir=Path("/tmp"),
    )
    rows = enrich_rows_with_keep_payload(load_selected_records(selected_root, opts))
    out: dict[str, str] = {}
    for r in rows:
        qid = f"{r.get('source_name','')}/{r.get('record_id','')}"
        text = normalize_text(f"{r.get('title','')} {r.get('document','')}")
        if text:
            out[qid] = text
    return out


def judge_item_id(prefix: str, judge_model: str, row: dict[str, Any]) -> str:
    blob = "||".join(
        [
            prefix,
            PROMPT_VERSION,
            judge_model,
            normalize_text(row.get("query_id", "")),
            normalize_text(row.get("retriever", "")),
            normalize_text(row.get("generator", "")),
            str(row.get("top_k_docs", "")),
            normalize_text(row.get("predicted_answer", "")),
        ]
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def summarize(rows: list[dict[str, Any]], group_keys: list[str]) -> list[dict[str, Any]]:
    if not rows:
        return []
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[tuple(r.get(k, "") for k in group_keys)].append(r)
    out = []
    for key, rs in sorted(groups.items()):
        rec = {k: v for k, v in zip(group_keys, key)}
        rec.update(
            {
                "count": len(rs),
                "llm_judge_score": round(sum(float(x.get("llm_judge_score", 0.0)) for x in rs) / len(rs), 6),
                "evidence_consistency": round(sum(float(x.get("evidence_consistency", 0.0)) for x in rs) / len(rs), 6),
            }
        )
        out.append(rec)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sample-per-source", type=int, default=80)
    ap.add_argument("--max-sources", type=int, default=6)
    ap.add_argument("--judge-model", required=True)
    ap.add_argument("--input-root", default="")
    ap.add_argument("--output-root", default="")
    ap.add_argument("--selected-root", default="outputs/query_context_independent_filtering_formal_complete_current")
    ap.add_argument("--targets", default="direct,oracle,rag", help="comma list: direct,oracle,rag")
    ap.add_argument("--rag-topk-docs", default="", help="optional filter, comma list like 3,5")
    ap.add_argument("--rag-retrievers", default="", help="optional retriever filter")
    ap.add_argument("--rag-generators", default="", help="optional generator filter")
    ap.add_argument("--cap-per-group", type=int, default=0, help="0 means full")
    ap.add_argument("--timeout-sec", type=int, default=120)
    ap.add_argument("--max-retries", type=int, default=6)
    ap.add_argument("--retry-base-sec", type=float, default=2.0)
    args = ap.parse_args()

    in_root = Path(args.input_root or f"outputs/paper_eval_v2_rag/seed_{args.seed}")
    out_root = Path(args.output_root or f"outputs/paper_eval_v2_rag_llm_judge_v2/seed_{args.seed}")
    out_root.mkdir(parents=True, exist_ok=True)
    model_tag = safe_model_tag(args.judge_model)
    targets = {x.strip().lower() for x in args.targets.split(",") if x.strip()}

    rag_topk_filter = {int(x.strip()) for x in args.rag_topk_docs.split(",") if x.strip()} if args.rag_topk_docs else set()
    rag_ret_filter = {x.strip() for x in args.rag_retrievers.split(",") if x.strip()} if args.rag_retrievers else set()
    rag_gen_filter = {x.strip() for x in args.rag_generators.split(",") if x.strip()} if args.rag_generators else set()

    print("[judge] building gold_doc map...", flush=True)
    gold_doc_map = build_gold_doc_map(Path(args.selected_root), args.seed, args.sample_per_source, args.max_sources)
    print(f"[judge] gold_doc_map size={len(gold_doc_map)}", flush=True)

    all_rows: list[dict[str, Any]] = []
    if "direct" in targets:
        all_rows.extend(read_jsonl(in_root / "shard4_baselines" / "results" / "direct_rows.jsonl"))
    if "oracle" in targets:
        all_rows.extend(read_jsonl(in_root / "shard4_baselines" / "results" / "oracle_doc_rows.jsonl"))
    if "rag" in targets:
        for p in sorted((in_root / "shard1" / "results").glob("rag_rows.jsonl")):
            all_rows.extend(read_jsonl(p))
        for p in sorted((in_root / "shard2" / "results").glob("rag_rows.jsonl")):
            all_rows.extend(read_jsonl(p))
        for p in sorted((in_root / "shard3" / "results").glob("rag_rows.jsonl")):
            all_rows.extend(read_jsonl(p))

    filtered: list[dict[str, Any]] = []
    for r in all_rows:
        mode = normalize_text(r.get("mode", ""))
        if mode == "rag_doc_topk":
            if rag_topk_filter and int(r.get("top_k_docs", 0)) not in rag_topk_filter:
                continue
            if rag_ret_filter and normalize_text(r.get("retriever", "")) not in rag_ret_filter:
                continue
            if rag_gen_filter and normalize_text(r.get("generator", "")) not in rag_gen_filter:
                continue
        filtered.append(r)

    if args.cap_per_group > 0:
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in filtered:
            mode = normalize_text(r.get("mode", ""))
            if mode == "rag_doc_topk":
                grp = f"rag::{r.get('retriever','')}::{r.get('generator','')}::k{r.get('top_k_docs',0)}"
            else:
                grp = f"{mode}::{r.get('generator','')}"
            grouped[grp].append(r)
        capped: list[dict[str, Any]] = []
        for gname, grows in sorted(grouped.items()):
            picked = stable_pick(grows, args.cap_per_group)
            print(f"[judge] group={gname} picked={len(picked)}/{len(grows)}", flush=True)
            capped.extend(picked)
        filtered = capped

    out_rows_path = out_root / f"llm_judge_rows__{model_tag}.jsonl"
    existing = {normalize_text(r.get("judge_item_id", "")): r for r in read_jsonl(out_rows_path)}
    judged = list(existing.values())
    new_count = 0

    total = len(filtered)
    for i, row in enumerate(filtered, start=1):
        jid = judge_item_id("RAG_V2", args.judge_model, row)
        if jid in existing:
            if i == 1 or i % 50 == 0 or i == total:
                print(f"[judge][progress] {i}/{total} (skip)", flush=True)
            continue
        qid = normalize_text(row.get("query_id", ""))
        q = normalize_text(row.get("query", ""))
        g = normalize_text(row.get("gold_answer", ""))
        p = normalize_text(row.get("predicted_answer", ""))
        gold_doc = normalize_text(gold_doc_map.get(qid, ""))[:6000]
        score, evidence, reason, raw_resp = judge_once(
            args.judge_model,
            q,
            g,
            p,
            gold_doc,
            timeout_sec=args.timeout_sec,
            max_retries=args.max_retries,
            retry_base_sec=args.retry_base_sec,
        )
        out = dict(row)
        out["judge_item_id"] = jid
        out["judge_model"] = args.judge_model
        out["judge_prompt_version"] = PROMPT_VERSION
        out["llm_judge_score"] = round(score, 6)
        out["evidence_consistency"] = round(evidence, 6)
        out["llm_judge_reason"] = reason
        out["judge_raw_response"] = raw_resp
        out["judge_parse_status"] = "ok" if not str(reason).startswith("parse_error:") else "parse_error"
        out["gold_doc_used_chars"] = len(gold_doc)
        append_jsonl(out_rows_path, out)
        judged.append(out)
        existing[jid] = out
        new_count += 1
        if i == 1 or i % 20 == 0 or i == total:
            print(f"[judge][progress] {i}/{total} new={new_count}", flush=True)

    summary = {
        "judge_model": args.judge_model,
        "prompt_version": PROMPT_VERSION,
        "seed": args.seed,
        "input_root": str(in_root),
        "output_root": str(out_root),
        "targets": sorted(targets),
        "total_candidates": total,
        "new_judged": new_count,
        "total_judged_rows": len(judged),
        "summary_by_mode_generator": summarize(judged, ["mode", "generator"]),
        "summary_by_rag": summarize([r for r in judged if normalize_text(r.get("mode", "")) == "rag_doc_topk"], ["retriever", "generator", "top_k_docs"]),
    }
    (out_root / f"llm_judge_summary__{model_tag}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output_rows": str(out_rows_path), "summary": str(out_root / f"llm_judge_summary__{model_tag}.json"), "new_judged": new_count}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
