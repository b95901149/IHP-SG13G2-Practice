#!/usr/bin/env python3
"""Query the local IHP SG13G2 documentation index.

  /root/.venvs/rag/bin/python rag/query.py "question" [-k 5] [--json] [--mode hybrid|bm25|dense] [--full]

Works with BM25 only (plain python3, stdlib) when embeddings.npy / fastembed are unavailable.
"""
import argparse
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "index" / "ihp_docs.sqlite"
EMB = HERE / "index" / "embeddings.npy"
EMB_META = HERE / "index" / "embeddings.json"

STOP = set("""a an the of for to in on at by is are was were be been how what which who when where why do does did
can could should would i we you it its this that these those and or with from as into about use using""".split())


def tokens(q):
    return [t for t in re.findall(r"[A-Za-z0-9]+", q.lower()) if t not in STOP]


def bm25_search(con, q, n):
    toks = tokens(q)
    if not toks:
        return []
    expr = " OR ".join(f'"{t}"' for t in dict.fromkeys(toks))
    rows = con.execute(
        "SELECT rowid, bm25(chunks_fts, 4.0, 1.0, 2.0) AS s FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY s LIMIT ?",
        (expr, n)).fetchall()
    return [(r[0], -r[1]) for r in rows]


def dense_search(q, n):
    if not (EMB.exists() and EMB_META.exists()):
        return None
    try:
        import numpy as np
        from fastembed import TextEmbedding
    except Exception:
        return None
    meta = json.loads(EMB_META.read_text())
    cache = os.environ.get("RAG_MODEL_CACHE", str(Path.home() / ".cache" / "ihp_rag_models"))
    model = TextEmbedding(model_name=meta["model"], cache_dir=cache)
    qv = np.array(list(model.query_embed([q]))[0], dtype="float32")
    qv /= np.linalg.norm(qv) + 1e-9
    sims = np.load(EMB) @ qv
    top = np.argsort(-sims)[:n]
    return [(int(i) + 1, float(sims[i])) for i in top]


def rrf(lists, k=60):
    sc = {}
    for lst in lists:
        for rank, (cid, _) in enumerate(lst):
            sc[cid] = sc.get(cid, 0.0) + 1.0 / (k + rank + 1)
    return sorted(sc.items(), key=lambda x: -x[1])


def snippet(text, q, width=60):
    toks = set(tokens(q))
    ws = text.split()
    if len(ws) <= width:
        return " ".join(ws)
    best, bi = -1, 0
    for i in range(0, len(ws) - width + 1, 10):
        hit = sum(1 for w in ws[i:i + width] if re.sub(r"\W+", "", w.lower()) in toks)
        if hit > best:
            best, bi = hit, i
    return ("... " if bi else "") + " ".join(ws[bi:bi + width]) + " ..."


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query")
    ap.add_argument("-k", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--mode", choices=["hybrid", "bm25", "dense"], default="hybrid")
    ap.add_argument("--full", action="store_true", help="print full chunk text instead of a snippet")
    a = ap.parse_args()
    if not DB.exists():
        sys.exit("index missing: run  python rag/build_rag.py  first")
    con = sqlite3.connect(DB)
    pool = max(50, a.k * 5)
    lists, used = [], []
    if a.mode in ("hybrid", "bm25"):
        lists.append(bm25_search(con, a.query, pool))
        used.append("bm25")
    if a.mode in ("hybrid", "dense"):
        d = dense_search(a.query, pool)
        if d is None:
            if a.mode == "dense":
                sys.exit("dense index/fastembed not available")
            print("[note] dense index unavailable, using BM25 only", file=sys.stderr)
        else:
            lists.append(d)
            used.append("dense")
    fused = rrf(lists)[:a.k] if len(lists) > 1 else lists[0][:a.k]
    out = []
    for rank, (cid, score) in enumerate(fused, start=1):
        r = con.execute("""SELECT c.section, c.page_start, c.page_end, c.url, c.text, d.title, d.path, d.source, d.license, d.commit_id
                           FROM chunks c JOIN docs d ON d.id=c.doc_id WHERE c.id=?""", (cid,)).fetchone()
        sec, p0, p1, url, text, title, path, source, lic, commit = r
        page = None if p0 is None else (str(p0) if p0 == p1 else f"{p0}-{p1}")
        out.append({"rank": rank, "score": round(score, 5), "chunk_id": cid, "source": f"{source}:{path}",
                    "doc_title": title, "section": sec, "page": page, "url": url, "license": lic,
                    "commit": commit[:10], "text": text if (a.full or a.json) else None,
                    "snippet": snippet(text, a.query)})
    if a.json:
        print(json.dumps({"query": a.query, "mode": "+".join(used), "results": out}, ensure_ascii=False, indent=1))
        return
    print(f"# query: {a.query}   [{'+'.join(used)}]")
    for o in out:
        loc = f"p.{o['page']}" if o["page"] else o["url"]
        print(f"\n[{o['rank']}] {o['source']}  |  {o['doc_title']}\n    section: {o['section'] or '-'}\n    where:   {loc}   (commit {o['commit']}, {o['license']})")
        body = o["text"] if a.full else o["snippet"]
        print("    " + body.replace("\n", "\n    "))


if __name__ == "__main__":
    main()
