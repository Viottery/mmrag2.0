#!/usr/bin/env python3
"""Generate a simple PPTX progress deck without external dependencies."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile


NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CP = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
NS_DC = "http://purl.org/dc/elements/1.1/"
NS_DCTERMS = "http://purl.org/dc/terms/"
NS_DCMITYPE = "http://purl.org/dc/dcmitype/"
NS_XSI = "http://www.w3.org/2001/XMLSchema-instance"
NS_VT = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"

SLIDE_CX = 12 * 914400
SLIDE_CY = 7_620_000


SLIDES = [
    {
        "title": "mmRAG2.0 毕设阶段进度汇报",
        "lines": [
            "面向真实知识环境的 RAG 评测集构建",
            "当前重点：数据部署、边界确认、Query 筛选",
            "更新时间：2026-03-23",
        ],
    },
    {
        "title": "数据集部署情况",
        "lines": [
            "本地已部署数据约 341G，已登记 34 个 artifact。",
            "当前状态：ready 33 / manual 1；standardized 14 / raw 12。",
            "已可直接结构化读取的主力数据包括 BioASQ、DocVQA、ChartQA、SciFact 等。",
            "housing_qa、natural_questions、mrag_bench、omnieval 等 raw 快照已可接入分析。",
            "目前仅 chemlit_qa 仍是待补齐的数据缺口。",
        ],
    },
    {
        "title": "边界确认方法设计",
        "lines": [
            "先做 first-pass analysis，观察字段、长度分布、主题词和噪声模式。",
            "再做 lexical bucketing + 均匀抽样，兼顾头部和长尾，控制分析成本。",
            "将 question + answer + title + snippet 组成联合语义输入，做 embedding 和聚类。",
            "最后结合 cluster 关键词和代表性样例，人工归纳数据集边界。",
            "原因：cluster 只是证据，不是边界本身，最终需要人工保证语义纯度。",
        ],
    },
    {
        "title": "边界确认效果",
        "lines": [
            "HousingQA：可恢复 eviction、service、court、writ 等清晰主题簇。",
            "Natural Questions：在超大规模开放域数据中也能恢复 entertainment、science、sports 等语义簇。",
            "DocVQA：暴露出 source、https、n/a 等 OCR 与模板噪声问题。",
            "结论：当前流程既能发现主干主题，也能识别边缘内容和脏数据风险。",
        ],
    },
    {
        "title": "筛选方法设计",
        "lines": [
            "在边界确定后，对全量 query 做 keep / review / drop 三分类。",
            "当前 demo 采用三段式：hard rules、positive/negative group scoring、prototype margin。",
            "目标是保留全量扫描能力、保持可解释性，并尽量不依赖大模型。",
            "正式方向已明确为 family-level calibration + dataset-level overlay。",
            "第二阶段 query independence 将在第一阶段候选集上再做抽样判断。",
        ],
    },
    {
        "title": "筛选效果",
        "lines": [
            "HousingQA：全量 9297 条，keep 8013 / review 699 / drop 585。",
            "说明方法能保留驱逐程序相关核心 query，并排除边缘但不属于目标边界的问题。",
            "Natural Questions：全量 323033 条，keep 6934 / review 30227 / drop 285872。",
            "说明方法在超大规模开放域数据中也有较强的边界收缩能力。",
        ],
    },
    {
        "title": "后续计划",
        "lines": [
            "继续推进大规模数据处理和更多数据集接入。",
            "建立 family 级别的参数校准和 dataset overlay。",
            "补充分组相关性标注与小规模 calibration 集。",
            "引入第二阶段 query independence 判断。",
            "最终报告 boundary pass rate、independence pass rate 和 effective usable yield。",
        ],
    },
]


def xml_decl(body: str) -> str:
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + body


def rels_xml(rels: list[tuple[str, str, str]]) -> str:
    items = []
    for rel_id, rel_type, target in rels:
        items.append(
            f'  <Relationship Id="{rel_id}" Type="{rel_type}" Target="{target}"/>'
        )
    body = f'<Relationships xmlns="{NS_REL}">\n' + "\n".join(items) + "\n</Relationships>\n"
    return xml_decl(body)


def text_run(text: str, size: int, color: str, bold: bool = False) -> str:
    bold_attr = ' b="1"' if bold else ""
    return (
        f"<a:r>"
        f'<a:rPr lang="zh-CN" sz="{size}"{bold_attr}>'
        f"<a:solidFill><a:srgbClr val=\"{color}\"/></a:solidFill>"
        f'<a:latin typeface="Aptos"/>'
        f'<a:ea typeface="Microsoft YaHei"/>'
        f'<a:cs typeface="Aptos"/>'
        f"</a:rPr>"
        f"<a:t>{escape(text)}</a:t>"
        f"</a:r>"
    )


def paragraph(text: str, size: int, color: str, bold: bool = False) -> str:
    return (
        "<a:p>"
        '<a:pPr algn="l"/>'
        f"{text_run(text, size=size, color=color, bold=bold)}"
        f'<a:endParaRPr lang="zh-CN" sz="{size}"/>'
        "</a:p>"
    )


def textbox(
    shape_id: int,
    name: str,
    x: int,
    y: int,
    cx: int,
    cy: int,
    paragraphs: list[str],
    size: int,
    color: str,
    bold_first: bool = False,
) -> str:
    para_xml = []
    for idx, line in enumerate(paragraphs):
        para_xml.append(paragraph(line, size=size, color=color, bold=bold_first and idx == 0))
    return f"""
    <p:sp>
      <p:nvSpPr>
        <p:cNvPr id="{shape_id}" name="{escape(name)}"/>
        <p:cNvSpPr txBox="1"/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm>
          <a:off x="{x}" y="{y}"/>
          <a:ext cx="{cx}" cy="{cy}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:noFill/>
        <a:ln><a:noFill/></a:ln>
      </p:spPr>
      <p:txBody>
        <a:bodyPr wrap="square" anchor="t" rtlCol="0"/>
        <a:lstStyle/>
        {''.join(para_xml)}
      </p:txBody>
    </p:sp>
    """


def rect(shape_id: int, name: str, x: int, y: int, cx: int, cy: int, fill: str) -> str:
    return f"""
    <p:sp>
      <p:nvSpPr>
        <p:cNvPr id="{shape_id}" name="{escape(name)}"/>
        <p:cNvSpPr/>
        <p:nvPr/>
      </p:nvSpPr>
      <p:spPr>
        <a:xfrm>
          <a:off x="{x}" y="{y}"/>
          <a:ext cx="{cx}" cy="{cy}"/>
        </a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>
        <a:ln><a:noFill/></a:ln>
      </p:spPr>
      <p:style>
        <a:lnRef idx="0"><a:schemeClr val="accent1"/></a:lnRef>
        <a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef>
        <a:effectRef idx="0"><a:schemeClr val="accent1"/></a:effectRef>
        <a:fontRef idx="minor"><a:schemeClr val="lt1"/></a:fontRef>
      </p:style>
      <p:txBody>
        <a:bodyPr/>
        <a:lstStyle/>
        <a:p><a:endParaRPr lang="zh-CN"/></a:p>
      </p:txBody>
    </p:sp>
    """


def slide_xml(title: str, lines: list[str], slide_num: int) -> str:
    title_box = textbox(
        shape_id=3,
        name=f"Title {slide_num}",
        x=640080,
        y=420000,
        cx=9_800_000,
        cy=800000,
        paragraphs=[title],
        size=2800,
        color="0F172A",
        bold_first=True,
    )
    body_box = textbox(
        shape_id=4,
        name=f"Body {slide_num}",
        x=760000,
        y=1_450_000,
        cx=10_650_000,
        cy=4_850_000,
        paragraphs=lines,
        size=1900,
        color="1F2937",
    )
    footer = textbox(
        shape_id=5,
        name=f"Footer {slide_num}",
        x=760000,
        y=6_620_000,
        cx=10_650_000,
        cy=250000,
        paragraphs=[f"mmRAG2.0 progress deck | Slide {slide_num}"],
        size=1000,
        color="64748B",
    )
    accent_bar = rect(
        shape_id=2,
        name="Accent Bar",
        x=0,
        y=0,
        cx=SLIDE_CX,
        cy=260000,
        fill="2563EB",
    )
    body = f"""
