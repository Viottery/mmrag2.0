#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


def read_jsonl(path: Path):
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def eval_split(model: SentenceTransformer, rows: list[dict], split_name: str):
    out = []
    total = max(1, len(rows))
    for i, r in enumerate(rows, start=1):
        if i == 1 or i == total or i % max(1, total // 20) == 0:
            print(f"[progress][eval-{split_name}] {i}/{total}", flush=True)
        q = r["query"]
        cands = r["candidates"]
        ctexts = [r["candidate_texts"][c] for c in cands]
        q_emb = model.encode([q], normalize_embeddings=True)
        c_emb = model.encode(ctexts, normalize_embeddings=True)
        scores = (c_emb @ q_emb[0]).tolist()
        best = int(np.argmax(scores))
        pred = cands[best]
        sorted_scores = sorted(scores, reverse=True)
        top = sorted_scores[0]
        sec = sorted_scores[1] if len(sorted_scores) > 1 else top - 1.0
        conf = 1.0 / (1.0 + np.exp(-(top - sec)))
        out.append({
            "record_id": r["record_id"],
            "gold": r["gold"],
            "pred": pred,
            "gold_seen": bool(r.get("gold_seen", False)),
            "correct": pred == r["gold"],
            "confidence": float(conf),
        })
    return out


def summarize(rows: list[dict]):
    if not rows:
        return {"count": 0}
    n = len(rows)
    seen = [r for r in rows if r["gold_seen"]]
    unseen = [r for r in rows if not r["gold_seen"]]

    def acc(xs):
        return 0.0 if not xs else sum(1 for x in xs if x["correct"]) / len(xs)

    overall = acc(rows)
    seen_acc = acc(seen)
    unseen_acc = acc(unseen)
    return {
        "count": n,
        "accuracy": round(overall, 6),
        "accuracy_seen": round(seen_acc, 6),
        "accuracy_unseen": round(unseen_acc, 6),
        "gap_unseen": round(seen_acc - unseen_acc, 6),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Evaluate bi-encoder router on open-world splits")
    ap.add_argument("--data-dir", default="data/processed/open_router_bge_small")
    ap.add_argument("--model-dir", default="outputs/open_router/bge_small_biencoder")
    ap.add_argument("--output", default="outputs/open_router/bge_small_biencoder_eval/summary.json")
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    model_dir = Path(args.model_dir)
    out = Path(args.output)

    model = SentenceTransformer(str(model_dir))
    seen_rows = read_jsonl(data_dir / "eval_seen.jsonl")
    unseen_rows = read_jsonl(data_dir / "eval_unseen.jsonl")

    pred_seen = eval_split(model, seen_rows, "seen")
    pred_unseen = eval_split(model, unseen_rows, "unseen")
    merged = pred_seen + pred_unseen

    payload = {
        "seen": summarize(pred_seen),
        "unseen": summarize(pred_unseen),
        "overall": summarize(merged),
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
