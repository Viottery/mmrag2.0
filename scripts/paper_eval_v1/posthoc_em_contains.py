#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

SPACE_RE = re.compile(r"\s+")
NON_WORD_RE = re.compile(r"[^\w\u4e00-\u9fff]+", flags=re.UNICODE)


def normalize_text(v: Any) -> str:
    if v is None:
        return ""
    s = str(v).strip().lower()
    s = NON_WORD_RE.sub(" ", s)
    s = SPACE_RE.sub(" ", s).strip()
    return s


def exact_match(pred: str, gold: str) -> float:
    return 1.0 if normalize_text(pred) == normalize_text(gold) and normalize_text(gold) else 0.0


def contains_match(pred: str, gold: str) -> float:
    p = normalize_text(pred)
    g = normalize_text(gold)
    if not g:
        return 0.0
    if p == g:
        return 1.0
    # 归一化后，任一方向包含都视为命中（覆盖“答案更短/更长表达”）
    return 1.0 if (g in p or p in g) else 0.0


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Post-hoc EM correction with normalized contain matching")
    ap.add_argument("--input", required=True, help="path to generator_rows.jsonl")
    ap.add_argument("--output", required=True, help="path to output summary json")
    args = ap.parse_args()

    in_path = Path(args.input)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = read_jsonl(in_path)
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        grouped[str(r.get("generator", "unknown"))].append(r)

    per_generator = []
    total_n = 0
    sum_old_em = 0.0
    sum_new_em = 0.0
    improved_cases = 0

    for gen, items in sorted(grouped.items()):
        n = 0
        old_em_sum = 0.0
        new_em_sum = 0.0
        for r in items:
            gold = str(r.get("gold_answer", "") or "")
            pred = str(r.get("predicted_answer", "") or "")
            if not normalize_text(gold):
                continue
            n += 1
            old_em = float(r.get("em", exact_match(pred, gold)))
            new_em = max(old_em, contains_match(pred, gold))
            old_em_sum += old_em
            new_em_sum += new_em
            if new_em > old_em:
                improved_cases += 1

        old_rate = old_em_sum / n if n else 0.0
        new_rate = new_em_sum / n if n else 0.0
        per_generator.append(
            {
                "generator": gen,
                "count": n,
                "old_em": round(old_rate, 6),
                "em_contains": round(new_rate, 6),
                "absolute_gain": round(new_rate - old_rate, 6),
                "relative_gain_pct": round(((new_rate - old_rate) / old_rate * 100.0) if old_rate > 0 else 0.0, 3),
            }
        )
        total_n += n
        sum_old_em += old_em_sum
        sum_new_em += new_em_sum

    overall_old = sum_old_em / total_n if total_n else 0.0
    overall_new = sum_new_em / total_n if total_n else 0.0

    payload = {
        "metric_definition": {
            "old_em": "exact match after existing normalization",
            "em_contains": "max(old_em, contains_match(pred, gold))",
            "contains_match": "after normalization, pred contains gold OR gold contains pred",
        },
        "input": str(in_path),
        "total_scored": total_n,
        "improved_cases": improved_cases,
        "overall": {
            "old_em": round(overall_old, 6),
            "em_contains": round(overall_new, 6),
            "absolute_gain": round(overall_new - overall_old, 6),
            "relative_gain_pct": round(((overall_new - overall_old) / overall_old * 100.0) if overall_old > 0 else 0.0, 3),
        },
        "per_generator": per_generator,
    }

    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
