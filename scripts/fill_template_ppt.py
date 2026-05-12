#!/usr/bin/env python3
"""Fill a user-provided PPTX template with an mmRAG progress deck.

Focus: non-text modalities, final dataset organization, and quantity statistics.
No external dependencies (edits PPTX XML in-place).
"""

from __future__ import annotations

import copy
import json
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}

ET.register_namespace("a", NS["a"])
ET.register_namespace("p", NS["p"])
ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _counter(items: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for item in items:
        out[item] = out.get(item, 0) + 1
    return out


def build_stats(root: Path) -> dict[str, object]:
    manifest_path = root / "data/processed/filtered_unified_dataset/formal_complete_current/manifest.json"
    eng_root = root / "data/processed/filtered_unified_dataset/formal_complete_current/engineering_normalized_v1"
    qads_path = eng_root / "qads/all_qads.jsonl"
    docs_path = eng_root / "documents/all_documents.jsonl"

    manifest = _read_json(manifest_path)

    qads_by_dataset: dict[str, int] = {}
    qads_total = 0
    with qads_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            ds = row.get("dataset") or "unknown"
            qads_by_dataset[ds] = qads_by_dataset.get(ds, 0) + 1
            qads_total += 1

    docs_total = 0
    docs_by_dataset: dict[str, int] = {}
    modality_hints: list[str] = []
    raw_storage_kinds: list[str] = []
    with docs_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            ds = (row.get("access") or {}).get("dataset") or row.get("dataset") or "unknown"
            docs_by_dataset[ds] = docs_by_dataset.get(ds, 0) + 1
            docs_total += 1
            modality_hints.append(row.get("modality_hint") or "unknown")
            raw_storage_kinds.append(((row.get("raw_storage") or {}).get("kind")) or "unknown")

    return {
        "manifest": manifest,
        "qads_total": qads_total,
        "qads_by_dataset": qads_by_dataset,
        "docs_total": docs_total,
        "docs_by_dataset": docs_by_dataset,
        "modality_hint_counts": _counter(modality_hints),
        "raw_storage_kind_counts": _counter(raw_storage_kinds),
        "paths": {
            "manifest": str(manifest_path),
            "all_records": str(root / "data/processed/filtered_unified_dataset/formal_complete_current/all_records.jsonl"),
            "engineering_root": str(eng_root),
        },
    }


def build_content(stats: dict[str, object], date_text: str) -> dict[int, dict[str, list[str]]]:
    manifest: dict = stats["manifest"]  # type: ignore[assignment]
    qads_total: int = int(stats["qads_total"])  # type: ignore[arg-type]
    docs_total: int = int(stats["docs_total"])  # type: ignore[arg-type]
    qads_by_dataset: dict[str, int] = stats["qads_by_dataset"]  # type: ignore[assignment]
    docs_by_dataset: dict[str, int] = stats["docs_by_dataset"]  # type: ignore[assignment]
    modality_counts: dict[str, int] = stats["modality_hint_counts"]  # type: ignore[assignment]
    raw_storage_counts: dict[str, int] = stats["raw_storage_kind_counts"]  # type: ignore[assignment]
    paths: dict[str, str] = stats["paths"]  # type: ignore[assignment]

    datasets_in_manifest = manifest.get("datasets") or []
    exported_counts: dict[str, int] = {}
    for d in datasets_in_manifest:
        ds = d.get("dataset") or "unknown"
        exported_counts[ds] = int(d.get("exported_count") or 0)

    non_text_candidates = [
        ("docvqa", "图像（文档页）", "external_file（HF bytes 可加载）"),
        ("chartqa", "图像（图表）", "materialized_payload（blobs/*.bin）"),
        ("finragbench_v", "PDF/图像（归档成员）", "archive_member（tar.gz 内成员）"),
        ("wikitablequestions", "表格（结构化）", "materialized_payload（payload.json）"),
    ]

    non_text_lines = [
        f"• {slug}: {kind}｜QAD {qads_by_dataset.get(slug,0)}｜Doc {docs_by_dataset.get(slug,0)}｜存储 {storage}"
        for slug, kind, storage in non_text_candidates
        if (qads_by_dataset.get(slug, 0) or docs_by_dataset.get(slug, 0))
    ]

    per_ds_lines: list[str] = []
    for ds, cnt in sorted(qads_by_dataset.items(), key=lambda kv: (-kv[1], kv[0])):
        exported = exported_counts.get(ds, 0)
        per_ds_lines.append(f"• {ds}: QAD {cnt}（exported {exported}）")

    modality_line = "｜".join(
        f"{k}:{v}" for k, v in sorted(modality_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    )
    raw_storage_line = "｜".join(
        f"{k}:{v}" for k, v in sorted(raw_storage_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    )

    org_lines = [
        "• filtered_unified_dataset/formal_complete_current/",
        "  - manifest.json（全局索引）",
        "  - all_records.jsonl（统一 record 视图）",
        "  - datasets/*.jsonl（按数据集导出）",
        "  - engineering_normalized_v1/（工程版：QAD+Doc 拆分）",
        "    - qads/all_qads.jsonl（QAD 主表）",
        "    - documents/all_documents.jsonl（Doc 索引）",
        "    - raw_documents/<dataset>/<artifact>/<split>/record_*/doc_*/payload.json(+blobs)（落盘 payload）",
    ]

    schema_version = manifest.get("schema_version") or "unknown"

    return {
        1: {
            "title": ["mmRAG2.0 工程数据集进度汇报"],
            "subtitle": [f"重点：文本外模态处理 + 最终数据组织与统计（{date_text}）"],
            "notes": ["本次汇报聚焦工程数据集整理完成度，尤其是文本外模态（图像/表格/PDF）的处理与落盘形式。"],
        },
        2: {
            "title": ["工程数据集完成度概览"],
            "body": [
                f"• 当前工程导出：QAD {qads_total}｜Doc {docs_total}｜数据集 {len(qads_by_dataset)}",
                f"• filtered_unified schema: {schema_version}｜total_records: {manifest.get('total_records')}",
                f"• 关键产物：{Path(paths['engineering_root']).as_posix()}",
                f"• 关键产物：{Path(paths['manifest']).as_posix()}",
                f"• 关键产物：{Path(paths['all_records']).as_posix()}",
                f"• 文档模态（documents/all_documents.jsonl）：{modality_line}",
                f"• 原始存储（raw_storage.kind）：{raw_storage_line}",
            ],
        },
        3: {
            "title": ["文本外模态：覆盖范围"],
            "body": non_text_lines
            + ["• 目标：统一 record→documents 结构下，支持文本检索 + 图像/表格/PDF 引用与复现实验。"],
        },
        4: {
            "title": ["文本外模态：处理与落盘方式"],
            "body": [
                "• 图像（ChartQA）：raw→HF arrow→工程导出时 materialize 为 payload.json + blobs/blob_*.bin。",
                "• 图像（DocVQA）：raw→HF arrow；工程导出为 external_file 引用，运行时可解析并加载 bytes（byte_length 可追踪）。",
                "• 归档（FinRAGBench-V）：pdf_en/pdf_ch.tar.gz；documents 以 archive_member 记录成员路径，按需解包读取。",
                "• 表格（WikiTableQuestions）：table 文档落盘为结构化 payload（支持转文本/结构化渲染）。",
            ],
        },
        5: {
            "title": ["最终数据集组织形式"],
            "body": org_lines,
        },
        6: {
            "title": ["数量统计（按数据集）"],
            "body": ["• QAD 数量（engineering_normalized_v1/qads/all_qads.jsonl）："] + per_ds_lines[:10],
        },
        7: {
            "title": ["数量统计（补充）"],
            "body": per_ds_lines[10:]
            + ["• 注：exported=最终进入工程集的条目数（与 query 筛选/过滤链路绑定）。"],
        },
        8: {
            "title": ["完成度核对 & 下一步"],
            "body": [
                "• 非文本数据可访问性：DocVQA/ChartQA 可在 unified view 返回 inline_binary（非仅引用）。",
                "• 归档数据可定位：FinRAGBench-V 为 local_archive_reference（本地 tar.gz）。",
                "• 下一步 1：统一 external_file 的根目录解析（避免仅 filename 造成歧义）。",
                "• 下一步 2：为 archive_member 提供可选批量解包/缓存策略（加速训练/评测）。",
                "• 下一步 3：补充最终“发布包”形式（索引+必要 payload，或索引+可复现下载脚本）。",
            ],
        },
        9: {
            "title": ["谢谢！"],
            "subtitle": ["mmRAG2.0 工程数据集进度汇报"],
            "notes": ["谢谢老师。"],
        },
    }


# Will be populated in main().
CONTENT: dict[int, dict[str, list[str]]] = {}


def qn(tag: str) -> str:
    prefix, local = tag.split(":")
    return f"{{{NS[prefix]}}}{local}"


def find_shape_by_name(root: ET.Element, needle: str) -> ET.Element | None:
    for sp in root.findall(".//p:sp", NS):
        c_nv_pr = sp.find("./p:nvSpPr/p:cNvPr", NS)
        if c_nv_pr is not None and needle in c_nv_pr.get("name", ""):
            return sp
    return None


def clone_child(parent: ET.Element, child_tag: str) -> ET.Element | None:
    child = parent.find(child_tag, NS)
    return copy.deepcopy(child) if child is not None else None


def replace_textbox_paragraphs(sp: ET.Element, paragraphs: list[str]) -> None:
    tx_body = sp.find("./p:txBody", NS)
    if tx_body is None:
        return

    body_pr = clone_child(tx_body, "a:bodyPr")
    lst_style = clone_child(tx_body, "a:lstStyle")
    sample_par = tx_body.find("a:p", NS)
    sample_ppr = clone_child(sample_par, "a:pPr") if sample_par is not None else None
    sample_rpr = None
    if sample_par is not None:
        sample_run = sample_par.find("a:r", NS)
        if sample_run is not None:
            sample_rpr = clone_child(sample_run, "a:rPr")
    sample_end = clone_child(sample_par, "a:endParaRPr") if sample_par is not None else None

    tx_body.clear()
    if body_pr is not None:
        tx_body.append(body_pr)
    if lst_style is not None:
        tx_body.append(lst_style)

    for text in paragraphs:
        p = ET.Element(qn("a:p"))
        if sample_ppr is not None:
            p.append(copy.deepcopy(sample_ppr))
        r = ET.SubElement(p, qn("a:r"))
        if sample_rpr is not None:
            r.append(copy.deepcopy(sample_rpr))
        t = ET.SubElement(r, qn("a:t"))
        t.text = text
        if sample_end is not None:
            p.append(copy.deepcopy(sample_end))
        else:
            ET.SubElement(p, qn("a:endParaRPr"))
        tx_body.append(p)


def update_date_fields(root: ET.Element, new_date: str) -> None:
    for fld in root.findall(".//a:fld", NS):
        if fld.get("type", "").startswith("datetime"):
            t = fld.find("a:t", NS)
            if t is not None:
                t.text = new_date


def fill_slide(xml_bytes: bytes, slide_number: int, date_text: str) -> bytes:
    root = ET.fromstring(xml_bytes)
    spec = CONTENT.get(slide_number)
    if spec is None:
        return xml_bytes

    title_shape = find_shape_by_name(root, "标题")
    subtitle_shape = find_shape_by_name(root, "副标题")
    body_shape = find_shape_by_name(root, "内容占位符")

    if title_shape is not None and "title" in spec:
        replace_textbox_paragraphs(title_shape, spec["title"])
    if subtitle_shape is not None and "subtitle" in spec:
        replace_textbox_paragraphs(subtitle_shape, spec["subtitle"])
    if body_shape is not None and "body" in spec:
        replace_textbox_paragraphs(body_shape, spec["body"])

    update_date_fields(root, date_text)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def fill_notes(xml_bytes: bytes, slide_number: int) -> bytes:
    root = ET.fromstring(xml_bytes)
    spec = CONTENT.get(slide_number)
    if spec is None or "notes" not in spec:
        return xml_bytes

    notes_shape = find_shape_by_name(root, "备注占位符")
    if notes_shape is not None:
        replace_textbox_paragraphs(notes_shape, spec["notes"])
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    template = root / "tempfiles/开题报告.pptx"

    now = datetime.now()
    date_text = f"{now.year}/{now.month}/{now.day}"

    stats = build_stats(root)
    global CONTENT
    CONTENT = build_content(stats, date_text)

    output = root / f"outputs/ppt/mmrag_progress_from_template_{now.date().isoformat()}.pptx"
    outline = root / f"outputs/ppt/mmrag_progress_from_template_{now.date().isoformat()}_outline.md"
    output.parent.mkdir(parents=True, exist_ok=True)

    with ZipFile(template) as zin, ZipFile(output, "w", ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("ppt/slides/slide") and item.filename.endswith(".xml"):
                slide_num = int(item.filename.rsplit("slide", 1)[1].split(".xml")[0])
                data = fill_slide(data, slide_num, date_text)
            elif item.filename.startswith("ppt/notesSlides/notesSlide") and item.filename.endswith(".xml"):
                slide_num = int(item.filename.rsplit("notesSlide", 1)[1].split(".xml")[0])
                data = fill_notes(data, slide_num)
            zout.writestr(item, data)

    outline_lines = ["# Template-based mmRAG Progress PPT", ""]
    for slide_num in range(1, 10):
        spec = CONTENT[slide_num]
        outline_lines.append(f"## Slide {slide_num}")
        outline_lines.extend(f"- {line}" for line in spec.get("title", []))
        outline_lines.extend(f"- {line}" for line in spec.get("subtitle", []))
        outline_lines.extend(f"- {line}" for line in spec.get("body", []))
        outline_lines.append("")
    outline.write_text("\n".join(outline_lines), encoding="utf-8")

    print(output)
    print(outline)


if __name__ == "__main__":
    main()