<p:sld xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" cy="0"/>
        </a:xfrm>
      </p:grpSpPr>
      {accent_bar}
      {title_box}
      {body_box}
      {footer}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr>
    <a:masterClrMapping/>
  </p:clrMapOvr>
</p:sld>
"""
    return xml_decl(body)


def content_types_xml(slide_count: int) -> str:
    slide_overrides = "\n".join(
        f'  <Override PartName="/ppt/slides/slide{i}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, slide_count + 1)
    )
    body = f"""
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>
  <Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>
  <Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
{slide_overrides}
</Types>
"""
    return xml_decl(body)


def root_rels_xml() -> str:
    rels = [
        ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument", "ppt/presentation.xml"),
        ("rId2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml"),
        ("rId3", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties", "docProps/app.xml"),
    ]
    return rels_xml(rels)


def app_xml(slide_titles: list[str]) -> str:
    titles = "\n".join(f"      <vt:lpstr>{escape(title)}</vt:lpstr>" for title in slide_titles)
    body = f"""
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
            xmlns:vt="{NS_VT}">
  <Application>OpenAI Codex</Application>
  <PresentationFormat>Custom</PresentationFormat>
  <Slides>{len(slide_titles)}</Slides>
  <Notes>0</Notes>
  <HiddenSlides>0</HiddenSlides>
  <MMClips>0</MMClips>
  <ScaleCrop>false</ScaleCrop>
  <HeadingPairs>
    <vt:vector size="2" baseType="variant">
      <vt:variant><vt:lpstr>Slides</vt:lpstr></vt:variant>
      <vt:variant><vt:i4>{len(slide_titles)}</vt:i4></vt:variant>
    </vt:vector>
  </HeadingPairs>
  <TitlesOfParts>
    <vt:vector size="{len(slide_titles)}" baseType="lpstr">
{titles}
    </vt:vector>
  </TitlesOfParts>
  <Company>OpenAI</Company>
  <LinksUpToDate>false</LinksUpToDate>
  <SharedDoc>false</SharedDoc>
  <HyperlinksChanged>false</HyperlinksChanged>
  <AppVersion>16.0000</AppVersion>
