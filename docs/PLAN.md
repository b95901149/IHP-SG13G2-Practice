# IHP SG13G2 PDK 實作練習 · 計畫書 / Plan

日期 / Date：2026-12-07　狀態 / Status：**v2**（已依 Fable 5.2 審核意見修訂，審核結論：approve with changes；修訂點見第 8 節）

## 0. 一句話目標

把 GF180PDK-Practice（`D:\clin\openPDK\openPDK`）的架構原封不動搬到 **IHP SG13G2（130 nm SiGe BiCMOS）開源 PDK**：同樣的網站、同樣的章節編排、同樣的工具鏈（Xschem · ngspice · KLayout），並且用**和 GF180 版一模一樣的電晶體架構**（RX-5G LNA 的 M1/M2 與偏壓鏡），在 IHP 上重新調參數。

本輪範圍（本週用量有限）：**網站骨架 + 第一章（單一電晶體特性）**。其他章節只在網站上列為「規劃中」。影片本輪不做，只先定好「中英雙配音」的做法（第 6 節）。

## 1. 參考專案拆解（GF180 版有什麼）

| 元件 | GF180 版 | IHP 版做法 |
|---|---|---|
| 網站 | `index.html`（單頁、章節分頁、中英切換、淺/深色、更新紀錄、RSS、訂閱） + `site-data.js` | **原樣複製**，只改文字、品牌、repo 網址；`site-data.js` 由腳本產生 |
| 網站資料 | `tools/build_site_data.py`：CH 清單、UPDATES、usage 表、feed.xml、CHANGELOG、YouTube 上傳包 | 複製並精簡：拿掉 GF180 特有的 usage json 與 YouTube 上傳包（影片之後再加），保留 CH／APPX／UPDATES／planned／feed |
| 部署 | `.github/workflows/pages.yml`（push main → GitHub Pages） | 原樣複製 |
| 章節 | `chapters/NN-name/`：`GUIDE_*.md`、`GUIDE_*.en.md`、各自 html/pdf、`img/`、`tools/`、`xschem/` | 同樣結構 |
| 文件 | `docs/INSTALL(.en).md`、`docs/THIRD_PARTY`、`docs/USAGE.md`、`docs/PLAN*.md` | INSTALL 改成 IHP 版；THIRD_PARTY 改列 IHP（Apache-2.0） |
| PDF | `tools/md2pdf.py`（Markdown → HTML → Edge 印 PDF） | 原樣複製 |

## 2. 製程對照（為什麼不是「直接換名字」）

| 項目 | GF180MCU D | IHP SG13G2 |
|---|---|---|
| 節點 | 180 nm CMOS | 130 nm SiGe BiCMOS |
| 核心 NMOS | `nfet_03v3`（3.3 V，Lmin 0.28 µm） | `sg13_lv_nmos`（1.2 V，Lmin 0.13 µm）；`sg13_hv_nmos`（3.3 V，Lmin 0.45 µm） |
| MOS 模型 | BSIM4（ngspice 內建） | **PSP 103**，ngspice 需載入 OSDI 模組。**git 版 PDK 不附預編 .osdi**：要裝 OpenVAF，跑 `libs.tech/verilog-a/openvaf-compile-va.sh`，再用 PDK 的 `.spiceinit`（載入 `psp103`、`psp103_nqs`、`r3_cmc`、`mosvar`、`cap_cmomi`、`cap_cmomf` 六個 .osdi） |
| 尺寸參數 | `w` 每 finger？`nf`、`m` | 子電路 `sg13_lv_nmos d g s b w l ng m`：**`w` 是總寬**、finger 數叫 **`ng`**（不是 nf）、`m` 為並聯倍數；另有 `rfmode=1`（含閘極電阻的 RF 版，ch3 再用） |
| 製程角 | `.lib sm141064.ngspice typical` | `.lib cornerMOSlv.lib mos_tt`、`cornerMOShv.lib mos_tt` |
| op 變數 | `@m.xm1.m0[id]` | OSDI 實例：`@n.xm1.nsg13_lv_nmos[...]`（名稱用 ngspice `show` 確認） |
| 特色元件 | MIM、poly 電阻 | **SiGe HBT `npn13G2`（fT/fmax ≈ 350/450 GHz）**、MIM `cmim`、`rsil/rppd/rhigh` |
| 測試電路 | `xschem/` tests | `libs.tech/xschem/sg13g2_tests/` |
| 安裝 | `ciel enable --pdk-family gf180mcu` | `ciel enable --pdk-family ihp-sg13g2 <hash>`，失敗則 `git clone IHP-Open-PDK`（`PDK_ROOT`、`PDK=ihp-sg13g2`） |

