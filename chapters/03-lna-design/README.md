# 第三章 · IHP 3.5 GHz LNA 設計 / Chapter 3 · IHP 3.5 GHz LNA design

本資料夾是第三章的全部內容：模擬與最佳化腳本、最終網表、圖與所有被教材引用的數字。教材文字見 `GUIDE_LNA_Design_IHP.md`（中文，為準）與 `GUIDE_LNA_Design_IHP.en.md`（英文翻譯）。
This folder holds everything of chapter 3: simulation and optimisation scripts, final netlists, figures and every number the guide cites. The guide text is `GUIDE_LNA_Design_IHP.md` (Chinese, authoritative) and `GUIDE_LNA_Design_IHP.en.md` (English translation).

環境 / environment：IHP-Open-PDK `e73adb40`、ngspice 45.2＋OSDI（PSP103）、WSL Ubuntu、Python 3（無 scipy）。
結果 / Result：1.2 V `sg13_lv_nmos` 疊接 LNA，S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB（3.5 GHz，tt27）、15/15 角落通過；PSP103 在 OSDI 0.3 下雜訊為 0，NF 用外加 4kTγgm 模型；另附 SiGe HBT 對照表。
1.2 V `sg13_lv_nmos` cascode LNA: S11 −13.5 dB, S21 17.5 dB, NF 2.00 dB (3.5 GHz, tt27), 15/15 corners pass; PSP103 noise is 0 under OSDI 0.3, so NF uses an external 4kTγgm model; a SiGe HBT side table is included.

## 檔案 / Files

| 檔案 File | 用途 Purpose |
|---|---|
| `tools/input_load.py` | ESD＋焊墊的固定輸入負載 / fixed input load of ESD + pad |
| `tools/spiral.py`、`pcell_check.tcl` | 電感模型與 PDK Tcl 公式比對 / inductor model and its check against the PDK Tcl formula |
| `tools/headroom.py` | 1.2 V 疊接 headroom / cascode headroom |
| `tools/lab.py`、`lna.py` | 網表產生器（模擬版、LVS 版）與單次模擬 / netlist generators and single run |
| `tools/opt.py` | Nelder–Mead 最佳化 / optimiser |
| `tools/final.py`、`report.py`、`summarize.py` | 終值、角落、IIP3、SOA、出圖、json / final values, corners, IIP3, SOA, plots, json |
| `tools/hbt_compare.py` | SiGe HBT vs MOS 對照表 / HBT vs MOS table |
| `tools/run_all.sh` | 一鍵重跑 / regenerate everything |
| `netlist/lna_sim.cir`、`lna_lvs.cir` | 最終網表 / final netlists |
| `img/*.png` | 教材圖 / guide figures |
| `data/ch3_results.json`、`hbt_compare.json`、`ch3_curves.npz` | 教材引用的唯一數字來源與曲線 / single source of the cited numbers, and curves |
| `GUIDE_LNA_Design_IHP[.en].md/.html/.pdf` | 教材（中英文）/ the guide (Chinese and English) |

## 快速開始 / Quick start（WSL Ubuntu）

```bash
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/03-lna-design"
bash tools/run_all.sh          # 全部重產（含最佳化，約 100 秒）/ regenerate everything (about 100 s)
python3 tools/hbt_compare.py   # HBT 對照表，另外跑 / HBT table, run separately
```

注意 / Notes
- 所有模擬都經過 ch2 的 `tools/sim.py`（`--swsoa`）。 / all simulations go through ch2's `tools/sim.py` with `--swsoa`.
- PSP103 在 OSDI 0.3 下雜訊為 0，MOS 的 NF 與 NFmin 是外加模型的結果。 / PSP103 noise is 0 under OSDI 0.3; MOS NF and NFmin come from the external noise model.
