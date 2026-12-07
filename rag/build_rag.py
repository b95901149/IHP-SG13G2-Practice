#!/usr/bin/env python3
"""Build the local RAG index of the IHP SG13G2 open-PDK documentation.

Sources (all read in place, nothing is copied into git):
  1. Sphinx source of https://ihp-open-pdk-docs.readthedocs.io/en/latest/
     (git clone of IHP-GmbH/IHP-Open-PDK-docs)
  2. Documentation PDFs / Markdown of the local IHP-Open-PDK clone
     (libs.doc/doc/*.pdf, HBT noise reports, README/CHANGELOG, tool READMEs)

Outputs (rag/index/, git-ignored):
  ihp_docs.sqlite      docs + chunks tables, FTS5/BM25 index
  embeddings.npy       float32 (n_chunks, dim), L2-normalised, row i = chunk id i+1
  embeddings.json      model name / dim
  rag/manifest.json    committed summary

Usage (inside the venv):
  /root/.venvs/rag/bin/python rag/build_rag.py [--no-dense]
"""
import argparse
import csv
import datetime
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
INDEX_DIR = HERE / "index"
DB_PATH = INDEX_DIR / "ihp_docs.sqlite"
EMB_PATH = INDEX_DIR / "embeddings.npy"
EMB_META = INDEX_DIR / "embeddings.json"
MANIFEST = HERE / "manifest.json"

DOCS_REPO = Path(os.environ.get("IHP_DOCS_REPO", "/root/ihp-open-pdk-docs"))
PDK_REPO = Path(os.environ.get("IHP_PDK_REPO", "/root/IHP-Open-PDK"))
RTD_BASE = "https://ihp-open-pdk-docs.readthedocs.io/en/latest/"
GH_PDK = "https://github.com/IHP-GmbH/IHP-Open-PDK/blob/{commit}/{path}"
MODEL = "BAAI/bge-small-en-v1.5"

TARGET_WORDS = 450   # chunk is closed once it reaches this many words
MAX_WORDS = 600      # hard upper bound
OVERLAP_WORDS = 50   # carried into next chunk when a section is split
MIN_WORDS = 100      # chunks below this are merged with the next one if room

# PDK files to index (relative to PDK_REPO); glob patterns.
PDK_FILES = [
    ("README.md", "pdk-md"),
    ("CHANGELOG.md", "pdk-md"),
    ("ihp-sg13g2/libs.doc/doc/*.pdf", "pdk-pdf"),
    ("ihp-sg13g2/libs.doc/meas/HBT/doc/*/*.pdf", "pdk-pdf"),     # HF/LF noise reports
    ("ihp-sg13g2/libs.doc/meas/MOS/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/verilog-a/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/verilog-a/psp103/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/ngspice/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/xschem/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/klayout/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/klayout/tech/drc/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/klayout/tech/drc/docs/*.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/klayout/tech/lvs/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/magic/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/gnucap/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/qucs-s/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.tech/gdsfactory/README.md", "pdk-md"),
    ("ihp-sg13g2/libs.ref/sg13g2_io/doc/README.md", "pdk-md"),
]


def git_commit(repo: Path) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def words(s: str) -> int:
    return len(s.split())


# ----------------------------------------------------------------------------
# Inline cleanup
# ----------------------------------------------------------------------------
_INLINE = [
    (re.compile(r":(?:ref|doc|numref|term|cite|footcite):`([^`<]*?)\s*<[^>]*>`"), r"\1"),
    (re.compile(r":[a-zA-Z0-9_:-]+:`([^`]*)`"), r"\1"),
    (re.compile(r"`([^`<]+?)\s*<([^>]+)>`_{1,2}"), lambda m: m.group(1) if m.group(2).startswith(("http", "mailto")) is False else f"{m.group(1)} ({m.group(2)})"),
    (re.compile(r"``([^`]+)``"), r"\1"),
    (re.compile(r"\*\*([^*]+)\*\*"), r"\1"),
    (re.compile(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])"), r"\1"),
    (re.compile(r"`([^`]+)`_{0,2}"), r"\1"),
]


def clean_rst_inline(s: str) -> str:
    for rx, rep in _INLINE:
        s = rx.sub(rep, s)
    return s


def clean_md_inline(s: str) -> str:
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"<img[^>]*>", "", s)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</?(?:p|div|span|a|b|i|sub|sup|details|summary|center)[^>]*>", "", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]*)\)", lambda m: m.group(1) if not m.group(2).startswith("http") or m.group(1).startswith("http") else f"{m.group(1)} ({m.group(2)})", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"(?<![\w*])`([^`\n]+)`", r"\1", s)
    return s