**電晶體移植原則（ch1 的核心）**：GF180 LNA 的 M1 是 `nfet_03v3 W=100u L=0.28u nf=10 m=2`，偏壓 VGS≈0.90 V、Id≈3.56 mA、gm≈21.5 mS、fT≈13 GHz、VDD=1.8 V。在 IHP 上保留同樣的**拓樸與 finger 結構（nf=10、m=2）**，依序做三種對照：

0. **GF180 基準現場重算**：WSL 已有 `gf180mcuD`，用同一支腳本、同一套萃取方式（AC 求 gm/gds/Cgg/fT）重跑 GF180 M1，不抄舊數字。偏壓 VGS=0.90 V、**VDS=0.85 V**（M1 在 1.8 V 疊接下的實際 VDS）。
1. **同 W、取 Lmin**：`sg13_hv_nmos`（3.3 V I/O 元件）`w=100u l=0.45u ng=10 m=2`，VDS=0.85 V、VDD 仍用 1.8 V 對齊 GF180。L 從 0.28 變 0.45 µm，gm、fT 預期比 GF180 差——用來說明「hv 不是 RF 的選擇」。
2. **lv_nmos 重調**（`l=0.13u`，VDD=1.2 V，M1 的 VDS≈0.55 V）：
   - **2a 同 gm、同 Id**：gm≈21.5 mS、Id≈3.5 mA（gm/Id≈6 /V，強反轉），求 W 與 VGS。
   - **2b 同 gm、gm/Id≈12–15 /V**：求 W、VGS 與省下的電流。
   - 每 finger 寬 ≤ 5 µm，`ng` 由總寬推出，不硬套 ng=10。
3. 比較表：Id、Vth（定電流法 100 nA·W/L，並與 PSP op 變數對照）、Vdsat、gm、gm/Id、gds、本質增益 gm/gds、Cgg、fT、Id/W，以及 **headroom 列：Vdsat1+Vdsat2 vs VDD**。註明 lv 的最大電壓 1.5 V，電感負載的汲極擺幅會超過 VDD（ch3 的風險）。
4. 一個點上把 AC 求得的 gm 和 OSDI op 值互相比對（誤差 < 1%）。

偏壓鏡縮放表與整顆 LNA 移到 ch3，本輪不做。

## 3. Repo 結構（本輪建立）

```
index.html, site-data.js, feed.xml        課程網站（從 GF180 版複製改寫）
assets/site.css, assets/img/              網站樣式、首頁精選圖
.github/workflows/pages.yml               GitHub Pages 部署
tools/build_site_data.py, tools/md2pdf.py 網站資料產生器、PDF 轉檔
docs/PLAN.md, docs/INSTALL(.en).md, docs/THIRD_PARTY.md, docs/CHANGELOG.md
chapters/01-pdk-xschem/
  GUIDE_PDK_Xschem_IHP.md / .en.md (+ .html/.pdf)
  README.md
  pdk_catalog.md / .csv                   IHP 元件目錄
  img/                                    截圖、掃描圖、對照圖
  data/ch1_results.json                   所有寫進教材的數字（教材只引用這裡的數）
  tools/pdk_catalog.py, mos_quick.py, transplant.py, shoot.sh
  xschem/xschemrc, tb_nmos_char.sch
Progress.md                               即時進度
README.md                                 中英並列
```

`.gitignore` 沿用 GF180 版（不 commit PDK、mp4、私有資料）。

