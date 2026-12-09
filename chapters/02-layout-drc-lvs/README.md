# 第二章 · IHP 佈局、DRC 與 LVS / Chapter 2 · IHP layout, DRC and LVS

本資料夾是第二章的「驗證端」：產生佈局的腳本、參考網表、DRC／LVS 的包裝、截圖與所有被教材引用的數字。教材文字（`GUIDE_*.md`）另寫。
This folder is the verification side of chapter 2: layout generators, reference netlists, DRC / LVS wrappers, screenshots and every number the guide cites. The guide text (`GUIDE_*.md`) is written separately.

數字來源 / numbers come from: PDK `IHP-Open-PDK` commit `e73adb4045731ddec21634146d536380057f6a26`, KLayout 0.30.0（PDK 要求 ≥ 0.30.5，見教材 8.3 / the PDK asks for ≥ 0.30.5, see guide 8.3）, DRC `run_drc.py` maximal deck `--no_density`, LVS `run_lvs.py` → `data/ch2_results.json`。

結果 / Result：`zoo`（16 種元件）DRC 0、LVS 相符（15 顆、39 網路）；`lna_in`（LNA 輸入級＋焊墊）DRC 0、LVS 相符（5 顆、6 網路）；故意畫錯的 `lna_in_bad` 剛好抓到 `M1.b` 一條。
`zoo` (all device types): DRC 0, LVS match (15 devices, 39 nets); `lna_in` (LNA input stage + pad): DRC 0, LVS match (5 devices, 6 nets); the deliberately broken `lna_in_bad` trips exactly one rule, `M1.b`.

## 檔案 / Files

| 檔案 File | 用途 Purpose |
|---|---|
| `tools/env.sh` | 路徑與環境變數，其他腳本先 `source` / paths and environment, sourced by every script |
| `tools/zoo_lib.py` | pcell 呼叫、標籤、元件清單的共用函式 / shared helpers: pcell calls, labels, device list |
| `tools/gen_zoo.py`、`gen_lna_in.py`、`make_bad.py`（`.sh` 包裝）| 產生 `layout/zoo.gds`、`lna_in.gds`、`lna_in_bad.gds` / generate the three layouts |
| `tools/lvs_netlist.py` | 從 `data/*_devices.json` 輸出 LVS 參考網表 `lvs/*.cir` / writes the LVS reference netlists |
| `tools/pdk_run.py` | 呼叫 PDK 的 `run_drc.py`／`run_lvs.py`，在記憶體裡略過版本檢查 / calls the PDK scripts, skipping the version check in memory |
| `tools/make_deck.sh` | 複製並補丁 LVS deck 到 `lvs/deck/`（KLayout 0.30.0 用；可重產，不進 git）/ patched copy of the LVS deck (regenerable, git-ignored) |
| `tools/run_drc.sh`、`run_lvs.sh` | DRC／LVS 包裝，輸出 `drc/<名稱>.json`、`lvs/<名稱>.json` / wrappers writing the JSON summaries |
| `tools/drc_summary.py`、`lvs_report.py` | `.lyrdb` / `.lvsdb` → JSON |
| `tools/mim_facts.py` | 量 `cmim`／`rfcmim` 外框與面積代價（教材第 9 節）/ measures the MIM outlines (guide section 9) |
| `tools/render.sh`、`render.py`、`shoot.sh`、`shoot.py`、`term.py` | 佈局截圖與終端機截圖 / layout and terminal screenshots |
| `tools/build_results.py` | 彙整所有數字到 `data/ch2_results.json` / collects all numbers |
| `tools/flow.sh` | 一行重產一切 / regenerate everything |
| `tools/video_script.py` | 影片腳本（目前只有中文）/ video script (Chinese only for now) |
| `layout/*.gds`、`lvs/*.cir` | 佈局與參考網表（進 git）/ layouts and reference netlists (committed) |
| `drc/*.json`、`lvs/*.json` | DRC／LVS 摘要（進 git）；`drc/<名稱>/`、`lvs/<名稱>/` 的執行資料夾可重產，不進 git / summaries are committed, run folders are regenerable and git-ignored |
| `img/l0N_*.png`、`img/t0N_*.png` | KLayout 截圖與終端機截圖 / screenshots |
| `data/` | `ch2_results.json`（教材引用的唯一數字來源）、`*_devices.json`、`mim_*.json`、`known_limits.json` |

## 快速開始 / Quick start（WSL Ubuntu, root）

```bash
# 前提 / prerequisites（見教材第 2 節）：KLayout（apt）、IHP-Open-PDK 與 ciel 安裝的同一個 commit、
# /root/.venvs/ihp（含 klayout wheel）、xvfb + PIL（截圖）
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/02-layout-drc-lvs"
bash tools/flow.sh                                    # 全部重產，約 1 分鐘 / regenerate everything, about 1 minute

# 單獨跑 / one at a time
klayout -zz -r tools/gen_zoo.py -rd root="$PWD"      # 產生佈局 / generate a layout
bash tools/run_drc.sh layout/lna_in.gds              # DRC → drc/lna_in.json
bash tools/run_lvs.sh layout/lna_in.gds lvs/lna_in.cir   # LVS → lvs/lna_in.json
```

注意 / Notes
- `--no_density`：小區塊不可能達到全域密度，密度、填充與天線規則放到 ch5 全晶片。 / density, fill and antenna rules are left to the full chip in ch5.
- 專案路徑含空白，而 `run_lvs.py` 會用空白切路徑，所以 LVS 經由無空白的符號連結 `/root/.ihp_ch2`（`env.sh` 建立）。 / the repo path contains a space and `run_lvs.py` splits paths on spaces, so LVS goes through the space-free symlink `/root/.ihp_ch2`.
- pcell 一律用一般 MOS（`rfmode=0`）；`cmim` 要指定 `Calculate="C"`，電阻要 `Calculate="R"`。 / always use the ordinary MOS pcell (`rfmode=0`); `cmim` needs `Calculate="C"`, resistors `Calculate="R"`.
- RF 路徑的串聯電容用 `rfcmim`，旁路用 `cmim`（教材第 9 節）。 / series caps on the RF path use `rfcmim`, bypass uses `cmim` (guide section 9).
