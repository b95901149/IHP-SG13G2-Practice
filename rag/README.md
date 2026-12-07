# IHP SG13G2 文件 RAG 索引 / Local docs retrieval index

本機檢索 IHP SG13G2 開源 PDK 文件（製程規格、佈局規則、DRC/LVS、模擬流程）。
Local retrieval over the IHP SG13G2 open-PDK documentation (process spec, layout rules, DRC/LVS, simulation flow).

## 收錄內容 / What is indexed

| Source | Commit | License |
|---|---|---|
| Sphinx source of <https://ihp-open-pdk-docs.readthedocs.io/en/latest/> = `IHP-GmbH/IHP-Open-PDK-docs` (`docs/**/*.rst,*.md`, CSV/list tables expanded) | `f79c1aa616361a5980994feffda1e2766a4b500b` | Apache-2.0 |
| `IHP-GmbH/IHP-Open-PDK` (`libs.doc/doc/*.pdf`: process spec, layout rules, EM overview; HBT noise PDFs; top-level README/CHANGELOG; tool READMEs under `libs.tech`) | `e73adb4045731ddec21634146d536380057f6a26` | Apache-2.0 |

Skipped on purpose: measurement data (`libs.doc/meas/**/*.mdm`) and the 3000+ page MOS model-vs-measurement plot reports. Exact document list and chunk counts: `manifest.json`.

Chunks are 300-600 words, split by section/heading (PDF: by detected numbered headings), 50-word overlap, each with source file, section path, page (PDF) or readthedocs URL, license.

## 重建 / Rebuild

```bash
# one-time (WSL; system python is Debian-managed -> venv)
python3 -m venv /root/.venvs/rag && /root/.venvs/rag/bin/pip install pypdf pymupdf fastembed numpy
git clone --depth 1 https://github.com/IHP-GmbH/IHP-Open-PDK-docs.git /root/ihp-open-pdk-docs
# PDK clone expected at /root/IHP-Open-PDK (override: IHP_DOCS_REPO / IHP_PDK_REPO env vars)

cd "/mnt/d/clin/IHP-SG13G2 PDK-practice"
/root/.venvs/rag/bin/python rag/build_rag.py            # BM25 + dense (~30 s on CPU)
/root/.venvs/rag/bin/python rag/build_rag.py --no-dense # BM25 only
```

Output: `rag/index/ihp_docs.sqlite` (FTS5/BM25), `rag/index/embeddings.npy` (BAAI/bge-small-en-v1.5, 384-d; model cached in `~/.cache/ihp_rag_models`). Both git-ignored.

## 查詢 / Query

```bash
/root/.venvs/rag/bin/python rag/query.py "MIM capacitor capacitance per area" -k 5
/root/.venvs/rag/bin/python rag/query.py "Metal1 minimum width" --json      # machine-readable, full text
python3 rag/query.py "..." --mode bm25                                       # stdlib only, no venv needed
```

Default is hybrid (reciprocal-rank fusion of BM25 + dense); falls back to BM25 automatically if embeddings/fastembed are missing. Use `--full` for whole chunks. Tip: put rule IDs / parameter names (`M1.a`, `CMIMA`, `sg13_hv_nmos`) in the query; PDF numbers are authoritative over prose.

## 給 Claude / agents 的用法 / How agents should use it

- 回答 PDK 數值、設計規則、模型名稱、工具流程前，先跑 `query.py`，**引用來源**：PDF 寫「檔名 p.頁碼 + 章節」，docs 站寫 readthedocs URL。
- Before stating a PDK number, rule or flow, run `query.py` and cite the result (PDF: file + page + section; docs site: URL). If the hits disagree, prefer the PDF spec (process spec / layout rules) and say which revision.
- 檢索不到就說沒查到，不要憑記憶補數值。 If nothing relevant is returned, say so; do not fill in values from memory.
- 索引內容為 Apache-2.0 文件，但原始檔與索引不進 git。 Raw sources and index are not committed.