## 4. 第一章內容大綱（對應 GF180 ch1，章名「IHP PDK 元件導覽與 Xschem 繪圖」）

1. 準備環境：WSL、ngspice ≥ 42（OSDI）、Xschem、安裝 IHP PDK、**裝 OpenVAF、編譯 .osdi、複製 PDK 的 `.spiceinit`**，確認沒有 "unknown device" 警告。
2. PDK 裡有什麼：元件命名、分類（MOS／HBT／被動／ESD／pad），`pdk_catalog.py` 產生精簡目錄表。
3. 快速找元件：`pdk_catalog.py find nmos 1.2v`、`show sg13_lv_nmos`；PDK 內建 `sg13g2_tests`（**原封不動跑一個 MOS 測試電路**）。
4. 快速查電晶體參數：`mos_quick.py sg13_lv_nmos --w .. --l .. --ng .. --vgs .. --vds ..`，`--sweep` 出 Id／gm/Id／fT 圖；`w` 是總寬、`ng` 是 finger 數。
5. **電晶體移植**（IHP 版新增）：`transplant.py` 現場重算 GF180 基準與 case 1／2a／2b，出對照表與疊圖（gm/Id–Id/W、fT–Id/W）。
6. 用 Xschem 畫 nmos 特性測試電路、網表、模擬、看波形（截圖用 Xvfb 自動拍）；op 結果與 `mos_quick.py` 交叉驗證。
7. 給初學者的提醒、常用指令、常見錯誤（OSDI 沒載入、`nf` 寫成 `ng`、`w` 總寬、VDD 1.2 V／1.5 V 上限）。

本輪不做：HBT `npn13G2`（VBIC、測試電路不同，移到 ch3 預告）、偏壓鏡縮放表、完整元件 CSV。

教材中文為主；**數字凍結後**再做英文翻譯（開頭註明以中文為準），兩種語言都出 html/pdf（沿用 md2pdf，成本低）。

## 5. 分工（多模型）

| 工作 | 負責 | 產出 |
|---|---|---|
| 計畫書撰寫、README、Progress、最後整合 | Opus 5.5（主對話） | 本文件 |
| 計畫審核 | **Fable 5.2** | 審核意見（已併入 v2） |
| 網站骨架（index.html、site.css、build_site_data.py、INSTALL、THIRD_PARTY） | Sonnet 5.5 子代理 A | 網站 |
| IHP PDK、OpenVAF、`pdk_catalog.py`／`mos_quick.py`／`transplant.py`、出圖、`ch1_results.json`、Xschem 測試電路與截圖、`Makefile` | Sonnet 5.5 子代理 B | `chapters/01-*/` |
| 第一章中文教材 | Opus | GUIDE md |
| 英文翻譯、html/pdf | Sonnet 子代理 | GUIDE .en.md、html、pdf |
| 結果審查（數字是否來自 json、圖是否對） | Opus 抽查 | Progress 記錄 |

### 驗收條件

- OSDI 六個模組載入無 "unknown device" 警告；PDK 內一個 `sg13g2_tests` MOS 測試電路不修改即可跑。
- `mos_quick.py` 的 op 點與該測試電路（或 Xschem 測試電路）的 Id 差 < 1%；AC 求得的 gm 與 OSDI op 的 gm 差 < 1%。
- `ch1_results.json` 記錄 PDK commit hash、ngspice 版本、OpenVAF 版本、corner；教材裡每個數字都出自這個檔。
- `make ch1`（或 `bash tools/run_all.sh`）一行重產所有圖、表與 json。
- 網站本機開啟（`python -m http.server`）中英切換正常、ch1 分頁能開 html/pdf。

## 6. 影片：中、英文各做一支（2026-12-08 改版）

原本的設計是「畫面不帶語言、兩條音軌共用一份畫面」。但 YouTube 內嵌播放器無法指定音軌，網站本來就要放兩支影片，所以改成**中文、英文各自獨立的兩支影片，各自內嵌字幕與配音**：

