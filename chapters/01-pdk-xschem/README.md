# 第一章 · IHP PDK 元件導覽與 Xschem 繪圖 / Chapter 1 · IHP PDK tour and Xschem

本資料夾是第一章的「模擬端」：腳本、Xschem 測試電路、截圖與所有被教材引用的數字。教材文字（`GUIDE_*.md`）另寫。
This folder is the simulation side of chapter 1: scripts, the Xschem testbench, screenshots and every number the guide cites. The guide text (`GUIDE_*.md`) is written separately.

數字來源 / numbers come from: PDK `IHP-Open-PDK` commit `e73adb4045731ddec21634146d536380057f6a26`（`v0.3.0-1152-ge73adb40`）, ngspice 45.2, OpenVAF 23.5.0, corner `mos_tt`（GF180: `typical`）, 27 °C → `data/ch1_results.json`。

## 檔案 / Files

| 檔案 File | 用途 Purpose |
|---|---|
| `tools/pdk_catalog.py` | 元件目錄：`find <關鍵字>`、`show <元件>`、無參數時寫 `pdk_catalog.md` / device catalog |
| `pdk_catalog.md` | 47 個符號的精簡目錄（元件、大類、電壓、說明）/ compact catalog |
| `tools/mos_quick.py` | 單點工作點（Id、Vth、Vdsat、gm、gds、Cgg、fT）與 `--sweep` 圖；`--pdk ihp-sg13g2` / `--pdk gf180mcuD` / op point and sweep for both PDKs |
| `tools/transplant.py` | 電晶體移植：GF180 M1 → IHP hv / lv（case 0、1、2a、2b）→ `data/transplant*.{json,md}`、`img/transplant_{gmid,ft}.png` |
| `tools/crosscheck.py` | 驗收：OSDI 六模組、PDK 測試電路原封不動執行、Id 與 mos_quick 比對、AC gm vs op gm → `data/crosscheck.json` |
| `tools/make_results.py` | 彙整所有數字到 `data/ch1_results.json` / collects all numbers |
| `tools/run_all.sh`、`Makefile` | 一行重產一切 / regenerate everything (`make ch1`) |
| `tools/shoot.sh`、`tools/shots.tcl`、`tools/netlist.tcl` | 在 Xvfb 中拍 Xschem 與終端機截圖；批次出網表 / headless screenshots and netlisting |
| `xschem/xschemrc` | 載入 PDK 的 xschemrc，開啟本章測試電路 / sources the PDK xschemrc |
| `xschem/tb_nmos_char.sch` | `sg13_lv_nmos` 特性測試電路（w=10u l=0.13u ng=2，Id–VDS 掃描）/ the testbench |
| `xschem/simulations/.spiceinit` | PDK `libs.tech/ngspice/.spiceinit` 的複本（載入六個 OSDI 模組）/ copy of the PDK `.spiceinit` |
| `img/x0N_*.png`、`img/t0N_*.png` | Xschem 截圖與終端機截圖 / screenshots |
| `data/` | `ch1_results.json`（教材引用的唯一數字來源）、`transplant_table.md` 等 |

## 快速開始 / Quick start（WSL Ubuntu, root）

```bash
# 1. PDK + OSDI（只需一次 / once）
git clone https://github.com/IHP-GmbH/IHP-Open-PDK /root/IHP-Open-PDK      # 或 ciel enable --pdk-family ihp-sg13g2 <hash>
# OpenVAF 23.5.0 → /usr/local/bin/openvaf（https://openva.fra1.cdn.digitaloceanspaces.com/openvaf_23_5_0_linux_amd64.tar.gz）
cd /root/IHP-Open-PDK/ihp-sg13g2/libs.tech/verilog-a && bash openvaf-compile-va.sh     # 產生 ../ngspice/osdi/*.osdi（6 個）
export PDK_ROOT=/root/IHP-Open-PDK PDK=ihp-sg13g2            # ciel 安裝時 PDK_ROOT=/root/.ciel
cp $PDK_ROOT/$PDK/libs.tech/ngspice/.spiceinit ~/.spiceinit   # 或放在跑 ngspice 的資料夾 / or into the run folder

# 2. 玩玩看 / try it
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/01-pdk-xschem"
python3 tools/pdk_catalog.py find nmos 1.2v
python3 tools/pdk_catalog.py show sg13_lv_nmos
python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vgs 0.6 --vds 0.6
python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vds 0.6 --sweep --png sweep.png
python3 tools/mos_quick.py nfet_03v3 --pdk gf180mcuD --w 100u --l 0.28u --nf 10 --m 2 --vgs 0.9 --vds 0.85
python3 tools/transplant.py
cd xschem && xschem          # 開啟 tb_nmos_char.sch（要有 PDK_ROOT / PDK 環境變數）
```

