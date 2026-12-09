# RX-5G 接收前端移植到 IHP SG13G2 · 計畫書 / Plan for porting the RX-5G receiver to IHP

日期 / Date：2026-12-09　狀態 / Status：**v2**（已依 Fable 5.2 審核修訂：approve with changes，5 must-fix、6 should、5 nit；見第 7 節）
前一份計畫：[PLAN.md](PLAN.md)（網站骨架與 ch1）。本計畫涵蓋 ch2 之後的章節。

---

## 0. 目標與總額度

把 GF180 課程裡做了五個版本（ch4 → ch8）的 **RX-5G 接收前端**（5G NR n78：LNA → I/Q Gilbert 混頻器 ← VCO／LO 緩衝器，含偏壓、ESD、焊墊），在 IHP SG13G2 上**從電路到 DRC／LVS 乾淨的全晶片 GDS 再做一次**，寫成中英文教材與影片。

**總額度：本專案用量 ≤ 每週額度的 10%。** 這是硬限制，凌駕於「做得完整」之上；做不完的項目寫進「已知限制」，不另開版本追。

額度指**整個專案（ch2–ch5）的總用量**，不是每週各用 10%；跨週做的話累計計算。停損有兩條，先到先停：API 等值累計達 $85，或使用者回報的每週用量增量累計達 10%（$ 換算 % 的誤差約 2 倍）。

| 換算 | 數字 | 出處 |
|---|---|---|
| 每週價值（API 等值） | 約 $808–924 | GF180 `docs/USAGE.md`：$100 月費 ≈ $3,500–4,000 月價值 |
| 實測對照 | ch6 $18.22 ≈ 每週 2%（69→71%）；ch7 $14.61 ≈ 1%（71→72%） | 同上（百分比是整數，誤差大） |
| **10% 額度** | **≈ $85 API 等值**（取保守值） | — |
| GF180 對應章節花費 | ch3 $6.75、ch4 $21.45、ch5 $33.57、ch6 $18.22、ch7 $14.61、ch8 ≈ 每週 20%（77→97%，未結算，約 $170） | 合計約 **$265**，是本預算的 3 倍 |

所以本計畫必須把成本壓到 GF180 的三分之一。做法見第 2 節。

---

## 1. 要搬的是哪一個系統

**以 GF180 ch8 的 v4 為終點架構，直接一次設計到位**，不重走 v1→v2→v3→v3.1→v4 的改版歷程。GF180 五個版本學到的事，在 IHP 版變成**起始設計規則**：

| GF180 學到的事（章節） | IHP 版一開始就照做 |
|---|---|
| 走線寄生讓增益掉 2 dB，原因是 LNA 汲極槽失諧（ch8 §5） | 平面規劃前先用估計長度算走線 RC，佈局前模擬就帶入 |
| LS–LT1 互耦讓 RF 焊墊 LO 洩漏 −85 → −25 dBm（ch8 §2） | 平面規劃階段只用電感外框跑互感估算（`kextract` 的 Neumann 積分版），**LNA 電感與 VCO 電感 k ≤ 0.001 才開始繞線**（原 0.01，ch4 後收緊）；不用固定距離，因為 IHP 電感尺寸不同。**ch4 更新（2026-12-10）：槽↔Lg k = 0.01 時 RF 焊墊洩漏 −31 dBm，門檻改為 k ≤ 0.001**（`chapters/04-rx5g-system/data/lo_leak_k.json`） |
| iqbuf 離混頻器太遠，ss/85 °C LO 擺幅不足（ch8 §9） | I/Q 緩衝器緊貼混頻器（≤ 0.3× 原距離），isobuf 緊貼 RC-CR |
| 焊墊到箝位的電阻 LVS 看不到（ch8 §4.4） | 一開始就有 `rcheck.py`（焊墊→箝位電阻自動檢查） |
| 同一規格兩種量法差 3 dB（IIP3） | 規格表每一列寫明量法 |
| 單次週期圖 NF 的散布被誤當物理（ch6 勘誤） | 系統 NF 用 Welch 多種子（`nf_full.py` 的方法）或 `.noise` |
| 填充後 DRC 從幾分鐘變 5 小時 | 填充放最後，只跑一次 |