1. **一份雙語腳本當唯一來源**：每章 `tools/video_script.py`，每個場景一筆 `{img, title: {zh, en}, zh: [句…], en: [句…], boxes}`。兩種語言的句數可以不同，但**場景一一對應**，內容只改一處。
2. **各走各的節奏**：中文、英文分別 TTS（`zh-TW-HsiaoChenNeural`、`en-US-AndrewNeural`），每一句一個字幕＋一段語音，畫面長度跟著該語言的語音走。不需要調語速、補靜音或對齊時間軸。
3. **字幕燒進畫面**：畫面最下方保留固定的字幕帶（150 px），截圖放在字幕帶以上，不會被蓋住。另外產生同時間軸的 `.srt`，**上傳到 YouTube 是選用的**（畫面已有字幕；上傳的好處只有搜尋索引與自動翻譯，觀眾開 CC 時會看到兩層字幕）。
4. **共用產生器** `tools/make_video.py --chapter 01 --lang zh|en`：沿用 GF180 的方法（一個場景 = 一張圖 + 標題；一句 = 一個字幕 + 一段 TTS；ffmpeg 串接），配色改成本站的橘紅 RF 主題。
5. **輸出**：每個版本一個資料夾 `youtube/upload/chNN/{zh,en}/`，放影片（mp4 不進 git）、`thumbnail.png`、`title.txt`、`description.txt`、`tags.txt`、`subtitles.srt`；預覽影格放 `youtube/videos/_preview/`。
6. **上傳輔助頁** `youtube/uploader.html`：每章兩張卡（中文版、英文版），可一鍵複製標題／說明／標籤、勾選上傳步驟、貼上影片連結後自動產生 `YT_IDS` 與 `YT_IDS_EN` 兩行，貼回 `tools/build_site_data.py`。
7. **網站**：中文介面播 `yt`，英文介面播 `yt_en`；`yt_en` 還沒上傳時退回 `yt` 並打開英文 CC。
8. **注意**：燒進去的字幕改不了，錯字要重新輸出、重新上傳（網址會換）。上傳前先看過一次，或先設「不公開」確認。旁白是 AI 合成語音，YouTube 的「變更或合成的內容」要如實勾選。

## 7. 風險與待確認

| 風險 | 處理 |
|---|---|
| ciel 的 ihp-sg13g2 版本裝不起來或內容不完整 | 改用 `git clone --depth 1 https://github.com/IHP-GmbH/IHP-Open-PDK`，PDK_ROOT 指過去；json 記錄 commit |
| 沒有 OpenVAF → 沒有 .osdi | 下載 OpenVAF（或 openvaf-r）Linux 版放 `/usr/local/bin`，跑 PDK 的編譯腳本 |
| PSP op 變數名稱和 BSIM4 不同 | gm／gds／Cgg／fT 用 AC 求；Vth 用定電流法並與 PSP op 變數對照；名稱用 `show` 確認 |
| lv_nmos 1.2 V 下 cascode headroom 不夠 | 對照表加 headroom 列；ch3 再處理（可能改 1.5 V 或折疊式） |
| GF180 vs IHP 對照會讓人誤以為是「哪家比較好」 | 教材明講：節點不同、目的只是讓同一個電路架構在新製程跑起來 |
| GitHub repo 名稱與帳號 | 暫定 `b95901149/IHP-SG13G2-Practice`；本輪不建 repo、不 push，等你確認 |

## 8. Fable 審核紀錄（v1 → v2）

