#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS_ROOT = ROOT / "outputs" / "query_context_independent_filtering_formal_complete_current"
DEFAULT_MANIFEST_PATH = ROOT / "outputs" / "query_routing_filtering_complete_current" / "indices" / "manifest.json"
DEFAULT_DOC_PATH = ROOT / "docs" / "QUERY_CONTEXT_INDEPENDENCE_SAMPLE_REVIEW_2026-04-18.md"
DEFAULT_SVG_PATH = ROOT / "docs" / "QUERY_CONTEXT_INDEPENDENCE_SAMPLE_REVIEW_SUMMARY_2026-04-18.svg"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a sampled review document for query context-independence results."
    )
    parser.add_argument("--results-root", default=str(DEFAULT_RESULTS_ROOT))
    parser.add_argument("--manifest-path", default=str(DEFAULT_MANIFEST_PATH))
    parser.add_argument("--output-doc", default=str(DEFAULT_DOC_PATH))
    parser.add_argument("--output-svg", default=str(DEFAULT_SVG_PATH))
    parser.add_argument("--selected-sample-size", type=int, default=100)
    parser.add_argument("--failed-sample-size", type=int, default=12)
    return parser


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def even_sample(rows: list[dict[str, Any]], target: int) -> list[dict[str, Any]]:
    if target <= 0 or not rows:
        return []
    if len(rows) <= target:
        return list(rows)
    sampled: list[dict[str, Any]] = []
    used: set[int] = set()
    total = len(rows)
    for idx in range(target):
        pos = min(total - 1, (idx * total) // target)
        while pos in used and pos + 1 < total:
            pos += 1
        if pos in used:
            pos = max(0, pos - 1)
            while pos in used and pos > 0:
                pos -= 1
        used.add(pos)
        sampled.append(rows[pos])
    return sampled


def truncate(text: str, limit: int = 220) -> str:
    normalized = " ".join(str(text).split())
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 3] + "..."


def load_boundary_descriptions(manifest_path: Path) -> dict[str, str]:
    manifest = read_json(manifest_path)
    descriptions: dict[str, str] = {}
    for item in manifest.get("datasets") or []:
        name = str(item["name"])
        spec_path = Path(item["spec_path"])
        raw = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
        descriptions[name] = str((raw.get("boundary") or {}).get("description", "")).strip()
    return descriptions


def format_fail_types(rows: list[dict[str, Any]], top_n: int = 5) -> str:
    counter = Counter(
        str(row.get("context_dependency_type") or "other")
        for row in rows
        if not row.get("pass")
    )
    if not counter:
        return "无"
    return ", ".join(f"{key}:{value}" for key, value in counter.most_common(top_n))


def markdown_escape(text: str) -> str:
    return str(text).replace("|", "\\|")


def sample_block(rows: list[dict[str, Any]], *, passed: bool) -> list[str]:
    lines: list[str] = []
    if not rows:
        lines.append("_无样本_")
        return lines
    for index, row in enumerate(rows, start=1):
        dependency_type = row.get("context_dependency_type") or ("none" if passed else "other")
        query = markdown_escape(row.get("query") or "")
        cot = markdown_escape(truncate(row.get("cot") or "", 240))
        lines.append(
            f"{index}. `type={dependency_type}` `split={row.get('split') or 'n/a'}`  \n"
            f"   Query: {query}  \n"
            f"   Note: {cot}"
        )
    return lines


