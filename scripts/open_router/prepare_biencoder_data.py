#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[2]


def norm(x: Any) -> str:
    return " ".join(str(x or "").split())


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_profiles(path: Path) -> dict[str, dict[str, Any]]:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = {}
    for d in cfg.get("datasets") or []:
        slug = norm(d.get("slug"))
        if not slug:
            continue
        profile = {
            "slug": slug,
            "group": norm(d.get("group") or "unknown"),
            "domain": norm(d.get("domain") or "unknown"),
            "display": norm(d.get("display_name") or slug),
            "summary": norm(d.get("summary") or ""),
            "modalities": [norm(m) for m in (d.get("modalities") or [])],
        }
        profile["text"] = f"{profile['display']}. {profile['summary']}. group={profile['group']}. domain={profile['domain']}. modalities={', '.join(profile['modalities'])}"
        out[slug] = profile
    return out


def load_selected(selected_root: Path, profiles: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for fp in sorted(selected_root.glob("*/selected_queries.jsonl")):
        for r in read_jsonl(fp):
            ds = norm(r.get("dataset"))
            q = norm(r.get("query"))
            rid = norm(r.get("record_id"))
            if ds in profiles and q and rid:
                rows.append({"record_id": rid, "dataset": ds, "query": q})
    return rows


def split_classes(classes: list[str], seed: int, train_ratio: float = 0.6, seen_ratio: float = 0.2):
    rng = random.Random(seed)
    cs = list(classes)
    rng.shuffle(cs)
    n = len(cs)
    n_train = max(1, int(n * train_ratio))
    n_seen = max(1, int(n * seen_ratio))
    if n_train + n_seen >= n:
        n_seen = max(1, n - n_train - 1)
    train = set(cs[:n_train])
    seen = set(cs[n_train:n_train + n_seen])
    unseen = set(cs[n_train + n_seen:])
    if not unseen:
        unseen = {cs[-1]}
    return train, seen, unseen


def hard_negatives(query: str, gold: str, class_list: list[str], profile_texts: dict[str, str], k: int) -> list[str]:
    others = [c for c in class_list if c != gold]
    if len(others) <= k:
        return others
    vec = TfidfVectorizer(max_features=20000, ngram_range=(1, 2))
    mat = vec.fit_transform([profile_texts[c] for c in others] + [query])
    qv = mat[-1]
    scores = (mat[:-1] @ qv.T).toarray().ravel()
    idx = scores.argsort()[::-1][:k]
    return [others[i] for i in idx]


def main() -> int:
    ap = argparse.ArgumentParser(description="Prepare bi-encoder training/eval data for open-world routing")
    ap.add_argument("--selected-root", default="outputs/query_context_independent_filtering_formal_complete_current")
    ap.add_argument("--datasets-yaml", default="configs/datasets.yaml")
    ap.add_argument("--output-dir", default="data/processed/open_router_bge_small")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-samples-per-class", type=int, default=30)
    ap.add_argument("--negatives-per-query", type=int, default=6)
    args = ap.parse_args()

    selected_root = Path(args.selected_root)
    datasets_yaml = Path(args.datasets_yaml)
    output_dir = Path(args.output_dir)
    if not selected_root.is_absolute():
        selected_root = ROOT / selected_root
    if not datasets_yaml.is_absolute():
        datasets_yaml = ROOT / datasets_yaml
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir

    profiles = load_profiles(datasets_yaml)
    rows = load_selected(selected_root, profiles)
    by_cls = defaultdict(list)
    for r in rows:
        by_cls[r["dataset"]].append(r)

    classes = sorted([c for c, rs in by_cls.items() if len(rs) >= args.min_samples_per_class])
    train_classes, seen_classes, unseen_classes = split_classes(classes, args.seed)

    rng = random.Random(args.seed)
    train_rows, dev_rows, test_seen, test_unseen = [], [], [], []
    for c in classes:
        items = list(by_cls[c])
        rng.shuffle(items)
        if c in train_classes:
            k = max(1, int(len(items) * 0.85))
            train_rows.extend(items[:k])
            dev_rows.extend(items[k:])
        elif c in seen_classes:
            test_seen.extend(items)
        else:
            test_unseen.extend(items)

    ptexts = {c: profiles[c]["text"] for c in classes}

    train_pairs = []
    for i, r in enumerate(train_rows, start=1):
        if i % 500 == 0:
            print(f"[progress][prepare-train] {i}/{len(train_rows)}", flush=True)
        neg = hard_negatives(r["query"], r["dataset"], sorted(train_classes), ptexts, args.negatives_per_query)
        train_pairs.append({
            "record_id": r["record_id"],
            "query": r["query"],
            "positive_class": r["dataset"],
            "positive_text": ptexts[r["dataset"]],
            "negative_classes": neg,
            "negative_texts": [ptexts[n] for n in neg],
        })

    def make_eval(rows_in: list[dict[str, Any]], name: str):
        out = []
        all_classes = sorted(classes)
        for i, r in enumerate(rows_in, start=1):
            if i % 500 == 0:
                print(f"[progress][prepare-{name}] {i}/{len(rows_in)}", flush=True)
            cands = [r["dataset"]] + hard_negatives(r["query"], r["dataset"], all_classes, ptexts, 7)
            rng.shuffle(cands)
            out.append({
                "record_id": r["record_id"],
                "query": r["query"],
                "gold": r["dataset"],
                "gold_seen": r["dataset"] in seen_classes,
                "candidates": cands,
                "candidate_texts": {c: ptexts[c] for c in cands},
            })
        return out

    eval_seen = make_eval(test_seen, "test-seen")
    eval_unseen = make_eval(test_unseen, "test-unseen")

    write_jsonl(output_dir / "train_pairs.jsonl", train_pairs)
    write_jsonl(output_dir / "dev_rows.jsonl", dev_rows)
    write_jsonl(output_dir / "eval_seen.jsonl", eval_seen)
    write_jsonl(output_dir / "eval_unseen.jsonl", eval_unseen)
    (output_dir / "class_profiles.json").write_text(json.dumps({c: profiles[c] for c in classes}, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / "split_meta.json").write_text(json.dumps({
        "seed": args.seed,
        "class_count": len(classes),
        "train_classes": sorted(train_classes),
        "seen_test_classes": sorted(seen_classes),
        "unseen_test_classes": sorted(unseen_classes),
        "train_rows": len(train_rows),
        "dev_rows": len(dev_rows),
        "eval_seen_rows": len(eval_seen),
        "eval_unseen_rows": len(eval_unseen),
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "output_dir": str(output_dir),
        "class_count": len(classes),
        "train_pairs": len(train_pairs),
        "eval_seen": len(eval_seen),
        "eval_unseen": len(eval_unseen),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