### 1.1 方塊（沿用 GF180 v4 的方塊清單）

LNA（電感退化疊接）、兩顆 Gilbert 混頻器（I、Q）、LC VCO（槽電感用有中心抽頭的 `inductor3`）、LO 緩衝器、isobuf → RC-CR 多相 → iqbuf／q_iqbuf、主偏壓與 I/Q 偏壓、ESD、焊墊、封環。

**相對 GF180 v4 拿掉一樣**：π 低通＋Wilkinson 的 LO 測試輸出，改成一顆 hv 緩衝直接到焊墊。少 3 顆電感，GF180 的 lo1／lo2 不平衡（LWB–LWC k = 0.038）問題整個消失，互感對數與繞線也大減。

GF180 原專案的 `spiral.py`、`sim.py`、`layout_top.py` **不在這台電腦上**；ch8 留下的 `iq_design/{blocks,design,system}.py` 與 `layout_v4/*.py` 是可讀的快照，但不能直接執行。**IHP 版重建一個精簡的模擬骨架**，方塊拓樸照 ch8 的 `blocks.py` 抄。

### 1.2 規格表（量法寫在每一列）

| 項目 | 目標 | 量法 |
|---|---|---|
| 頻帶 | n78 3.3–3.8 GHz；RF 3.5、LO 3.6、IF 0.1 GHz（同 GF180） | — |
| LNA S11 | ≤ −10 dB（3.3–3.8 GHz，typical 與 15 角落） | `.sp`，含 ESD 與焊墊電容 |
| LNA NF | ≤ 2.5 dB @ 3.5 GHz（typical） | `.noise` |
| LNA 增益 | ≥ 15 dB | `.sp` S21 |
| LNA 穩定 | μ > 1（0.1–20 GHz） | `.sp` |
| SOA（lv） | 設計目標各端電壓 ≤ 1.5 V（`sim.py` 自己量暫態峰值）；`SWSOA=1`（模型卡門檻 1.6 V）零警告是第二道防線 | `sim.py` 把警告彙總成（元件、類型、最大值）計數，不回傳原始 log |
| SOA（hv） | 以製程額定 3.3 V（+10%）為準；模型卡的 VDS/VGS/VGD 3.0 V、VDB/VSB 1.6 V 門檻偏保守，相關警告列為已知模型限制，只報計數 | 同上 |
| 轉換增益 I／Q | typical ≥ 25 dB | 全鏈暫態（實際 VCO） |
| IIP3 | ≥ −11 dBm | **兩種都報**：lin_tb（理想 LO）與全鏈 |
| I/Q 相位誤差 | ≤ 3°（15 角落） | 全鏈暫態 |
| IRR | typical ≥ 30 dB；角落 ≥ 25 dB 為延伸目標 | 由 I/Q 振幅與相位誤差計算 |
| VCO | 15/15 角落涵蓋 3.6 GHz | `.tran` 掃 V_TUNE |
| 系統 SSB NF | 報告值（不設門檻） | Welch 多種子或 `.noise` 等效 |
| RF 焊墊 LO 洩漏 | 報告值（GF180 v4：k = 0.0095 時 −36.6 dBm） | 全鏈暫態，含 k |
| DRC | `sg13g2_maximal` 0 個違規（或逐條列出的 waiver） | KLayout `run_drc.py` |
| LVS | 相符 | KLayout `run_lvs.py` |
| 密度 | 各層達標或列 waiver | PDK `filler.py` 後跑 density deck |
| HBM（估算） | **報告值，不設門檻**（ESD 二極體模型串聯電阻約 8 Ω，2 kV HBM 1.33 A 光二極體就掉約 11 V；lv 閘氧暫態崩潰值查不到） | ESD 矩陣表格估算（GF180 `esd_matrix.py` 方法） |

