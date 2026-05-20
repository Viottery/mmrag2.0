#!/usr/bin/env python3
"""Extract color-marked text spans from an AIGC PDF report.

The current report marks suspected AIGC text with PDF span color 6172876.
Use --list-colors first if a future report uses different colors.

Examples:
  python3 scripts/extract_aigc_marked_spans.py report.pdf
  python3 scripts/extract_aigc_marked_spans.py report.pdf -o aigc_spans.txt
  python3 scripts/extract_aigc_marked_spans.py report.pdf --list-colors

If PyMuPDF is not installed in the active Python environment, run with:
  pipx run --spec pymupdf python scripts/extract_aigc_marked_spans.py report.pdf
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path


DEFAULT_SUSPECT_COLOR = 6172876


def load_fitz():
    try:
        import fitz  # type: ignore
    except ModuleNotFoundError:
        print(
            "PyMuPDF is required. Try:\n"
            "  pipx run --spec pymupdf python3 scripts/extract_aigc_marked_spans.py <report.pdf>\n"
            "or install it in your environment with:\n"
            "  python3 -m pip install pymupdf",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return fitz


def iter_spans(pdf_path: Path):
    fitz = load_fitz()
    with fitz.open(pdf_path) as doc:
        for page_no, page in enumerate(doc, 1):
            page_dict = page.get_text("dict")
            for block in page_dict.get("blocks", []):
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        if not text:
                            continue
                        yield page_no, span.get("color"), text


def list_colors(pdf_path: Path, top_k: int) -> str:
    counts: Counter[int] = Counter()
    samples: dict[int, str] = {}
    for _, color, text in iter_spans(pdf_path):
        counts[color] += len(text)
        samples.setdefault(color, text[:80])

    lines = ["color\tchars\tsample"]
    for color, count in counts.most_common(top_k):
        sample = samples[color].replace("\t", " ")
        lines.append(f"{color}\t{count}\t{sample}")
    return "\n".join(lines)


def extract_marked_text(pdf_path: Path, color: int) -> str:
    out: list[str] = []
    current_page: int | None = None
    for page_no, span_color, text in iter_spans(pdf_path):
        if span_color != color:
            continue
        if page_no != current_page:
            if out:
                out.append("")
            out.append(f"===== PAGE {page_no} =====")
            current_page = page_no
        out.append(text)
    return "\n".join(out)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract suspected AIGC color-marked spans from a PDF report."
    )
    parser.add_argument("pdf", type=Path, help="Path to the AIGC PDF report.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output text file. Defaults to stdout.",
    )
    parser.add_argument(
        "--color",
        type=int,
        default=DEFAULT_SUSPECT_COLOR,
        help=f"PDF span color to extract. Default: {DEFAULT_SUSPECT_COLOR}.",
    )
    parser.add_argument(
        "--list-colors",
        action="store_true",
        help="List span colors and text samples instead of extracting marked spans.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=20,
        help="Number of colors to show with --list-colors.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.pdf.exists():
        print(f"PDF not found: {args.pdf}", file=sys.stderr)
        return 1

    text = (
        list_colors(args.pdf, args.top_k)
        if args.list_colors
        else extract_marked_text(args.pdf, args.color)
    )

    if args.output:
        args.output.write_text(text + ("\n" if text else ""), encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
