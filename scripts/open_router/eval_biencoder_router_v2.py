#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


def read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def summarize(rows: list[dict]) -> dict:
    if not rows:
        return {"count": 0}

    def acc(values: list[dict], key: str = "correct") -> float:
        if not values:
            return 0.0
        return sum(1 for value in values if value.get(key)) / len(values)

    seen = [row for row in rows if row.get("gold_seen")]
    unseen = [row for row in rows if not row.get("gold_seen")]
    seen_acc = acc(seen)
    unseen_acc = acc(unseen)
    return {
        "count": len(rows),
        "accuracy": round(acc(rows), 6),
        "accuracy_seen": round(seen_acc, 6),
        "accuracy_unseen": round(unseen_acc, 6),
        "gap_unseen": round(seen_acc - unseen_acc, 6),
        "hit_at_3": round(acc(rows, key="hit_at_3"), 6),
        "hit_at_3_seen": round(acc(seen, key="hit_at_3"), 6),
        "hit_at_3_unseen": round(acc(unseen, key="hit_at_3"), 6),
    }


def per_class_summary(rows: list[dict]) -> dict[str, dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["gold"]].append(row)
    return {key: summarize(value) for key, value in sorted(groups.items())}


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def evaluate_model(model: SentenceTransformer, rows: list[dict], split_name: str, batch_size: int) -> list[dict]:
    output: list[dict] = []
    total = max(1, len(rows))
    for idx, row in enumerate(rows, start=1):
        if idx == 1 or idx == total or idx % max(1, total // 20) == 0:
            print(f"[progress][eval-v2-{split_name}] {idx}/{total}", flush=True)
        candidates = row["candidates"]
        candidate_texts = [row["candidate_texts"][c] for c in candidates]
        query_emb = model.encode([row["query"]], batch_size=1, normalize_embeddings=True)
        cand_emb = model.encode(candidate_texts, batch_size=batch_size, normalize_embeddings=True)
        scores = (cand_emb @ query_emb[0]).tolist()
        order = list(np.argsort(scores)[::-1])
        pred = candidates[int(order[0])]
        top3 = {candidates[int(i)] for i in order[:3]}
        output.append({
            "record_id": row["record_id"],
            "gold": row["gold"],
            "pred": pred,
            "gold_seen": bool(row.get("gold_seen")),
            "correct": pred == row["gold"],
            "hit_at_3": row["gold"] in top3,
            "score": float(scores[int(order[0])]),
        })
    return output


def evaluate_random(rows: list[dict], seed: int) -> list[dict]:
    rng = random.Random(seed)
    output: list[dict] = []
    for row in rows:
        candidates = list(row["candidates"])
        rng.shuffle(candidates)
        pred = candidates[0]
        top3 = set(candidates[:3])
        output.append({
            "record_id": row["record_id"],
            "gold": row["gold"],
            "pred": pred,
            "gold_seen": bool(row.get("gold_seen")),
            "correct": pred == row["gold"],
            "hit_at_3": row["gold"] in top3,
        })
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate v2 bi-encoder open router with top-k and random baseline.")
    parser.add_argument("--data-dir", default="data/processed/open_router_bge_small_v2")
    parser.add_argument("--model-dir", default="outputs/open_router/bge_small_biencoder_v2")
    parser.add_argument("--output", default="outputs/open_router/bge_small_biencoder_v2_eval/summary.json")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    seen_rows = read_jsonl(data_dir / "eval_seen.jsonl")
    unseen_rows = read_jsonl(data_dir / "eval_unseen.jsonl")
    all_rows = seen_rows + unseen_rows

    model = SentenceTransformer(str(args.model_dir))
    pred_seen = evaluate_model(model, seen_rows, "seen", batch_size=args.batch_size)
    pred_unseen = evaluate_model(model, unseen_rows, "unseen", batch_size=args.batch_size)
    pred_all = pred_seen + pred_unseen

    random_all = evaluate_random(all_rows, seed=args.seed)
    payload = {
        "model": {
            "seen": summarize(pred_seen),
            "unseen": summarize(pred_unseen),
            "overall": summarize(pred_all),
            "per_class": per_class_summary(pred_all),
        },
        "random_baseline": {
            "overall": summarize(random_all),
            "per_class": per_class_summary(random_all),
        },
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_jsonl(output.parent / "predictions_model.jsonl", pred_all)
    write_jsonl(output.parent / "predictions_random.jsonl", random_all)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