| # | 等級 | 意見 | 處理 |
|---|---|---|---|
| 1 | must-fix | IHP 的 finger 參數是 `ng`，`w` 是總寬 | 第 2 節加尺寸參數列；M1 寫成 `w=100u ng=10 m=2` |
| 2 | must-fix | git 版 PDK 沒有預編 .osdi，要 OpenVAF 編譯；`.spiceinit` 載入 6 個模組 | 第 2、4、7 節改為主要路徑 |
| 3 | must-fix | op 變數路徑是 `@n.xm1.nsg13_lv_nmos[...]`；AC 求不出 Vth | Vth 用定電流法並對照 op；AC gm 與 op gm 交叉驗證 |
| 4 | must-fix | 要固定 VDS（GF180 M1 約 0.85 V；lv 約 0.55 V）並看 headroom | 第 2 節逐案寫 VDS，加 headroom 列與 1.5 V 上限 |
| 5 | should | case 2 過度限制 | 拆成 2a（同 gm 同 Id）、2b（同 gm、gm/Id 12–15） |
| 6 | should | case 1 不是「同尺寸」 | 改稱「同 W、取 Lmin」，說明 hv 不是 RF 用 |
| 7 | should | GF180 基準要現場重算 | 改為 case 0 現場重算 |
| 8 | should | 縮減範圍 | 移除 HBT 預告、偏壓鏡表、完整 CSV；英文翻譯等數字凍結後做。**保留** html/pdf（你要中英對照，md2pdf 成本低） |
| 9 | should | 影片：YouTube 忽略 MP4 第二音軌、內嵌無法指定音軌、靜音空白、錄影時間固定、字幕 zh-Hant | 第 6 節改為兩支影片為主、語速調整、靜態畫面為主 |
| 10 | should | 驗收條件 | 第 5 節新增驗收條件 |
| 11 | nit | hv case 的 VDD、`rfmode=1`、INSTALL 設 PDK_ROOT | 已寫入 |

## 9. 追加：第一章的 ADS 交叉驗證（2026-12-08）

目標：把 ch1 用的同一套 IHP PSP 模型搬進 Keysight ADS 2025（`C:\Program Files\Keysight\ADS2025_Update1`，hpeesofsim），對同樣的偏壓與尺寸，比較 ngspice（OSDI）與 ADS 的數值差多少；抽取流程寫成可重用的 MD（`docs/MODEL_EXTRACTION_ngspice_to_ADS.md`），之後其他專案（含 HBT、被動元件）可照做。

已知事實：IHP 的 Verilog-A 原始碼是 PSP **103.8.2**（`releasenotesPSP103.8.2.txt`），模型卡註記 PSP 103.6；ADS 內建 `psp103` 模擬 **103.11**（文件另列 103.82）。所以版本差異要分開量。

### 兩條路線（都做，用來歸因）

| 路線 | 做法 | 意義 |
|---|---|---|
| A：同一份 Verilog-A | ADS 編譯 PDK 的 `psp103.va`（ADS 的 Verilog-A 載入機制），模型卡參數照搬 | 模型程式碼相同，差異只來自模擬器（收斂、數值、op 定義） |
| B：ADS 內建 PSP103 | 用 ADS 內建 `psp103`（version 參數盡量設成 103.8x），參數照搬 | 實務上商用 PDK 的做法；差異 = 模擬器 + 模型版本 |

### 抽取步驟（寫進 MD）

1. 在 ngspice 端把 `cornerMOSlv.lib mos_tt` → `sg13g2_moslv_mod.lib` 的子電路與 `.model`（含 corner 參數運算式）**攤平成數值**：所有 `.param` 求值、子電路內的幾何運算（w、l、ng、m → PSP 實例參數）寫成 ADS 參數運算式或數值。
2. 產生 ADS 網表：`.model`（PSP103 或 VA 模組）+ 子電路 `sg13_lv_nmos(d g s b)`，參數 w、l、ng、m；hv 同理。
3. **正確性檢查（先做）**：同一顆、同一偏壓，比 ADS 與 ngspice 的 op 輸出（ids、gm、gds、cgg…），以及兩邊攤平後的模型參數清單逐項比對（參數數量、數值）。
4. 測試矩陣（全部在 typical、27 °C）：
   - T1 單點：ch1 例子 `sg13_lv_nmos w=10u l=0.13u ng=2`，VGS=VDS=0.6 V。
   - T2 DC 掃描：Id–VGS（VDS 0.6 V）、Id–VDS 曲線族；比較 Id 與 gm 的最大相對誤差（只計 Id > 1 nA 的點）。
   - T3 小訊號：2-port S/Y 參數 0.1–100 GHz（理想 bias tee），求 gm、Cgg、fT（|h21|=1），與 ngspice AC 比。
   - T4 移植案例：case 1、2a、2b 三組（hv 與 lv）單點全部參數。
