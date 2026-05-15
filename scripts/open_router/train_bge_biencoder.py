#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from sentence_transformers import InputExample, SentenceTransformer
from sentence_transformers.sentence_transformer import losses
from torch.utils.data import DataLoader


def read_jsonl(path: Path):
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Train bi-encoder router with bge-small")
    ap.add_argument("--data-dir", default="data/processed/open_router_bge_small")
    ap.add_argument("--model-name", default="BAAI/bge-small-en-v1.5")
    ap.add_argument("--output-dir", default="outputs/open_router/bge_small_biencoder")
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--max-length", type=int, default=256)
    ap.add_argument("--warmup-ratio", type=float, default=0.1)
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.output_dir)

    train_rows = read_jsonl(data_dir / "train_pairs.jsonl")
    examples = []
    total = max(1, len(train_rows))
    for i, r in enumerate(train_rows, start=1):
        if i == 1 or i == total or i % max(1, total // 20) == 0:
            print(f"[progress][build-examples] {i}/{total}", flush=True)
        examples.append(InputExample(texts=[r["query"], r["positive_text"]]))

    try:
        import accelerate  # noqa: F401
    except Exception as exc:
        raise RuntimeError(
            "Missing dependency: accelerate>=1.1.0 is required by sentence-transformers fit(). "
            "Install it with: pip install 'accelerate>=1.1.0'"
        ) from exc

    model = SentenceTransformer(args.model_name)
    model.max_seq_length = args.max_length

    loader = DataLoader(examples, batch_size=args.batch_size, shuffle=True, drop_last=True)
    loss = losses.MultipleNegativesRankingLoss(model)

    warmup_steps = int(len(loader) * args.epochs * args.warmup_ratio)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(json.dumps({
        "device": device,
        "train_examples": len(examples),
        "epochs": args.epochs,
        "batch_size": args.batch_size,
        "warmup_steps": warmup_steps,
    }, ensure_ascii=False, indent=2), flush=True)

    model.fit(
        train_objectives=[(loader, loss)],
        epochs=args.epochs,
        warmup_steps=warmup_steps,
        optimizer_params={"lr": args.lr},
        output_path=str(out_dir),
        show_progress_bar=True,
    )

    print(json.dumps({"saved_model": str(out_dir)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