def generate_svg(summary_rows: list[dict[str, Any]], output_path: Path) -> None:
    row_height = 28
    top_margin = 90
    left_margin = 220
    panel_gap = 70
    selected_panel_width = 360
    failed_panel_width = 360
    width = left_margin + selected_panel_width + panel_gap + failed_panel_width + 280
    height = top_margin + row_height * len(summary_rows) + 70
    max_selected = max((row["selected_count"] for row in summary_rows), default=1)
    max_failed = max((row["failed_count"] for row in summary_rows), default=1)

    svg_lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>',
        '.title { font: 700 22px sans-serif; fill: #111827; }',
        '.subtitle { font: 12px sans-serif; fill: #4b5563; }',
        '.label { font: 12px sans-serif; fill: #111827; }',
        '.small { font: 11px sans-serif; fill: #374151; }',
        '.axis { stroke: #d1d5db; stroke-width: 1; }',
        '</style>',
        '<rect width="100%" height="100%" fill="#ffffff" />',
        '<text x="24" y="34" class="title">Query Context-Independence Sample Review Summary</text>',
        '<text x="24" y="56" class="subtitle">Green = final selected count; Red = failed judgments count; right-side text shows sampled counts and selected/cluster.</text>',
        f'<text x="{left_margin}" y="82" class="label">Selected count</text>',
        f'<text x="{left_margin + selected_panel_width + panel_gap}" y="82" class="label">Failed judgments</text>',
    ]

    for idx, row in enumerate(summary_rows):
        y = top_margin + idx * row_height
        selected_w = 0 if max_selected == 0 else (row["selected_count"] / max_selected) * selected_panel_width
        failed_w = 0 if max_failed == 0 else (row["failed_count"] / max_failed) * failed_panel_width
        selected_x = left_margin
        failed_x = left_margin + selected_panel_width + panel_gap
        meta_x = failed_x + failed_panel_width + 28

        svg_lines.extend(
            [
                f'<text x="20" y="{y + 14}" class="label">{html.escape(row["short_name"])}</text>',
                f'<line x1="{selected_x}" y1="{y + 10}" x2="{selected_x + selected_panel_width}" y2="{y + 10}" class="axis" />',
                f'<line x1="{failed_x}" y1="{y + 10}" x2="{failed_x + failed_panel_width}" y2="{y + 10}" class="axis" />',
                f'<rect x="{selected_x}" y="{y + 3}" width="{selected_w:.2f}" height="14" fill="#10b981" rx="3" />',
                f'<rect x="{failed_x}" y="{y + 3}" width="{failed_w:.2f}" height="14" fill="#ef4444" rx="3" />',
                f'<text x="{selected_x + selected_panel_width + 8}" y="{y + 14}" class="small">{row["selected_count"]}</text>',
                f'<text x="{failed_x + failed_panel_width + 8}" y="{y + 14}" class="small">{row["failed_count"]}</text>',
                (
                    f'<text x="{meta_x}" y="{y + 14}" class="small">'
                    f'sampled={row["selected_sampled"]}/100, failed_sampled={row["failed_sampled"]}, '
                    f'selected/cluster={row["selected_per_cluster"]:.3f}'
                    "</text>"
                ),
            ]
        )

    svg_lines.append("</svg>")
    output_path.write_text("\n".join(svg_lines), encoding="utf-8")


def short_dataset_name(name: str) -> str:
    aliases = {
        "barexam_qa_qa_query_routing_v1": "barexam_qa",
        "bioasq_qa_query_routing_v1": "bioasq",
        "chartqa_qa_query_routing_v1": "chartqa",
        "dochop_qa_qa_query_routing_v1": "dochop_qa",
        "docvqa_qa_query_routing_v1": "docvqa",
        "finragbench_v_dataset_repo_query_routing_v2": "finragbench_v",
        "housing_qa_questions_aux_query_routing_v1": "housing_qa",
        "mrag_bench_qa_and_corpus_query_routing_v1": "mrag_bench",
        "natural_questions_qa_query_routing_v1": "natural_questions",
        "omnieval_qa_query_routing_v1": "omnieval",
        "open_australian_legal_qa_qa_query_routing_v1": "open_australian_legal_qa",
        "scidqa_qa_query_routing_v1": "scidqa",
        "scifact_claims_query_routing_v1": "scifact",
        "scigraphqa_qa_query_routing_v2": "scigraphqa",
        "scirgen_geo_qa_query_routing_v1": "scirgen_geo",
        "spiqa_dataset_repo_query_routing_v2": "spiqa",
        "wikitablequestions_qa_query_routing_v1": "wikitablequestions",
    }
    return aliases.get(name, name)