# ----------------------------------------------------------------------------
# reStructuredText
# ----------------------------------------------------------------------------
ADORN = re.compile(r"^([=\-~^\"'`#*+:.<>_])\1{2,}\s*$")
DIRECTIVE = re.compile(r"^(\s*)\.\. ([\w:-]+)::\s*(.*)$")
SUBDEF = re.compile(r"^\.\. \|([^|]+)\| (\w+)::\s*(.*)$")
ADMON = {"tip", "note", "warning", "important", "caution", "hint", "attention", "danger", "admonition", "seealso", "todo"}
DROP = {"toctree", "role", "rst-class", "bibliography", "ifconfig", "image", "index", "raw", "highlight",
        "automodule", "autoclass", "autofunction", "contents", "sectnum", "default-role", "tabularcolumns", "cssclass"}


def _split_options(body):
    """body: list of dedented lines. Returns (opts dict, remaining lines)."""
    opts, i = {}, 0
    while i < len(body) and (body[i].strip() == "" and i == 0):
        i += 1
    while i < len(body):
        m = re.match(r"^:([\w-]+):\s*(.*)$", body[i])
        if not m:
            break
        opts[m.group(1)] = m.group(2).strip()
        i += 1
    return opts, body[i:]


def _render_table(header, rows, caption=None):
    out = []
    if caption:
        out.append(f"Table: {caption}")
    header = [h.strip() for h in header] if header else None
    for r in rows:
        r = [c.strip().replace("\n", " ") for c in r]
        if not any(r):
            continue
        if header and len(header) >= len(r) - 0 and len(header) > 1:
            parts = [f"{h}: {c}" for h, c in zip(header, r) if c]
            out.append("- " + "; ".join(parts))
        else:
            out.append("- " + " | ".join(r))
    return "\n".join(out)


def _csv_rows(text):
    return list(csv.reader(io.StringIO(text), skipinitialspace=True))


def _list_table(body):
    """Parse the body of a list-table into a list of rows (list of cell strings)."""
    rows, cur_row, cur_cell = [], None, None
    for ln in body:
        m_row = re.match(r"^\*\s+-\s?(.*)$", ln)
        m_cell = re.match(r"^\s+-\s?(.*)$", ln)
        if m_row:
            if cur_cell is not None:
                cur_row.append(" ".join(cur_cell))
            if cur_row is not None:
                rows.append(cur_row)
            cur_row, cur_cell = [], [m_row.group(1)]
        elif m_cell and cur_row is not None:
            cur_row.append(" ".join(cur_cell))
            cur_cell = [m_cell.group(1)]
        elif cur_cell is not None and ln.strip():
            cur_cell.append(ln.strip())
    if cur_cell is not None:
        cur_row.append(" ".join(cur_cell))
    if cur_row is not None:
        rows.append(cur_row)
    return rows


