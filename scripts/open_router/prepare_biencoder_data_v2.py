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
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def routing_terms_for_dataset(slug: str, artifact: str | None = None) -> dict[str, list[str]]:
    roots = sorted((ROOT / "data/processed/boundaries" / slug).glob("*/query_routing_spec.yaml"))
    if artifact:
        preferred = ROOT / "data/processed/boundaries" / slug / artifact / "query_routing_spec.yaml"
        if preferred.exists():
            roots = [preferred]
    if not roots:
        return {"positive_terms": [], "negative_terms": [], "boundary_description": []}

    spec = load_yaml(roots[0])
    scoring = spec.get("scoring") or {}
    positive: list[str] = []
    negative: list[str] = []
    for group in (scoring.get("positive_groups") or {}).values():
        positive.extend(norm(t) for t in (group.get("terms") or [])[:12])
    for group in (scoring.get("negative_groups") or {}).values():
        negative.extend(norm(t) for t in (group.get("terms") or [])[:8])
    description = norm((spec.get("boundary") or {}).get("description"))
    return {
        "positive_terms": [t for t in positive if t][:60],
        "negative_terms": [t for t in negative if t][:40],
        "boundary_description": [description] if description else [],
    }


def load_profiles(path: Path) -> dict[str, dict[str, Any]]:
    cfg = load_yaml(path)
    out: dict[str, dict[str, Any]] = {}
    for item in cfg.get("datasets") or []:
        slug = norm(item.get("slug"))
        if not slug:
            continue
        artifact_names = list((item.get("artifacts") or {}).keys())
        artifact = artifact_names[0] if artifact_names else None
        route_terms = routing_terms_for_dataset(slug, artifact=artifact)
        profile = {
            "slug": slug,
            "display": norm(item.get("display_name") or slug),
            "summary": norm(item.get("summary") or ""),
            "group": norm(item.get("group") or "unknown"),
            "domain": norm(item.get("domain") or "unknown"),
            "modalities": [norm(m) for m in (item.get("modalities") or [])],
            "boundary_description": route_terms["boundary_description"],
            "positive_terms": route_terms["positive_terms"],
            "negative_terms": route_terms["negative_terms"],
            "support_queries": [],
        }
        out[slug] = profile
    return out


def parse_class_list(value: str) -> set[str]:
    return {norm(item) for item in value.split(",") if norm(item)}


def profile_text(profile: dict[str, Any], mode: str = "full") -> str:
    parts = [
        f"Dataset: {profile['display']} ({profile['slug']}).",
        f"Summary: {profile['summary']}",
        f"Group: {profile['group']}. Domain: {profile['domain']}. Modalities: {', '.join(profile['modalities'])}.",
    ]
    if mode == "metadata_only":
        return " ".join(p for p in parts if norm(p))
    if mode in {"full", "no_support", "cues_only"} and profile.get("boundary_description"):
        parts.append("Routing boundary: " + " ".join(profile["boundary_description"]))
    if mode in {"full", "no_support", "cues_only"} and profile.get("positive_terms"):
        parts.append("Positive routing cues: " + ", ".join(profile["positive_terms"][:40]))
    if mode in {"full", "no_support", "cues_only"} and profile.get("negative_terms"):
        parts.append("Negative routing cues: " + ", ".join(profile["negative_terms"][:25]))
    if mode == "cues_only":
        return " ".join(parts[3:])
    if mode == "full" and profile.get("support_queries"):
        parts.append("Representative questions: " + " | ".join(profile["support_queries"]))
    return " ".join(p for p in parts if norm(p))