def main() -> int:
    args = build_parser().parse_args()
    results_root = Path(args.results_root).resolve()
    manifest_path = Path(args.manifest_path).resolve()
    output_doc = Path(args.output_doc).resolve()
    output_svg = Path(args.output_svg).resolve()
    output_doc.parent.mkdir(parents=True, exist_ok=True)
    output_svg.parent.mkdir(parents=True, exist_ok=True)

    all_summaries = read_json(results_root / "all_summaries.json")
    boundary_descriptions = load_boundary_descriptions(manifest_path)

    summary_rows: list[dict[str, Any]] = []
    doc_lines: list[str] = [
        "# Query Context-Independence 抽样审查（2026-04-18）",
        "",
        "## 1. 说明",
        "",
        "这份文档基于当前正式第二阶段输出：",
        "",
        f"- 结果根目录：`{results_root}`",
        f"- 输入 manifest：`{manifest_path}`",
        "",
        "抽样口径如下：",
        "",
        f"- 每个数据集从最终通过集 `selected_queries.jsonl` 中做均匀抽样，最多 `100` 条",
        f"- 每个数据集从未通过 judgment 中额外均匀抽样，最多 `{args.failed_sample_size}` 条",
        "- 如果最终通过样本不足 `100` 条，则保留现有样本，并在节内注明空缺数量",
        "- 边界说明使用当前对应 `query_routing_spec.yaml` 中的 `boundary.description`",
        "",
        "## 2. 可视化",
        "",
        f"![Sample Review Summary]({output_svg})",
        "",
        "## 3. 总览",
        "",
        "| 数据集 | 边界说明 | 最终通过 | 未通过 judgments | 本次通过抽样 | 本次失败抽样 | selected/cluster | top fail types |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]

    for item in all_summaries:
        name = item["name"]
        short_name = short_dataset_name(name)
        selected_path = results_root / name / "selected_queries.jsonl"
        judgments_path = results_root / name / "llm_judgments.jsonl"
        selected_rows = read_jsonl(selected_path)
        judgment_rows = read_jsonl(judgments_path)
        failed_rows = [row for row in judgment_rows if not row.get("pass")]
        sampled_selected = even_sample(selected_rows, args.selected_sample_size)
        sampled_failed = even_sample(failed_rows, args.failed_sample_size)
        boundary = boundary_descriptions.get(name, "")
        top_fail_types = format_fail_types(judgment_rows)

        summary_rows.append(
            {
                "name": name,
                "short_name": short_name,
                "selected_count": len(selected_rows),
                "failed_count": len(failed_rows),
                "selected_sampled": len(sampled_selected),
                "failed_sampled": len(sampled_failed),
                "selected_per_cluster": (
                    len(selected_rows) / item["cluster_count"] if item["cluster_count"] else 0.0
                ),
            }
        )

        doc_lines.append(
            "| "
            + " | ".join(
                [
                    markdown_escape(short_name),
                    markdown_escape(truncate(boundary, 88)),
                    str(len(selected_rows)),
                    str(len(failed_rows)),
                    str(len(sampled_selected)),
                    str(len(sampled_failed)),
                    f"{(len(selected_rows) / item['cluster_count']) if item['cluster_count'] else 0.0:.3f}",
                    markdown_escape(top_fail_types),
                ]
            )
            + " |"
        )

    generate_svg(summary_rows, output_svg)

    doc_lines.extend(["", "## 4. 分数据集抽样", ""])

    for item in all_summaries:
        name = item["name"]
        short_name = short_dataset_name(name)
        selected_rows = read_jsonl(results_root / name / "selected_queries.jsonl")
        judgment_rows = read_jsonl(results_root / name / "llm_judgments.jsonl")
        failed_rows = [row for row in judgment_rows if not row.get("pass")]
        sampled_selected = even_sample(selected_rows, args.selected_sample_size)
        sampled_failed = even_sample(failed_rows, args.failed_sample_size)
        boundary = boundary_descriptions.get(name, "")
        selected_gap = max(0, args.selected_sample_size - len(sampled_selected))
        fail_types = format_fail_types(judgment_rows)

        doc_lines.extend(
            [
                f"## {short_name}",
                "",
                f"- 源数据集名：`{name}`",
                f"- 边界说明：{boundary}",
                f"- 最终通过：`{len(selected_rows)}`",
                f"- 未通过 judgments：`{len(failed_rows)}`",
                f"- 聚类数：`{item['cluster_count']}`",
                f"- `selected/cluster = {(len(selected_rows) / item['cluster_count']) if item['cluster_count'] else 0.0:.3f}`",
                f"- 失败类型 Top-5：`{fail_types}`",
                f"- 通过样本本次展示：`{len(sampled_selected)}/100`",
                f"- 通过样本空缺：`{selected_gap}`",
                f"- 未通过样本本次展示：`{len(sampled_failed)}`",
                "",
                "<details>",
                f"<summary>通过样本（均匀抽样，展示 {len(sampled_selected)} 条）</summary>",
                "",
            ]
        )
        doc_lines.extend(sample_block(sampled_selected, passed=True))
        if selected_gap > 0:
            doc_lines.extend(["", f"_本数据集可展示通过样本不足 100 条，剩余空缺 {selected_gap} 条。_"])
        doc_lines.extend(["", "</details>", "", "<details>", f"<summary>未通过样本（均匀抽样，展示 {len(sampled_failed)} 条）</summary>", ""])
        doc_lines.extend(sample_block(sampled_failed, passed=False))
        doc_lines.extend(["", "</details>", ""])

    output_doc.write_text("\n".join(doc_lines) + "\n", encoding="utf-8")
    print(f"Wrote {output_doc}")
    print(f"Wrote {output_svg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
