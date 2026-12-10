# Progress · IHP SG13G2 PDK 實作練習

最後更新：2026-12-10（台灣時間）
計畫書：[docs/PLAN.md](docs/PLAN.md)、[docs/PLAN_RX5G.md](docs/PLAN_RX5G.md)　參考專案 / Reference：`D:\clin\openPDK\openPDK`（GF180PDK-Practice）

## 目前狀態（工作中每 30–60 分鐘更新）

- **更新時間**：2026-12-10 16:40（台灣時間）
- **現在**：停在預算上限前，等你決定要不要放寬 $85。
- **剛完成**：tt27 佈局後反標（RC＋L＋k）跑完，`data/postlayout_tt27.json`。
  - 沿用 ch4 的 V_TUNE 時 f_LO = 3.447 GHz，低於 RF。重新二分後 V_TUNE = 1.671 V，f_LO = 3.598 GHz。
  - 重調前：CG_I／Q 16.25／15.96 dB（ch4 為 25.29／25.12），相位誤差 1.34°，IRR 33.7 dB（ch4 為 40.0），IIP3 約 −6.3 dBm，LO 洩漏到 RF 腳 −72 dBm（ch4 為 −151），3.3 V 電流 32.7 mA。
  - Cd／Rd 一輪（4 組）後：Cd 9.8、Rd 360，CG_I／Q 17.44／17.14 dB，IIP3 約 −7.5 dBm，其他不變。
  - 仍比 ch4 少約 8 dB 增益。依「每個問題最多一輪找原因 → 修正」規則，不再追，列入已知限制。疑似原因：LNA 輸出到 I／Q 各 740 µm 的走線電容、混頻器 LO 端被拉低的振幅（0.46 V）、地線經基板合併。
- **下一步**：（等放寬預算）中文教材、影片腳本、zh／en 影片、handoff ch5.md、網站。
- **等你**：決定是否放寬 $85 上限（ch5 $34.9，累計約 $80.9）。ss85／ff−40 依「超過 $70 只跑 tt27」規則不跑；英文教材延後。
- **累計用量**：ch5 約 $35，累計約 $81。

圖例：✅ 完成　🔄 進行中　⏳ 待辦　⏸ 暫緩　❌ 卡住

## 本輪範圍：網站骨架 + 第一章

