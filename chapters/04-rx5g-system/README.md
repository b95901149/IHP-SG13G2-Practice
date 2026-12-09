# 第四章 · IHP RX-5G 接收前端系統 / Chapter 4 · IHP RX-5G receiver front-end system

本資料夾是第四章的全部內容：網表產生器、各方塊與全鏈模擬腳本、LVS 網表、圖與所有被教材引用的數字。教材文字見 `GUIDE_RX5G_System_IHP.md`（中文，為準）與 `GUIDE_RX5G_System_IHP.en.md`（英文翻譯）。
This folder holds everything of chapter 4: the netlist generator, block and full-chain simulation scripts, LVS netlists, figures and every number the guide cites. The guide text is `GUIDE_RX5G_System_IHP.md` (Chinese, authoritative) and `GUIDE_RX5G_System_IHP.en.md` (English translation).

環境 / environment：IHP-Open-PDK `e73adb40`、ngspice 45.2＋OSDI（PSP103）、WSL Ubuntu、Python 3。
結果 / Result：ch3 的 LNA＋兩顆 Gilbert 混頻器（I/Q）＋頂端偏壓 LC VCO＋RC-CR 正交 LO 鏈，tt27 全鏈 CG 25.29／25.12 dB、IIP3 −10.81 dBm、I/Q 相位誤差 0.26°、IRR 40.0 dB；15 角落相位誤差最大 1.83°、VCO 15/15 涵蓋 3.6 GHz；LO 洩漏要求槽電感與 Lg 的 k 壓到約 0.001。
ch3 LNA + two Gilbert mixers (I/Q) + top-biased LC VCO + RC-CR quadrature LO chain: at tt27 the full chain gives CG 25.29/25.12 dB, IIP3 −10.81 dBm, I/Q phase error 0.26°, IRR 40.0 dB; over 15 corners the phase error is at most 1.83° and the VCO covers 3.6 GHz in 15/15; LO leakage requires the tank-to-Lg coupling k to be about 0.001.

## 檔案 / Files

| 檔案 File | 用途 Purpose |
|---|---|
| `tools/rx.py` | 網表產生器（單一數值來源；模擬版與 LVS 版）/ netlist generator (single source of numbers; simulation and LVS versions) |
| `tools/bias_table.py`、`tail_check.py` | 偏壓介面 `.op` 驗證、15 角落尾端 headroom / bias-interface `.op` check, 15-corner tail headroom |
| `tools/vco_tb.py`、`vco_corners.py`、`vt_cal.py`、`startup.py` | VCO 調諧、角落、V_TUNE 校正、起振裕度 / VCO tuning, corners, V_TUNE calibration, start-up margin |
| `tools/lin_tb.py`、`fullchain.py`、`corners.py` | lin_tb、全鏈暫態、15 角落 / lin_tb, full-chain transient, 15 corners |
| `tools/nf_tb.py`、`nf_cal.py` | 混頻器 trnoise 雜訊與校正 / mixer trnoise noise and its calibration |
| `tools/leak_k.py` | LO 洩漏 vs k / LO leakage vs k |
| `tools/run_typ.sh` | typical 一鍵重產 / regenerate the typical results |
| `tools/video_script.py` | 影片雙語腳本 / bilingual video script |
| `design/bias_interface.md` | 偏壓介面表（設計目標）/ bias-interface table (design targets) |
| `netlist/*_lvs.cir`、`rx_top_sim.cir` | 各方塊 LVS 網表與頂層模擬網表 / per-block LVS netlists and top-level simulation netlist |
| `img/*.png` | 教材圖 / guide figures |
| `data/ch4_typ.json`、`ch4_corners.json` 等 | 教材引用的唯一數字來源 / single source of the cited numbers |
| `GUIDE_RX5G_System_IHP[.en].md/.html/.pdf` | 教材（中英文）/ the guide (Chinese and English) |

## 快速開始 / Quick start（WSL Ubuntu）

```bash
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/04-rx5g-system"
bash tools/run_typ.sh          # typical 全鏈重產，約 8 分鐘 / regenerate typical results, about 8 minutes
python3 tools/corners.py       # 15 角落，32 核心平行，另外在背景跑 / 15 corners, 32 cores in parallel, run separately in the background
```

注意 / Notes
- 所有模擬都經過 ch2 的 `tools/sim.py`。 / all simulations go through ch2's `tools/sim.py`.
- 本章只做電路，佈局在 ch5。 / this chapter is circuit only; layout is in ch5.
- PSP103 在 OSDI 0.3 下雜訊為 0，系統 NF 由混頻器 trnoise＋Friis 估算。 / PSP103 noise is 0 under OSDI 0.3, so the system NF is estimated from mixer trnoise + Friis.