15 角落 = `mos_{tt,ss,ff,sf,fs}` × {−40, 27, 85 °C}。ss → `res_wcs`／`cap_wcs`，ff → `res_bcs`／`cap_bcs`，sf／fs → `res_typ`／`cap_typ`；HBT 同理。lv 與 hv 的角落檔 section 同名（`mos_tt` 等），**兩個檔都要載**（`SVaricap` 的角落參數在 `cornerMOShv.lib`）。`sim.py` 開頭用單點驗證 wcs／bcs 的方向，不假設。

---

## 2. 怎麼把成本壓到三分之一

GF180 ch5 的 $33.57 裡，**讀取快取（長對話每次重讀前文）約佔 $18**。成本主要來自「主對話太長」和「主對話自己讀大量輸出」，不是寫程式本身。

| 手段 | 預期效果 |
|---|---|
| **每章開一個新的主對話**（從本計畫與上一章的交接摘要開始），不在現在這個長對話裡做 | 快取讀取減半以上 |
| 不做改版章節；v4 的教訓當起始規則（第 1 節） | 省掉 ch5–ch7 等級的整章（約 $65） |
| Sonnet 寫腳本、跑模擬、出圖；**只回傳 JSON 摘要與圖檔路徑**，主對話不讀原始 log | 主對話輸出與讀取都下降 |
| Haiku 跑批次角落與 DRC／LVS（只回報數字） | 便宜的模型做重複工作 |
| Fable 只審三次：本計畫、ch4 方塊設計、ch5 初版佈局 | 審核約 $12 封頂 |
| Opus 只寫中文教材；英文翻譯、PDF、網站資料交給 Sonnet | 同 ch1 的做法 |
| 每章最多一輪「查原因 → 修」；第二輪問題直接列為已知限制 | 防止 ch8 那種失控 |
| 影片沿用 `tools/make_video.py`，算圖與 TTS 不耗 token；只有腳本要寫 | 每章約 $1–2 |
| 填充預設只做「一個區塊示範＋waiver 表」；HBT 對照預設一張表；英文影片照做（使用者 2026-12-10 改回：中英文影片都算圖） | 每項省 $2–5 |

### 2.1 預算分配（API 等值，單位 USD）

| 章節 | Opus | Sonnet | Fable | Haiku | 小計 | GF180 對應花費 |
|---|--:|--:|--:|--:|--:|--:|
| 計畫＋本次審核（本對話） | 4 | — | 4 | — | **8** | — |
| W0 骨架＋ch2 佈局、DRC、LVS（含全元件 LVS 動物園） | 5 | 6 | — | 1 | **12** | 15.25 |
| ch3 LNA | 5 | 5 | — | 1 | **11** | 6.75 |
| ch4 系統（電路層級，含 I/Q） | 7 | 10 | 4 | 1 | **22** | 21.45 + 部分 ch8 |
| ch5 全晶片佈局與驗證 | 10 | 9 | 4 | 1 | **24** | ch5–ch8 佈局部分（ch8 單章約 $170） |
| 影片（4 章中文；英文延後）＋網站 | 2 | 2 | — | — | **4** | — |
| **合計** | **33** | **32** | **8** | **4** | **81** | ≈ 265 |
| 保留 | | | | | **4** | |
| **上限** | | | | | **85** | |

Fable 的獨立估計：不砍範圍約 $109（±30%），進 $85 的機率約 25–30%；照本版砍後約 $81，機率約 60%。所以 2.2 的砍項要有實際份量。

### 2.2 檢查點與砍項順序

每章結束時：(1) 用 `tools/claude_usage.py` 算該章實際 API 等值；(2) 請使用者回報帳號頁面上的每週用量 %；(3) 寫進 `Progress.md`。

