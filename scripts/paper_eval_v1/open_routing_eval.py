#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import os
import random
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
import yaml

try:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics import f1_score
    from sklearn.svm import LinearSVC
except Exception as exc:
    raise RuntimeError("open_routing_eval requires numpy and scikit-learn") from exc

ROOT = Path(__file__).resolve().parents[2]


def normalize_text(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return " ".join(v.split())
    return " ".join(str(v).split())


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def call_chat(model: str, messages: list[dict[str, str]], max_tokens: int = 32) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "").strip().rstrip("/")
    if not api_key or not base_url:
        raise RuntimeError("Missing OPENAI_API_KEY / OPENAI_BASE_URL")
    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "messages": messages, "temperature": 0.0, "max_tokens": max_tokens},
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        return ""
    return normalize_text((choices[0].get("message") or {}).get("content"))


def stable_hash(s: str) -> int:
    import hashlib

    return int(hashlib.md5(s.encode("utf-8")).hexdigest()[:8], 16)


def load_dataset_profiles(path: Path) -> dict[str, dict[str, Any]]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out: dict[str, dict[str, Any]] = {}
    for row in payload.get("datasets") or []:
        slug = str(row.get("slug") or "").strip()
        if not slug:
            continue
        display = normalize_text(row.get("display_name") or slug)
        summary = normalize_text(row.get("summary") or "")
        group = normalize_text(row.get("group") or "unknown")
        domain = normalize_text(row.get("domain") or "unknown")
        modalities = [normalize_text(x) for x in (row.get("modalities") or [])]
        profile_text = f"{display}. {summary}. group={group}. domain={domain}. modalities={', '.join(modalities)}"
        out[slug] = {
            "slug": slug,
            "display_name": display,
            "summary": summary,
            "group": group,
            "domain": domain,
            "modalities": modalities,
            "profile_text": profile_text,
        }
    return out