| # | 工作 | 負責 | 狀態 | 備註 |
|---|---|---|---|---|
| 0.1 | 拆解 GF180 參考專案（網站、產生器、ch1 結構） | Opus | ✅ | |
| 0.2 | 檢查 WSL 工具（ngspice 45.2、xschem、klayout、ciel 3.3.0） | Opus | ✅ | IHP PDK 尚未安裝 |
| 0.3 | 計畫書 v1 | Opus | ✅ | docs/PLAN.md |
| 0.4 | Fable 審核計畫書 | Fable 5.2 | ✅ | approve with changes：4 must-fix、6 should、1 nit |
| 0.5 | 依審核意見修訂計畫書 v2 | Opus | ✅ | 見 PLAN.md 第 8 節 |
| 1.1 | 安裝 IHP SG13G2 PDK | Opus／Sonnet | ✅ | ciel（/root/.ciel/ihp-sg13g2）與 git clone（/root/IHP-Open-PDK）皆為 commit e73adb40；腳本用 git 版 |
| 1.2 | OpenVAF 編譯 .osdi、ngspice 載入 PSP103 | Sonnet | ✅ | OpenVAF 23.5.0；6 模組載入、0 錯誤 |
| 2.1 | 網站骨架：index.html、site.css、build_site_data.py、pages.yml | Sonnet | ✅ | 從 GF180 版改寫；build_site_data.py 只連結存在的檔案；支援 yt_en |
| 2.2 | README（中英並列）、INSTALL、THIRD_PARTY | Sonnet | ✅ | 另加 LICENSE |
| 3.1 | ch1 `pdk_catalog.py` + 元件目錄 | Sonnet | ✅ | 47 個符號 |
| 3.2 | ch1 `mos_quick.py`（PSP103 版）+ 掃描圖 | Sonnet | ✅ | 支援 IHP 與 GF180；AC gm 與 op gm 誤差 0.000% |
| 3.3 | ch1 `transplant.py`：GF180 nfet_03v3 → IHP lv/hv nmos 對照 | Sonnet | ✅ | 2b 同 gm 省 56% 電流；2a fT 66 GHz |
| 3.4 | ch1 Xschem 測試電路 + 自動截圖 | Sonnet | ✅ | 4 張 Xschem、7 張終端機截圖；Id 與 PDK 測試電路誤差 < 0.001% |
| 3.5 | ch1 `data/ch1_results.json`（教材數字唯一來源） | Sonnet | ✅ | `make ch1` 約 40 秒重產 |
| 3.6 | ch1 中文教材 GUIDE_PDK_Xschem_IHP.md | Opus | ✅ | |
| 3.7 | ch1 英文翻譯 + html/pdf + 網站資料 | Sonnet | ✅ | 中文 PDF 2.0 MB、英文 1.7 MB |
| 3.8 | 數字與圖抽查 | Opus | ✅ | 數字對 json；修正 3 處元件名稱 |
| 4.1 | 網站本機驗證（中英切換、ch1 分頁） | Opus | ✅ | 首頁、ch1 分頁、中英切換、PDF/Markdown 按鈕正常 |
| 4.2 | 建 GitHub repo、push、開 Pages | Opus | ✅ | [https://b95901149.github.io/IHP-SG13G2-Practice/](https://b95901149.github.io/IHP-SG13G2-Practice/)（GitHub Actions 部署） |

## 其他 / Extras

| # | 工作 | 負責 | 狀態 | 備註 |
|---|---|---|---|---|
| 5.1 | 網站改用橘紅色 RF 主題 | Opus | ✅ | 史密斯圖、載波線條、新圖示；教材 PDF 同步換色 |
| 5.2 | 章節依 ch1、ch2、ch3… 排列 | Opus | ✅ | 原 ch0 併入 ch3 |
| 5.3 | IHP 文件 RAG（`rag/`） | Sonnet | ✅ | 111 份文件、395 段；BM25 + 向量混合檢索；索引不進 git |
| 5.4 | ch1 ADS 交叉驗證（ngspice vs ADS） | Sonnet／Opus | ✅ | 路線 A、B 皆通過，差 ~1e-15；教材第 7 節；抽取流程 docs/MODEL_EXTRACTION_ngspice_to_ADS.md |
| 5.5 | ch1 影片：中、英文各一支（內嵌字幕＋配音）＋上傳輔助頁 | Opus | ✅ | 雙語腳本 `chapters/01-pdk-xschem/tools/video_script.py`；產生器 `tools/make_video.py`；`youtube/uploader.html` |
| 6.0 | RX-5G 移植計畫（ch2–ch5，總額度 ≤ 每週 10%） | Opus／Fable 5.2 | ✅ | [docs/PLAN_RX5G.md](docs/PLAN_RX5G.md) v2；使用者 2026-12-09 核准（G0） |

## RX-5G 移植 / RX-5G port（ch2–ch5）

| # | 工作 | 負責 | 狀態 | 備註 |
|---|---|---|---|---|
| W0 | `tools/sim.py`（OSDI、15 角落、平行、SOA 彙總、JSON）＋用量工具 | Sonnet | ✅ | ch1 點重算 Id 257.328 µA，誤差 0.000%；15/15 角落；wcs = 慢（R +15%、C +10%） |
| W2a | ch2 全元件 LVS 動物園（16 種）＋ LNA 輸入級＋焊墊＋LVS 網表輸出器 | Sonnet | ✅ | DRC（maximal、`--no_density`）0；LVS 相符（zoo 15 顆／39 網路、lna_in 5 顆） |
| W2b | DRC／LVS 包裝、違規示範（M1.b） | Sonnet | ✅ | KLayout 0.30.0 < PDK 要求 0.30.5：略過版本檢查＋LVS deck 一行補丁（已知限制） |
| 2.1 | cmim vs rfcmim 決定 | Opus | ✅ | RF 串聯用 rfcmim、旁路用 cmim |
| 2.2 | ch2 中文教材 GUIDE_Layout_DRC_IHP.md | Opus | ✅ | |
| 2.3 | 英文翻譯、html／pdf、網站（CH、PLANNED、UPDATES） | Sonnet | ✅ | |
| 2.4 | ch2 影片：中文 5:44、英文 5:46（13 場景） | Opus／Sonnet | 🔄 | 兩支都算好，等使用者看過才上傳 |
| 2.5 | 用量結算 | Opus | ✅ | API 等值 $10.52（Opus 2.35＋Sonnet 8.17）；每週 % 待使用者回報 |
| W3a | ch3 固定輸入負載、`spiral.py`、headroom | Sonnet | ✅ | ESD 21.7＋33.0 fF、焊墊 79.8 fF（手算）；L、R 與 pcell Tcl 公式誤差 4e-16；1.2 V 疊接餘裕 ≥ 0.28 V |
| W3b | ch3 LNA 最佳化、15 角落、SOA、L ±10%、IIP3 | Sonnet | ✅ | S11 −13.5、S21 17.5、NF 2.00 dB；15/15 角落過；SOA ≤ −30 dBm；IIP3 −10.4 dBm |
| W3c | ch3 `npn13G2` vs `sg13_lv_nmos` 對照表 | Sonnet | ✅ | HBT gm 約 2 倍、輸入電容約 1/4 |
| 3.1 | ch3 中文教材 GUIDE_LNA_Design_IHP.md | Opus | ✅ | |
| 3.2 | ch3 英文、html／pdf、網站 | Sonnet | ✅ | PDF 中文 15 頁、英文 17 頁 |
| 3.3 | ch3 影片（中 5:53、英 5:50，13 場景） | Opus／make_video | ✅ | 不上傳，等你看過 |
| 3.4 | ch3 用量結算 | Opus | ✅ | API 等值 $8.94（Opus 4.04＋Sonnet 4.90）；`docs/handoff/ch3_usage.json` |
| W4a | ch4 偏壓介面表、方塊網表（`rx.py`）、typical 全鏈 | Opus／Sonnet | ✅ | CG 25.3／25.1 dB、IIP3 −10.8 dBm、IRR 40 dB、VCO 3.26–3.99 GHz |
| W4b | ch4 Fable 方塊審核 | Fable 5.2 | ✅ | 3 must（尾端 headroom、寬電阻、LO 洩漏標示）全採納 |
| W4c | ch4 15 角落全鏈、IIP3 兩種量法、NF、LO 洩漏 vs k | Sonnet | ✅ | 相位 ≤ 1.83°、VCO 15/15；CG／IIP3 角落只報數字 |
| 4.1 | ch4 中文教材、影片腳本、交接摘要 | Opus | ✅ | `GUIDE_RX5G_System_IHP.md`、`docs/handoff/ch4.md` |
| 4.2 | ch4 英文、html／pdf、網站、中英影片 | Sonnet | ✅ | PDF 各 12 頁；影片中 4:51、英 4:54（未上傳） |
| 4.3 | ch4 用量結算 | Opus | ✅ | $18.59（Opus 4.90＋Sonnet 11.08＋Fable 2.61）；`docs/handoff/ch4_usage.json` |

## ch3 決策紀錄（使用者授權到 10:00 自行決定）

| 時間 | 決策 | 理由 |
|---|---|---|
| 01:10 | W3a＋W3b 交給同一個 Sonnet 子代理，W3c 另一個並行 | W3b 直接用 W3a 的 `spiral.py` 與輸入負載，同一代理省重讀；HBT 表與 LNA 無相依 |
| 01:10 | LNA 電流目標 ≤ 6 mA（1.2 V，約 7 mW） | GF180 版 3.56 mA＠1.8 V；IHP 1.2 V 同功耗可多給電流換 NF／增益 |
| 01:10 | Lg 放晶片上（`inductor2`），不用片外電感 | 與 GF180 一致、ch5 全晶片可佈；NF 不達標時列已知限制，不改架構 |
| 01:20 | ch3 影片中、英文都算（都不上傳） | 使用者經主 session 轉達：「英文版也要順便一起做」；約 +$1，從保留款出 |
| 01:25 | **發現**：ngspice 45.2 + 我們的 `psp103.osdi`（OpenVAF 23.5，OSDI 0.3）MOS 雜訊**恆為 0**（負載電阻設 noisy=0 → onoise 全 0）；HBT（ngspice 內建模型）雜訊正常 | 推測原因：OSDI 0.3 不支援雜訊，0.4（OpenVAF-reloaded）才有 |
| 01:25 | 不下載新的 OpenVAF（下載執行檔需要你同意）；NF 改用外加雜訊模型：通道熱雜訊 4kTγgm（γ = 1，另報 2/3、1.5）＋閘極電阻 Rg，忽略感應閘極雜訊 | 列為已知限制；之後你若同意換 OpenVAF-reloaded，可重算 NF 對照 |
| 01:30 | SOA 大訊號不合格（−20 dBm 時 M2 汲極 1.96 V）不修，安全輸入上限 −30 dBm 列已知限制 | 要守 1.5 V 需少約 9 dB 增益，S21 會不及格；n78 訊號遠小於 −30 dBm，阻擋訊號留給 ch4 系統層面 |
| 01:30 | 三顆電感一起 −10% 時 S11 −8.6 dB，列已知限制，不移設計中心 | 單顆 ±10% 都過；電感是估算模型，等 ch6 EM 驗證再決定 |
| 01:30 | μ 最小值 1.00001（0.1 GHz 端點）視為通過，但教材註明不是穩定餘裕 | 端點 S21、S12 → 0 時 μ 自然趨近 1⁺；頻帶內 2.05 |
| 01:30 | 1.2 V 疊接保留，不用 §6 備案 | 15 角落最差 Vds − Vdsat 餘裕 M1 0.28 V、M2 0.36 V |
| 01:30 | IIP3 報最差值 −10.4 dBm（隨輸入功率變） | IM3 斜率不是 3:1；保守 |
| 01:30 | HBT 表中 MOS 的 NFmin 用外加雜訊模型，教材註明偏樂觀、不可直接比 | 同上 OSDI 雜訊問題 |

## ch4 決策紀錄（使用者授權自行決定，依計畫規則）

| 時間 | 決策 | 理由 |
|---|---|---|
| 01:50 | VCO 用 3.3 V 頂端偏壓：hv PMOS 電流源接 `inductor3` 中心抽頭、hv NMOS 交錯對源極接地 | hv Vth 0.70 V，1.2 V 供電下尾端只剩約 0.3 V；3.3 V 底端尾端會讓交錯對 VSB ≈ 2.5 V；頂端偏壓兩者都避開，也不用加第三個電源 |
| 01:50 | 只用兩個電源：VDD12（LNA）、VDD33（其他全部）；LNA 的 Iref 由 hv PMOS 鏡從 VDD33 供給 | GF180 v4 用三個電源；少一個焊墊與去耦 |
| 01:50 | LNA 輸出不再匹配 50 Ω：拿掉 Cm，重調 Cout／Cd 讓汲極槽帶兩顆混頻器閘極負載在 3.5 GHz 共振 | 混頻器 RF 閘是電容性高阻抗，匹配 50 Ω 沒有意義 |
| 01:50 | 系統 NF：理想 LO 混頻器＋外加 trnoise（MOS 4kTγgm、電阻 4kT/R）量混頻器 SSB NF，再用 Friis 加 LNA（typical）；不做全鏈帶雜訊暫態 | PSP103 在 OSDI 0.3 沒有雜訊；全鏈雜訊暫態太貴 |
| 01:50 | W4a 整包交給一個 Sonnet 子代理（方塊＋typical 全鏈＋VCO 15 角落調諧曲線） | 同一代理接續省重讀；VCO 角落曲線便宜，且 W4c 需要每角落的 V_TUNE |
| 01:50 | 兩音 IIP3 用 3.49／3.51 GHz（IF 110／90 MHz） | 3.45／3.55 GHz 時 2f2−f1 的 IF 會落在 f2 的 IF（50 MHz）上 |
| 02:45 | LNA 汲極加並聯 Rd 300 Ω（降 Q），混頻器 RL 820 Ω、CL 0.2 pF | 沒有 Rd 時 LNA 電壓增益 25.5 dB、全鏈 IIP3 −13.7 dBm（不及格）；加 Rd 後 CG 26.0 dB、IIP3 −9.9 dBm，兩項都過 |
| 02:45 | VCM_LO 2.4 → 2.3 V | LO 閘 Vgb 峰值 3.09 V 超過 hv 3.0 V 門檻；改後約 2.96 V |
| 02:45 | LO 洩漏 −140 dBm 只當「理想對稱下限」，不當結果 | 沒有失配、沒有電感互感 k（ch5 才有），所以沒有意義 |
| 02:45 | **G2：typical 全鏈完成時累計約 $35.6（ch4 $8.15）< $45 → 保留 I/Q 雙混頻器進 ch5，不降級** | 計畫 §2.2 規則 |
| 03:00 | W4b Fable 審核：3 項必修全採納（尾端電流源 headroom 先跑 15 角落 `.op` 再修、負載多晶電阻加寬到 W ≥ 4–5 µm、LO 洩漏 −140 dBm 改標為 k = 0 對稱下限並加一次 k = 0.01）；LO 測試緩衝改用自己的偏壓節點，不和混頻器 RF 閘共用 | 必修項都會讓角落結果或佈局失真 |
| 03:00 | 角落判定：I/Q 相位 ≤ 3° 與 VCO 涵蓋 15/15 為過／不過；CG ≥ 25 dB、IIP3 ≥ −11 dBm 只在 typical 判定，角落列數字；IRR 角落 ≥ 25 dB 為延伸目標 | 照計畫 §1.2 的寫法；CG 與 IIP3 透過 Rd 互相拉扯，角落同時保證兩者要多一輪設計 |
| 03:00 | NF 報三個數字：單一 IF 通道 SSB（含鏡像頻帶雜訊）、I/Q 合成（鏡像抑制後）、原先的估算值；開關四顆 MOS 的雜訊 ×2 當上界 | Fable：3.89 dB 只算一顆混頻器、沒算鏡像頻帶 |
| 04:30 | W4c 結果：相位 ≤ 1.83°、VCO 15/15 過；CG（20.9–27.3 dB）與 IIP3（−14.3…−8.5 dBm）角落只報數字；IRR 延伸目標 ss@85、ff@85 未達；LO 開關閘峰值 3.16 V（模型 3.0、額定 3.3）列已知限制，不降 VCM_LO（會讓 typical IIP3 掉到 −11.9 dBm） | 每項最多一輪修正；計畫 §1.2 hv 以製程額定為準 |
| 04:30 | 平面規劃門檻 k ≤ 0.01 → **k ≤ 0.001**（已改 PLAN §1） | 槽↔Lg k = 0.01 時 RF 焊墊 LO 洩漏 −31 dBm |
| 03:00 | 必修修正與 15 角落全鏈（W4c）交給同一個 Sonnet 代理一次背景跑完 | 它已有全部腳本與上下文；計畫要 Haiku 只讀最終 JSON，這裡由 Opus 讀，Haiku 省略（JSON 很小） |

## ch5 決策紀錄（使用者授權自行決定）

| 時間 | 決策 | 理由 |
|---|---|---|
| 04:00 | W5a（平面規劃）與 W5b（方塊單元）兩個 Sonnet 並行 | 方塊單元不依賴平面圖；省等待時間 |
| 04:40 | LNA 出→I/Q 混頻器、LO I/Q 路徑強制等長（±2%） | W5a 佈局前估計 380 vs 510 µm 造成 1.05° 相位誤差 |
| 05:40 | 實際晶片 2600 × 1760 µm（W5a 估 1.38 × 1.29 mm），接受 | Ls 在 LNA 與混頻器之間、焊墊離封環 25 µm 規則；面積不影響規格，縮小要多一輪佈局 |
| 05:40 | LVS 首次相符時累計約 $62.3 < $70，不砍項 | 計畫 §2.2 |
| 06:10 | Fable 4 必修全採納（電源樹電阻、槽引線、`routes.json` 負寬度、沒有電源箝位）；建議項只做 IF 等長與局部去耦；ptap 保護環、偏壓 RC 濾波列已知限制 | 必修項會讓佈局後數字失真；其餘每項都要再一輪佈局，預算不夠 |

## 暫緩 / Deferred

| 項目 | 狀態 | 備註 |
|---|---|---|
| ch1 影片（中英雙配音） | ⏸ | 規格見 PLAN.md 第 6 節 |
| ngspice LNA 網表起點（原 ch0） | ⏸ | 併入 ch3 開頭；章節改為 ch1、ch2、ch3… 順序 |
| ch2–ch5 | ⏸ | 看完 ch1 效果再決定順序 |

## 紀錄 / Log

- 2026-12-07　計畫書 v1 完成；送 Fable 審核；開始安裝 IHP PDK；網站骨架交給 Sonnet 子代理。
- 2026-12-07　Fable 審核完成（approve with changes），計畫書改為 v2：`ng`／總寬 `w`、OpenVAF 編譯 OSDI、固定 VDS 與 headroom、case 2 拆 2a/2b、GF180 基準現場重算、影片改以「中英兩支影片」為主。ch1 模擬子代理開始工作。
- 2026-12-07　網站骨架完成（index.html、site-data.js、feed.xml、README、INSTALL、THIRD_PARTY）；本機 http.server 回應 200，JS 語法檢查通過；瀏覽器實測待 ch1 完成後一起做。
- 2026-12-07　ch1 模擬端完成（OSDI、目錄、mos_quick、transplant、Xschem 截圖、驗收全過）；中文教材完成；英文翻譯與 PDF 交給 Sonnet。
- 2026-12-07　英文版與中英 PDF 完成；網站本機驗證通過。本輪完成，等你看過 ch1 再決定下一章。
- 2026-12-08　推上 GitHub（b95901149/IHP-SG13G2-Practice）並開啟 GitHub Pages；RAG 完成（readthedocs 原始檔 + PDK 內 PDF），用它查證 npn13G2 fT/fmax 目標值 350/450 GHz 正確。
- 2026-12-08　新增 ch1 的 ADS 交叉驗證：計畫寫在 PLAN.md 第 9 節；Fable 審核（4 個 must-fix：模型卡在子電路內含運算式、包裝範圍限 rfmode=0、ADS 內建 psp103 只跑 103.11、溫度／gmin 要釘住），修訂為 9.1；交由 Sonnet 執行（路線 A：ADS 編譯 PDK 的 Verilog-A；路線 B：ADS 內建 PSP103，只報告）。
- 2026-12-08　ADS 交叉驗證完成：路線 A（ADS 編譯 PDK Verilog-A）與 B（內建 psp103）皆與 ngspice 一致到 ~1e-15；Opus 另以手寫網表在 VGS=0.61 V 複驗（282.98507 vs 282.9851 µA）。發現：內建 psp103 寫 version=103.11 會差 12.9 %、pmos 要用 Gender=-1。ch1 教材加第 7 節（中英、PDF）。
- 2026-12-08　ch1 第 7 節補充：路線 A／B 為何一致（IHP = 標準 PSP 103 + 參數卡 + 小修改）；新增 7.4 SOA 參數（IHP 擴充，ADS 內建 psp103 沒有）。實測 VDS=1.8 V：ngspice 與路線 A 在 swsoa=1 時警告、路線 B 不會，三邊端點電流皆 380.6264 µA。新增 ads/soa_check.py、data/soa_check.json；抽取指南 §7 補 SOA 通則。
- 2026-12-08　影片方案改為中、英文各一支（PLAN §6）。ch1 兩版完成：中文 11:47、英文 11:26，各約 26 MB、22 個場景、64 句字幕；音量平均 −22／−24 dB、無超過 2.5 s 的空白。上傳資料在 youtube/upload/ch01/{zh,en}/，上傳輔助頁 youtube/uploader.html（測過 ID 擷取與雙語互連）。
- 2026-12-08　ch1 影片上線：中文 https://youtu.be/hjQPt_4SmOo 、英文 https://youtu.be/50gOQQKjeV0 ；網站已填 YT_IDS／YT_IDS_EN。
- 2026-12-08　抽取指南新增第 15 節：BSIM4 分段模型卡（GF180 `nfet_03v3`，16 張卡、ADS BinModel），資料取自 GF180 第 0 章報告與本機 PDK 卡片。
- 2026-12-09　RX-5G 移植計畫 v1（Opus）→ Fable 審核（approve with changes）→ v2：VCO 改 hv 交錯對＋inductor3、拿掉 LPF＋Wilkinson、ch2 全元件 LVS 動物園、HBM 改報告值、bondpad 電容自算、G2 > $45 降單混頻器、週用量增量 10% 停損。預算 $81＋保留 $4（≈ $85）。
- 2026-12-09　計畫 G0 核准。W0：`sim.py` 完成，ch1 點誤差 0.000%。ch2：16 種元件 DRC 0／LVS 相符、LNA 輸入級＋焊墊小區塊、cmim／rfcmim 決定、中英教材與 PDF、網站、中文影片（待審）。交接摘要 [docs/handoff/ch2.md](docs/handoff/ch2.md)。W0＋ch2 實際 API 等值 $10.52（上限 $12）。
- 2026-12-10　ch3 LNA 完成（使用者睡覺期間自行決定，決策見「ch3 決策紀錄」）：1.2 V lv 疊接，S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB、15/15 角落；發現 PSP103 在 OSDI 0.3 下 MOS 雜訊為 0，改用外加 4kTγgm 模型；SOA 安全輸入 ≤ −30 dBm；HBT 對照表；中英教材、PDF、網站、中英影片（未上傳）。ch3 用量 $8.94，累計約 $27.4。
- 2026-12-10　ch4 RX-5G 系統（電路層級，含 I/Q）完成（使用者睡覺期間自行決定，見「ch4 決策紀錄」）：兩電源、頂端偏壓 hv VCO、LNA 加 Rd 換線性度；Fable 審核 3 項必修全修；typical 全過、15 角落相位與 VCO 過，CG／IIP3／IRR 角落列已知限制；G2 保留 I/Q；平面規劃 k 門檻改 0.001。ch4 用量 $18.59，累計約 $46.0。