| 檢查點 | 累計上限 | 超過時砍什麼（依序） |
|---|---|---|
| ch3 結束 | $31 | 不做 openEMS（本來就在 ch6） |
| G2（ch4 typical 全鏈完成） | **$45** | **I/Q 降為單混頻器**：RC-CR 與 iqbuf 留在 ch4 電路層當側欄，ch5 只佈一路（省 $6–8） |
| ch5 佈局 LVS 過 | $70 | 互感重算只做最大的 3 對；走線 RC 只帶回 tt27 |
| ch5 結束 | $80 | 英文教材延後 |
| 任何時候 ≥ $85 或週用量增量 ≥ 10% | 停 | 寫交接摘要，等使用者決定 |

---

## 3. 章節安排

| 章 | 標題（暫定） | 對應 GF180 | 內容重點 |
|---|---|---|---|
| ch2 | 佈局、DRC、LVS，到送廠 GDS | ch2 | IHP pcell 與 KLayout `run_drc.py`、`run_lvs.py`；**全元件 LVS 動物園**：本案會用到的每種元件各一顆（`sg13_lv_nmos`、`sg13_hv_nmos/pmos`、`cmim`／`rfcmim`、`rsil`／`rppd`／`rhigh`、`inductor2`／`inductor3`、`SVaricap`、`diodevdd_2kv`／`diodevss_2kv`、`nmoscl_2`、`bondpad`、`sealring`），LVS 相符才算過；DRC 驗收是 maximal 扣掉 density／filler 類規則為 0（小區塊不可能達到全域密度） |
| ch3 | LNA 設計：從 ngspice 網表起步 | ch0 起點＋ch3 | 先算固定輸入負載（ESD 二極體約 30 fF × 2 ＋ 基板項 ＋ 手算焊墊電容），寫進 `ch3_results.json` 給 ch5 沿用；電感退化疊接 LNA，`sg13_lv_nmos` 1.2 V；電感 L、R 用 pcell 自帶的 `lEstim`／`rEstim` 公式，只補對基板電容與集膚效應，另加 L ±10% 兩點；S11／NF／增益／μ／IIP3、15 角落、SOA；側欄：`npn13G2` HBT 單點 `.op`／`.noise` 對照表 |
| ch4 | RX-5G 接收前端系統（電路層級） | ch4 + ch8 的 I/Q | 系統預算（Friis、串接 IIP3）→ 混頻器、VCO（`SVaricap`）、LO 緩衝、isobuf／RC-CR／iqbuf → 全鏈暫態、15 角落、IRR、系統 NF |
| ch5 | 全晶片佈局與驗證 | ch5–ch8 的佈局部分 | 平面規劃（電感外框先估 k）→ KLayout Python 產生器（PDK pcell）→ PDK ESD 元件、`bondpad`、`sealring` → DRC 0／LVS 相符 → 走線 RC 與 k 帶回關鍵角落 → `rcheck`、HBM 表格估算 → 填充示範一區塊＋密度 waiver 表 |
| ch6 | （不在本預算內）延伸 | ch8 §9、ch9 | openEMS 電感 EM 驗證、Monte Carlo、送廠檢查清單；只有剩下額度才做 |

網站的 `PLANNED` 清單同步改成這個表。

---

## 4. 製程移植的技術決定

