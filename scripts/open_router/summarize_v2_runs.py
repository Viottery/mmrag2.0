#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize open-router v2 evaluation runs.")
    parser.add_argument("--root", default="outputs/open_router")
    parser.add_argument("--pattern", default="bge_small_biencoder_v2*_eval/summary.json")
    parser.add_argument("--output", default="outputs/open_router/open_router_v2_summary_table.json")
    args = parser.parse_args()

    root = Path(args.root)
    rows = []
    for path in sorted(root.glob(args.pattern)):
        payload = json.loads(path.read_text(encoding="utf-8"))
        model = payload.get("model") or {}
        overall = model.get("overall") or {}
        seen = model.get("seen") or {}
        unseen = model.get("unseen") or {}
        random_overall = (payload.get("random_baseline") or {}).get("overall") or {}
        rows.append({
            "run": path.parent.name,
            "summary_path": str(path),
            "accuracy": overall.get("accuracy"),
            "accuracy_seen": seen.get("accuracy"),
            "accuracy_unseen": unseen.get("accuracy"),
            "gap_unseen": overall.get("gap_unseen"),
            "hit_at_3": overall.get("hit_at_3"),
            "hit_at_3_seen": seen.get("hit_at_3"),
            "hit_at_3_unseen": unseen.get("hit_at_3"),
            "random_accuracy": random_overall.get("accuracy"),
            "random_hit_at_3": random_overall.get("hit_at_3"),
        })

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    print("run\tacc\tseen\tunseen\tgap\thit@3\tunseen_hit@3\trandom_acc")
    for row in rows:
        print(
            f"{row['run']}\t{row['accuracy']}\t{row['accuracy_seen']}\t{row['accuracy_unseen']}\t"
            f"{row['gap_unseen']}\t{row['hit_at_3']}\t{row['hit_at_3_unseen']}\t{row['random_accuracy']}"
        )
    print(json.dumps({"output": str(output), "runs": len(rows)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
