# 第三方內容與版權

原則：**不能或不適合放進本 repo 的第三方內容，一律不放，只留連結。**

| 項目 | 本 repo 有放嗎 | 取得方式（連結） |
|---|---|---|
| IHP Open PDK（SG13G2 模型、規則檔、符號、測試電路） | 否 | https://github.com/IHP-GmbH/IHP-Open-PDK （Apache-2.0）；安裝步驟見 [INSTALL.md](INSTALL.md) |
| Xschem | 否 | https://xschem.sourceforge.io/ （GPL-2.0） |
| ngspice | 否 | https://ngspice.sourceforge.io/ （修訂版 BSD；部分元件為其他自由授權） |
| KLayout | 否 | https://www.klayout.de/ （GPL-3.0） |
| ciel | 否 | https://github.com/fossi-foundation/ciel （Apache-2.0） |
| 旁白語音（規劃中） | 否 | 之後用 AI 合成語音；影片放在 YouTube |

本 repo 內的圖、資料與網表，是用上述公開工具由作者與 Claude 產生的成果。授權以各專案官方公告為準；若你發現有不該公開的內容，請開 Issue，我會立即移除。

## 本機文件索引（RAG）

`rag/` 會從 IHP PDK 文件建一個本機搜尋索引（SQLite FTS5 + 可選的向量嵌入）：ihp-open-pdk-docs 的 Sphinx 原始檔（Apache-2.0）與 IHP-Open-PDK 內的說明文件與 PDF（Apache-2.0）。原始檔與建好的索引不進 git（`rag/sources/`、`rag/index/`），只 commit 腳本與 `rag/manifest.json`。說明見 [rag/README.md](../rag/README.md)。
