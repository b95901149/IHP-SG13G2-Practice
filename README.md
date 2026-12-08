# IHP SG13G2 PDK 實作練習 · IHP SG13G2 PDK Practice

> 用開源工具鏈（**Xschem · ngspice · KLayout**）和 IHP **SG13G2（130 nm SiGe BiCMOS）開源 PDK**，從電路圖、模擬一路做到（之後）DRC／LVS 都通過的 GDS。本課程把 GF180 版的 RX-5G LNA 電晶體架構原封不動搬到 IHP，再針對 IHP 重新調參數。
> 姊妹專案：[GF180PDK 實作練習](https://b95901149.github.io/GF180PDK-Practice/)。
> 🌐 課程網頁：**[https://b95901149.github.io/IHP-SG13G2-Practice/](https://b95901149.github.io/IHP-SG13G2-Practice/)**（右上角可切換 English）
>
> From schematic and simulation, eventually all the way to a DRC/LVS-clean GDS, with open-source tools (**Xschem · ngspice · KLayout**) and the IHP **SG13G2 (130 nm SiGe BiCMOS) open PDK**. This course re-runs the exact transistor architecture of the GF180 RX-5G LNA on IHP and re-tunes it there.
> Sister project: [GF180PDK Practice](https://b95901149.github.io/GF180PDK-Practice/).
> 🌐 Course site: **[https://b95901149.github.io/IHP-SG13G2-Practice/?lang=en](https://b95901149.github.io/IHP-SG13G2-Practice/?lang=en)** (switch language at the top right)

## ⚠️ 先說清楚：這是怎麼做出來的 · How this was made

- 整個專案是由 **Claude Code** 協助建置與自動開發：**Claude Opus 5.5** 規劃與撰寫，**Fable 5.2** 審核，**Sonnet 5.5** 執行模擬。
- repo 作者**沒有太多佈局與電路設計經驗**，工作是**審核 AI 產出的東西**，再決定下一步。
- 目標是**熟悉整套工具鏈**，以及展示「開源 PDK ＋ AI 助手」讓入門變得多容易；**不是**要做高性能的晶片。教材中的規格與數據是學習範例，不保證可量產、也未經過實際流片與量測。GF180 與 IHP 的對照只是為了讓同一個電路架構在新製程跑起來，不是比較哪家製程比較好。
- 教學對象：修過基礎微波系統導論、但沒有太多量測與 EDA 經驗的學生。

<!-- -->

- The whole project was built and developed with **Claude Code**: **Claude Opus 5.5** plans and writes, **Fable 5.2** reviews, and **Sonnet 5.5** runs the simulations.
- The repo author **has little layout and circuit design experience**; the author's job is to **review what the AI produces** and decide the next step.
- The goal is to **learn the whole tool chain** and show how easy an "open PDK + AI assistant" makes getting started, **not** to build a high-performance chip. Specs and data in the guides are learning examples: not production-ready, never taped out or measured. The GF180 vs. IHP comparison only gets the same circuit architecture running on a new process; it is not a ranking of the two.
- Audience: students who have taken an introductory microwave systems class but have little measurement or EDA experience.
- The English guides are translations of the Chinese originals, made with Claude; where they differ, the Chinese version is authoritative.

## 電晶體移植與參數掃描 · Transplant and parameter sweep

| | |
|---|---|
| ![sweep](assets/img/c1_sweep.png) | ![transplant](assets/img/c1_transplant.png) |
| **一行指令查電晶體參數**（ch1）：`sg13_lv_nmos` 的 Id、gm/Id、fT 隨偏壓掃描，PSP103 經 OSDI 載入 ngspice。<br>**Transistor parameters in one command** (ch1): Id, gm/Id and fT of `sg13_lv_nmos` swept over bias, with PSP103 loaded into ngspice through OSDI. | **電晶體移植**（ch1）：GF180 `nfet_03v3` 搬到 IHP lv／hv nmos，比較 fT 對 Id/W 的曲線與各案例的工作點。<br>**Transistor transplant** (ch1): GF180 `nfet_03v3` moved to IHP lv/hv nmos; fT vs Id/W curves with the operating point of each case. |
## 課程內容 · Chapters

目前只有第 1 章；其餘章節規劃中，影片製作中（中英雙配音）。
Only chapter 1 so far; the other chapters are planned, and the videos are in preparation (Chinese and English narration).

| 章 Ch. | 主題 Topic | 中文教材 Chinese | English | 狀態 Status |
|---|---|---|---|---|
| ch1 | PDK 元件導覽、電晶體移植與 Xschem 繪圖<br>PDK device tour, transistor transplant and Xschem schematics | [md](chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.md) · [html](chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.html) · [pdf](chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.pdf) | [md](chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.md) · [html](chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.html) · [pdf](chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.pdf) | 已上線 online |
| ch2 | 佈局、DRC 與 LVS<br>Layout, DRC and LVS | | | 規劃中 planned |
| ch3 | LNA 設計：從 ngspice 網表起步，含 SiGe HBT 選項<br>LNA design: starting from an ngspice netlist, with a SiGe HBT option | | | 規劃中 planned |
| ch4 | 接收前端系統<br>Receiver front-end system | | | 規劃中 planned |
| ch5+ | 改善與迭代<br>Improvements and iterations | | | 規劃中 planned |

進度與計畫 · Progress and plan：[Progress.md](Progress.md) · [docs/PLAN.md](docs/PLAN.md)（中文）

## 自己動手 · Do it yourself

1. 安裝 WSL Ubuntu 與工具：[docs/INSTALL.md](docs/INSTALL.md)。<br>Install WSL Ubuntu and the tools: [docs/INSTALL.en.md](docs/INSTALL.en.md).
2. 從 ch1 開始。各章 `tools/` 有產圖與資料的腳本。<br>Start with ch1. Each chapter's `tools/` has the scripts that make its figures and data.

## Repo 結構 · Repo layout

```
index.html, site-data.js, feed.xml   課程網頁（GitHub Pages），中文／English 切換 · course site with a language switch
chapters/01-pdk-xschem/              各章教材（GUIDE_*.md 中文、GUIDE_*.en.md 英文，各含 pdf/html）、img、data、tools、xschem
                                     guides per chapter (GUIDE_*.md Chinese, GUIDE_*.en.md English, each with pdf/html), img, data, tools, xschem
assets/                              site.css、首頁精選圖 img/ · site styles, selected images in img/
docs/                                PLAN、INSTALL（中／英）、THIRD_PARTY（中／英）、CHANGELOG · plan, install (zh/en), third-party notes (zh/en), changelog
tools/                               build_site_data.py（網站資料、feed、changelog）、md2pdf.py · site data / feed / changelog generator, Markdown → PDF
.github/workflows/pages.yml          push main → GitHub Pages
Progress.md                          即時進度 · live progress
```

影片檔（mp4）放在 YouTube，不放在 repo；網頁用內嵌播放。每章中文、英文各一支（各自內嵌字幕與配音），網頁依語言嵌入對應的影片。影片由 `tools/make_video.py` 從每章的雙語腳本產生，上傳用 `youtube/uploader.html`。

Videos (mp4) live on YouTube, not in the repo; the site embeds them. Each chapter has a Chinese and an English video (each with its own narration and burned-in subtitles), and the site embeds the one matching the page language. Videos are rendered by `tools/make_video.py` from each chapter's bilingual script; `youtube/uploader.html` helps with the upload.

## 授權與免責 · License and disclaimer

- 本 repo 的文字、圖與腳本：見 [LICENSE](LICENSE)。
- IHP Open PDK（Apache-2.0）、Xschem、ngspice、KLayout 等屬各自作者與授權，這裡只引用與示範；見 [docs/THIRD_PARTY.md](docs/THIRD_PARTY.md)。
- 內容由 AI 產生並經作者審核，可能有錯；請以實際製程文件與規則為準。

<!-- -->

- Text, images and scripts in this repo: see [LICENSE](LICENSE).
- The IHP Open PDK (Apache-2.0), Xschem, ngspice, KLayout and other tools belong to their authors under their own licenses; this repo only cites and demonstrates them. See [docs/THIRD_PARTY.en.md](docs/THIRD_PARTY.en.md).
- The content was generated by AI and reviewed by the author, and may contain mistakes; follow the actual process documents and rules.