注意 / Notes
- IHP：`w` 是**總寬**，finger 數叫 **`ng`**（不是 `nf`），`m` 是並聯倍數；每根 finger 寬建議 ≤ 5 µm。 / `w` is the total width, fingers are `ng`, `m` is the multiplier.
- lv 元件標稱 1.2 V（最大 1.5 V）、hv 3.3 V。 / lv nominal 1.2 V (max 1.5 V), hv 3.3 V.
- ngspice 要找得到 `.spiceinit`，否則會出現 unknown device。 / without `.spiceinit` ngspice cannot find the OSDI devices.
- Xschem 3.4.4 載入 PDK 的 xschemrc 時會警告缺一個 cheatsheet 符號，可忽略。 / harmless symbol warning with xschem 3.4.4.

## 重產一切 / Regenerate

```bash
bash tools/run_all.sh            # 或 make ch1；約 1–2 分鐘（含截圖）
SKIP_SHOTS=1 bash tools/run_all.sh   # 不拍截圖，約 40 秒
```

會重產 `pdk_catalog.md`、`data/*`、`img/*`，並複製兩張重點圖到 `../../assets/img/c1_sweep.png`、`c1_transplant.png`。
截圖需要 `xvfb openbox xterm xdotool imagemagick fonts-dejavu fonts-noto-cjk`（`apt install`）。

## ADS 交叉驗證 / ADS cross-check（`ads/`）

同一個 IHP PSP103 模型搬進 Keysight ADS 2025 與 ngspice 比較（教材第 7 節）。需要 Windows 上的 ADS 2025 Update 1。
The same IHP PSP103 model, moved into Keysight ADS 2025 and compared with ngspice (guide section 7). Needs ADS 2025 Update 1 on Windows.

| 檔案 File | 用途 Purpose |
|---|---|
| `ads/ng2ads_psp.py` | ngspice 子電路 + 模型卡 → ADS 網表（路線 A：Verilog-A；路線 B：內建 psp103）/ converter |
| `ads/compare.py`、`ng_ref.py`、`adsrun.py`、`make_figs.py` | 測試矩陣、ngspice 參考值、跑 hpeesofsim、出圖 / test matrix, reference, runner, figures |
| `ads/soa_check.py` | 安全工作區（SOA）檢查示範：swsoa 開／關、路線 A／B（教材 7.4）/ SOA-check demo (guide 7.4) |
| `ads/run_ads_compare.ps1` | 一行重跑（約 4–5 分鐘；`-ReuseNg`、`-Quick`）/ one-command rerun |
| `ads/data/ads_compare.json` | 全部數字、版本、警告、通過與否 / all numbers, versions, warnings, pass/fail |
| `ads/data/psp_param_diff.json` | 模型卡參數 vs ADS 接受的參數 / card vs ADS-accepted parameters |

抽取方法（可重用）：[docs/MODEL_EXTRACTION_ngspice_to_ADS.md](../../docs/MODEL_EXTRACTION_ngspice_to_ADS.md)
Reusable extraction method: [docs/MODEL_EXTRACTION_ngspice_to_ADS.md](../../docs/MODEL_EXTRACTION_ngspice_to_ADS.md)