| 項目 | GF180 v4 | IHP 版 | 理由／待查證 |
|---|---|---|---|
| LNA 供電與元件 | 1.8 V，`nfet_03v3` | **1.2 V，`sg13_lv_nmos`**（Lmin 0.13 µm） | ch1 case 2b：同 gm 省 56% 電流；疊接 headroom 要在 ch3 開頭先算 |
| VCO | 3.3 V 元件跑 1.8 V | **`sg13_hv_nmos` 交錯耦合**（與 GF180「3.3 V 元件跑低壓」同構）；槽電感 `inductor3`（中心抽頭）；變容 `SVaricap`（hv，V_TUNE 可到 3.3 V）；備案：lv 互補式 | lv NMOS 交錯對在 1.2 V 中心抽頭下 Vgd = 2A，1.6 V 門檻限制單端振幅 ≤ 0.4 V，推不動 hv 緩衝（Fable F2，`sg13g2_moslv_parm.lib:186-187`） |
| 混頻器、LO／I/Q 緩衝 | 3.3 V，`nfet_03v3` | **3.3 V，`sg13_hv_nmos`／`sg13_hv_pmos`** | 三層疊接需要 headroom；hv 的 fT 夠 3.6 GHz（ch1 的 hv 數據確認） |
| 電感 | GF180 原專案 `spiral.py`（解析式） | **重建 `spiral.py`**：L、R 直接用 pcell 的 `lEstim`／`rEstim`（`inductors_code.py:72-73`），補對基板電容與集膚效應；幾何參數與 `inductor2`／`inductor3` 一一對應。**兩套網表**：模擬用 π 模型 subckt，LVS 用 `L… inductor w= s= d= nr_r=` | IHP ngspice 模型清單沒有電感；openEMS 驗證列 ch6 |
| MIM | `mimcap` | `cmim`（2 端，1.5 fF/µm²；單顆 ≤ 5625 µm²，MIM.g）或 `rfcmim`（3 端含 bn）；RF 路徑用哪個在 ch2 定 | 製程規格 CMIMA、佈局規則 6.11；`capacitors_mod.lib:64,88` |
| 電阻 | `ppolyf` | `rsil`（低阻）、`rppd`（中阻）、`rhigh`（高阻） | 片電阻從 `resistors_mod.lib` 讀，不寫死 |
| ESD | 自刻 pd2nw／nd2ps 二極體＋自刻箝位 | **PDK 固定尺寸元件**：`diodevdd_2kv`／`diodevss_2kv`（有模型）、電源箝位 `nmoscl_2`／`nmoscl_4`（有 subckt，但是閘極接地的 lv PSP、沒有 snapback，佈局卻是厚氧：**只當關斷電容，排除 SOA，不能模擬箝位行為**） | 省掉 GF180 ch5、ch8 的 ESD 尺寸設計；`sg13g2_moslv_mod.lib:243-249` |
| 焊墊／封環／填充 | 自刻 | `bondpad` pcell（**ngspice 模型是空殼、電容 0，LVS 不萃取** → 焊墊電容自算，LVS 網表濾掉 bondpad）；`sealring.py`、`filler.py`、`bondpad.py` 在 `libs.tech/klayout/tech/scripts/` | `sg13g2_bondpad.lib:19-23` |
| DRC／LVS | KLayout（GF180 deck）＋ Magic／Netgen | **KLayout `run_drc.py`、`run_lvs.py`**；全案用一般 MOS pcell（`rfmode=0`），不用 `rfnmos` pcell（LVS 會當成另一類元件） | `custom_reader.lvs:298-300`；`run_*.py` 關 density 的選項名稱在 ch2 確認 |
| 角落 | `typical/ss/ff/sf/fs` | `mos_*`＋`res_*`／`cap_*`／`hbt_*` | 見 1.2 |
| SOA | — | `SWSOA=1` 每次角落模擬都開，lv／hv 規則見 1.2 | ch1 §7.4 的延續 |

**HBT**：IHP 的招牌是 SiGe HBT（`npn13G2`）。為了預算，HBT 只在 ch3 做一張單點對照表（同電流下的 NFmin、gm、fT），系統仍用 MOS，與 GF180 架構保持可比。

---

## 5. 分工與流程

### 5.1 每章的固定流程

1. **Opus（新對話）**讀本計畫＋上一章交接摘要 → 寫該章的 Sonnet 任務書（目標、檔案、驗收條件、只回傳 JSON 摘要）。
2. **Sonnet** 寫腳本、跑模擬、出圖，結果寫進 `chapters/NN-*/data/chNN_results.json`（教材數字唯一來源）。
3. **Haiku** 只讀最終 JSON：長時間的角落與 DRC／LVS 由 `sim.py`／包裝腳本一次背景跑完、寫 JSON；Haiku 不輪詢、不讀波形，失敗時回報「哪一角、哪一列」。
4. **Opus** 讀 JSON 與圖，判斷是否達標；不達標時最多一輪「查原因 → 修」。
5. **使用者檢查點**（見 5.3）。
6. **Opus** 寫中文教材；**Sonnet** 翻英文、轉 html／pdf、更新網站資料。
7. **Opus** 寫影片腳本 → `make_video.py` 算圖 → 使用者看過 → 上傳。
8. 用量結算、`Progress.md`、交接摘要（`docs/handoff/chNN.md`，≤ 1 頁）→ commit／push。