def load_selected(selected_root: Path, profiles: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(selected_root.glob("*/selected_queries.jsonl")):
        for row in read_jsonl(path):
            dataset = norm(row.get("dataset"))
            query = norm(row.get("query"))
            record_id = norm(row.get("record_id"))
            if dataset in profiles and query and record_id:
                rows.append({"record_id": record_id, "dataset": dataset, "query": query})
    return rows


def split_classes(classes: list[str], seed: int, train_ratio: float, seen_ratio: float):
    rng = random.Random(seed)
    values = list(classes)
    rng.shuffle(values)
    n_train = max(1, int(len(values) * train_ratio))
    n_seen = max(1, int(len(values) * seen_ratio))
    if n_train + n_seen >= len(values):
        n_seen = max(1, len(values) - n_train - 1)
    train = set(values[:n_train])
    seen = set(values[n_train:n_train + n_seen])
    unseen = set(values[n_train + n_seen:])
    if not unseen:
        unseen = {values[-1]}
    return train, seen, unseen


def tfidf_nearest(query: str, gold: str, candidates: list[str], texts: dict[str, str], k: int) -> list[str]:
    others = [c for c in candidates if c != gold]
    if len(others) <= k:
        return others
    vectorizer = TfidfVectorizer(max_features=30000, ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([texts[c] for c in others] + [query])
    scores = (matrix[:-1] @ matrix[-1].T).toarray().ravel()
    order = scores.argsort()[::-1][:k]
    return [others[i] for i in order]


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare v2 open-router bi-encoder data with richer profiles.")
    parser.add_argument("--selected-root", default="outputs/query_context_independent_filtering_formal_complete_current")
    parser.add_argument("--datasets-yaml", default="configs/datasets.yaml")
    parser.add_argument("--output-dir", default="data/processed/open_router_bge_small_v2")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--train-class-ratio", type=float, default=0.6)
    parser.add_argument("--seen-class-ratio", type=float, default=0.2)
    parser.add_argument("--min-samples-per-class", type=int, default=30)
    parser.add_argument("--profile-examples-per-class", type=int, default=8)
    parser.add_argument("--negatives-per-query", type=int, default=8)
    parser.add_argument("--candidate-size", type=int, default=8)
    parser.add_argument("--profile-mode", choices=["full", "no_support", "no_cues", "metadata_only", "cues_only"], default="full")
    parser.add_argument("--split-name", default="seed42")
    parser.add_argument("--train-classes", default="")
    parser.add_argument("--seen-test-classes", default="")
    parser.add_argument("--unseen-test-classes", default="")
    args = parser.parse_args()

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
    by_class: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_class[row["dataset"]].append(row)

    classes = sorted([c for c, values in by_class.items() if len(values) >= args.min_samples_per_class])
    explicit_train = parse_class_list(args.train_classes)
    explicit_seen = parse_class_list(args.seen_test_classes)
    explicit_unseen = parse_class_list(args.unseen_test_classes)
    if explicit_train or explicit_seen or explicit_unseen:
        train_classes = explicit_train
        seen_classes = explicit_seen
        unseen_classes = explicit_unseen
        overlap = (train_classes & seen_classes) | (train_classes & unseen_classes) | (seen_classes & unseen_classes)
        unknown = (train_classes | seen_classes | unseen_classes) - set(classes)
        if overlap:
            raise ValueError(f"Class split overlap: {sorted(overlap)}")
        if unknown:
            raise ValueError(f"Unknown classes in explicit split: {sorted(unknown)}")
        if not train_classes or not seen_classes or not unseen_classes:
            raise ValueError("Explicit split requires non-empty train/seen/unseen class lists.")
    else:
        train_classes, seen_classes, unseen_classes = split_classes(
            classes,
            seed=args.seed,
            train_ratio=args.train_class_ratio,
            seen_ratio=args.seen_class_ratio,
        )

    rng = random.Random(args.seed)
    train_rows: list[dict[str, Any]] = []
    dev_rows: list[dict[str, Any]] = []
    eval_seen_rows: list[dict[str, Any]] = []
    eval_unseen_rows: list[dict[str, Any]] = []
    support_rows: dict[str, list[dict[str, Any]]] = {}

    for cls in classes:
        items = list(by_class[cls])
        rng.shuffle(items)
        support = items[:args.profile_examples_per_class]
        rest = items[args.profile_examples_per_class:]
        support_rows[cls] = support
        profiles[cls]["support_queries"] = [r["query"] for r in support]

        if cls in train_classes:
            train_cut = max(1, int(len(rest) * 0.85))
            train_rows.extend(rest[:train_cut])
            dev_rows.extend(rest[train_cut:])
        elif cls in seen_classes:
            eval_seen_rows.extend(rest)
        else:
            eval_unseen_rows.extend(rest)

    if args.profile_mode == "no_cues":
        for profile in profiles.values():
            profile["boundary_description"] = []
            profile["positive_terms"] = []
            profile["negative_terms"] = []
    profile_texts = {cls: profile_text(profiles[cls], mode=args.profile_mode) for cls in classes}

    train_pairs: list[dict[str, Any]] = []
    for idx, row in enumerate(train_rows, start=1):
        if idx == 1 or idx == len(train_rows) or idx % max(1, len(train_rows) // 20) == 0:
            print(f"[progress][v2-train-pairs] {idx}/{len(train_rows)}", flush=True)
        negatives = tfidf_nearest(
            row["query"],
            row["dataset"],
            sorted(train_classes),
            profile_texts,
            args.negatives_per_query,
        )
        train_pairs.append({
            "record_id": row["record_id"],
            "query": row["query"],
            "positive_class": row["dataset"],
            "positive_text": profile_texts[row["dataset"]],
            "negative_classes": negatives,
            "negative_texts": [profile_texts[n] for n in negatives],
        })

    def make_eval(values: list[dict[str, Any]], split: str) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        for idx, row in enumerate(values, start=1):
            if idx == 1 or idx == len(values) or idx % max(1, len(values) // 20) == 0:
                print(f"[progress][v2-eval-{split}] {idx}/{len(values)}", flush=True)
            candidates = [row["dataset"]] + tfidf_nearest(
                row["query"],
                row["dataset"],
                classes,
                profile_texts,
                args.candidate_size - 1,
            )
            rng.shuffle(candidates)
            output.append({
                "record_id": row["record_id"],
                "query": row["query"],
                "gold": row["dataset"],
                "gold_seen": row["dataset"] in seen_classes,
                "candidates": candidates,
                "candidate_texts": {c: profile_texts[c] for c in candidates},
            })
        return output

    eval_seen = make_eval(eval_seen_rows, "seen")
    eval_unseen = make_eval(eval_unseen_rows, "unseen")

    output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(output_dir / "train_pairs.jsonl", train_pairs)
    write_jsonl(output_dir / "dev_rows.jsonl", dev_rows)
    write_jsonl(output_dir / "eval_seen.jsonl", eval_seen)
    write_jsonl(output_dir / "eval_unseen.jsonl", eval_unseen)
    write_jsonl(output_dir / "support_rows.jsonl", [r for values in support_rows.values() for r in values])
    (output_dir / "class_profiles.json").write_text(
        json.dumps({c: {**profiles[c], "text": profile_texts[c]} for c in classes}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "split_meta.json").write_text(
        json.dumps({
            "seed": args.seed,
            "split_name": args.split_name,
            "profile_mode": args.profile_mode,
            "class_count": len(classes),
            "train_classes": sorted(train_classes),
            "seen_test_classes": sorted(seen_classes),
            "unseen_test_classes": sorted(unseen_classes),
            "profile_examples_per_class": args.profile_examples_per_class,
            "candidate_size": args.candidate_size,
            "train_rows": len(train_rows),
            "dev_rows": len(dev_rows),
            "eval_seen_rows": len(eval_seen),
            "eval_unseen_rows": len(eval_unseen),
            "support_rows": sum(len(v) for v in support_rows.values()),
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(json.dumps({
        "output_dir": str(output_dir),
        "split_name": args.split_name,
        "profile_mode": args.profile_mode,
        "class_count": len(classes),
        "train_pairs": len(train_pairs),
        "eval_seen": len(eval_seen),
        "eval_unseen": len(eval_unseen),
        "support_rows": sum(len(v) for v in support_rows.values()),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