class RstParser:
    def __init__(self, base_dir: Path, root_dir: Path):
        self.base = base_dir
        self.root = root_dir
        self.subs = {}

    def parse(self, text, top=True, depth=0):
        """Return list of items: ('h', level_key, title) | ('p', text, is_code)."""
        lines = text.expandtabs(4).splitlines()
        items = []
        para = []

        def flush():
            if para:
                items.append(("p", textwrap.dedent("\n".join(para)).strip("\n"), False))
                para.clear()

        i, n = 0, len(lines)
        while i < n:
            ln = lines[i]
            st = ln.strip()
            # substitution definitions
            m = SUBDEF.match(ln)
            if m:
                flush()
                self.subs[m.group(1)] = clean_rst_inline(m.group(3).strip())
                i += 1
                while i < n and (lines[i].strip() == "" or lines[i].startswith(" ")):
                    i += 1
                continue
            m = DIRECTIVE.match(ln)
            if m:
                flush()
                indent, name, arg = len(m.group(1)), m.group(2), m.group(3).strip()
                j = i + 1
                body = []
                while j < n and (lines[j].strip() == "" or len(lines[j]) - len(lines[j].lstrip()) > indent):
                    body.append(lines[j])
                    j += 1
                while body and not body[-1].strip():
                    body.pop()
                body = textwrap.dedent("\n".join(body)).splitlines()
                items.extend(self.directive(name.lower(), arg, body, depth))
                i = j
                continue
            if re.match(r"^\s*\.\. (_[^:]+:|\[[^\]]+\]|[^\s:].*)?$", ln) and ln.lstrip().startswith(".."):
                # hyperlink target, footnote or comment: skip it and its indented body
                flush()
                i += 1
                while i < n and (lines[i].strip() == "" or lines[i].startswith(" ")):
                    i += 1
                continue
            # headings: overline + text + underline
            if top and ADORN.match(st) and i + 2 < n and lines[i + 1].strip() and not ADORN.match(lines[i + 1].strip()) \
                    and ADORN.match(lines[i + 2].strip()) and lines[i + 2].strip()[0] == st[0]:
                flush()
                items.append(("h", "o" + st[0], lines[i + 1].strip()))
                i += 3
                continue
            # heading: text + underline
            if top and st and not ADORN.match(st) and not ln.startswith(" ") and i + 1 < n \
                    and ADORN.match(lines[i + 1].strip()) and len(lines[i + 1].strip()) >= max(3, len(st) - 1) \
                    and not para:
                items.append(("h", "u" + lines[i + 1].strip()[0], st))
                i += 2
                continue
            if not st:
                flush()
                i += 1
                continue
            para.append(ln)
            i += 1
        flush()
        return items

    def directive(self, name, arg, body, depth):
        opts, rest = _split_options(body)
        out = []
        if name in ("csv-table",):
            header = None
            if "header" in opts:
                hr = _csv_rows(opts["header"])
                header = hr[0] if hr else None
            rows = []
            if "file" in opts:
                p = (self.base / opts["file"]).resolve()
                if p.exists():
                    rows = _csv_rows(p.read_text(encoding="utf-8", errors="replace"))
            if rest:
                rows += _csv_rows("\n".join(rest))
            if not header and "header-rows" in opts and rows:
                header, rows = rows[0], rows[1:]
            txt = _render_table(header, rows, clean_rst_inline(arg) or None)
            if txt:
                out.append(("p", txt, False))
        elif name == "list-table":
            rows = _list_table(rest)
            nh = int(opts.get("header-rows", "0") or 0)
            header = rows[0] if nh and rows else None
            rows = rows[nh:]
            txt = _render_table(header, rows, clean_rst_inline(arg) or None)
            if txt:
                out.append(("p", txt, False))
        elif name in ("code-block", "code", "sourcecode", "parsed-literal", "literalinclude"):
            if name == "literalinclude":
                p = (self.base / arg).resolve()
                if p.exists():
                    rest = p.read_text(encoding="utf-8", errors="replace").splitlines()[:200]
            code = "\n".join(rest).strip("\n")
            if code:
                out.append(("p", code, True))
        elif name in ADMON:
            sub = self.parse("\n".join(rest), top=False, depth=depth + 1)
            label = name.capitalize() if name != "admonition" else (arg or "Note")
            first = True
            for it in sub:
                if it[0] == "p":
                    out.append(("p", (f"{label}: " if first else "") + it[1], it[2]))
                    first = False
            if not sub and arg and name != "admonition":
                out.append(("p", f"{label}: {arg}", False))
        elif name == "only" or name == "container" or name == "topic":
            sub = self.parse("\n".join(rest), top=False, depth=depth + 1)
            out.extend(sub)
        elif name == "include" and depth < 5:
            p = (self.base / arg).resolve()
            if p.exists():
                out.extend(self.parse(p.read_text(encoding="utf-8", errors="replace"), top=False, depth=depth + 1))
        elif name == "figure":
            cap = " ".join(l.strip() for l in rest if l.strip())
            if cap:
                out.append(("p", "Figure: " + cap, False))
        elif name == "math":
            out.append(("p", "\n".join(rest).strip(), True))
        elif name in DROP:
            pass
        else:  # unknown directive: keep body text
            txt = "\n".join(rest).strip()
            if txt:
                out.append(("p", txt, False))
        return out


def rst_to_sections(path: Path, root: Path):
    """Parse an .rst file -> (title, sections) where sections = [(path_list, [(text,page)])]."""
    parser = RstParser(path.parent, root)
    items = parser.parse(path.read_text(encoding="utf-8", errors="replace"))
    return _items_to_sections(items, parser.subs, rst=True)


