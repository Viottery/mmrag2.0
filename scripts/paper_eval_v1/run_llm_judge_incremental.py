#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
from typing import Any

import requests

from mmrag.paper_eval.runner import call_openai_compatible_chat, normalize_text, read_jsonl


PROMPT_VERSION = "v1_answer_accuracy_semantic"
DEFAULT_PROMPT_OVERHEAD_TOKENS = 110
DEFAULT_OUTPUT_TOKENS = 24


def safe_model_tag(model: str) -> str:
    tag = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in model.strip())
    return tag or "unknown_model"


def stable_pick(rows: list[dict[str, Any]], limit: int, key_fields: list[str]) -> list[dict[str, Any]]:
    if limit <= 0 or len(rows) <= limit:
        return rows

    def row_key(row: dict[str, Any]) -> str:
        s = "||".join(normalize_text(row.get(k, "")) for k in key_fields)
        h = hashlib.sha256(s.encode("utf-8")).hexdigest()
        return h

    ranked = sorted(rows, key=row_key)
    return ranked[:limit]


def estimate_tokens_for_text(text: str) -> int:
    # Heuristic-only estimate: robust for mixed zh/en payloads.
    # Use the larger of:
    # - word-based estimate (good for English)
    # - char-based estimate (good fallback for CJK / punctuation-heavy text)
    s = normalize_text(text)
    if not s:
        return 0
    words = max(1, len(s.split()))
    chars = len(s)
    by_words = int(words * 1.35)
    by_chars = int(chars / 4) + 1
    return max(by_words, by_chars)


def parse_judge_score(text: str) -> tuple[float, str]:
    raw = normalize_text(text)
    try:
        payload = json.loads(raw)
    except Exception:
        return 0.0, f"parse_error:{raw[:160]}"
    score = payload.get("score", 0)
    reason = normalize_text(payload.get("reason", ""))
    try:
        score_f = float(score)
    except Exception:
        score_f = 0.0
    if score_f < 0:
        score_f = 0.0
    if score_f > 1:
        score_f = 1.0
    return score_f, reason


def judge_once(
    model: str,
    question: str,
    gold: str,
    pred: str,
    timeout_sec: int,
    max_retries: int,
    retry_base_sec: float,
) -> tuple[float, str]:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a strict but fair QA evaluator. "
                "Score semantic answer correctness against reference answer. "
                "Ignore wording differences if meaning is equivalent. "
                "Return ONLY compact JSON: {\"score\": <0|0.5|1>, \"reason\": \"...\"}."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Question: {question}\n"
                f"Reference answer: {gold}\n"
                f"Model answer: {pred}\n\n"
                "Scoring rubric:\n"
                "- 1: semantically correct; key facts/numbers/entities match.\n"
                "- 0.5: partially correct or underspecified but not contradictory.\n"
                "- 0: incorrect, contradictory, or irrelevant.\n"
                "Output JSON only."
            ),
        },
    ]
    last_exc: Exception | None = None
    for attempt in range(1, max(1, max_retries) + 1):
        try:
            out = call_openai_compatible_chat(
                model=model,
                messages=messages,
                temperature=0.0,
                max_tokens=96,
                timeout_sec=timeout_sec,
            )
            return parse_judge_score(out)
        except requests.exceptions.Timeout as exc:
            last_exc = exc
            if attempt >= max_retries:
                break
            sleep_s = retry_base_sec * (2 ** (attempt - 1))
            print(f"[judge][retry][timeout] attempt={attempt}/{max_retries} sleep={sleep_s:.1f}s", flush=True)
            time.sleep(sleep_s)
        except requests.exceptions.RequestException as exc:
            last_exc = exc
            if attempt >= max_retries:
                break
            sleep_s = retry_base_sec * (2 ** (attempt - 1))
            print(f"[judge][retry][request] attempt={attempt}/{max_retries} sleep={sleep_s:.1f}s", flush=True)
            time.sleep(sleep_s)
        except Exception as exc:
            last_exc = exc
            if attempt >= max_retries:
                break
            sleep_s = retry_base_sec * (2 ** (attempt - 1))
            print(f"[judge][retry][other] attempt={attempt}/{max_retries} sleep={sleep_s:.1f}s", flush=True)
            time.sleep(sleep_s)
    return 0.0, f"judge_error:{type(last_exc).__name__ if last_exc else 'unknown'}"


