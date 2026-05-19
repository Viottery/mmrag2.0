#!/usr/bin/env python3
"""Build a Word docx from the local njuthesis LaTeX source.

This intentionally does not modify any LaTeX source file.  It creates a new
docx by reusing the provided Word template package and replacing only the main
document body.
"""

from __future__ import annotations

import html
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "assets" / "word_specs" / "17-南京大学本科毕业论文模板【WORD版本】2026届更新.docx"
OUT = ROOT / "thesis_word.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        i = 0
        cut = len(line)
        while True:
            j = line.find("%", i)
            if j < 0:
                break
            if j == 0 or line[j - 1] != "\\":
                cut = j
                break
            i = j + 1
        out.append(line[:cut])
    return "\n".join(out)


def read_tex(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def expand_inputs(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        name = match.group(2).strip()
        path = ROOT / name
        if path.suffix == "":
            path = path.with_suffix(".tex")
        if not path.exists():
            return ""
        return "\n" + expand_inputs(read_tex(path)) + "\n"

    pattern = re.compile(r"\\(include|input)\{([^}]+)\}")
    prev = None
    while prev != text:
        prev = text
        text = pattern.sub(repl, text)
    return text


def find_braced(text: str, start: int) -> tuple[str, int]:
    assert text[start] == "{"
    depth = 0
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "{" and (i == 0 or text[i - 1] != "\\"):
            depth += 1
        elif ch == "}" and (i == 0 or text[i - 1] != "\\"):
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i + 1
    return text[start + 1 :], len(text)


def parse_setup_info() -> dict[str, str]:
    setup = read_tex(ROOT / "njuthesis-setup.def")
    block_match = re.search(r"\\njusetup\[info\]\{", setup)
    info: dict[str, str] = {}
    if not block_match:
        return info
    block, _ = find_braced(setup, block_match.end() - 1)
    block = strip_comments(block)
    for key in [
        "title",
        "title*",
        "author",
        "author*",
        "student-id",
        "department",
        "major",
        "supervisor",
        "keywords",
        "keywords*",
        "grade",
    ]:
        m = re.search(rf"(?m)^\s*{re.escape(key)}\s*=\s*\{{", block)
        if m:
            val, _ = find_braced(block, m.end() - 1)
            info[key] = clean_latex_inline(val)
    return info


def latex_accents(text: str) -> str:
    replacements = {
        r"{\"{u}}": "ü",
        r"{\"{a}}": "ä",
        r"{\"{o}}": "ö",
        r"{\'{e}}": "é",
        r"{\'{u}}": "ú",
        r"{\`{e}}": "è",
        r"{-}": "-",
        r"\_": "_",
        r"\&": "&",
        r"\%": "%",
    }
    for a, b in replacements.items():
        text = text.replace(a, b)
    text = re.sub(r"\\[\"'`]\{([^}])\}", r"\1", text)
    return text


def clean_latex_inline(text: str, cite_numbers: dict[str, int] | None = None, refs: dict[str, str] | None = None) -> str:
    cite_numbers = cite_numbers or {}
    refs = refs or {}
    text = latex_accents(text)
    text = text.replace("~", "")
    text = text.replace("\\\\", "\n")
    text = re.sub(r"\\parencite\{([^}]+)\}", lambda m: "[" + ",".join(str(cite_numbers.get(k.strip(), "?")) for k in m.group(1).split(",")) + "]", text)
    text = re.sub(r"\\(?:cite|textcite)\{([^}]+)\}", lambda m: "[" + ",".join(str(cite_numbers.get(k.strip(), "?")) for k in m.group(1).split(",")) + "]", text)
    text = re.sub(r"\\(?:ref|autoref)\{([^}]+)\}", lambda m: refs.get(m.group(1), m.group(1)), text)
    text = re.sub(r"\\(texttt|emph|textbf|textit|mathrm|mathbf)\{([^{}]*)\}", r"\2", text)
    text = re.sub(r"\\(?:LaTeX|TeX)\b", "LaTeX", text)
    text = re.sub(r"\\tau\b", "τ", text)
    text = re.sub(r"\\mathrm\{([^{}]+)\}", r"\1", text)
    text = re.sub(r"\$([^$]+)\$", lambda m: clean_math(m.group(1)), text)
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?", "", text)
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return text.strip()


def clean_math(text: str) -> str:
    text = text.replace(r"\mathrm{accuracy}", "accuracy")
    text = re.sub(r"\\mathrm\{([^{}]+)\}", r"\1", text)
    text = text.replace(r"\tau", "τ")
    text = text.replace(r"\ge", "≥").replace(r"\le", "≤")
    text = text.replace(r"\{", "{").replace(r"\}", "}")
    text = re.sub(r"\\[a-zA-Z]+", "", text)
    return text.strip()


def parse_bib_entries(bib_path: Path) -> dict[str, dict[str, str]]:
    text = bib_path.read_text(encoding="utf-8")
    entries: dict[str, dict[str, str]] = {}
    i = 0
    while True:
        m = re.search(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text[i:])
        if not m:
            break
        start = i + m.start()
        body_start = i + m.end()
        body, end = find_braced(text, text.find("{", start))
        key = m.group(2)
        fields: dict[str, str] = {"type": m.group(1)}
        for fm in re.finditer(r"(?ms)^\s*([A-Za-z]+)\s*=\s*\{", body):
            val, _ = find_braced(body, fm.end() - 1)
            fields[fm.group(1).lower()] = clean_latex_inline(val)
        entries[key] = fields
        i = end
    return entries


def collect_citations(text: str) -> dict[str, int]:
    order: list[str] = []
    for m in re.finditer(r"\\(?:paren)?cite\{([^}]+)\}", text):
        for key in m.group(1).split(","):
            key = key.strip()
            if key and key not in order:
                order.append(key)
    return {key: idx + 1 for idx, key in enumerate(order)}


def collect_refs(text: str) -> dict[str, str]:
    refs: dict[str, str] = {}
    table_no = 0
    fig_no = 0
    for m in re.finditer(r"\\begin\{(table|figure)\}.*?\\end\{\1\}", text, flags=re.S):
        block = m.group(0)
        label = re.search(r"\\label\{([^}]+)\}", block)
        if not label:
            continue
        if m.group(1) == "table":
            table_no += 1
            refs[label.group(1)] = str(table_no)
        else:
            fig_no += 1
            refs[label.group(1)] = str(fig_no)
    return refs


def bibliography(cite_numbers: dict[str, int], bib_entries: dict[str, dict[str, str]]) -> list[str]:
    out = []
    for key, num in sorted(cite_numbers.items(), key=lambda kv: kv[1]):
        e = bib_entries.get(key, {})
        author = re.sub(r"\s+and\s+", ", ", e.get("author", ""))
        title = e.get("title", key)
        year = e.get("year", "")
        venue = e.get("journaltitle") or e.get("journal") or e.get("booktitle", "")
        url = e.get("doi") or e.get("url", "")
        parts = [f"[{num}]"]
        if author:
            parts.append(author + ".")
        parts.append(title + ".")
        if venue:
            parts.append(venue + ".")
        if year:
            parts.append(year + ".")
        if url:
            parts.append(url + ".")
        out.append(" ".join(parts))
    return out


@dataclass
class DocItem:
    kind: str
    text: str = ""
    level: int = 0
    rows: list[list[str]] | None = None


def parse_tabular(block: str, cites: dict[str, int], refs: dict[str, str]) -> tuple[str, list[list[str]]]:
    cap = ""
    cm = re.search(r"\\caption\{", block)
    if cm:
        cap, _ = find_braced(block, cm.end() - 1)
        cap = clean_latex_inline(cap, cites, refs)
    begin = re.search(r"\\begin\{tabular\}", block)
    if not begin:
        return cap, []
    spec_start = block.find("{", begin.end())
    if spec_start < 0:
        return cap, []
    _, content_start = find_braced(block, spec_start)
    end = block.find(r"\end{tabular}", content_start)
    if end < 0:
        return cap, []
    body = block[content_start:end]
    rows = []
    for raw in re.split(r"\\\\", body):
        raw = raw.strip()
        raw = re.sub(r"\\(toprule|midrule|bottomrule|hline)\b", "", raw).strip()
        if not raw:
            continue
        raw = re.sub(r"\\multicolumn\{\d+\}\{[^}]*\}\{([^{}]*)\}", r"\1", raw)
        cells = [clean_latex_inline(c, cites, refs) for c in raw.split("&")]
        if any(cells):
            rows.append(cells)
    width = max((len(r) for r in rows), default=0)
    for row in rows:
        row.extend([""] * (width - len(row)))
    return cap, rows


def extract_environment(text: str, env: str, start: int) -> tuple[str, int]:
    begin = re.search(rf"\\begin\{{{re.escape(env)}\}}(?:\[[^\]]*\])?", text[start:])
    if not begin:
        return "", start
    b = start + begin.start()
    e_match = re.search(rf"\\end\{{{re.escape(env)}\}}", text[b:])
    if not e_match:
        return text[b:], len(text)
    e = b + e_match.end()
    return text[b:e], e


def parse_document(text: str, cites: dict[str, int], refs: dict[str, str], bib_entries: dict[str, dict[str, str]]) -> list[DocItem]:
    items: list[DocItem] = []
    text = re.sub(r"\\maketitle", "\n@@MAKETITLE@@\n", text)
    text = re.sub(r"\\tableofcontents", "\n@@TOC@@\n", text)
    text = re.sub(r"\\printbibliography", "\n@@BIB@@\n", text)
    text = re.sub(r"\\appendix", "\n@@APPENDIX@@\n", text)
    pos = 0
    para: list[str] = []
    in_appendix = False

    def flush() -> None:
        nonlocal para
        txt = clean_latex_inline("\n".join(para), cites, refs)
        if txt:
            for part in txt.split("\n"):
                if part.strip():
                    items.append(DocItem("p", part.strip()))
        para = []

    token_re = re.compile(
        r"@@(?:MAKETITLE|TOC|BIB|APPENDIX)@@|\\(chapter|section|subsection)\{",
        re.S,
    )
    while pos < len(text):
        env_m = re.search(r"\\begin\{(abstract\*?|acknowledgement|table|figure|enumerate|itemize)\}", text[pos:])
        tok_m = token_re.search(text[pos:])
        next_m = None
        if env_m and (not tok_m or env_m.start() < tok_m.start()):
            next_m = ("env", env_m)
        elif tok_m:
            next_m = ("tok", tok_m)
        if not next_m:
            para.append(text[pos:])
            break
        kind, m = next_m
        start = pos + m.start()
        para.append(text[pos:start])
        flush()
        if kind == "tok":
            token = m.group(0)
            pos = pos + m.end()
            if token == "@@MAKETITLE@@":
                items.append(DocItem("cover"))
            elif token == "@@TOC@@":
                items.append(DocItem("h", "目录", 1))
                for hm in re.finditer(r"\\(chapter|section|subsection)\{([^{}]+)\}", text):
                    level = {"chapter": 1, "section": 2, "subsection": 3}[hm.group(1)]
                    title = clean_latex_inline(hm.group(2), cites, refs)
                    items.append(DocItem("toc", ("  " * (level - 1)) + title))
            elif token == "@@BIB@@":
                items.append(DocItem("h", "参考文献", 1))
                for line in bibliography(cites, bib_entries):
                    items.append(DocItem("p", line))
            elif token == "@@APPENDIX@@":
                in_appendix = True
            else:
                title, end = find_braced(text, pos - 1)
                cmd = m.group(1)
                level = {"chapter": 1, "section": 2, "subsection": 3}[cmd]
                prefix = ""
                if in_appendix and cmd == "chapter":
                    prefix = "附录 "
                items.append(DocItem("h", prefix + clean_latex_inline(title, cites, refs), level))
                pos = end
        else:
            env = m.group(1)
            block, pos = extract_environment(text, env, start)
            if env in ("abstract", "abstract*"):
                title = "摘要" if env == "abstract" else "Abstract"
                items.append(DocItem("h", title, 1))
                inner = re.sub(rf"\\begin\{{{re.escape(env)}\}}|\\end\{{{re.escape(env)}\}}", "", block)
                items.append(DocItem("p", clean_latex_inline(inner, cites, refs)))
            elif env == "acknowledgement":
                items.append(DocItem("h", "致谢", 1))
                inner = re.sub(r"\\begin\{acknowledgement\}|\\end\{acknowledgement\}", "", block)
                for part in re.split(r"\n\s*\n", inner):
                    txt = clean_latex_inline(part, cites, refs)
                    if txt:
                        items.append(DocItem("p", txt))
            elif env == "table":
                cap, rows = parse_tabular(block, cites, refs)
                if cap:
                    items.append(DocItem("caption", "表 " + refs.get(re.search(r"\\label\{([^}]+)\}", block).group(1), "") + " " + cap if re.search(r"\\label\{([^}]+)\}", block) else cap))
                if rows:
                    items.append(DocItem("table", rows=rows))
            elif env == "figure":
                cap = ""
                cm = re.search(r"\\caption\{", block)
                if cm:
                    cap, _ = find_braced(block, cm.end() - 1)
                    cap = clean_latex_inline(cap, cites, refs)
                label = re.search(r"\\label\{([^}]+)\}", block)
                num = refs.get(label.group(1), "") if label else ""
                items.append(DocItem("p", "（图形由 LaTeX/TikZ 绘制；Word 版本保留图题，图形定稿请参照 PDF。）"))
                if cap:
                    items.append(DocItem("caption", f"图 {num} {cap}".strip()))
            elif env in ("enumerate", "itemize"):
                inner = re.sub(rf"\\begin\{{{env}\}}|\\end\{{{env}\}}", "", block)
                for idx, part in enumerate(re.split(r"\\item", inner)):
                    txt = clean_latex_inline(part, cites, refs)
                    if txt:
                        bullet = f"{idx}. " if env == "enumerate" else "• "
                        items.append(DocItem("p", bullet + txt))
    flush()
    return items


def p(text: str, style: str | None = None, align: str | None = None, bold: bool = False, size: int = 24) -> str:
    props = []
    if style:
        props.append(f'<w:pStyle w:val="{style}"/>')
    if align:
        props.append(f'<w:jc w:val="{align}"/>')
    rpr = f'<w:rPr><w:rFonts w:ascii="Times New Roman" w:eastAsia="宋体" w:hAnsi="Times New Roman"/>{("<w:b/>" if bold else "")}<w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>'
    ppr = f"<w:pPr>{''.join(props)}{rpr}</w:pPr>" if props or rpr else ""
    runs = []
    for i, line in enumerate(text.split("\n")):
        if i:
            runs.append("<w:r><w:br/></w:r>")
        runs.append(f"<w:r>{rpr}<w:t xml:space=\"preserve\">{html.escape(line)}</w:t></w:r>")
    return f"<w:p>{ppr}{''.join(runs)}</w:p>"


def heading(text: str, level: int) -> str:
    style = {1: "1", 2: "2", 3: "3"}.get(level, "3")
    size = {1: 32, 2: 28, 3: 26}.get(level, 24)
    return p(text, style=style, align="center" if level == 1 else None, bold=True, size=size)


def word_table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    cols = max(len(r) for r in rows)
    grid = "".join('<w:gridCol w:w="1800"/>' for _ in range(cols))
    trs = []
    for r, row in enumerate(rows):
        cells = []
        for cell in row:
            shd = '<w:shd w:fill="F2F2F2"/>' if r == 0 else ""
            cells.append(
                "<w:tc><w:tcPr><w:tcW w:w=\"0\" w:type=\"auto\"/>"
                '<w:tcBorders><w:top w:val="single" w:sz="4"/><w:left w:val="single" w:sz="4"/>'
                '<w:bottom w:val="single" w:sz="4"/><w:right w:val="single" w:sz="4"/></w:tcBorders>'
                f"{shd}</w:tcPr>{p(cell, size=20)}</w:tc>"
            )
        trs.append("<w:tr>" + "".join(cells) + "</w:tr>")
    return (
        '<w:tbl><w:tblPr><w:tblStyle w:val="ab"/><w:tblW w:w="0" w:type="auto"/>'
        '<w:tblLook w:firstRow="1" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
        f"<w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>"
    )


def build_document_xml(items: list[DocItem], info: dict[str, str], sect_pr: str) -> str:
    body: list[str] = []
    for item in items:
        if item.kind == "cover":
            body.append(p(info.get("title", ""), align="center", bold=True, size=36))
            body.append(p(info.get("title*", ""), align="center", bold=True, size=28))
            body.append(p(""))
            lines = [
                f"作者：{info.get('author', '')}",
                f"学号：{info.get('student-id', '')}",
                f"院系：{info.get('department', '')}",
                f"专业：{info.get('major', '')}",
                f"指导教师：{info.get('supervisor', '').replace(',', ' ')}",
            ]
            body.append(p("\n".join(lines), align="center", size=26))
            body.append(p(""))
        elif item.kind == "h":
            body.append(heading(item.text, item.level))
        elif item.kind == "toc":
            body.append(p(item.text, size=22))
        elif item.kind == "caption":
            body.append(p(item.text, align="center", size=22))
        elif item.kind == "table" and item.rows is not None:
            body.append(word_table(item.rows))
        elif item.kind == "p":
            body.append(p(item.text, size=24))
    return (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}"><w:body>'
        + "".join(body)
        + sect_pr
        + "</w:body></w:document>"
    )


def main() -> None:
    thesis = read_tex(ROOT / "thesis.tex")
    body_match = re.search(r"\\begin\{document\}(.*)\\end\{document\}", thesis, flags=re.S)
    if not body_match:
        raise SystemExit("Cannot find document body")
    body = strip_comments(expand_inputs(body_match.group(1)))
    refs = collect_refs(body)
    cites = collect_citations(body)
    bib_entries = parse_bib_entries(ROOT / "njuthesis-sample.dblp.bib")
    items = parse_document(body, cites, refs, bib_entries)
    info = parse_setup_info()

    with zipfile.ZipFile(TEMPLATE) as zf:
        doc_xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")
        sect_match = re.search(r"(<w:sectPr\b.*?</w:sectPr>)", doc_xml, flags=re.S)
        sect_pr = sect_match.group(1) if sect_match else '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1800" w:bottom="1440" w:left="1800"/></w:sectPr>'

    new_xml = build_document_xml(items, info, sect_pr)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        with zipfile.ZipFile(TEMPLATE) as zf:
            zf.extractall(tmp)
        (tmp / "word" / "document.xml").write_text(new_xml, encoding="utf-8")
        if OUT.exists():
            OUT.unlink()
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(tmp.rglob("*")):
                if path.is_file():
                    zf.write(path, path.relative_to(tmp).as_posix())
    print(OUT)


if __name__ == "__main__":
    main()