# ----------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------
def md_to_sections(path: Path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    items, para, in_fence = [], [], False

    def flush(code=False):
        if para:
            items.append(("p", "\n".join(para).strip("\n"), code))
            para.clear()

    for ln in lines:
        if ln.strip().startswith("```"):
            if in_fence:
                flush(True)
                in_fence = False
            else:
                flush()
                in_fence = True
            continue
        if in_fence:
            para.append(ln)
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", ln)
        if m:
            flush()
            items.append(("h", "h%d" % len(m.group(1)), clean_md_inline(m.group(2)).strip()))
            continue
        if not ln.strip():
            flush()
            continue
        if re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", ln):
            continue  # md table separator
        para.append(clean_md_inline(ln))
    flush(in_fence)
    return _items_to_sections(items, {}, rst=False)


# ----------------------------------------------------------------------------
# Shared: items -> sections
# ----------------------------------------------------------------------------
def _items_to_sections(items, subs, rst):
    levels = []  # list of level keys in order of first appearance
    stack = []   # [(level_idx, title)]
    sections = []  # (path_list, blocks)
    cur = ([], [])
    title = None
    for it in items:
        if it[0] == "h":
            _, key, t = it
            t = clean_rst_inline(t) if rst else t
            if key not in levels:
                levels.append(key)
            lvl = levels.index(key) if rst else int(key[1:]) - 1
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack.append((lvl, t))
            if title is None:
                title = t
            if cur[1]:
                sections.append(cur)
            cur = ([s[1] for s in stack], [(f"{'#' * (lvl + 1)} {t}", None)])
        else:
            _, txt, is_code = it
            if not is_code:
                txt = clean_rst_inline(txt) if rst else txt
            for k, v in subs.items():
                txt = txt.replace(f"|{k}|", v)
            if txt.strip():
                cur[1].append((txt, None))
    if cur[1]:
        sections.append(cur)
    return title, sections


# ----------------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------------
HEAD_RX = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,3})\s+([A-Z][A-Za-z0-9][^\n]{0,70})$")