**進度回報（使用者 2026-12-10 要求）**：工作中每 30–60 分鐘更新一次 `Progress.md` 頂端的「目前狀態」（現在在做什麼、剛完成什麼、下一步、累計用量、是否在等使用者），等子代理時也一樣；報告以中文為主，檔名、程式名與數字照原樣。更新後 commit，push 可等下一個里程碑。

### 5.2 工作包

| 包 | 章 | 負責 | 產出 | 驗收 |
|---|---|---|---|---|
| W0 | ch2 前 | Sonnet | `tools/claude_usage.py`、`ch_usage_models.py` 從 GF180 搬過來並改路徑；`sim.py`（ngspice＋OSDI 執行器、lv＋hv 角落表、平行、SOA 彙總、JSON） | 對 ch1 已知點重算 Id 差 < 0.01%；wcs／bcs 方向單點驗證 |
| W2a | ch2 | Sonnet | KLayout Python 產生器：全元件 LVS 動物園（見第 3 節清單）＋「LNA 輸入級＋焊墊」小區塊；**LVS 網表輸出器**（電感 LVS 參數、濾掉 bondpad、rfmode） | DRC（maximal 扣 density）0、LVS 相符 |
| W2b | ch2 | Sonnet | DRC／LVS 包裝腳本、違規示範（故意畫錯一條，看報告） | 報告截圖 |
| W3a | ch3 | Sonnet | `spiral.py`（pcell 公式＋基板電容＋集膚效應）＋固定輸入負載＋LNA 網表產生器＋測試台 | L、R 與 pcell 公式一致；輸入負載寫進 json |
| W3b | ch3 | Sonnet／Haiku | LNA 最佳化（S11、NF、增益、μ）＋ 15 角落＋SOA | 第 1.2 節 LNA 各列 |
| W3c | ch3 | Sonnet | HBT 單點對照表 | 一張表 |
| W4a | ch4 | Sonnet | 系統預算 → 各方塊（照 ch8 `blocks.py` 拓樸改 IHP 元件）→ typical 全鏈 | CG、VCO 涵蓋、相位 |
| W4b | ch4 | Fable | 方塊設計審核（只看網表、偏壓表、typical 結果） | 必修項清單 |
| W4c | ch4 | Haiku | 15 角落全鏈、IRR、IIP3（兩種量法）、系統 NF | 規格表 |
| W5a | ch5 | Opus＋Sonnet | 平面規劃（第 1 節規則、走線長度估計）；Sonnet 先寫 `kextract` 的 Neumann 積分版（八角形中心線折線，numpy）並用外框估 k → 佈局前帶 RC 模擬 | LNA–VCO 電感 k ≤ 0.001（ch4 後收緊） |
| W5b | ch5 | Sonnet | 全晶片 KLayout 產生器（移植 ch8 `lay_lib.py` 的走線函式）、`rcheck.py`、`keepout_check.py` | DRC 0、LVS 相符 |
| W5c | ch5 | Fable | 初版平面圖＋佈局審核 | 必修項 |
| W5d | ch5 | Sonnet／Haiku | 佈局後走線 RC 與 k（W5a 的工具）帶回關鍵角落（tt27、ss85、ff−40）；HBM 表格估算 | 規格表 |
| W5e | ch5 | Sonnet | `filler.py` 示範一個區塊＋各層密度表與 waiver | 密度表 |
| W6 | 各章 | Sonnet | 英文翻譯、html／pdf、網站、影片算圖 | 同 ch1 |

### 5.3 需要使用者決定的檢查點