</Properties>
"""
    return xml_decl(body)


def core_xml() -> str:
    created = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    body = f"""
<cp:coreProperties xmlns:cp="{NS_CP}"
                   xmlns:dc="{NS_DC}"
                   xmlns:dcterms="{NS_DCTERMS}"
                   xmlns:dcmitype="{NS_DCMITYPE}"
                   xmlns:xsi="{NS_XSI}">
  <dc:title>mmRAG2.0 毕设阶段进度汇报</dc:title>
  <dc:subject>RAG benchmark progress</dc:subject>
  <dc:creator>OpenAI Codex</dc:creator>
  <cp:keywords>mmRAG,RAG benchmark,boundary filtering</cp:keywords>
  <dc:description>Progress slides for mmRAG2.0 thesis report.</dc:description>
  <cp:lastModifiedBy>OpenAI Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{created}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{created}</dcterms:modified>
</cp:coreProperties>
"""
    return xml_decl(body)


def presentation_xml(slide_count: int) -> str:
    slide_ids = "\n".join(
        f'    <p:sldId id="{255 + i}" r:id="rId{i + 1}"/>'
        for i in range(1, slide_count + 1)
    )
    body = f"""
<p:presentation xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">
  <p:sldMasterIdLst>
    <p:sldMasterId id="2147483648" r:id="rId{slide_count + 1}"/>
  </p:sldMasterIdLst>
  <p:sldIdLst>
{slide_ids}
  </p:sldIdLst>
  <p:sldSz cx="{SLIDE_CX}" cy="{SLIDE_CY}" type="screen16x9"/>
  <p:notesSz cx="6858000" cy="9144000"/>
  <p:defaultTextStyle/>