def load_selected_rows(selected_root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for p in sorted(selected_root.glob("*/selected_queries.jsonl")):
        for r in read_jsonl(p):
            q = normalize_text(r.get("query"))
            ds = normalize_text(r.get("dataset"))
            rid = normalize_text(r.get("record_id"))
            if q and ds and rid:
                rows.append({"record_id": rid, "dataset": ds, "query": q, "source_name": normalize_text(r.get("source_name"))})
    return rows


def split_classes(classes: list[str], seed: int, train_ratio: float, seen_test_ratio: float) -> tuple[set[str], set[str], set[str]]:
    rng = random.Random(seed)
    items = list(classes)
    rng.shuffle(items)
    n = len(items)
    n_train = max(1, int(n * train_ratio))
    n_seen = max(1, int(n * seen_test_ratio))
    if n_train + n_seen >= n:
        n_seen = max(1, n - n_train - 1)
    train = set(items[:n_train])
    seen = set(items[n_train : n_train + n_seen])
    unseen = set(items[n_train + n_seen :])
    if not unseen:
        unseen = {items[-1]}
        seen = set(items[n_train:-1])
    return train, seen, unseen


def split_rows(rows: list[dict[str, Any]], train_classes: set[str], seen_classes: set[str], unseen_classes: set[str], seed: int) -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(seed)
    by_class: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_class[r["dataset"]].append(r)
    train: list[dict[str, Any]] = []
    dev: list[dict[str, Any]] = []
    test_seen: list[dict[str, Any]] = []
    test_unseen: list[dict[str, Any]] = []
    for c, items in by_class.items():
        rng.shuffle(items)
        if c in train_classes:
            k = max(1, int(len(items) * 0.85))
            train.extend(items[:k])
            dev.extend(items[k:])
        elif c in seen_classes:
            for it in items:
                x = dict(it)
                x["is_seen_test"] = True
                test_seen.append(x)
        elif c in unseen_classes:
            for it in items:
                x = dict(it)
                x["is_seen_test"] = False
                test_unseen.append(x)
    return {"train": train, "dev": dev, "test_seen": test_seen, "test_unseen": test_unseen}


def choose_negatives(gold: str, classes: list[str], profiles: dict[str, dict[str, Any]], query: str, size: int, difficulty: str, train_classes: set[str], unseen_ratio: float = 0.5, rng: random.Random | None = None) -> list[str]:
    rng = rng or random
    others = [c for c in classes if c != gold]
    if len(others) <= size - 1:
        return others
    if difficulty == "easy":
        rng.shuffle(others)
        return others[: size - 1]
    if difficulty == "medium":
        g = profiles[gold]["group"]
        in_group = [c for c in others if profiles[c]["group"] == g]
        out_group = [c for c in others if profiles[c]["group"] != g]
        rng.shuffle(in_group)
        rng.shuffle(out_group)
        return (in_group + out_group)[: size - 1]
    if difficulty == "unseen_heavy":
        unseen = [c for c in others if c not in train_classes]
        seen = [c for c in others if c in train_classes]
        target_u = int((size - 1) * unseen_ratio)
        rng.shuffle(unseen)
        rng.shuffle(seen)
        cand = unseen[:target_u] + seen[: (size - 1 - min(target_u, len(unseen)))]
        if len(cand) < size - 1:
            rest = [c for c in others if c not in cand]
            rng.shuffle(rest)
            cand.extend(rest[: (size - 1 - len(cand))])
        return cand
    # hard
    corpus = [profiles[c]["profile_text"] for c in others]
    vec = TfidfVectorizer(max_features=20000, ngram_range=(1, 2))
    mat = vec.fit_transform(corpus + [query])
    qv = mat[-1]
    scores = (mat[:-1] @ qv.T).toarray().ravel()
    order = np.argsort(-scores)
    return [others[i] for i in order[: size - 1]]


def build_candidate_tasks(test_rows: list[dict[str, Any]], all_classes: list[str], profiles: dict[str, dict[str, Any]], train_classes: set[str], candidate_size: int, difficulty: str, unseen_ratio: float, seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    tasks: list[dict[str, Any]] = []
    for row in test_rows:
        gold = row["dataset"]
        neg = choose_negatives(gold, all_classes, profiles, row["query"], candidate_size, difficulty, train_classes, unseen_ratio=unseen_ratio, rng=rng)
        cand = [gold] + neg
        rng.shuffle(cand)
        tasks.append({
            "record_id": row["record_id"],
            "query": row["query"],
            "gold": gold,
            "candidates": cand,
            "gold_seen": bool(row.get("is_seen_test", False)),
        })
    return tasks


@dataclass
class EvalResult:
    rows: list[dict[str, Any]]

    def summarize(self) -> dict[str, Any]:
        if not self.rows:
            return {"count": 0}
        y = [r["gold"] for r in self.rows]
        p = [r["pred"] for r in self.rows]
        correct = [int(a == b) for a, b in zip(y, p)]
        seen_mask = [r["gold_seen"] for r in self.rows]
        seen_idx = [i for i, m in enumerate(seen_mask) if m]
        unseen_idx = [i for i, m in enumerate(seen_mask) if not m]

        def acc(indices: list[int]) -> float:
            if not indices:
                return 0.0
            return float(sum(correct[i] for i in indices) / len(indices))

        overall = acc(list(range(len(self.rows))))
        out = {
            "count": len(self.rows),
            "accuracy": round(overall, 6),
            "accuracy_seen": round(acc(seen_idx), 6),
            "accuracy_unseen": round(acc(unseen_idx), 6),
            "gap_unseen": round(acc(seen_idx) - acc(unseen_idx), 6),
            "macro_f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 6),
        }
        conf = [float(r.get("confidence", 0.0)) for r in self.rows]
        curve = []
        for tau in [x / 10 for x in range(0, 10)]:
            idx = [i for i, c in enumerate(conf) if c >= tau]
            if not idx:
                curve.append({"tau": tau, "coverage": 0.0, "risk": 0.0})
            else:
                a = acc(idx)
                curve.append({"tau": tau, "coverage": round(len(idx) / len(self.rows), 6), "risk": round(1 - a, 6)})
        out["risk_coverage"] = curve
        return out


def eval_tfidf_svm_projected(train_rows: list[dict[str, Any]], tasks: list[dict[str, Any]], profiles: dict[str, dict[str, Any]]) -> EvalResult:
    q_train = [r["query"] for r in train_rows]
    y_train = [r["dataset"] for r in train_rows]
    vec = TfidfVectorizer(max_features=30000, ngram_range=(1, 2))
    x_train = vec.fit_transform(q_train)
    clf = LinearSVC()
    clf.fit(x_train, y_train)
    classes = list(clf.classes_)
    rows = []
    # fallback profile index for unseen candidate scoring
    p_vec = TfidfVectorizer(max_features=30000, ngram_range=(1, 2))
    p_classes = sorted({c for t in tasks for c in t["candidates"]})
    p_mat = p_vec.fit_transform([profiles[c]["profile_text"] for c in p_classes])
    p_map = {c: i for i, c in enumerate(p_classes)}
    for t in tasks:
        xq = vec.transform([t["query"]])
        d = clf.decision_function(xq)
        if d.ndim == 1:
            d = d.reshape(1, -1)
        score_map = {c: float(d[0][i]) for i, c in enumerate(classes)}
        cand_scores = []
        for c in t["candidates"]:
            if c in score_map:
                s = score_map[c]
            else:
                q2 = p_vec.transform([t["query"]])
                s = float((p_mat[p_map[c]] @ q2.T).toarray().ravel()[0]) - 1.0
            cand_scores.append((c, s))
        cand_scores.sort(key=lambda x: x[1], reverse=True)
        pred, top = cand_scores[0]
        sec = cand_scores[1][1] if len(cand_scores) > 1 else top - 1.0
        conf = 1.0 / (1.0 + math.exp(-(top - sec)))
        rows.append({**t, "pred": pred, "confidence": round(float(conf), 6), "correct": pred == t["gold"], "method": "tfidf_svm_projected"})
    return EvalResult(rows)


def eval_profile_tfidf(tasks: list[dict[str, Any]], profiles: dict[str, dict[str, Any]]) -> EvalResult:
    rows = []
    for t in tasks:
        cand = t["candidates"]
        vec = TfidfVectorizer(max_features=30000, ngram_range=(1, 2))
        mat = vec.fit_transform([profiles[c]["profile_text"] for c in cand] + [t["query"]])
        qv = mat[-1]
        scores = (mat[:-1] @ qv.T).toarray().ravel()
        order = np.argsort(-scores)
        pred = cand[int(order[0])]
        top = float(scores[int(order[0])])
        sec = float(scores[int(order[1])]) if len(order) > 1 else top - 1.0
        conf = 1.0 / (1.0 + math.exp(-(top - sec)))
        rows.append({**t, "pred": pred, "confidence": round(float(conf), 6), "correct": pred == t["gold"], "method": "profile_tfidf"})
    return EvalResult(rows)


def eval_api_router(tasks: list[dict[str, Any]], profiles: dict[str, dict[str, Any]], model: str) -> EvalResult:
    rows = []
    total = max(1, len(tasks))
    for idx, t in enumerate(tasks, start=1):
        if idx == 1 or idx == total or idx % max(1, total // 20) == 0:
            print(f"[progress][api_router:{model}] {idx}/{total}", flush=True)
        ctext = "\n".join([f"- {c}: {profiles[c]['profile_text']}" for c in t["candidates"]])
        messages = [
            {"role": "system", "content": "You are a routing model. Choose exactly one candidate class slug."},
            {"role": "user", "content": f"Query: {t['query']}\nCandidates:\n{ctext}\nReturn only one slug."},
        ]
        try:
            out = call_chat(model, messages, max_tokens=24)
            pred = out.split()[0].strip() if out else ""
        except Exception:
            pred = ""
        if pred not in t["candidates"]:
            pred = t["candidates"][stable_hash(t["query"]) % len(t["candidates"])]
        rows.append({**t, "pred": pred, "confidence": 0.5, "correct": pred == t["gold"], "method": f"api:{model}"})
    return EvalResult(rows)


def run_one(cfg: dict[str, Any]) -> dict[str, Any]:
    input_cfg = cfg.get("input") or {}
    selected_root = Path(input_cfg.get("selected_root", "outputs/query_context_independent_filtering_formal_complete_current"))
    datasets_yaml = Path(input_cfg.get("datasets_yaml", "configs/datasets.yaml"))
    if not selected_root.is_absolute():
        selected_root = ROOT / selected_root
    if not datasets_yaml.is_absolute():
        datasets_yaml = ROOT / datasets_yaml

    runtime = cfg.get("runtime") or {}
    out_dir = Path(runtime.get("output_dir", "outputs/paper_eval_open/E17"))
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    settings = cfg.get("settings") or {}
    seed = int(runtime.get("random_seed", 42))
    train_ratio = float(settings.get("train_class_ratio", 0.6))
    seen_ratio = float(settings.get("seen_test_class_ratio", 0.2))
    candidate_sizes = list(settings.get("candidate_sizes") or [8])
    difficulties = list(settings.get("difficulties") or ["easy", "medium", "hard"])
    methods = list(settings.get("methods") or ["tfidf_svm_projected", "profile_tfidf"])
    unseen_ratio = float(settings.get("unseen_negative_ratio", 0.5))

    print("[progress] loading dataset profiles", flush=True)
    profiles = load_dataset_profiles(datasets_yaml)
    print("[progress] loading selected rows", flush=True)
    rows = [r for r in load_selected_rows(selected_root) if r["dataset"] in profiles]
    by_class = defaultdict(list)
    for r in rows:
        by_class[r["dataset"]].append(r)
    min_samples = int(settings.get("min_samples_per_class", 30))
    classes = sorted([c for c, rs in by_class.items() if len(rs) >= min_samples])

    print("[progress] splitting classes into train/seen-test/unseen-test", flush=True)
    train_classes, seen_classes, unseen_classes = split_classes(classes, seed, train_ratio, seen_ratio)
    split = split_rows(rows, train_classes, seen_classes, unseen_classes, seed)
    test_all = split["test_seen"] + split["test_unseen"]

    scenarios = []
    total_scenarios = max(1, len(candidate_sizes) * len(difficulties))
    scenario_idx = 0
    for csz in candidate_sizes:
        for d in difficulties:
            scenario_idx += 1
            print(f"[progress][scenario] {scenario_idx}/{total_scenarios} candidate_size={csz} difficulty={d}", flush=True)
            tasks = build_candidate_tasks(test_all, classes, profiles, train_classes, int(csz), d, unseen_ratio, seed)
            meth_results = []
            total_methods = max(1, len(methods))
            for m_idx, m in enumerate(methods, start=1):
                print(f"[progress][method] {m_idx}/{total_methods} method={m}", flush=True)
                if m == "tfidf_svm_projected":
                    ev = eval_tfidf_svm_projected(split["train"], tasks, profiles)
                elif m == "profile_tfidf":
                    ev = eval_profile_tfidf(tasks, profiles)
                elif m.startswith("api_router:"):
                    ev = eval_api_router(tasks, profiles, m.split(":", 1)[1])
                else:
                    continue
                summ = ev.summarize()
                meth_results.append({"method": m, **summ})
                write_json(out_dir / f"predictions_{m.replace(':','_')}_c{csz}_{d}.json", ev.rows)
            scenarios.append({"candidate_size": csz, "difficulty": d, "results": meth_results})

    payload = {
        "experiment": cfg.get("experiment", {}).get("name", "open_routing"),
        "seed": seed,
        "class_split": {
            "train_classes": sorted(train_classes),
            "seen_test_classes": sorted(seen_classes),
            "unseen_test_classes": sorted(unseen_classes),
            "class_count": len(classes),
        },
        "row_split": {
            "train": len(split["train"]),
            "dev": len(split["dev"]),
            "test_seen": len(split["test_seen"]),
            "test_unseen": len(split["test_unseen"]),
        },
        "scenarios": scenarios,
    }
    write_json(out_dir / "summary.json", payload)
    return payload


def run_incremental(cfg: dict[str, Any]) -> dict[str, Any]:
    settings = cfg.get("settings") or {}
    increments = list(settings.get("incremental_known_class_counts") or [4, 6, 8, 10])
    base_out = Path((cfg.get("runtime") or {}).get("output_dir", "outputs/paper_eval_open/E20"))
    if not base_out.is_absolute():
        base_out = ROOT / base_out

    results = []
    total_steps = max(1, len(increments))
    for step_idx, k in enumerate(increments, start=1):
        print(f"[progress][incremental] {step_idx}/{total_steps} known_class_count={k}", flush=True)
        cfg_k = json.loads(json.dumps(cfg))
        cfg_k.setdefault("settings", {})
        # Convert desired known-class count to ratio dynamically after loading classes
        cfg_k["settings"]["_known_class_count"] = int(k)
        cfg_k["runtime"]["output_dir"] = str(base_out / f"known_{k}")

        # custom run with forced known count
        input_cfg = cfg_k.get("input") or {}
        selected_root = Path(input_cfg.get("selected_root", "outputs/query_context_independent_filtering_formal_complete_current"))
        datasets_yaml = Path(input_cfg.get("datasets_yaml", "configs/datasets.yaml"))
        if not selected_root.is_absolute():
            selected_root = ROOT / selected_root
        if not datasets_yaml.is_absolute():
            datasets_yaml = ROOT / datasets_yaml
        profiles = load_dataset_profiles(datasets_yaml)
        rows = [r for r in load_selected_rows(selected_root) if r["dataset"] in profiles]
        by_class = defaultdict(list)
        for r in rows:
            by_class[r["dataset"]].append(r)
        min_samples = int(cfg_k["settings"].get("min_samples_per_class", 30))
        classes = sorted([c for c, rs in by_class.items() if len(rs) >= min_samples])
        seed = int((cfg_k.get("runtime") or {}).get("random_seed", 42))
        rng = random.Random(seed)
        classes_shuf = list(classes)
        rng.shuffle(classes_shuf)
        known = max(1, min(int(k), len(classes_shuf) - 1))
        train_classes = set(classes_shuf[:known])
        rest = classes_shuf[known:]
        seen_classes = set(rest[: max(1, len(rest) // 2)])
        unseen_classes = set(rest[max(1, len(rest) // 2) :])
        if not unseen_classes:
            unseen_classes = {rest[-1]}

        split = split_rows(rows, train_classes, seen_classes, unseen_classes, seed)
        test_all = split["test_seen"] + split["test_unseen"]
        csz = int((cfg_k["settings"].get("candidate_sizes") or [8])[0])
        diff = str((cfg_k["settings"].get("difficulties") or ["hard"])[0])
        tasks = build_candidate_tasks(test_all, classes, profiles, train_classes, csz, diff, float(cfg_k["settings"].get("unseen_negative_ratio", 0.5)), seed)
        out_dir = Path(cfg_k["runtime"]["output_dir"]) if Path(cfg_k["runtime"]["output_dir"]).is_absolute() else ROOT / cfg_k["runtime"]["output_dir"]
        out_dir.mkdir(parents=True, exist_ok=True)

        ev = eval_profile_tfidf(tasks, profiles)
        summ = ev.summarize()
        write_json(out_dir / "summary.json", {"known_class_count": known, "result": summ})
        results.append({"known_class_count": known, **summ})

    payload = {"experiment": cfg.get("experiment", {}).get("name", "E20_incremental"), "steps": results}
    write_json(base_out / "summary.json", payload)
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="Open-world routing experiments (E17-E20)")
    ap.add_argument("--config", required=True)
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8")) or {}
    exp_name = str((cfg.get("experiment") or {}).get("name", "")).lower()
    if "incremental" in exp_name or str((cfg.get("experiment") or {}).get("id", "")).upper() == "E20":
        payload = run_incremental(cfg)
    else:
        payload = run_one(cfg)
    print(json.dumps({"experiment": (cfg.get("experiment") or {}).get("name"), "output": ((cfg.get("runtime") or {}).get("output_dir"))}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