| 檢查點 | 時機 | 內容 |
|---|---|---|
| G0 | 現在 | 本計畫（含 Fable 審核修訂）核准 → 才派 Sonnet |
| G1 | ch3 結束 | LNA 數字、累計用量、是否保留 HBT／openEMS |
| G2 | ch4 typical 全鏈完成 | 系統架構與偏壓、累計用量 |
| G3 | ch5 初版平面圖 | 面積、擺放、是否值得做填充 |
| G4 | ch5 結束 | 最終規格表、已知限制、用量總結 |

---

## 6. 風險

| 風險 | 影響 | 處理 |
|---|---|---|
| lv 元件 1.2 V 的疊接 headroom 不夠 | LNA 增益或線性度 | ch3 第一步先算 Vdsat 預算；不行就改單級＋電阻回授或 1.5 V（仍在額定內） |
| VCO 擺幅與 hv 緩衝介面的偏壓 | ch4 除錯輪 | VCO 預設 hv 交錯對；ch4 先做介面偏壓表再接全鏈 |
| 自建電感模型不準 | S11、VCO 頻率偏移 | L ±10% 兩點；openEMS 驗證放 ch6 |
| ESD 箝位沒有可用的行為模型 | HBM 只能估算 | 表格估算、報告值不設門檻 |
| 全晶片 LVS 首次相符（電感、ESD、bondpad 網表對應）——Fable 評為最可能爆的一項 | ch5 超支 | ch2 的全元件 LVS 動物園先驗過每種元件與網表輸出器 |
| 全晶片 maximal DRC 跑很久 | 時間（不是 token） | 背景執行；填充後只跑一次 |
| 主對話又變長 | 超預算 | 每章新對話；交接摘要 ≤ 1 頁 |
| GF180 原專案腳本不在本機 | 不能直接重用 | 重建精簡 `sim.py`／`spiral.py`；拓樸照 ch8 快照 |

---

## 7. Fable 審核紀錄

審核者：Fable 5.2（2026-12-09）。結論：**approve with changes**。全部採納，修訂如下。

| # | 類別 | 問題 | 修訂 |
|---|---|---|---|
| F1 | must | hv 模型卡 SOA 門檻 3.0／1.6 V，3.3 V 供電下「零警告」做不到 | 1.2 SOA 拆 lv／hv 兩列；警告只回報彙總計數 |
| F2 | must | lv NMOS 交錯對 VCO 必違反 SOA，振幅推不動 hv 緩衝 | VCO 改 hv 交錯對＋`inductor3`；lv 互補式為備案 |
| F3 | must | `bondpad` 模型是空殼；`nmoscl` 沒有箝位行為；HBM 設門檻會沒完沒了 | 焊墊電容自算、LVS 濾 bondpad；箝位只當電容；HBM 改報告值 |
| F4 | must | ch2 元件不夠；小區塊 maximal DRC 必有密度違規；電感要兩套網表 | 全元件 LVS 動物園、DRC 扣 density、LVS 網表輸出器、不用 rfnmos |
| F5 | must | W0 沒預算；ch5 偏低；砍項太小擋不住超支 | 拿掉 LPF＋Wilkinson、填充示範、HBT 一張表、英文影片延後；G2 > $45 降單混頻器；加週用量停損 |
| S1 | should | 「≥ 300 µm」無依據 | 改成外框估 k ≤ 0.01；加 LO 洩漏列 |
| S2 | should | GF180 `kextract` 只算平行線段，IHP 電感是八角形 | Neumann 積分版，提前到 W5a |
| S3 | should | pcell 自帶 L／R 估算式 | 直接用，另加 L ±10% |
| S4 | should | 角落對應補細節 | sf／fs 用 typ、兩個角落檔都載、單點驗方向 |
| S5 | should | ch3 輸入負載要先有數字 | ch3 開頭先算並寫 json |
| S6 | should | Haiku 輪詢長暫態耗 token | 背景一次跑完，只讀 JSON |
| N1–N5 | nit | 額度定義、影片預算、cmim／rfcmim、腳本路徑、1.5 vs 1.6 V | 已併入第 0、2.1、4、1.2 節 |

審核費用約 $4（Fable，14 次工具呼叫）。
