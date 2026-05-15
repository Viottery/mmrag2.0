#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from sentence_transformers import InputExample, SentenceTransformer
from sentence_transformers.sentence_transformer import losses
from torch.utils.data import DataLoader


def read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def build_examples(rows: list[dict], loss_name: str, max_negatives: int) -> list[InputExample]:
    examples: list[InputExample] = []
    total = max(1, len(rows))
    for idx, row in enumerate(rows, start=1):
        if idx == 1 or idx == total or idx % max(1, total // 20) == 0:
            print(f"[progress][build-{loss_name}] {idx}/{total}", flush=True)
        if loss_name == "triplet":
            for neg_text in row.get("negative_texts", [])[:max_negatives]:
                examples.append(InputExample(texts=[row["query"], row["positive_text"], neg_text]))
        else:
            examples.append(InputExample(texts=[row["query"], row["positive_text"]]))
    return examples


def main() -> int:
    parser = argparse.ArgumentParser(description="Train v2 open-router bi-encoder.")
    parser.add_argument("--data-dir", default="data/processed/open_router_bge_small_v2")
    parser.add_argument("--model-name", default="BAAI/bge-small-en-v1.5")
    parser.add_argument("--output-dir", default="outputs/open_router/bge_small_biencoder_v2")
    parser.add_argument("--loss", choices=["mnrl", "triplet"], default="triplet")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=24)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--warmup-ratio", type=float, default=0.1)
    parser.add_argument("--max-negatives-per-query", type=int, default=4)
    args = parser.parse_args()

    try:
        import accelerate  # noqa: F401
    except Exception as exc:
        raise RuntimeError("Install accelerate first: pip install 'accelerate>=1.1.0'") from exc

    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    rows = read_jsonl(data_dir / "train_pairs.jsonl")
    examples = build_examples(rows, args.loss, args.max_negatives_per_query)

    model = SentenceTransformer(args.model_name)
    model.max_seq_length = args.max_length

    loader = DataLoader(examples, batch_size=args.batch_size, shuffle=True, drop_last=True)
    if args.loss == "triplet":
        train_loss = losses.TripletLoss(model=model)
    else:
        train_loss = losses.MultipleNegativesRankingLoss(model)

    warmup_steps = int(len(loader) * args.epochs * args.warmup_ratio)
    print(json.dumps({
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "loss": args.loss,
        "source_rows": len(rows),
        "train_examples": len(examples),
        "epochs": args.epochs,
        "batch_size": args.batch_size,
        "warmup_steps": warmup_steps,
        "output_dir": str(output_dir),
    }, ensure_ascii=False, indent=2), flush=True)

    model.fit(
        train_objectives=[(loader, train_loss)],
        epochs=args.epochs,
        warmup_steps=warmup_steps,
        optimizer_params={"lr": args.lr},
        output_path=str(output_dir),
        show_progress_bar=True,
    )
    print(json.dumps({"saved_model": str(output_dir)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
