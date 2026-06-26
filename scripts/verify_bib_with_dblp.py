#!/usr/bin/env python3
"""
Verify BibTeX entries against DBLP.

Usage:
  python3 scripts/verify_bib_with_dblp.py nju_thesis_template/njuthesis-sample.bib --out reports/dblp_check.md

Notes:
  - DBLP does not index every reference (e.g., some arXiv-only entries, books, tech reports).
  - Matching is best-effort. Prefer DOI, then title+author+year.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from typing import Dict, Iterable, List, Optional, Tuple


_USER_AGENT = "mmrag2-bib-dblp-check/0.1 (mailto:local)"


def _collapse_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _strip_wrapping_braces(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == "{" and s[-1] == "}":
        return s[1:-1].strip()
    return s


def _unbrace(s: str) -> str:
    # Remove braces but keep content, while collapsing whitespace.
    return _collapse_ws(re.sub(r"[{}]", "", s))


def _norm_title(s: str) -> str:
    s = _unbrace(s)
    # DBLP sometimes prefixes titles with a unicode marker like {\unicode{9835}}.
    s = re.sub(r"\\\s*unicode\s*\{\s*\d+\s*\}\s*", " ", s, flags=re.IGNORECASE)
    s = s.rstrip(".")
    s = s.replace("–", "-").replace("—", "-")
    return _collapse_ws(s).lower()


def _title_query_variants(title: str) -> List[str]:
    base = _collapse_ws(_unbrace(title))
    variants = [base]
    # Remove most punctuation (keeps alnum/spaces).
    simplified = re.sub(r"[^A-Za-z0-9\\s]", " ", base)
    simplified = _collapse_ws(simplified)
    if simplified and simplified not in variants:
        variants.append(simplified)
    # Drop a leading acronym token like "REALM" if present (often differs across DBLP).
    m = re.match(r"^([A-Z]{3,})\s*[:\-]\s*(.+)$", base)
    if m:
        tail = _collapse_ws(m.group(2))
        if tail and tail not in variants:
            variants.append(tail)
        tail_s = re.sub(r"[^A-Za-z0-9\\s]", " ", tail)
        tail_s = _collapse_ws(tail_s)
        if tail_s and tail_s not in variants:
            variants.append(tail_s)
    return variants


def _norm_pages(s: str) -> str:
    s = _unbrace(s)
    s = s.replace("–", "--").replace("—", "--")
    s = re.sub(r"\s+", "", s)
    return s


def _norm_doi(s: str) -> str:
    s = _unbrace(s).strip()
    s = re.sub(r"^https?://(dx\\.)?doi\\.org/", "", s, flags=re.IGNORECASE)
    return s.lower()


def _split_authors(author_field: str) -> List[str]:
    # BibTeX author separator is " and ". DBLP bib uses "and" too.
    parts = [p.strip() for p in re.split(r"\s+and\s+", author_field) if p.strip()]
    # Normalize "Last, First" to "First Last" (best-effort), then lowercase.
    normed: List[str] = []
    for p in parts:
        p = _unbrace(p)
        if "," in p:
            chunks = [c.strip() for c in p.split(",") if c.strip()]
            if len(chunks) >= 2:
                p = f"{chunks[1]} {chunks[0]}".strip()
        normed.append(_collapse_ws(p).lower())
    return normed


def _author_last_names(author_field: str) -> List[str]:
    last_names: List[str] = []
    for a in _split_authors(author_field):
        if not a:
            continue
        last_names.append(_norm_name_token(a.split()[-1]))
    return last_names


def _norm_name_token(s: str) -> str:
    # Best-effort: drop common LaTeX accent commands and keep alnum.
    s = s.lower()
    s = re.sub(r"\\\\[a-zA-Z]+\\s*", "", s)  # commands like \'{e} -> remove command
    s = re.sub(r"\\\\[^a-zA-Z0-9]\\s*", "", s)  # commands like \" -> remove
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s


def _last_name_token(name: str) -> Optional[str]:
    toks = [t for t in _collapse_ws(name).split() if t]
    for t in reversed(toks):
        nt = _norm_name_token(t)
        if nt and not nt.isdigit():
            return nt
    return None


def _norm_venue(fields: Dict[str, str]) -> Optional[str]:
    for k in ("booktitle", "journaltitle", "journal"):
        if k in fields and fields[k].strip():
            return _collapse_ws(_unbrace(fields[k])).lower()
    return None


@dataclasses.dataclass
class BibEntry:
    entry_type: str
    key: str
    fields: Dict[str, str]

    def get(self, name: str) -> Optional[str]:
        v = self.fields.get(name)
        if v is None:
            return None
        v = v.strip()
        return v or None


class BibTeXParseError(RuntimeError):
    pass


def _parse_bibtex_value(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return raw
    if raw[0] == "{":
        # keep braces content
        return raw
    if raw[0] == '"':
        return raw
    return raw  # bareword (month etc.)


def _consume_balanced(text: str, start: int, open_ch: str, close_ch: str) -> Tuple[str, int]:
    # start points at open_ch
    if start >= len(text) or text[start] != open_ch:
        raise BibTeXParseError("expected opening brace/paren")
    depth = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[start : i + 1], i + 1
        elif ch == '"' and open_ch != '"':
            # skip quoted strings inside braces/paren, respecting escapes
            j = i + 1
            while j < len(text):
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    i = j
                    break
                j += 1
        i += 1
    raise BibTeXParseError("unbalanced braces/parens in entry")


def parse_bibtex_entries(bib_text: str) -> List[BibEntry]:
    entries: List[BibEntry] = []
    i = 0
    n = len(bib_text)

    def skip_ws_and_comments(idx: int) -> int:
        while idx < n:
            if bib_text[idx].isspace():
                idx += 1
                continue
            if bib_text[idx] == "%":
                # comment till end of line
                nl = bib_text.find("\n", idx)
                if nl == -1:
                    return n
                idx = nl + 1
                continue
            return idx
        return idx

    i = skip_ws_and_comments(i)
    while i < n:
        i = skip_ws_and_comments(i)
        if i >= n:
            break
        if bib_text[i] != "@":
            i += 1
            continue
        i += 1
        # entry type
        m = re.match(r"[A-Za-z]+", bib_text[i:])
        if not m:
            raise BibTeXParseError(f"invalid entry type near offset {i}")
        entry_type = m.group(0).lower()
        i += len(m.group(0))
        i = skip_ws_and_comments(i)
        if i >= n or bib_text[i] not in "{(":
            raise BibTeXParseError(f"expected '{{' or '(' after entry type {entry_type}")
        open_ch = bib_text[i]
        close_ch = "}" if open_ch == "{" else ")"
        entry_block, next_i = _consume_balanced(bib_text, i, open_ch, close_ch)
        i = next_i

        body = entry_block[1:-1].strip()
        # key up to first comma (top-level)
        comma = body.find(",")
        if comma == -1:
            # @comment{...} etc.
            continue
        key = body[:comma].strip()
        fields_block = body[comma + 1 :].strip()
        if entry_type in {"comment", "preamble", "string"}:
            continue

        fields: Dict[str, str] = {}
        # Split fields by top-level commas.
        parts: List[str] = []
        start = 0
        depth = 0
        in_quote = False
        j = 0
        while j < len(fields_block):
            ch = fields_block[j]
            if in_quote:
                if ch == "\\":
                    j += 2
                    continue
                if ch == '"':
                    in_quote = False
                j += 1
                continue
            # BibTeX uses "..." for string values, but LaTeX accent commands contain \" which
            # must NOT start a quoted string.
            if ch == '"' and (j == 0 or fields_block[j - 1] != "\\"):
                in_quote = True
                j += 1
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)
            elif ch == "," and depth == 0:
                parts.append(fields_block[start:j].strip())
                start = j + 1
            j += 1
        tail = fields_block[start:].strip()
        if tail:
            parts.append(tail)

        for part in parts:
            if not part:
                continue
            if "=" not in part:
                continue
            name, val = part.split("=", 1)
            name = name.strip().lower()
            val = _parse_bibtex_value(val.strip())
            if name and val:
                fields[name] = val

        entries.append(BibEntry(entry_type=entry_type, key=key, fields=fields))
        i = skip_ws_and_comments(i)
    return entries


def dblp_search(query: str, max_hits: int = 5, timeout_s: int = 20) -> List[dict]:
    url = "https://dblp.org/search/publ/api?" + urllib.parse.urlencode({"q": query, "format": "json", "h": str(max_hits)})
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    data = _urlopen_json_with_retries(req, timeout_s=timeout_s)
    hits = data.get("result", {}).get("hits", {}).get("hit", [])
    if isinstance(hits, dict):
        hits = [hits]
    return hits or []


def dblp_fetch_bibtex(rec_url: str, timeout_s: int = 20) -> str:
    bib_url = rec_url.rstrip("/") + ".bib"
    req = urllib.request.Request(bib_url, headers={"User-Agent": _USER_AGENT, "Accept": "application/x-bibtex,text/plain;q=0.9,*/*;q=0.8"})
    raw = _urlopen_bytes_with_retries(req, timeout_s=timeout_s)
    return raw.decode("utf-8", errors="replace")


def _urlopen_bytes_with_retries(req: urllib.request.Request, timeout_s: int, retries: int = 6) -> bytes:
    last_err: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            return _urlopen_bytes_follow_redirects(req, timeout_s=timeout_s, max_redirects=8)
        except Exception as e:  # noqa: BLE001
            last_err = e
            # Backoff on transient errors (DBLP sometimes returns 5xx/429).
            time.sleep(min(2.0, 0.3 * (2**attempt)))
    assert last_err is not None
    raise last_err


def _urlopen_json_with_retries(req: urllib.request.Request, timeout_s: int, retries: int = 6) -> dict:
    raw = _urlopen_bytes_with_retries(req, timeout_s=timeout_s, retries=retries)
    return json.loads(raw.decode("utf-8", errors="replace"))


def _urlopen_bytes_follow_redirects(req: urllib.request.Request, timeout_s: int, max_redirects: int = 8) -> bytes:
    # Work around occasional urllib redirect-loop errors by following redirects manually.
    visited: set[str] = set()
    cur_req = req
    for _ in range(max_redirects + 1):
        url = cur_req.full_url
        if url in visited:
            raise urllib.error.HTTPError(url, 310, "Redirect loop detected", hdrs=None, fp=None)
        visited.add(url)
        try:
            with urllib.request.urlopen(cur_req, timeout=timeout_s) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in {301, 302, 303, 307, 308}:
                loc = e.headers.get("Location")
                if not loc:
                    raise
                next_url = urllib.parse.urljoin(url, loc)
                # Recreate request with same headers.
                cur_req = urllib.request.Request(next_url, headers=dict(cur_req.header_items()))
                continue
            raise
    raise urllib.error.HTTPError(cur_req.full_url, 310, "Too many redirects", hdrs=None, fp=None)


_SEARCH_CACHE: Dict[str, List[dict]] = {}
_BIB_CACHE: Dict[str, str] = {}


def cached_dblp_search(query: str, max_hits: int = 5, timeout_s: int = 20) -> List[dict]:
    cache_key = f"{query}||{max_hits}"
    if cache_key in _SEARCH_CACHE:
        return _SEARCH_CACHE[cache_key]
    hits = dblp_search(query, max_hits=max_hits, timeout_s=timeout_s)
    _SEARCH_CACHE[cache_key] = hits
    return hits


def cached_dblp_fetch_bibtex(rec_url: str, timeout_s: int = 20) -> str:
    if rec_url in _BIB_CACHE:
        return _BIB_CACHE[rec_url]
    bib = dblp_fetch_bibtex(rec_url, timeout_s=timeout_s)
    _BIB_CACHE[rec_url] = bib
    return bib


def _pick_best_hit(entry: BibEntry, hits: List[dict]) -> Tuple[Optional[dict], str]:
    if not hits:
        return None, "no_hits"

    local_title = entry.get("title")
    local_year = entry.get("year")
    local_authors = entry.get("author")

    local_title_n = _norm_title(local_title or "")
    local_year_n = str(local_year).strip() if local_year else ""
    local_first_author = None
    if local_authors:
        a = _split_authors(local_authors)
        local_first_author = a[0] if a else None

    def score(hit: dict) -> float:
        info = hit.get("info", {})
        hit_title = info.get("title", "")
        hit_year = str(info.get("year", "")).strip()
        hit_url = (info.get("url") or "").lower()
        hit_venue = (info.get("venue") or "").lower()
        hit_authors = info.get("authors", {}).get("author", [])
        if isinstance(hit_authors, dict):
            hit_authors = [hit_authors]
        hit_first_author = None
        if hit_authors:
            name = hit_authors[0].get("text") or hit_authors[0].get("@text") or ""
            hit_first_author = _collapse_ws(name).lower() if name else None

        s = 0.0
        if local_title_n and _norm_title(hit_title) == local_title_n:
            s += 5.0
        elif local_title_n and _norm_title(hit_title).startswith(local_title_n[: max(10, len(local_title_n) // 3)]):
            s += 2.0

        if local_year_n and hit_year == local_year_n:
            s += 2.0
        if local_first_author and hit_first_author:
            l_last = _last_name_token(local_first_author) or ""
            h_last = _last_name_token(hit_first_author) or ""
            if l_last and h_last and l_last == h_last:
                s += 1.0
            else:
                s -= 6.0
        if local_year_n and hit_year and hit_year != local_year_n:
            s -= 0.5

        # Prefer non-arXiv records when possible.
        # DBLP often uses journals/corr/abs-XXXX for arXiv; penalize these.
        if "/journals/corr/" in hit_url or "/corr/abs-" in hit_url or hit_venue == "corr":
            s -= 2.5
        # If the local entry looks like a proper venue (non-arXiv), further penalize corr hits.
        local_venue = _norm_venue(entry.fields) or ""
        if local_venue and ("arxiv" not in local_venue) and ("corr" not in local_venue) and (("/journals/corr/" in hit_url) or (hit_venue == "corr")):
            s -= 2.0
        # If local type is inproceedings, prefer conf/* records over corr.
        if entry.entry_type == "inproceedings" and hit_url.startswith("https://dblp.org/rec/journals/corr/"):
            s -= 1.0
        return s

    # Expose scores for debugging if needed by callers (kept internal here).

    ranked = sorted(hits, key=score, reverse=True)
    best = ranked[0]
    # Tie-breaker: if best is a corr/arXiv record but there is a very close non-corr hit, prefer non-corr.
    try:
        best_info = best.get("info", {})
        best_url = (best_info.get("url") or "").lower()
        best_venue = (best_info.get("venue") or "").lower()
        best_is_corr = ("/journals/corr/" in best_url) or ("/corr/abs-" in best_url) or (best_venue == "corr")
        if best_is_corr and len(ranked) > 1:
            best_score = score(best)
            for alt in ranked[1:]:
                alt_info = alt.get("info", {})
                alt_url = (alt_info.get("url") or "").lower()
                alt_venue = (alt_info.get("venue") or "").lower()
                alt_is_corr = ("/journals/corr/" in alt_url) or ("/corr/abs-" in alt_url) or (alt_venue == "corr")
                if alt_is_corr:
                    continue
                if score(alt) >= best_score - 1.0:
                    best = alt
                    break
    except Exception:
        pass
    # If everything scores ~0, label as ambiguous.
    if score(best) < 1.5:
        return best, "low_confidence"
    if len(hits) >= 2 and abs(score(ranked[0]) - score(ranked[1])) < 0.5:
        return best, "ambiguous"
    return best, "ok"


def _field_compare(local: Optional[str], dblp: Optional[str], kind: str) -> Tuple[bool, str, str]:
    if local is None and dblp is None:
        return True, "", ""
    if local is None:
        return False, "", dblp or ""
    if dblp is None:
        return False, local, ""

    if kind == "title":
        return (_norm_title(local) == _norm_title(dblp), local, dblp)
    if kind == "pages":
        return (_norm_pages(local) == _norm_pages(dblp), local, dblp)
    if kind == "doi":
        return (_norm_doi(local) == _norm_doi(dblp), local, dblp)
    if kind == "venue":
        return (_venue_equiv(local, dblp), local, dblp)
    if kind == "year":
        return (str(local).strip() == str(dblp).strip(), local, dblp)
    if kind == "author":
        # DBLP often expands initials and adds diacritics/hyphens; compare last names in order.
        return (_author_last_names(local) == _author_last_names(dblp), local, dblp)
    return (_collapse_ws(_unbrace(local)) == _collapse_ws(_unbrace(dblp)), local, dblp)


_VENUE_EXPAND = {
    "trans": "transactions",
    "assoc": "association",
    "comput": "computational",
    "ling": "linguistics",
    "conf": "conference",
    "proc": "proceedings",
    "int": "international",
}


def _venue_tokens(s: str) -> List[str]:
    s = _collapse_ws(_unbrace(s)).lower()
    s = re.sub(r"[^a-z0-9\\s]", " ", s)
    toks = [t for t in s.split() if t]
    out: List[str] = []
    for t in toks:
        out.append(_VENUE_EXPAND.get(t, t))
    # Drop common noise.
    stop = {"of", "the", "and", "on", "in", "for", "a", "an"}
    return [t for t in out if t not in stop]


def _venue_equiv(a: str, b: str) -> bool:
    ta = _venue_tokens(a)
    tb = _venue_tokens(b)
    if not ta or not tb:
        return _collapse_ws(_unbrace(a)).lower() == _collapse_ws(_unbrace(b)).lower()
    if ta == tb:
        return True
    sa, sb = set(ta), set(tb)
    inter = len(sa & sb)
    # Consider equivalent if most tokens overlap.
    return inter >= max(2, int(0.7 * min(len(sa), len(sb))))


@dataclasses.dataclass
class CheckResult:
    key: str
    entry_type: str
    status: str  # ok | mismatch | not_found | fetch_error | low_confidence | ambiguous
    dblp_url: Optional[str] = None
    mismatches: List[Tuple[str, str, str]] = dataclasses.field(default_factory=list)  # field, local, dblp
    notes: Optional[str] = None


def verify_entry(entry: BibEntry, sleep_s: float = 0.2) -> CheckResult:
    doi = entry.get("doi")
    title = entry.get("title")
    year = entry.get("year")
    author = entry.get("author")

    # Try multiple queries (DBLP search can be finicky with DOI-like tokens).
    queries: List[Tuple[str, str]] = []
    first_author_last = None
    if author:
        a = _split_authors(author)
        if a:
            first_author_last = a[0].split()[-1]

    if doi:
        queries.append((_norm_doi(doi), "doi_only"))
    if title:
        for tv in _title_query_variants(title):
            if year and first_author_last:
                queries.append((_collapse_ws(f"{tv} {year} {first_author_last}"), "title_year_author"))
            if year:
                queries.append((_collapse_ws(f"{tv} {year}"), "title_year"))
            queries.append((_collapse_ws(tv), "title_only"))

    if not queries:
        return CheckResult(key=entry.key, entry_type=entry.entry_type, status="not_found", notes="empty_query")

    hits: List[dict] = []
    used_query = ""
    used_label = ""
    last_err: Optional[Exception] = None
    seen_urls: set[str] = set()

    for q, label in queries:
        used_query, used_label = q, label
        try:
            new_hits = cached_dblp_search(q, max_hits=8)
        except Exception as e:  # noqa: BLE001
            last_err = e
            continue
        for h in new_hits:
            info = h.get("info", {})
            u = info.get("url")
            if u and u not in seen_urls:
                seen_urls.add(u)
                hits.append(h)
        # If we already have some non-corr candidates, no need to keep searching.
        has_non_corr = False
        for h in hits:
            info = h.get("info", {})
            u = (info.get("url") or "").lower()
            v = (info.get("venue") or "").lower()
            if ("/journals/corr/" not in u) and ("/corr/abs-" not in u) and (v != "corr"):
                has_non_corr = True
                break
        if has_non_corr and hits:
            break
    if last_err and not hits:
        return CheckResult(key=entry.key, entry_type=entry.entry_type, status="fetch_error", notes=f"search_error: {last_err}")
    if not hits:
        return CheckResult(key=entry.key, entry_type=entry.entry_type, status="not_found", notes=f"query({used_label})={used_query}")

    best, pick_status = _pick_best_hit(entry, hits)
    if not best:
        return CheckResult(key=entry.key, entry_type=entry.entry_type, status="not_found", notes=f"query({used_label})={used_query}")
    info = best.get("info", {})
    rec_url = info.get("url")
    if not rec_url:
        return CheckResult(key=entry.key, entry_type=entry.entry_type, status="fetch_error", notes="missing_dblp_url")

    time.sleep(sleep_s)
    try:
        dblp_bib = cached_dblp_fetch_bibtex(rec_url)
        dblp_entries = parse_bibtex_entries(dblp_bib)
    except Exception as e:  # noqa: BLE001
        return CheckResult(
            key=entry.key,
            entry_type=entry.entry_type,
            status="fetch_error",
            dblp_url=rec_url,
            notes=f"bib_fetch_or_parse_error: {e}",
        )
    if not dblp_entries:
        return CheckResult(key=entry.key, entry_type=entry.entry_type, status="fetch_error", dblp_url=rec_url, notes="empty_dblp_bib")

    dblp_entry = dblp_entries[0]

    mismatches: List[Tuple[str, str, str]] = []
    # Compare common, high-signal fields. (DBLP may not have DOI/pages for all records.)
    compare_fields: List[Tuple[str, str]] = [
        ("title", "title"),
        ("author", "author"),
        ("year", "year"),
        ("pages", "pages"),
        ("doi", "doi"),
    ]

    # Venue field differs between biblatex and bibtex.
    local_venue = _norm_venue(entry.fields)
    dblp_venue = _norm_venue(dblp_entry.fields)
    if local_venue or dblp_venue:
        ok, lraw, draw = _field_compare(local_venue, dblp_venue, "venue")
        if not ok:
            mismatches.append(("venue(booktitle/journal)", lraw, draw))

    for local_k, kind in compare_fields:
        ok, lraw, draw = _field_compare(entry.get(local_k), dblp_entry.get(local_k), kind)
        if not ok:
            mismatches.append((local_k, lraw, draw))

    status = "ok" if not mismatches else "mismatch"
    if pick_status in {"low_confidence", "ambiguous"}:
        status = pick_status if status == "ok" else f"{pick_status}+mismatch"

    return CheckResult(
        key=entry.key,
        entry_type=entry.entry_type,
        status=status,
        dblp_url=rec_url,
        mismatches=mismatches,
        notes=f"query({used_label})={used_query}",
    )


def render_markdown(results: List[CheckResult], bib_path: str) -> str:
    ok = sum(1 for r in results if r.status == "ok")
    not_found = sum(1 for r in results if r.status == "not_found")
    fetch_err = sum(1 for r in results if r.status.startswith("fetch_error"))
    mismatch = sum(1 for r in results if "mismatch" in r.status and r.status != "ok")

    lines: List[str] = []
    lines.append(f"# DBLP BibTeX 校验报告\n")
    lines.append(f"- Bib 文件: `{bib_path}`")
    lines.append(f"- 条目总数: {len(results)}")
    lines.append(f"- 完全一致: {ok}")
    lines.append(f"- 存在差异: {mismatch}")
    lines.append(f"- DBLP 未命中: {not_found}")
    lines.append(f"- 拉取/解析失败: {fetch_err}\n")

    lines.append("## 详细结果\n")
    for r in results:
        url = r.dblp_url or "-"
        lines.append(f"### `{r.key}` ({r.entry_type})")
        lines.append(f"- 状态: **{r.status}**")
        lines.append(f"- DBLP: {url}")
        if r.notes:
            lines.append(f"- 备注: `{r.notes}`")
        if r.mismatches:
            lines.append("- 差异:")
            for field, local, dblp in r.mismatches:
                local_s = local.replace("\n", " ").strip()
                dblp_s = dblp.replace("\n", " ").strip()
                lines.append(f"  - `{field}`")
                lines.append(f"    - local: `{_collapse_ws(local_s)}`")
                lines.append(f"    - dblp:  `{_collapse_ws(dblp_s)}`")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _bib_value_to_output(v: str) -> str:
    v = v.strip()
    if not v:
        return "{}"
    # Preserve existing braced/quoted values, otherwise brace it.
    if v[0] in "{'\"":
        return v
    # Bareword like month = mar
    if re.fullmatch(r"[A-Za-z]+", v):
        return v
    return "{" + v + "}"


def _map_dblp_fields_for_biblatex(entry_type: str, fields: Dict[str, str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for k, v in fields.items():
        lk = k.lower()
        if lk in {"biburl", "bibsource", "timestamp"}:
            continue
        if entry_type == "article" and lk == "journal":
            out["journaltitle"] = v
            continue
        out[lk] = v
    # DBLP sometimes provides both journal and journaltitle in different formats; normalize.
    if "journal" in out and "journaltitle" not in out and entry_type == "article":
        out["journaltitle"] = out.pop("journal")
    if "journaltitle" in out and entry_type != "article":
        # Avoid journaltitle on non-articles.
        out.pop("journaltitle", None)
    return out


def serialize_bibtex(entries: List[BibEntry]) -> str:
    lines: List[str] = []
    for e in entries:
        lines.append(f"@{e.entry_type}{{{e.key},")
        # stable ordering: common fields first, then alpha
        common = ["title", "author", "booktitle", "journaltitle", "year", "pages", "doi", "url", "publisher", "address", "volume", "number"]
        seen = set()
        for k in common:
            if k in e.fields:
                seen.add(k)
                lines.append(f"  {k} = {_bib_value_to_output(e.fields[k])},")
        for k in sorted(e.fields.keys()):
            if k in seen:
                continue
            lines.append(f"  {k} = {_bib_value_to_output(e.fields[k])},")
        lines.append("}\n")
    return "\n".join(lines).rstrip() + "\n"


def sync_bib_with_dblp(bib_text: str, sleep_s: float = 0.2, limit: int = 0) -> Tuple[str, List[CheckResult]]:
    entries = parse_bibtex_entries(bib_text)
    if limit and limit > 0:
        entries = entries[:limit]

    results: List[CheckResult] = []
    new_entries: List[BibEntry] = []

    for entry in entries:
        res = verify_entry(entry, sleep_s=sleep_s)
        results.append(res)
        if res.status == "not_found" or res.status.startswith("fetch_error") or not res.dblp_url:
            new_entries.append(entry)
            continue
        # Replace local entry with DBLP record (mapped to biblatex field names), but keep the original cite key.
        try:
            dblp_bib = cached_dblp_fetch_bibtex(res.dblp_url)
            dblp_entry = parse_bibtex_entries(dblp_bib)[0]
            mapped_fields = _map_dblp_fields_for_biblatex(dblp_entry.entry_type, dblp_entry.fields)
            new_entries.append(BibEntry(entry_type=dblp_entry.entry_type, key=entry.key, fields=mapped_fields))
        except Exception:  # noqa: BLE001
            new_entries.append(entry)

    # If we limited entries, keep the rest untouched by appending originals.
    if limit and limit > 0:
        rest = parse_bibtex_entries(bib_text)[limit:]
        new_entries.extend(rest)

    return serialize_bibtex(new_entries), results


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Verify BibTeX entries against DBLP.")
    p.add_argument("bib", help="Path to .bib file")
    p.add_argument("--out", default=None, help="Write markdown report to this path")
    p.add_argument("--write-fixed-bib", default=None, help="Write a DBLP-synced .bib to this path (keeps cite keys; leaves not_found untouched)")
    p.add_argument("--limit", type=int, default=0, help="Only check first N entries (0 = all)")
    p.add_argument("--keys", default=None, help="Only check these cite keys (comma-separated)")
    p.add_argument("--sleep", type=float, default=0.2, help="Sleep seconds between DBLP requests")
    args = p.parse_args(argv)

    bib_path = args.bib
    try:
        bib_text = open(bib_path, "r", encoding="utf-8").read()
    except OSError as e:
        print(f"Failed to read {bib_path}: {e}", file=sys.stderr)
        return 2

    try:
        entries = parse_bibtex_entries(bib_text)
    except BibTeXParseError as e:
        print(f"BibTeX parse error: {e}", file=sys.stderr)
        return 2

    if args.keys:
        wanted = {k.strip() for k in args.keys.split(",") if k.strip()}
        entries = [e for e in entries if e.key in wanted]

    if args.limit and args.limit > 0:
        entries = entries[: args.limit]

    results: List[CheckResult] = []
    if args.write_fixed_bib:
        fixed_bib, results = sync_bib_with_dblp(bib_text, sleep_s=args.sleep, limit=args.limit)
        out_path = args.write_fixed_bib
        try:
            import os

            os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(fixed_bib)
        except OSError as e:
            print(f"Failed to write {out_path}: {e}", file=sys.stderr)
            return 2
    else:
        for idx, entry in enumerate(entries, 1):
            print(f"[{idx}/{len(entries)}] {entry.key}", file=sys.stderr)
            results.append(verify_entry(entry, sleep_s=args.sleep))

    md = render_markdown(results, bib_path=bib_path)
    if args.out:
        out_path = args.out
        try:
            import os

            os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(md)
        except OSError as e:
            print(f"Failed to write {out_path}: {e}", file=sys.stderr)
            return 2
    else:
        sys.stdout.write(md)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