</p:presentation>
"""
    return xml_decl(body)


def presentation_rels_xml(slide_count: int) -> str:
    rels = []
    for i in range(1, slide_count + 1):
        rels.append(
            (
                f"rId{i}",
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide",
                f"slides/slide{i}.xml",
            )
        )
    rels.extend(
        [
            (
                f"rId{slide_count + 1}",
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster",
                "slideMasters/slideMaster1.xml",
            ),
            (
                f"rId{slide_count + 2}",
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps",
                "presProps.xml",
            ),
            (
                f"rId{slide_count + 3}",
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps",
                "viewProps.xml",
            ),
            (
                f"rId{slide_count + 4}",
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles",
                "tableStyles.xml",
            ),
        ]
    )
    return rels_xml(rels)


def slide_master_xml() -> str:
    body = f"""
<p:sldMaster xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">
  <p:cSld name="Simple Master">
    <p:bg>
      <p:bgPr>
        <a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>
        <a:effectLst/>
      </p:bgPr>
    </p:bg>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm/>
      </p:grpSpPr>
      <p:sp>
        <p:nvSpPr>
          <p:cNvPr id="2" name="Title Placeholder 1"/>
          <p:cNvSpPr>
            <a:spLocks noGrp="1"/>
          </p:cNvSpPr>
          <p:nvPr>
            <p:ph type="title"/>
          </p:nvPr>
        </p:nvSpPr>
        <p:spPr/>
        <p:txBody>
          <a:bodyPr/>
          <a:lstStyle/>
          <a:p/>
        </p:txBody>
      </p:sp>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2"
            accent1="accent1" accent2="accent2" accent3="accent3"
            accent4="accent4" accent5="accent5" accent6="accent6"
            hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst>
    <p:sldLayoutId id="2147483649" r:id="rId1"/>
  </p:sldLayoutIdLst>
  <p:txStyles>
    <p:titleStyle/>
    <p:bodyStyle/>
    <p:otherStyle/>
  </p:txStyles>
</p:sldMaster>
"""
    return xml_decl(body)


def slide_master_rels_xml() -> str:
    rels = [
        ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout", "../slideLayouts/slideLayout1.xml"),
        ("rId2", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme", "../theme/theme1.xml"),
    ]
    return rels_xml(rels)


def slide_layout_xml() -> str:
    body = f"""
<p:sldLayout xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}" type="titleOnly" preserve="1">
  <p:cSld name="Title Only">
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm/>
      </p:grpSpPr>
      <p:sp>
        <p:nvSpPr>
          <p:cNvPr id="2" name="Title Placeholder 1"/>
          <p:cNvSpPr>
            <a:spLocks noGrp="1"/>
          </p:cNvSpPr>
          <p:nvPr>
            <p:ph type="title"/>
          </p:nvPr>
        </p:nvSpPr>
        <p:spPr/>
        <p:txBody>
          <a:bodyPr/>
          <a:lstStyle/>
          <a:p><a:endParaRPr/></a:p>
        </p:txBody>
      </p:sp>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr>
    <a:masterClrMapping/>
  </p:clrMapOvr>
</p:sldLayout>
"""
    return xml_decl(body)


def slide_layout_rels_xml() -> str:
    rels = [
        ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster", "../slideMasters/slideMaster1.xml")
    ]
    return rels_xml(rels)


def slide_rels_xml() -> str:
    rels = [
        ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout", "../slideLayouts/slideLayout1.xml")
    ]
    return rels_xml(rels)


def theme_xml() -> str:
    body = f"""