def load_existing_rows(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    existing = {}
    for row in read_jsonl(path):
        key = normalize_text(row.get("judge_item_id", ""))
        if key:
            existing[key] = row
    return existing


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def estimate_cost(items: list[dict[str, Any]], input_price_per_m: float, output_price_per_m: float) -> dict[str, Any]:
    in_tokens = 0
    for row in items:
        q = normalize_text(row.get("query", ""))
        g = normalize_text(row.get("gold_answer", ""))
        p = normalize_text(row.get("predicted_answer", ""))
        payload = f"Question: {q}\nReference answer: {g}\nModel answer: {p}"
        in_tokens += DEFAULT_PROMPT_OVERHEAD_TOKENS + estimate_tokens_for_text(payload)
    out_tokens = len(items) * DEFAULT_OUTPUT_TOKENS
    input_cost = (in_tokens / 1_000_000.0) * input_price_per_m
    output_cost = (out_tokens / 1_000_000.0) * output_price_per_m
    total_cost = input_cost + output_cost
    return {
        "items": len(items),
        "estimated_input_tokens": in_tokens,
        "estimated_output_tokens": out_tokens,
        "input_price_per_m": input_price_per_m,
        "output_price_per_m": output_price_per_m,
        "estimated_input_cost": round(input_cost, 6),
        "estimated_output_cost": round(output_cost, 6),
        "estimated_total_cost": round(total_cost, 6),
    }


def item_id(prefix: str, group: str, row: dict[str, Any], judge_model: str) -> str:
    base = [
        prefix,
        PROMPT_VERSION,
        judge_model,
        group,
        normalize_text(row.get("query_id", row.get("record_id", ""))),
        normalize_text(row.get("query", "")),
        normalize_text(row.get("gold_answer", "")),
        normalize_text(row.get("predicted_answer", "")),
    ]
    blob = "||".join(base)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def run_e8(
    base_dir: Path,
    judge_model: str,
    per_group_cap: int,
    estimate_only: bool,
    input_price_per_m: float,
    output_price_per_m: float,
    timeout_sec: int,
    max_retries: int,
    retry_base_sec: float,
    flush_every: int,
) -> dict[str, Any]:
    exp_dir = base_dir / "E8_generator_benchmark"
    src = exp_dir / "generator_rows.jsonl"
    if not src.exists():
        return {"warning": f"missing:{src}"}
    rows = read_jsonl(src)
    by_group: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by_group.setdefault(normalize_text(r.get("generator", "unknown")), []).append(r)

    model_tag = safe_model_tag(judge_model)
    out_rows_path = exp_dir / f"llm_judge_rows__{model_tag}.jsonl"
    existing = load_existing_rows(out_rows_path)
    judged = list(existing.values())
    new_count = 0
    total_targets = 0
    to_judge_now: list[dict[str, Any]] = []

    for group, group_rows in sorted(by_group.items()):
        selected = stable_pick(group_rows, per_group_cap, ["record_id", "query", "gold_answer", "predicted_answer"])
        total_targets += len(selected)
        for idx, row in enumerate(selected, start=1):
            print(f"[judge][E8][{model_tag}][{group}] {idx}/{len(selected)}", flush=True)
            q = normalize_text(row.get("query", ""))
            gold = normalize_text(row.get("gold_answer", ""))
            pred = normalize_text(row.get("predicted_answer", ""))
            jid = item_id("E8", group, row, judge_model)
            if jid in existing:
                continue
            to_judge_now.append(row)
            if estimate_only:
                continue
            score, reason = judge_once(
                judge_model,
                q,
                gold,
                pred,
                timeout_sec=timeout_sec,
                max_retries=max_retries,
                retry_base_sec=retry_base_sec,
            )
            out = dict(row)
            out["judge_item_id"] = jid
            out["judge_model"] = judge_model
            out["judge_prompt_version"] = PROMPT_VERSION
            out["llm_judge_score"] = round(score, 6)
            out["llm_judge_reason"] = reason
            judged.append(out)
            existing[jid] = out
            new_count += 1
            if flush_every > 0 and (new_count % flush_every == 0):
                write_jsonl(out_rows_path, judged)
                print(f"[judge][E8][{model_tag}] checkpoint flushed ({new_count} new)", flush=True)

    estimate = estimate_cost(to_judge_now, input_price_per_m=input_price_per_m, output_price_per_m=output_price_per_m)

    if not estimate_only:
        write_jsonl(out_rows_path, judged)

    by_gen: dict[str, list[float]] = {}
    for row in judged:
        g = normalize_text(row.get("generator", "unknown"))
        by_gen.setdefault(g, []).append(float(row.get("llm_judge_score", 0.0)))
    summary_rows = []
    for g, scores in sorted(by_gen.items()):
        n = len(scores)
        mean = sum(scores) / max(1, n)
        summary_rows.append(
            {
                "generator": g,
                "judged_count": n,
                "llm_judge_mean_score": round(mean, 6),
                "llm_judge_pass_rate_0_5": round(sum(1 for s in scores if s >= 0.5) / max(1, n), 6),
            }
        )
    summary = {
        "experiment": "E8",
        "judge_model": judge_model,
        "judge_prompt_version": PROMPT_VERSION,
        "target_per_group_cap": per_group_cap,
        "target_items_total": total_targets,
        "pending_items_this_run": len(to_judge_now),
        "newly_judged_items": new_count,
        "estimate": estimate,
        "rows": summary_rows,
    }
    if not estimate_only:
        write_json(exp_dir / f"llm_judge_summary__{model_tag}.json", summary)
    return summary


def run_e9(
    base_dir: Path,
    judge_model: str,
    per_group_cap: int,
    estimate_only: bool,
    input_price_per_m: float,
    output_price_per_m: float,
    timeout_sec: int,
    max_retries: int,
    retry_base_sec: float,
    flush_every: int,
) -> dict[str, Any]:
    exp_dir = base_dir / "E9_rag_matrix"
    src = exp_dir / "rag_rows.jsonl"
    if not src.exists():
        return {"warning": f"missing:{src}"}
    rows = read_jsonl(src)
    by_group: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        group = f"{normalize_text(r.get('retriever',''))}+{normalize_text(r.get('generator',''))}"
        by_group.setdefault(group, []).append(r)

    model_tag = safe_model_tag(judge_model)
    out_rows_path = exp_dir / f"llm_judge_rows__{model_tag}.jsonl"
    existing = load_existing_rows(out_rows_path)
    judged = list(existing.values())
    new_count = 0
    total_targets = 0
    to_judge_now: list[dict[str, Any]] = []

    for group, group_rows in sorted(by_group.items()):
        selected = stable_pick(group_rows, per_group_cap, ["query_id", "gold_answer", "predicted_answer"])
        total_targets += len(selected)
        for idx, row in enumerate(selected, start=1):
            print(f"[judge][E9][{model_tag}][{group}] {idx}/{len(selected)}", flush=True)
            q = normalize_text(row.get("query", ""))
            gold = normalize_text(row.get("gold_answer", ""))
            pred = normalize_text(row.get("predicted_answer", ""))
            jid = item_id("E9", group, row, judge_model)
            if jid in existing:
                continue
            to_judge_now.append(row)
            if estimate_only:
                continue
            score, reason = judge_once(
                judge_model,
                q,
                gold,
                pred,
                timeout_sec=timeout_sec,
                max_retries=max_retries,
                retry_base_sec=retry_base_sec,
            )
            out = dict(row)
            out["judge_item_id"] = jid
            out["judge_model"] = judge_model
            out["judge_prompt_version"] = PROMPT_VERSION
            out["llm_judge_score"] = round(score, 6)
            out["llm_judge_reason"] = reason
            judged.append(out)
            existing[jid] = out
            new_count += 1
            if flush_every > 0 and (new_count % flush_every == 0):
                write_jsonl(out_rows_path, judged)
                print(f"[judge][E9][{model_tag}] checkpoint flushed ({new_count} new)", flush=True)

    estimate = estimate_cost(to_judge_now, input_price_per_m=input_price_per_m, output_price_per_m=output_price_per_m)

    if not estimate_only:
        write_jsonl(out_rows_path, judged)

    by_pair: dict[str, list[float]] = {}
    for row in judged:
        pair = f"{normalize_text(row.get('retriever',''))}+{normalize_text(row.get('generator',''))}"
        by_pair.setdefault(pair, []).append(float(row.get("llm_judge_score", 0.0)))
    summary_rows = []
    for pair, scores in sorted(by_pair.items()):
        n = len(scores)
        mean = sum(scores) / max(1, n)
        retriever, generator = pair.split("+", 1) if "+" in pair else (pair, "")
        summary_rows.append(
            {
                "retriever": retriever,
                "generator": generator,
                "judged_count": n,
                "llm_judge_mean_score": round(mean, 6),
                "llm_judge_pass_rate_0_5": round(sum(1 for s in scores if s >= 0.5) / max(1, n), 6),
            }
        )
    summary = {
        "experiment": "E9",
        "judge_model": judge_model,
        "judge_prompt_version": PROMPT_VERSION,
        "target_per_group_cap": per_group_cap,
        "target_items_total": total_targets,
        "pending_items_this_run": len(to_judge_now),
        "newly_judged_items": new_count,
        "estimate": estimate,
        "rows": summary_rows,
    }
    if not estimate_only:
        write_json(exp_dir / f"llm_judge_summary__{model_tag}.json", summary)
    return summary


def run_e10(
    base_dir: Path,
    judge_model: str,
    cap: int,
    estimate_only: bool,
    input_price_per_m: float,
    output_price_per_m: float,
    timeout_sec: int,
    max_retries: int,
    retry_base_sec: float,
    flush_every: int,
) -> dict[str, Any]:
    exp_dir = base_dir / "E10_adaptive_rag"
    src = exp_dir / "adaptive_rows.jsonl"
    if not src.exists():
        return {"warning": f"missing:{src}"}
    rows = read_jsonl(src)
    selected = stable_pick(rows, cap, ["query_id", "gold_answer", "predicted_answer"])

    model_tag = safe_model_tag(judge_model)
    out_rows_path = exp_dir / f"llm_judge_rows__{model_tag}.jsonl"
    existing = load_existing_rows(out_rows_path)
    judged = list(existing.values())
    to_judge_now: list[dict[str, Any]] = []
    new_count = 0

    for idx, row in enumerate(selected, start=1):
        print(f"[judge][E10][{model_tag}][adaptive] {idx}/{len(selected)}", flush=True)
        q = normalize_text(row.get("query", ""))
        gold = normalize_text(row.get("gold_answer", ""))
        pred = normalize_text(row.get("predicted_answer", ""))
        jid = item_id("E10", "adaptive", row, judge_model)
        if jid in existing:
            continue
        to_judge_now.append(row)
        if estimate_only:
            continue
        score, reason = judge_once(
            judge_model,
            q,
            gold,
            pred,
            timeout_sec=timeout_sec,
            max_retries=max_retries,
            retry_base_sec=retry_base_sec,
        )
        out = dict(row)
        out["judge_item_id"] = jid
        out["judge_model"] = judge_model
        out["judge_prompt_version"] = PROMPT_VERSION
        out["llm_judge_score"] = round(score, 6)
        out["llm_judge_reason"] = reason
        judged.append(out)
        existing[jid] = out
        new_count += 1
        if flush_every > 0 and (new_count % flush_every == 0):
            write_jsonl(out_rows_path, judged)
            print(f"[judge][E10][{model_tag}] checkpoint flushed ({new_count} new)", flush=True)

    estimate = estimate_cost(to_judge_now, input_price_per_m=input_price_per_m, output_price_per_m=output_price_per_m)

    if not estimate_only:
        write_jsonl(out_rows_path, judged)

    scores = [float(r.get("llm_judge_score", 0.0)) for r in judged]
    n = len(scores)
    summary = {
        "experiment": "E10",
        "judge_model": judge_model,
        "judge_prompt_version": PROMPT_VERSION,
        "target_cap": cap,
        "target_items_total": len(selected),
        "pending_items_this_run": len(to_judge_now),
        "newly_judged_items": new_count,
        "estimate": estimate,
        "rows": [
            {
                "setting": "adaptive",
                "judged_count": n,
                "llm_judge_mean_score": round(sum(scores) / max(1, n), 6),
                "llm_judge_pass_rate_0_5": round(sum(1 for s in scores if s >= 0.5) / max(1, n), 6),
            }
        ],
    }
    if not estimate_only:
        write_json(exp_dir / f"llm_judge_summary__{model_tag}.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Incremental LLM-as-judge scoring for existing E8/E9 outputs.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-root", default="outputs/paper_eval_v1_full")
    parser.add_argument("--judge-model", default="GLM-4-FlashX")
    parser.add_argument("--target", choices=["e8", "e9", "e10", "all", "both"], default="both")
    parser.add_argument("--e8-cap-per-generator", type=int, default=120)
    parser.add_argument("--e9-cap-per-pipeline", type=int, default=60)
    parser.add_argument("--e10-cap", type=int, default=120)
    parser.add_argument("--estimate-only", action="store_true", help="Estimate tokens/cost only; do not call judge API.")
    parser.add_argument("--input-price-per-m", type=float, default=1.0, help="Input token price in $ per 1M tokens.")
    parser.add_argument("--output-price-per-m", type=float, default=4.0, help="Output token price in $ per 1M tokens.")
    parser.add_argument("--timeout-sec", type=int, default=180, help="Per-request timeout seconds.")
    parser.add_argument("--max-retries", type=int, default=5, help="Max retries per item on transient API/network failures.")
    parser.add_argument("--retry-base-sec", type=float, default=2.0, help="Retry backoff base seconds.")
    parser.add_argument("--flush-every", type=int, default=20, help="Checkpoint rows to disk every N new judged items.")
    args = parser.parse_args()

    base_dir = Path(args.output_root) / f"seed_{args.seed}"
    if not base_dir.exists():
        raise SystemExit(f"missing output seed dir: {base_dir}")

    summaries: list[dict[str, Any]] = []

    if args.target in {"e8", "both", "all"}:
        print(f"[judge] start E8 with model={args.judge_model}", flush=True)
        e8 = run_e8(
            base_dir,
            judge_model=args.judge_model,
            per_group_cap=args.e8_cap_per_generator,
            estimate_only=args.estimate_only,
            input_price_per_m=args.input_price_per_m,
            output_price_per_m=args.output_price_per_m,
            timeout_sec=args.timeout_sec,
            max_retries=args.max_retries,
            retry_base_sec=args.retry_base_sec,
            flush_every=args.flush_every,
        )
        print(json.dumps(e8, ensure_ascii=False, indent=2), flush=True)
        summaries.append(e8)
    if args.target in {"e9", "both", "all"}:
        print(f"[judge] start E9 with model={args.judge_model}", flush=True)
        e9 = run_e9(
            base_dir,
            judge_model=args.judge_model,
            per_group_cap=args.e9_cap_per_pipeline,
            estimate_only=args.estimate_only,
            input_price_per_m=args.input_price_per_m,
            output_price_per_m=args.output_price_per_m,
            timeout_sec=args.timeout_sec,
            max_retries=args.max_retries,
            retry_base_sec=args.retry_base_sec,
            flush_every=args.flush_every,
        )
        print(json.dumps(e9, ensure_ascii=False, indent=2), flush=True)
        summaries.append(e9)
    if args.target in {"e10", "all"}:
        print(f"[judge] start E10 with model={args.judge_model}", flush=True)
        e10 = run_e10(
            base_dir,
            judge_model=args.judge_model,
            cap=args.e10_cap,
            estimate_only=args.estimate_only,
            input_price_per_m=args.input_price_per_m,
            output_price_per_m=args.output_price_per_m,
            timeout_sec=args.timeout_sec,
            max_retries=args.max_retries,
            retry_base_sec=args.retry_base_sec,
            flush_every=args.flush_every,
        )
        print(json.dumps(e10, ensure_ascii=False, indent=2), flush=True)
        summaries.append(e10)

    if summaries:
        est_items = sum((x.get("estimate", {}) or {}).get("items", 0) for x in summaries)
        est_in = sum((x.get("estimate", {}) or {}).get("estimated_input_tokens", 0) for x in summaries)
        est_out = sum((x.get("estimate", {}) or {}).get("estimated_output_tokens", 0) for x in summaries)
        est_cost = sum((x.get("estimate", {}) or {}).get("estimated_total_cost", 0.0) for x in summaries)
        aggregate = {
            "target": args.target,
            "estimate_only": args.estimate_only,
            "items": est_items,
            "estimated_input_tokens": est_in,
            "estimated_output_tokens": est_out,
            "estimated_total_cost": round(est_cost, 6),
            "currency": "USD",
        }
        print("[judge][aggregate]")
        print(json.dumps(aggregate, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