5. 允收（沿用 GF180 第 0 章的標準）：Id、gm 差 < 0.1 %（路線 A）、< 1 %（路線 B）；S 參數 ≤ 0.05 dB／0.5°；fT 差 < 1 %。不合格時要指出是哪個參數或哪個版本差異造成，不准調參數湊數字。
6. 產出：`chapters/01-pdk-xschem/ads/`（腳本、網表、結果 json、比較圖）；教材新增一節「ADS 交叉驗證」與對照表（中英文）；`docs/MODEL_EXTRACTION_ngspice_to_ADS.md`（中英並列，通用步驟 + IHP 實例 + 常見陷阱）。

ADS 授權與安裝都只在 Windows；ngspice 參考值沿用 WSL 的 ch1 流程（`mos_quick.py`），ADS 端用 ADS 內建 Python（`ADS2025_Update1\tools\python\python.exe`）驅動 hpeesofsim。ADS 的 dataset 不進 git，只留 json 與圖。

### 9.1 Fable 審核後的修訂（2026-12-08）

| # | 等級 | 意見 | 處理 |
|---|---|---|---|
| 1 | must-fix | `.model` 不是靜態的：`sg13g2_moslv_parm.lib` 在子電路**裡面** include，卡片用到子電路參數 w、l、ng、pre_layout（如 `iginvlw`、`cfrw='2e-16/ng'`、dlq/lov） | 第 1 步改為：只把 corner 純量求值；ADS 的 model 放在子電路內，保留這些運算式；`a ? b : c`、`floor()` 奇偶判斷翻成 ADS 語法 |
| 2 | must-fix | 包裝範圍：沒有外加 R/C；包裝是依 ng 奇偶算 as/ad/ps/pd（z1、z2、wmin）、`nf=ng`、`mult=m`、`ngcon=2`、`dta=trise`、`delvto=0`、`factuo=1`；`rfmode=1` 會換成 `PSPNQS103VA` | 本輪只做 **rfmode=0、pre_layout=1**，寫進 MD 的限制 |
| 3 | must-fix | 路線 B 前提錯：ADS 內建 psp103 只跑 103.11，其他 version 只警告；卡片是 level 103.60，含 swedge 等 ADS 文件沒列的參數 | 路線 B 先過「hpeesofsim 是否接受卡片、哪些參數被丟掉」的關卡；結果**只報告、不設允收** |
| 4 | must-fix | 環境要釘住：ngspice temp = tnom = 27 °C、gmin 1e-12；卡片 `tr=27`、`trj=21`；VA 用 `$simparam("gmin")` | ADS 網表明寫 `Options Temp=27 Tnom=27` 與 gmin；記錄 ADS 的 `$simparam` 回傳值 |
| 5 | should | 路線 A 做法：模組名 `PSP103VA` 不會撞內建 psp103；.va 與所有 include 要放在 `<wrk>/veriloga`（或 `USER_VERILOGA_PATH`），不要用 `$HPEESOF_DIR/veriloga`（裡面有 2005 年的舊 PSP.va） | 照做，並記錄編譯警告 |
| 6 | should | `m=2` 在 ngspice 是 2 倍 ids／cgg；ADS 只傳 `mult=m` | 加一個 m=2 測試 |
| 7 | should | fT／Cgg 方法要和 `mos_quick.py` 一樣（gm@1 MHz、Cgg@100 MHz、\|h21\| 每十倍頻 40 點到 1 THz） | ADS 用同頻點與內插；另算 gm/(2πCgg) |
| 8 | should | op 變數定義：PSP `cgg` 不含重疊電容、`ids` 不含接面／閘極電流 | 同定義相比；端點電流另外比 |
| 9 | should | 路線 A 可以更嚴 | 允收改為：路線 A Id/gm < 0.01 %、S ≤ 0.05 dB／0.5°、fT < 0.5 %；用絕對＋相對誤差 |
| 10 | nit | MD 要有參數差異表、運算式翻譯表、單位規則、pmos 符號、版本歸因方法、雜訊不在範圍 | 寫進 MD |
