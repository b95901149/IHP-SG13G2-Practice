# 第五章 · IHP RX-5G 全晶片佈局 / Chapter 5 · IHP RX-5G full-chip layout

本資料夾是第五章的全部內容：區塊單元與全晶片產生器、DRC／LVS 腳本與報告、互感與佈局後反標工具、圖與所有被教材引用的數字。教材文字見 `GUIDE_RX5G_Layout_IHP.md`（中文，為準）與 `GUIDE_RX5G_Layout_IHP.en.md`（英文翻譯）。
This folder holds everything of chapter 5: the block-cell and full-chip generators, DRC/LVS scripts and reports, the mutual-coupling and post-layout back-annotation tools, figures and every number the guide cites. The guide text is `GUIDE_RX5G_Layout_IHP.md` (Chinese, authoritative) and `GUIDE_RX5G_Layout_IHP.en.md` (English translation).

環境 / environment：IHP-Open-PDK `e73adb40`、KLayout 0.30.0（DRC／LVS）、ngspice 45.2＋OSDI（PSP103）、WSL Ubuntu、Python 3。
結果 / Result：把 ch4 的接收前端畫成一顆 2600 × 1760 µm、17 個焊墊的晶片；全晶片 DRC 0 違規、LVS 相符（177 顆元件、76 條網）；槽電感與 Lg／Ld／Ls 的 k 最大 1.83×10⁻⁴。佈局後 tt27（V_TUNE 重調 1.671 V、Cd／Rd 重調）CG 17.4／17.1 dB（ch4 為 25.3／25.1）、IRR 33.6 dB；ss85／ff−40 只報數字，CG 9.3／11.0 與 20.1／19.5 dB。約 8 dB 的增益缺口已追到根因：LNA 內部的 Lg／Ls 走線約 −4.9 dB、LO 鏈約 −2.2 dB、LNA 出線約 −2.0 dB；見教材第 7.3 節。
The ch4 receiver front end drawn as one 2600 × 1760 µm chip with 17 pads: full-chip DRC 0 violations and an LVS match (177 devices, 76 nets); the tank-to-Lg/Ld/Ls coupling k is at most 1.83×10⁻⁴. Post-layout at tt27 (V_TUNE re-bisected to 1.671 V, Cd/Rd retuned): CG 17.4/17.1 dB (ch4: 25.3/25.1), IRR 33.6 dB; ss85 / ff−40 are report-only, with CG 9.3/11.0 and 20.1/19.5 dB. The gain gap of about 8 dB is root-caused: LNA-internal Lg/Ls routes about −4.9 dB, LO chain about −2.2 dB, LNA-out routes about −2.0 dB; see section 7.3 of the guide.

## 檔案 / Files

| 檔案 File | 用途 Purpose |
|---|---|
| `tools/env.sh` | 環境設定 / environment setup |
| `tools/floorplan.py`、`prelayout.py` | W5a 平面圖、電感 k 搜尋、佈局前 RC 估計與 tt27 全鏈 / W5a floorplan, inductor k search, pre-layout RC estimate and tt27 full chain |
| `tools/kextract.py`、`top_k.py` | Neumann 互感與最終佈局的 k / Neumann mutual inductance and the k of the final layout |
| `tools/lay_lib.py`、`gen_blocks.py`、`gen_top.py` | 15 個區塊單元與全晶片組裝（決定性產生器）/ the 15 block cells and full-chip assembly (deterministic generators) |
| `tools/run_drc.sh`、`run_lvs.sh`、`pdk_run.py`、`lvs_netlist.py`、`lvs_report.py`、`drc_summary.py`、`summarize.py` | DRC／LVS 與報告 / DRC, LVS and reports |
| `tools/run_top.sh`、`run_all.sh`、`flow.sh`、`flow_all.sh` | 一鍵流程 / one-shot flows |
| `tools/conn_check.py`、`rcheck.py`、`hbm.py`、`density.py` | 連通檢查、焊墊路徑電阻、HBM 估算、填充示範與密度 / connectivity, pad path resistance, HBM estimate, fill demo and density |
| `tools/backannot.py`、`postlayout.py`、`postlayout_corners.py` | 佈局後反標、tt27 重調、ss85／ff−40 / back-annotation, tt27 retune, ss85/ff−40 |
| `tools/render_top.py`、`render_lib.py`、`render.sh` | 出圖 / figures |
| `tools/video_script.py` | 影片雙語腳本 / bilingual video script |
| `layout/`、`drc/`、`lvs/` | GDS、DRC 與 LVS 報告 / GDS, DRC and LVS reports |
| `img/*.png` | 教材圖 / guide figures |
| `data/*.json` | 教材引用的唯一數字來源 / single source of the cited numbers |
| `GUIDE_RX5G_Layout_IHP[.en].md/.html/.pdf` | 教材（中英文）/ the guide (Chinese and English) |

## 快速開始 / Quick start（WSL Ubuntu）

```bash
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/05-rx5g-layout"
source tools/env.sh                 # 環境 / environment
python3 tools/gen_blocks.py         # 15 個單元 / the 15 cells
bash tools/run_top.sh               # 全晶片組裝＋DRC＋LVS / full-chip assembly + DRC + LVS
python3 tools/postlayout.py         # tt27 佈局後反標與 Cd/Rd 重調 / tt27 back-annotation and Cd/Rd retune
python3 tools/postlayout_corners.py # ss85、ff-40 報告值 / ss85 and ff-40 report values
```

注意 / Notes
- 各腳本的確切參數與順序以 `tools/run_all.sh`、`flow_all.sh` 為準。 / the exact arguments and order are in `tools/run_all.sh` and `flow_all.sh`.
- 所有 ngspice 模擬都經過 ch2 的 `tools/sim.py`，電路數字來自 ch4。 / all ngspice runs go through ch2's `tools/sim.py`; the circuit numbers come from ch4.
- `tools/pdk_run.py` 原樣執行 PDK 的 DRC／LVS 腳本，只略過 KLayout 版本檢查。 / `tools/pdk_run.py` runs the PDK DRC/LVS scripts unchanged except that it skips the KLayout version check.
- 全晶片沒有填充（waiver「fill at tape-out」）。 / the full chip has no fill (waiver "fill at tape-out").
