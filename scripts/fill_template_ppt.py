#!/usr/bin/env python3
"""Fill a user-provided PPTX template with mmRAG progress content."""

from __future__ import annotations

import copy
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


CONTENT = {
    1: {
        "title": ["面向真实知识环境的 RAG 评测集构建"],
        "subtitle": ["mmRAG2.0 毕设阶段进度汇报", "匡亚明学院 徐川 221240097", "指导老师：程龚"],
        "notes": [
            "各位老师好，我本阶段的工作围绕 mmRAG2.0 展开，目标是构建一个贴近真实知识环境的 RAG 评测集。",
            "这一阶段我主要推进了三部分内容，分别是数据集部署、边界确认方法，以及在边界确定后的 query 筛选流程。",
            "下面我按照这条主线，简要汇报当前已经完成的工作和下一步计划。",
        ],
    },
    2: {
        "title": ["数据集部署情况"],
        "body": [
            "• 本地已部署数据约 341G，已登记 34 个 artifact。",
            "• 当前状态：ready 33 / manual 1；standardized 14 / raw 12。",
            "• 已可直接结构化读取的主力数据包括 BioASQ、DocVQA、ChartQA、SciFact 等。",
            "• housing_qa、natural_questions、mrag_bench、omnieval 等 raw 快照已可接入分析。",
            "• 目前仅 chemlit_qa 仍是待补齐的数据缺口。",
        ],
        "notes": [
            "首先是数据部署情况。目前本地已经整理了大约 341G 数据，并完成了 34 个 artifact 的登记和状态审计。",
            "其中有一部分数据已经可以直接结构化读取，另一部分虽然仍然保留原始快照形式，但已经能够通过统一入口接入后续分析流程。",
            "也就是说，项目的数据侧已经从之前的零散下载，推进到了统一注册、统一访问和可批量处理的阶段，这为后面的边界分析和筛选实验提供了基础。",
        ],
    },
    3: {
        "title": ["边界确认方法设计"],
        "body": [
            "• 先做 first-pass analysis，观察字段、长度分布、主题词和噪声模式。",
            "• 再做 lexical bucketing + 均匀抽样，兼顾头部和长尾，控制分析成本。",
            "• 将 question + answer + title + snippet 组成联合语义输入，做 embedding 和聚类。",
            "• 最后结合 cluster 关键词和代表性样例，人工归纳数据集边界。",
            "• 原因：cluster 只是证据，不是边界本身，最终需要人工保证语义纯度。",
        ],
        "notes": [
            "边界确认这部分，我采用的是先观察、再聚类、最后人工归纳的思路。",
            "具体做法是，先通过 first-pass analysis 了解数据字段、主题词和噪声模式，再通过 lexical bucketing 和均匀抽样控制成本，同时覆盖头部和长尾样本。",
            "随后把 question、answer、title 和 snippet 组合成联合语义输入，做 embedding 和聚类分析。",
            "这里聚类的作用不是直接等于边界，而是提供证据，最后仍然由人工来归纳数据集真正的功能边界，这样可解释性会更强。",
        ],
    },
    4: {
        "title": ["边界确认效果"],
        "body": [
            "• HousingQA：可恢复 eviction、service、court、writ 等清晰主题簇。",
            "• Natural Questions：在超大规模开放域数据中也能恢复 entertainment、science、sports 等语义簇。",
            "• DocVQA：暴露出 source、https、n/a 等 OCR 与模板噪声问题。",
            "• 结论：当前流程既能发现主干主题，也能识别边缘内容和脏数据风险。",
        ],
        "notes": [
            "从目前的结果来看，这套边界确认流程在不同类型数据上都能给出有效反馈。",
            "比如在 HousingQA 上，可以恢复出 eviction、service、court 这些很清晰的主题簇，说明方法能够支持稳定边界的识别。",
            "在 Natural Questions 这种超大规模开放域数据上，也能够分离出 entertainment、science、sports 等语义簇，说明流程具有一定可扩展性。",
            "另外在 DocVQA 上，我也观察到了 source、https、n/a 这一类明显的 OCR 和模板噪声，这说明这个流程不仅能看边界，也能发现数据清洗风险。",
        ],
    },
    5: {
        "title": ["筛选方法设计"],
        "body": [
            "• 在边界确定后，对全量 query 做 keep / review / drop 三分类。",
            "• 当前 demo 采用三段式：hard rules、positive/negative group scoring、prototype margin。",
            "• 目标是保留全量扫描能力、保持可解释性，并尽量不依赖大模型。",
            "• 正式方向已明确为 family-level calibration + dataset-level overlay。",
            "• 第二阶段 query independence 将在第一阶段候选集上再做抽样判断。",
        ],
        "notes": [
            "在边界确定之后，下一步就是做 query 的筛选，也就是从原始数据里筛出更适合进入评测集的候选问题。",
            "当前 demo 采用的是三段式设计，分别是 hard rules、positive 和 negative group 的加权打分，以及 prototype margin。",
            "这样设计的原因是，希望它既能支持全量扫描，又保持较强的可解释性，同时尽量减少对大模型的依赖，避免成本过高。",
            "后续正式版本会进一步做 family-level calibration，再叠加 dataset overlay，使参数迁移更稳定。",
        ],
    },
    6: {
        "title": ["筛选效果"],
        "body": [
            "• HousingQA：全量 9297 条，keep 8013 / review 699 / drop 585。",
            "• 说明方法能保留驱逐程序相关核心 query，并排除边缘但不属于目标边界的问题。",
            "• Natural Questions：全量 323033 条，keep 6934 / review 30227 / drop 285872。",
            "• 说明方法在超大规模开放域数据中也有较强的边界收缩能力。",
        ],
        "notes": [
            "从筛选结果来看，当前 demo 已经体现出比较明确的区分能力。",
            "在 HousingQA 上，它能够保留驱逐程序相关的核心 query，同时把与主题相邻但并不属于目标边界的问题筛出去。",
            "在 Natural Questions 上，即使面对三十多万条开放域数据，方法也能把候选范围明显压缩下来，说明它在大规模数据上也具备一定的边界收缩能力。",
            "因此目前这套筛选流程已经具备初步的工程可运行性，也为后续正式评测集构建提供了基础。",
        ],
    },
    7: {
        "title": ["后续计划"],
        "body": [
            "• 继续推进大规模数据处理和更多数据集接入。",
            "• 建立 family 级别的参数校准和 dataset overlay。",
            "• 补充分组相关性标注与小规模 calibration 集。",
            "• 引入第二阶段 query independence 判断。",
            "• 最终报告 boundary pass rate、independence pass rate 和 effective usable yield。",
        ],
        "notes": [
            "下一阶段我主要会继续推进四部分工作。",
            "第一，是继续做更大规模的数据处理，并接入更多数据集；第二，是完善 family 级别的参数校准，以及分组相关性标注。",
            "第三，是把第二阶段的 query independence 判断接进流程里，使筛选结果更接近最终可用 query。",
            "最后，我希望能够基于这套流程，逐步报告 boundary pass rate、independence pass rate 和 effective usable yield 这些更完整的指标。",
        ],
    },
    8: {
        "title": ["当前总结"],
        "body": [
            "• 已完成数据统一接入、边界确认流程和可运行的筛选 demo。",
            "• 当前方法已经在中等规模、超大规模和困难数据上完成初步验证。",
            "• 边界确认和 query 筛选正在从 demo 走向正式科研版流程。",
            "• 现阶段的核心目标，是把这些流程转化为可用的 RAG 评测集构建方案。",
        ],
        "notes": [
            "最后总结一下，目前我已经完成了数据统一接入、边界确认方法，以及可运行的筛选 demo 的初步实现。",
            "这些工作已经在中等规模数据、超大规模开放域数据，以及带有明显噪声的数据上做了初步验证。",
            "接下来我会把这些流程进一步 formalize，让它们真正服务于 mmRAG2.0 的评测集构建，而不只是停留在实验性 demo 阶段。",
        ],
    },
    9: {
        "title": ["谢谢！"],
        "subtitle": ["面向真实知识环境的 RAG 评测集构建", "匡亚明学院 徐川 221240097"],
        "notes": ["谢谢老师。"],
    },
}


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
    template = Path("tempfiles/开题报告.pptx")
    output = Path("outputs/ppt/mmrag_progress_from_template_2026-03-23.pptx")
    outline = Path("outputs/ppt/mmrag_progress_from_template_2026-03-23_outline.md")
    output.parent.mkdir(parents=True, exist_ok=True)

    date_text = "2026/3/23"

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