<a:officeStyleSheet xmlns:a="{NS_A}" name="Simple Theme">
  <a:themeElements>
    <a:clrScheme name="Simple">
      <a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>
      <a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="1F2937"/></a:dk2>
      <a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="2563EB"/></a:accent1>
      <a:accent2><a:srgbClr val="0F766E"/></a:accent2>
      <a:accent3><a:srgbClr val="DC2626"/></a:accent3>
      <a:accent4><a:srgbClr val="7C3AED"/></a:accent4>
      <a:accent5><a:srgbClr val="EA580C"/></a:accent5>
      <a:accent6><a:srgbClr val="475569"/></a:accent6>
      <a:hlink><a:srgbClr val="2563EB"/></a:hlink>
      <a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Simple">
      <a:majorFont>
        <a:latin typeface="Aptos Display"/>
        <a:ea typeface="Microsoft YaHei"/>
        <a:cs typeface="Aptos"/>
      </a:majorFont>
      <a:minorFont>
        <a:latin typeface="Aptos"/>
        <a:ea typeface="Microsoft YaHei"/>
        <a:cs typeface="Aptos"/>
      </a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="Simple">
      <a:fillStyleLst>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="accent1"/></a:solidFill>
        <a:solidFill><a:schemeClr val="accent2"/></a:solidFill>
      </a:fillStyleLst>
      <a:lnStyleLst>
        <a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>
        <a:ln w="25400"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>
        <a:ln w="38100"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>
      </a:lnStyleLst>
      <a:effectStyleLst>
        <a:effectStyle><a:effectLst/></a:effectStyle>
        <a:effectStyle><a:effectLst/></a:effectStyle>
        <a:effectStyle><a:effectLst/></a:effectStyle>
      </a:effectStyleLst>
      <a:bgFillStyleLst>
        <a:solidFill><a:schemeClr val="lt1"/></a:solidFill>
        <a:solidFill><a:schemeClr val="lt2"/></a:solidFill>
        <a:solidFill><a:schemeClr val="accent1"/></a:solidFill>
      </a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
  <a:objectDefaults/>
  <a:extraClrSchemeLst/>
</a:officeStyleSheet>
"""
    return xml_decl(body)


def pres_props_xml() -> str:
    body = f'<p:presentationPr xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}"/>\n'
    return xml_decl(body)


def view_props_xml() -> str:
    body = f"""
<p:viewPr xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}" lastView="sldView">
  <p:normalViewPr horzBarState="minimized" vertBarState="restored"/>
  <p:slideViewPr>
    <p:cSldViewPr snapToGrid="1"/>
  </p:slideViewPr>
  <p:notesTextViewPr/>
  <p:gridSpacing cx="72008" cy="72008"/>
</p:viewPr>
"""
    return xml_decl(body)


def table_styles_xml() -> str:
    body = f'<a:tblStyleLst xmlns:a="{NS_A}" def=""/>\n'
    return xml_decl(body)


def outline_markdown(slides: list[dict[str, object]]) -> str:
    lines = ["# mmRAG2.0 毕设阶段进度汇报", ""]
    for idx, slide in enumerate(slides, start=1):
        lines.append(f"## Slide {idx}｜{slide['title']}")
        lines.append("")
        for item in slide["lines"]:
            lines.append(f"- {item}")
        lines.append("")
    return "\n".join(lines)


def validate_xml_package(pptx_path: Path) -> None:
    import xml.etree.ElementTree as ET

    with ZipFile(pptx_path) as zf:
        for name in zf.namelist():
            if name.endswith(".xml") or name.endswith(".rels"):
                ET.fromstring(zf.read(name))


def build_pptx(output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    slide_titles = [slide["title"] for slide in SLIDES]

    with ZipFile(output_path, "w", ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml(len(SLIDES)))
        zf.writestr("_rels/.rels", root_rels_xml())
        zf.writestr("docProps/app.xml", app_xml(slide_titles))
        zf.writestr("docProps/core.xml", core_xml())
        zf.writestr("ppt/presentation.xml", presentation_xml(len(SLIDES)))
        zf.writestr("ppt/_rels/presentation.xml.rels", presentation_rels_xml(len(SLIDES)))
        zf.writestr("ppt/presProps.xml", pres_props_xml())
        zf.writestr("ppt/viewProps.xml", view_props_xml())
        zf.writestr("ppt/tableStyles.xml", table_styles_xml())
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master_xml())
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels_xml())
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout_xml())
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels_xml())
        zf.writestr("ppt/theme/theme1.xml", theme_xml())
        for i, slide in enumerate(SLIDES, start=1):
            zf.writestr(f"ppt/slides/slide{i}.xml", slide_xml(slide["title"], slide["lines"], i))
            zf.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", slide_rels_xml())


def main() -> None:
    output_dir = Path("outputs/ppt")
    pptx_path = output_dir / "mmrag_progress_2026-03-23.pptx"
    outline_path = output_dir / "mmrag_progress_2026-03-23_outline.md"
    build_pptx(pptx_path)
    validate_xml_package(pptx_path)
    outline_path.write_text(outline_markdown(SLIDES), encoding="utf-8")
    print(pptx_path)
    print(outline_path)


if __name__ == "__main__":
    main()