def pdf_to_sections(path: Path):
    import pymupdf
    doc = pymupdf.open(str(path))
    pages = []
    for pno, page in enumerate(doc, start=1):
        ws = page.get_text("words")
        ws.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))
        rows, cur, cy = [], [], None
        for w in ws:
            yc = (w[1] + w[3]) / 2
            if cy is None or abs(yc - cy) <= 3.0:
                cur.append(w)
                cy = yc if cy is None else (cy + yc) / 2
            else:
                rows.append(cur)
                cur, cy = [w], yc
        if cur:
            rows.append(cur)
        lines = []
        for r in rows:
            r.sort(key=lambda w: w[0])
            lines.append(" ".join(w[4] for w in r).strip())
        pages.append(lines)
    # drop running headers / footers
    from collections import Counter
    cnt = Counter(l for p in pages for l in set(p[:2]))
    hdr = {l for l, c in cnt.items() if c >= max(3, len(pages) // 2) and len(pages) > 3}
    meta_title = (doc.metadata or {}).get("title") or ""
    sections, cur_path, cur_blocks, title = [], [], [], None
    stack = []
    for pno, lines in enumerate(pages, start=1):
        for l in lines:
            if not l or l in hdr or re.match(r"^\d+ of \d+$", l) or re.match(r"^Page \d+( of \d+)?$", l):
                continue
            m = HEAD_RX.match(l)
            if m and not re.search(r"[\d.]\s+\S+\s+\S+\s+[\d.-]+$", l) and len(l.split()) <= 10:
                depth = m.group(1).count(".") + 1
                while stack and stack[-1][0] >= depth:
                    stack.pop()
                stack.append((depth, l))
                if cur_blocks:
                    sections.append((cur_path, cur_blocks))
                cur_path, cur_blocks = [s[1] for s in stack], []
                if title is None and depth == 1:
                    title = None
            cur_blocks.append((l, pno))
    if cur_blocks:
        sections.append((cur_path, cur_blocks))
    if not title:
        title = meta_title.strip() or None
        if not title and pages and pages[0]:
            title = " ".join(pages[0][:2])
    return title, sections, len(pages)


# ----------------------------------------------------------------------------
# Chunking
# ----------------------------------------------------------------------------
def _split_long_block(text, page):
    """Split a block that exceeds MAX_WORDS by lines."""
    if words(text) <= MAX_WORDS:
        return [(text, page)]
    out, buf, bw = [], [], 0
    for ln in text.splitlines():
        lw = words(ln)
        if lw > MAX_WORDS:  # one gigantic line: split by words
            toks = ln.split()
            for k in range(0, len(toks), TARGET_WORDS):
                out.append((" ".join(toks[k:k + TARGET_WORDS]), page))
            continue
        if bw + lw > TARGET_WORDS and buf:
            out.append(("\n".join(buf), page))
            buf, bw = [], 0
        buf.append(ln)
        bw += lw
    if buf:
        out.append(("\n".join(buf), page))
    return out


def chunk_sections(sections):
    """sections -> list of dicts(section, text, page_start, page_end)."""
    chunks = []
    for path, blocks in sections:
        sec = " > ".join(path) if path else ""
        flat = []
        for t, p in blocks:
            flat.extend(_split_long_block(t, p))
        buf, bw, fresh = [], 0, 0
        sec_chunks = []

        def emit(final=False):
            nonlocal buf, bw, fresh
            if not buf:
                return
            fresh = 0
            text = "\n".join(b[0] for b in buf)
            pgs = [b[1] for b in buf if b[1] is not None]
            sec_chunks.append({"section": sec, "text": text,
                               "page_start": min(pgs) if pgs else None,
                               "page_end": max(pgs) if pgs else None})
            # overlap: keep trailing blocks up to OVERLAP_WORDS
            keep, kw = [], 0
            if not final:
                for b in reversed(buf):
                    w = words(b[0])
                    if kw + w > OVERLAP_WORDS:
                        break
                    keep.insert(0, b)
                    kw += w
            buf, bw = keep, kw

        for b in flat:
            w = words(b[0])
            if bw + w > MAX_WORDS and buf and bw > OVERLAP_WORDS:
                emit()
            buf.append(b)
            bw += w
            fresh += 1
            if bw >= TARGET_WORDS:
                emit()
        # leftover: only emit if it contains something not already in previous chunk
        if fresh:
            emit(final=True)
        chunks.extend(sec_chunks)
    # merge small neighbours
    merged = []
    for c in chunks:
        if merged and words(merged[-1]["text"]) < MIN_WORDS and words(merged[-1]["text"]) + words(c["text"]) <= MAX_WORDS:
            p = merged[-1]
            p["text"] += "\n" + c["text"]
            if c["page_end"] is not None:
                p["page_end"] = max(p["page_end"] or 0, c["page_end"])
                if p["page_start"] is None:
                    p["page_start"] = c["page_start"]
            if c["section"] and c["section"] != p["section"]:
                tail = c["section"].split(" > ")[-1]
                if tail not in p["section"]:
                    p["section"] = (p["section"] + " | " + tail) if p["section"] else c["section"]
        else:
            merged.append(dict(c))
    return merged


# ----------------------------------------------------------------------------
# Discover and process documents
# ----------------------------------------------------------------------------
def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def collect_docs():
    docs = []
    docs_commit, pdk_commit = git_commit(DOCS_REPO), git_commit(PDK_REPO)
    src = DOCS_REPO / "docs"
    for p in sorted(list(src.rglob("*.rst")) + list(src.rglob("*.md"))):
        rel = p.relative_to(src).as_posix()
        if rel.startswith(("_build", "env", "venv")) or rel == "common.inc":
            continue
        if p.suffix == ".rst":
            title, secs = rst_to_sections(p, src)
        else:
            title, secs = md_to_sections(p)
        if not secs:
            continue
        docs.append({"source": "ihp-open-pdk-docs", "kind": "docs-site", "path": f"docs/{rel}",
                     "title": title or p.stem, "commit": docs_commit, "license": "Apache-2.0",
                     "url": RTD_BASE + re.sub(r"\.(rst|md)$", ".html", rel), "sections": secs,
                     "pages": None, "anchors": True})
    for pattern, kind in PDK_FILES:
        for p in sorted(PDK_REPO.glob(pattern)):
            rel = p.relative_to(PDK_REPO).as_posix()
            if p.suffix.lower() == ".pdf":
                try:
                    title, secs, npages = pdf_to_sections(p)
                except Exception as e:  # noqa
                    print("PDF failed", rel, e, file=sys.stderr)
                    continue
            else:
                title, secs = md_to_sections(p)
                npages = None
            if not secs:
                continue
            docs.append({"source": "IHP-Open-PDK", "kind": kind, "path": rel, "title": title or p.stem,
                         "commit": pdk_commit, "license": "Apache-2.0",
                         "url": GH_PDK.format(commit=pdk_commit, path=rel), "sections": secs,
                         "pages": npages, "anchors": False})
    return docs


def build(no_dense=False):
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    docs = collect_docs()
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
        CREATE TABLE docs(id INTEGER PRIMARY KEY, source TEXT, kind TEXT, path TEXT, title TEXT, url TEXT,
                          license TEXT, commit_id TEXT, pages INTEGER, n_chunks INTEGER);
        CREATE TABLE chunks(id INTEGER PRIMARY KEY, doc_id INTEGER, ord INTEGER, section TEXT,
                            page_start INTEGER, page_end INTEGER, url TEXT, text TEXT, words INTEGER);
        CREATE VIRTUAL TABLE chunks_fts USING fts5(section, text, title, tokenize='porter unicode61');
    """)
    all_ctx = []
    manifest_docs = []
    cid = 0
    for di, d in enumerate(docs, start=1):
        chunks = chunk_sections(d["sections"])
        con.execute("INSERT INTO docs VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (di, d["source"], d["kind"], d["path"], d["title"], d["url"], d["license"], d["commit"],
                     d["pages"], len(chunks)))
        for k, c in enumerate(chunks):
            cid += 1
            last_sec = c["section"].split(" > ")[-1] if c["section"] else ""
            url = d["url"]
            if d["anchors"] and last_sec:
                url += "#" + slug(last_sec)
            con.execute("INSERT INTO chunks VALUES(?,?,?,?,?,?,?,?,?)",
                        (cid, di, k, c["section"], c["page_start"], c["page_end"], url, c["text"], words(c["text"])))
            con.execute("INSERT INTO chunks_fts(rowid, section, text, title) VALUES(?,?,?,?)",
                        (cid, c["section"], c["text"], d["title"]))
            all_ctx.append(f"{d['title']} > {c['section']}\n{c['text']}")
        manifest_docs.append({"source": d["source"], "path": d["path"], "title": d["title"],
                              "chunks": len(chunks), "pages": d["pages"], "url": d["url"]})
    con.commit()
    con.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('optimize')")
    con.commit()
    n_chunks = cid
    print(f"documents: {len(docs)}  chunks: {n_chunks}")

    index_types = ["sqlite-fts5-bm25"]
    dense_info = None
    if not no_dense:
        try:
            import numpy as np
            from fastembed import TextEmbedding
            cache = os.environ.get("RAG_MODEL_CACHE", str(Path.home() / ".cache" / "ihp_rag_models"))
            model = TextEmbedding(model_name=MODEL, cache_dir=cache)
            vecs = np.array(list(model.embed(all_ctx, batch_size=32)), dtype="float32")
            vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-9
            np.save(EMB_PATH, vecs)
            EMB_META.write_text(json.dumps({"model": MODEL, "dim": int(vecs.shape[1]), "n": int(vecs.shape[0])}))
            index_types.append("dense-embeddings-numpy+rrf-hybrid")
            dense_info = {"model": MODEL, "dim": int(vecs.shape[1])}
            print("dense embeddings:", vecs.shape)
        except Exception as e:  # noqa
            print("DENSE INDEX SKIPPED:", repr(e), file=sys.stderr)
            for p in (EMB_PATH, EMB_META):
                if p.exists():
                    p.unlink()
    con.close()

    sources = [
        {"name": "IHP-Open-PDK-docs (Sphinx source of ihp-open-pdk-docs.readthedocs.io/en/latest)",
         "repo": "https://github.com/IHP-GmbH/IHP-Open-PDK-docs", "local": str(DOCS_REPO),
         "commit": git_commit(DOCS_REPO), "license": "Apache-2.0"},
        {"name": "IHP-Open-PDK (libs.doc PDFs, READMEs, CHANGELOG)",
         "repo": "https://github.com/IHP-GmbH/IHP-Open-PDK", "local": str(PDK_REPO),
         "commit": git_commit(PDK_REPO), "license": "Apache-2.0"},
    ]
    sizes = {p.name: p.stat().st_size for p in (DB_PATH, EMB_PATH) if p.exists()}
    manifest = {
        "build_date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "index_types": index_types, "dense": dense_info,
        "chunking": {"target_words": TARGET_WORDS, "max_words": MAX_WORDS, "overlap_words": OVERLAP_WORDS},
        "n_documents": len(docs), "n_chunks": n_chunks, "index_sizes_bytes": sizes,
        "sources": sources, "documents": manifest_docs,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    print("sizes:", sizes)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-dense", action="store_true", help="build only the BM25 index")
    build(ap.parse_args().no_dense)
