window.SITE = {
 "repo": "https://github.com/b95901149/IHP-SG13G2-Practice",
 "pages": "https://b95901149.github.io/IHP-SG13G2-Practice/",
 "feed": "https://b95901149.github.io/IHP-SG13G2-Practice/feed.xml",
 "follow_it": "",
 "planned": [
  {
   "n": "06",
   "title": "ch6：（規劃中，選做）延伸——電感 EM 驗證、Monte Carlo、送廠檢查清單",
   "title_en": "ch6: (planned, optional) Extensions — inductor EM verification, Monte Carlo, tape-out checklist"
  }
 ],
 "updates": [
  {
   "date": "2026-12-10 22:00",
   "zh": "第 5 章上線：IHP RX-5G 全晶片佈局（2600×1760 µm、17 焊墊），DRC 0 違規、LVS 相符（177 顆元件、76 條網）；佈局後 tt27 重調 V_TUNE 與 Cd／Rd，CG 17.4／17.1 dB（ch4 為 25.3／25.1）、IRR 33.6 dB，ss85／ff−40 只報數字；記錄約 8 dB 增益缺口與已知限制（中英文、PDF）；影片製作中",
   "en": "Chapter 5 is online: the IHP RX-5G full-chip layout (2600 x 1760 um, 17 pads) with DRC 0 violations and an LVS match (177 devices, 76 nets); after layout V_TUNE and Cd/Rd are retuned at tt27, giving CG 17.4/17.1 dB (ch4: 25.3/25.1) and IRR 33.6 dB, with ss85 / ff-40 as report-only numbers; documents the gain gap of about 8 dB and the known limitations (Chinese and English, PDF); video in preparation"
  },
  {
   "date": "2026-12-10 18:00",
   "zh": "第 4 章上線：IHP RX-5G 接收前端系統（LNA＋I/Q 混頻器＋VCO＋正交 LO 鏈，電路層級），tt27 CG 25.3 dB、IIP3 −10.8 dBm、IRR 40 dB，15 角落相位誤差最大 1.83°、VCO 15/15 涵蓋 3.6 GHz；記錄外部審核三項修正與 LO 洩漏對耦合係數 k 的要求（中英文、PDF）；影片製作中",
   "en": "Chapter 4 is online: the IHP RX-5G receiver front-end system (LNA + I/Q mixers + VCO + quadrature LO chain, circuit level) with CG 25.3 dB, IIP3 -10.8 dBm and IRR 40 dB at tt27, a worst-case I/Q phase error of 1.83 deg and the VCO covering 3.6 GHz at 15/15 corners; documents the three fixes from the external review and the LO-leakage requirement on the coupling factor k (Chinese and English, PDF); video in preparation"
  },
  {
   "date": "2026-12-10 12:00",
   "zh": "第 3 章上線：IHP 1.2 V 疊接 LNA（sg13_lv_nmos），S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB、15/15 製程角落通過，附 SiGe HBT 對照側欄；記錄 PSP103 在 OSDI 下雜訊為 0 的發現，NF 改用外加雜訊模型（中英文、PDF）；影片製作中",
   "en": "Chapter 3 is online: an IHP 1.2 V lv cascode LNA (sg13_lv_nmos) with S11 -13.5 dB, S21 17.5 dB, NF 2.00 dB and 15/15 process corners passing, plus a SiGe HBT side table; documents the finding that PSP103 noise is zero under OSDI, so NF uses an external noise model (Chinese and English, PDF); video in preparation"
  },
  {
   "date": "2026-12-09 23:50",
   "zh": "第 2 章上線：IHP 佈局、DRC 與 LVS——用 Python 呼叫 PDK 的 KLayout pcell，16 種元件的全元件 LVS 動物園與 LNA 輸入級＋焊墊小區塊，DRC 0 個違規、LVS 相符（中英文、PDF）；影片製作中",
   "en": "Chapter 2 is online: IHP layout, DRC and LVS — PDK KLayout pcells driven from Python, an all-device LVS zoo of 16 device types and an LNA input-stage + pad block, with zero DRC violations and an LVS match (Chinese and English, PDF); video in preparation"
  },
  {
   "date": "2026-12-08 14:10",
   "zh": "第 1 章影片上線：中文版與英文版（各自配音、內嵌字幕）。網站切到英文時自動播放英文版",
   "en": "Chapter 1 videos are live: a Chinese and an English version, each with its own narration and burned-in subtitles. Switching the site to English plays the English version"
  },
  {
   "date": "2026-12-08 13:30",
   "zh": "影片改成中、英文各一支（各自內嵌字幕與配音），由每章的雙語腳本自動產生；第 1 章兩個版本已做好（約 11–12 分鐘），等上傳。新增 YouTube 上傳輔助頁 youtube/uploader.html",
   "en": "Videos are now two separate versions per chapter, Chinese and English, each with its own narration and burned-in subtitles, rendered from one bilingual script; both chapter 1 videos (about 11-12 minutes) are rendered and await upload. New YouTube upload helper: youtube/uploader.html"
  },
  {
   "date": "2026-12-08 12:30",
   "zh": "第 1 章第 7 節補充：說明 IHP 模型就是標準 PSP 103 加上自家參數卡與小修改，所以兩條路線本來就該一樣；新增 7.4 安全工作區（SOA）參數——這是 ADS 內建模型唯一少掉的東西，實測只影響過壓警告、不影響電流",
   "en": "Chapter 1, section 7 expanded: the IHP model is standard PSP 103 plus IHP's own card and small code changes, which is why both routes agree; new 7.4 on the safe-operating-area (SOA) parameters, the one thing ADS's built-in model lacks; measured to affect only over-voltage warnings, never the current"
  },
  {
   "date": "2026-12-08 11:05",
   "zh": "第 1 章新增第 7 節：同一個 IHP PSP103 模型搬進 Keysight ADS 交叉驗證（Verilog-A 與內建模型兩條路線），與 ngspice 差在 1e-15；抽取流程寫成 docs/MODEL_EXTRACTION_ngspice_to_ADS.md（中英文、PDF 更新）",
   "en": "Chapter 1 gains section 7: the same IHP PSP103 model moved into Keysight ADS for a cross-check (Verilog-A and built-in routes), agreeing with ngspice to 1e-15; the extraction method is written up in docs/MODEL_EXTRACTION_ngspice_to_ADS.md (Chinese and English, PDFs updated)"
  },
  {
   "date": "2026-12-07 23:58",
   "zh": "網站改用橘紅色 RF 主題（史密斯圖、載波線條、新圖示）；章節依 ch1、ch2、ch3… 順序排列，原 ch0 的 ngspice 網表起點併入 ch3",
   "en": "New orange-and-red RF theme (Smith chart, carrier-wave line, new icon); chapters now run in order ch1, ch2, ch3…, with the former ch0 ngspice-netlist starting point folded into ch3"
  },
  {
   "date": "2026-12-07 23:50",
   "zh": "第 1 章上線：IHP PDK 元件導覽、PSP103（OSDI）設定、電晶體移植（GF180 nfet_03v3 → IHP lv/hv nmos）與 Xschem 測試電路（中英文、PDF）",
   "en": "Chapter 1 is online: IHP PDK device tour, PSP103 (OSDI) setup, transistor transplant (GF180 nfet_03v3 → IHP lv/hv nmos) and an Xschem testbench (Chinese and English, PDF)"
  },
  {
   "date": "2026-12-07 23:21",
   "zh": "網站骨架上線；第 1 章製作中",
   "en": "Site skeleton online; chapter 1 in progress"
  }
 ],
 "last_update": "2026-12-10 22:00",
 "chapters": [
  {
   "n": "01",
   "label": "PDK＋Xschem",
   "dir": "01-pdk-xschem",
   "guide": "GUIDE_PDK_Xschem_IHP",
   "title": "ch1：IHP SG13G2 PDK 元件導覽、電晶體移植與 Xschem 繪圖",
   "short": "PDK 元件目錄、一行指令查電晶體參數（PSP103，經 OSDI 載入 ngspice）、把 GF180 LNA 的電晶體（nfet_03v3 100u/0.28u nf=10 m=2）在 sg13_lv_nmos／sg13_hv_nmos 上重新調參數，用 Xschem 畫測試平台，並把同一個模型搬進 ADS 交叉驗證（兩邊差在小數點後第 15 位）。",
   "label_en": "PDK + Xschem",
   "title_en": "ch1: IHP SG13G2 PDK device tour, transistor transplant and Xschem schematics",
   "short_en": "A catalog of the PDK devices, one-line transistor lookups (PSP103 loaded into ngspice via OSDI), re-tuning the GF180 LNA transistor (nfet_03v3 100u/0.28u nf=10 m=2) on sg13_lv_nmos / sg13_hv_nmos, an Xschem testbench, and an ADS cross-check of the same model (the two agree to the 15th digit).",
   "tags": [
    "Xschem",
    "PDK",
    "IHP SG13G2",
    "ngspice",
    "PSP103"
   ],
   "html": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.html",
   "html_en": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.html",
   "pdf": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.pdf",
   "pdf_en": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.pdf",
   "md": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.md",
   "md_en": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.md",
   "folder": "https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/01-pdk-xschem",
   "yt": "hjQPt_4SmOo",
   "yt_en": "50gOQQKjeV0",
   "yt_up": {
    "zh": {
     "title": "[IHP SG13G2 實作練習] ch1：PDK 元件導覽、電晶體移植與 Xschem（含 ADS 交叉驗證）",
     "desc": "IHP SG13G2（130 nm SiGe BiCMOS）開源 PDK 第一章：編譯 PSP103 模型給 ngspice、47 個元件的目錄、一行指令查電晶體參數、把 GF180 LNA 的輸入電晶體移植到 IHP，用 Xschem 畫測試電路，最後把同一個模型搬進 Keysight ADS 交叉驗證（兩邊一致到小數點後第 15 位）。\n\n📄 PDF 教材：https://b95901149.github.io/IHP-SG13G2-Practice/chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.pdf\n📄 English PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.pdf\n教材本文與程式：https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/01-pdk-xschem\n\n📚 完整課程與原始碼：https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 課程網頁（可切換中英文，英文介面播放英文版影片）：https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ 章節\n00:00 開場\n00:32 準備環境\n01:48 SG13G2 是什麼製程\n02:26 快速找元件\n03:32 快速查電晶體參數\n05:03 電晶體移植\n07:16 Xschem 測試電路\n08:33 ADS 交叉驗證\n11:09 總結\n\n⚠️ 關於這支影片：本系列由作者在 Claude Code（Claude Opus 5.5）協助下完成，作者的角色是審核 AI 產出的內容。目標是熟悉整套開源工具鏈（IHP SG13G2 PDK、OpenVAF、ngspice、Xschem），不是做出高性能的晶片，數據請當作學習範例。\n🔊 旁白為 AI 合成語音（Microsoft Edge neural TTS，zh-TW），字幕直接內嵌在畫面上。本片另有英文配音版。\n\n#IHP #SG13G2 #開源EDA #ngspice #Xschem #RFIC #AI輔助設計",
     "tags": "IHP, SG13G2, SiGe BiCMOS, 開源 PDK, PSP103, OpenVAF, ngspice, Xschem, Keysight ADS, RFIC, LNA, 類比 IC, 教學",
     "video": "ch01_IHP_PDK_Xschem_zh.mp4",
     "seconds": "706.7",
     "thumb": "youtube/upload/ch01/zh/thumbnail.png",
     "srt": "youtube/upload/ch01/zh/subtitles.srt"
    },
    "en": {
     "title": "[IHP SG13G2 Practice] ch1: PDK tour, transistor transplant and Xschem (with an ADS cross-check)",
     "desc": "Chapter 1 of the IHP SG13G2 (130 nm SiGe BiCMOS) open PDK course: compile the PSP103 model for ngspice, a catalog of the 47 devices, one-line transistor look-ups, moving the GF180 LNA input transistor to IHP, a testbench in Xschem, and finally the same model cross-checked in Keysight ADS (agreeing to the 15th digit).\n\n📄 PDF guide: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.pdf\n📄 Chinese PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.pdf\nGuide and code: https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/01-pdk-xschem\n\n📚 Full course and source: https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 Course site (switch to English to get this version): https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ Chapters\n00:00 Intro\n00:30 Prepare the environment\n01:42 What SG13G2 is\n02:24 Find a device\n03:26 Transistor parameters\n04:56 Transistor transplant\n07:14 Xschem testbench\n08:27 ADS cross-check\n10:50 Summary\n\n⚠️ About this video: the series was made with the help of Claude Code (Claude Opus 5.5); the author's role is to review what the AI produced. The goal is to learn the open-source tool chain (IHP SG13G2 PDK, OpenVAF, ngspice, Xschem), not to build a high-performance chip; treat the numbers as learning examples.\n🔊 Narration is an AI-generated voice (Microsoft Edge neural TTS, en-US); subtitles are burned into the picture. A Chinese-narrated version of this video is also available.\n\n#IHP #SG13G2 #OpenSourceEDA #ngspice #Xschem #RFIC #AIassisted",
     "tags": "IHP, SG13G2, SiGe BiCMOS, open source PDK, PSP103, OpenVAF, ngspice, Xschem, Keysight ADS, RFIC, LNA, analog IC, tutorial",
     "video": "ch01_IHP_PDK_Xschem_en.mp4",
     "seconds": "686.0",
     "thumb": "youtube/upload/ch01/en/thumbnail.png",
     "srt": "youtube/upload/ch01/en/subtitles.srt"
    }
   }
  },
  {
   "n": "02",
   "label": "佈局＋DRC＋LVS",
   "dir": "02-layout-drc-lvs",
   "guide": "GUIDE_Layout_DRC_IHP",
   "title": "ch2：IHP SG13G2 佈局、DRC 與 LVS——從元件到乾淨的 GDS",
   "short": "用 Python 呼叫 PDK 的 KLayout pcell 產生佈局，跑 PDK 自帶的 run_drc.py 與 run_lvs.py：RX-5G 接收器會用到的 16 種元件各放一顆（全元件 LVS 動物園）、再做 LNA 輸入級＋焊墊小區塊，DRC 0 個違規、LVS 相符；並決定 RF 路徑用 rfcmim、旁路用 cmim。",
   "label_en": "Layout + DRC + LVS",
   "title_en": "ch2: IHP SG13G2 layout, DRC and LVS — from devices to a clean GDS",
   "short_en": "Generate layout from the PDK's KLayout pcells in Python and check it with the PDK's own run_drc.py and run_lvs.py: one of each of the 16 device types the RX-5G receiver needs (an all-device LVS zoo), then an LNA input stage with its pad, with zero DRC violations and an LVS match; the RF path uses rfcmim, bypass uses cmim.",
   "tags": [
    "KLayout",
    "DRC",
    "LVS",
    "pcell",
    "IHP SG13G2"
   ],
   "html": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.html",
   "html_en": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.en.html",
   "pdf": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.pdf",
   "pdf_en": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.en.pdf",
   "md": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.md",
   "md_en": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.en.md",
   "folder": "https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/02-layout-drc-lvs",
   "yt": "_wOr1m0NQFU",
   "yt_en": "wW8U0SypdP0",
   "yt_up": {
    "zh": {
     "title": "[IHP SG13G2 實作練習] ch2：佈局、DRC 與 LVS（16 種元件全部驗過）",
     "desc": "IHP SG13G2 開源 PDK 第二章：用 Python 呼叫 PDK 的 KLayout pcell 產生佈局，跑 PDK 自帶的 run_drc.py 與 run_lvs.py。RX-5G 接收器會用到的 16 種元件各放一顆（全元件 LVS 動物園），再做一個 LNA 輸入級＋焊墊小區塊，DRC 0 個違規、LVS 相符；最後決定 RF 路徑用 rfcmim、旁路用 cmim。\n\n📄 PDF 教材：https://b95901149.github.io/IHP-SG13G2-Practice/chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.pdf\n📄 English PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.en.pdf\n教材本文與程式：https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/02-layout-drc-lvs\n\n📚 完整課程與原始碼：https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 課程網頁（可切換中英文，英文介面播放英文版影片）：https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ 章節\n00:00 開場\n00:24 整體流程\n00:58 用 Python 呼叫 pcell\n01:24 全元件 LVS 動物園\n02:19 參考網表\n02:46 LNA 輸入級＋焊墊\n03:14 DRC\n04:01 LVS\n04:47 cmim 還是 rfcmim\n05:14 總結\n\n⚠️ 關於這支影片：本系列由作者在 Claude Code（Claude Opus 5.5）協助下完成，作者的角色是審核 AI 產出的內容。目標是熟悉整套開源工具鏈（IHP SG13G2 PDK、OpenVAF、ngspice、Xschem），不是做出高性能的晶片，數據請當作學習範例。\n🔊 旁白為 AI 合成語音（Microsoft Edge neural TTS，zh-TW），字幕直接內嵌在畫面上。本片另有英文配音版。\n\n#IHP #SG13G2 #開源EDA #KLayout #RFIC #AI輔助設計",
     "tags": "IHP, SG13G2, 開源 PDK, KLayout, DRC, LVS, pcell, 佈局, RFIC, LNA, 電感, MIM, 類比 IC, 教學",
     "video": "ch02_IHP_Layout_DRC_LVS_zh.mp4",
     "seconds": "343.8",
     "thumb": "youtube/upload/ch02/zh/thumbnail.png",
     "srt": "youtube/upload/ch02/zh/subtitles.srt"
    },
    "en": {
     "title": "[IHP SG13G2 Practice] ch2: layout, DRC and LVS (all 16 device types verified)",
     "desc": "Chapter 2 of the IHP SG13G2 open PDK course: layout from the PDK's KLayout pcells in Python, checked with the PDK's run_drc.py and run_lvs.py. One of each of the 16 device types the RX-5G receiver needs, plus a small LNA input stage with its pad: zero DRC violations and an LVS match. RF path uses rfcmim, bypass uses cmim.\n\n📄 PDF guide: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.en.pdf\n📄 Chinese PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.pdf\nGuide and code: https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/02-layout-drc-lvs\n\n📚 Full course and source: https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 Course site (switch to English to get this version): https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ Chapters\n00:00 Intro\n00:24 Flow\n00:56 Pcells from Python\n01:22 Device zoo\n02:15 Reference netlist\n02:42 LNA input + pad\n03:08 DRC\n03:54 LVS\n04:45 cmim or rfcmim\n05:15 Summary\n\n⚠️ About this video: the series was made with the help of Claude Code (Claude Opus 5.5); the author's role is to review what the AI produced. The goal is to learn the open-source tool chain (IHP SG13G2 PDK, OpenVAF, ngspice, Xschem), not to build a high-performance chip; treat the numbers as learning examples.\n🔊 Narration is an AI-generated voice (Microsoft Edge neural TTS, en-US); subtitles are burned into the picture. A Chinese-narrated version of this video is also available.\n\n#IHP #SG13G2 #OpenSourceEDA #KLayout #RFIC #AIassisted",
     "tags": "IHP, SG13G2, open source PDK, KLayout, DRC, LVS, pcell, layout, RFIC, LNA, inductor, MIM, analog IC, tutorial",
     "video": "ch02_IHP_Layout_DRC_LVS_en.mp4",
     "seconds": "346.0",
     "thumb": "youtube/upload/ch02/en/thumbnail.png",
     "srt": "youtube/upload/ch02/en/subtitles.srt"
    }
   }
  },
  {
   "n": "03",
   "label": "LNA 設計",
   "dir": "03-lna-design",
   "guide": "GUIDE_LNA_Design_IHP",
   "title": "ch3：IHP SG13G2 的 3.5 GHz LNA——從 ngspice 網表到 15 個製程角落，含 SiGe HBT 側欄",
   "short": "1.2 V 的 sg13_lv_nmos 電感源極退化＋疊接 LNA（n78 頻段）：焊墊與 ESD 當固定輸入負載、用 pcell 公式自建電感模型、數值最佳化，S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB、15/15 角落通過；並記錄 PSP103 在 OSDI 下雜訊為 0 的坑與 SiGe HBT 對照表。",
   "label_en": "LNA design",
   "title_en": "ch3: A 3.5 GHz LNA in IHP SG13G2 — from an ngspice netlist to 15 process corners, with a SiGe HBT side note",
   "short_en": "A 1.2 V sg13_lv_nmos inductively degenerated cascode LNA for band n78: pad and ESD as a fixed input load, an inductor model built from the pcell formula, numerical optimisation, S11 -13.5 dB, S21 17.5 dB, NF 2.00 dB, 15/15 corners pass; plus the finding that PSP103 noise is zero under OSDI and a SiGe HBT comparison table.",
   "tags": [
    "LNA",
    "ngspice",
    "SiGe HBT",
    "IHP SG13G2",
    "PSP103"
   ],
   "html": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.html",
   "html_en": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.en.html",
   "pdf": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.pdf",
   "pdf_en": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.en.pdf",
   "md": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.md",
   "md_en": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.en.md",
   "folder": "https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/03-lna-design",
   "yt": "MHMJzPh5Q-w",
   "yt_en": "O-bws81AORo",
   "yt_up": {
    "zh": {
     "title": "[IHP SG13G2 實作練習] ch3：3.5 GHz LNA 設計（1.2 V 疊接、NF 2.0 dB、15 角落全過）",
     "desc": "IHP SG13G2 開源 PDK 第三章：用 ngspice 設計 5G n78 的電感源極退化疊接 LNA。1.2 V 的 sg13_lv_nmos、焊墊與 ESD 當固定輸入負載、用 pcell 公式自建電感模型、數值最佳化，S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB，15 個製程角落全部通過。也發現 PSP103 在 OSDI 0.3 下雜訊為 0，並附 SiGe HBT 對照表。\n\n📄 PDF 教材：https://b95901149.github.io/IHP-SG13G2-Practice/chapters/03-lna-design/GUIDE_LNA_Design_IHP.pdf\n📄 English PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/03-lna-design/GUIDE_LNA_Design_IHP.en.pdf\n教材本文與程式：https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/03-lna-design\n\n📚 完整課程與原始碼：https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 課程網頁（可切換中英文，英文介面播放英文版影片）：https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ 章節\n00:00 自建電感\n00:23 規格與架構\n00:48 焊墊與 ESD\n01:52 1.2 V headroom\n02:17 雜訊的坑\n02:54 手算與最佳化\n03:31 結果與角落\n04:27 線性度與 SOA\n05:19 總結\n\n⚠️ 關於這支影片：本系列由作者在 Claude Code（Claude Opus 5.5）協助下完成，作者的角色是審核 AI 產出的內容。目標是熟悉整套開源工具鏈（IHP SG13G2 PDK、OpenVAF、ngspice、Xschem），不是做出高性能的晶片，數據請當作學習範例。\n🔊 旁白為 AI 合成語音（Microsoft Edge neural TTS，zh-TW），字幕直接內嵌在畫面上。本片另有英文配音版。\n\n#IHP #SG13G2 #開源EDA #LNA #RFIC #AI輔助設計",
     "tags": "IHP, SG13G2, 開源 PDK, LNA, 低雜訊放大器, ngspice, PSP103, OSDI, 5G, n78, RFIC, 螺旋電感, SiGe HBT, 類比 IC, 教學",
     "video": "ch03_IHP_LNA_Design_zh.mp4",
     "seconds": "352.6",
     "thumb": "youtube/upload/ch03/zh/thumbnail.png",
     "srt": "youtube/upload/ch03/zh/subtitles.srt"
    },
    "en": {
     "title": "[IHP SG13G2 Practice] ch3: a 3.5 GHz LNA (1.2 V cascode, 2.0 dB NF, all 15 corners pass)",
     "desc": "Chapter 3 of the IHP SG13G2 open PDK course: an inductively degenerated cascode LNA for 5G n78 in ngspice. 1.2 V sg13_lv_nmos, pad and ESD as a fixed input load, inductor models from the pcell formulas, numerical optimisation: S11 −13.5 dB, S21 17.5 dB, NF 2.00 dB, all 15 process corners pass. Also: PSP103 has zero noise under OSDI 0.3, and a SiGe HBT comparison table.\n\n📄 PDF guide: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/03-lna-design/GUIDE_LNA_Design_IHP.en.pdf\n📄 Chinese PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/03-lna-design/GUIDE_LNA_Design_IHP.pdf\nGuide and code: https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/03-lna-design\n\n📚 Full course and source: https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 Course site (switch to English to get this version): https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ Chapters\n00:00 Intro\n00:25 Specs and topology\n00:50 Pad and ESD\n01:25 Inductor model\n01:53 1.2 V headroom\n02:17 The noise trap\n02:51 Hand calc and optimiser\n03:26 Results and corners\n04:24 Linearity and SOA\n05:14 Summary\n\n⚠️ About this video: the series was made with the help of Claude Code (Claude Opus 5.5); the author's role is to review what the AI produced. The goal is to learn the open-source tool chain (IHP SG13G2 PDK, OpenVAF, ngspice, Xschem), not to build a high-performance chip; treat the numbers as learning examples.\n🔊 Narration is an AI-generated voice (Microsoft Edge neural TTS, en-US); subtitles are burned into the picture. A Chinese-narrated version of this video is also available.\n\n#IHP #SG13G2 #OpenSourceEDA #LNA #RFIC #AIassisted",
     "tags": "IHP, SG13G2, open source PDK, LNA, low noise amplifier, ngspice, PSP103, OSDI, 5G, n78, RFIC, spiral inductor, SiGe HBT, analog IC, tutorial",
     "video": "ch03_IHP_LNA_Design_en.mp4",
     "seconds": "349.5",
     "thumb": "youtube/upload/ch03/en/thumbnail.png",
     "srt": "youtube/upload/ch03/en/subtitles.srt"
    }
   }
  },
  {
   "n": "04",
   "label": "RX-5G 系統",
   "dir": "04-rx5g-system",
   "guide": "GUIDE_RX5G_System_IHP",
   "title": "ch4：IHP SG13G2 的 RX-5G 接收前端——LNA＋I/Q 混頻器＋VCO 的全鏈系統模擬（電路層級）",
   "short": "把 ch3 的 LNA 接上兩顆 Gilbert 混頻器、頂端偏壓 LC VCO 與 RC-CR 正交 LO 鏈，只用 1.2 V 與 3.3 V 兩組電源，先做偏壓介面表再接全鏈；tt27 CG 25.3 dB、IIP3 −10.8 dBm、IRR 40 dB，15 角落相位誤差最大 1.83°、VCO 15/15 涵蓋 3.6 GHz；並記錄外部審核的三項修正與 LO 洩漏對 k 的要求。",
   "label_en": "RX-5G system",
   "title_en": "ch4: The RX-5G receiver front end in IHP SG13G2 — full-chain system simulation of LNA + I/Q mixers + VCO (circuit level)",
   "short_en": "The ch3 LNA connected to two Gilbert mixers, a top-biased LC VCO and an RC-CR quadrature LO chain on just two supplies (1.2 V and 3.3 V), with the bias-interface table made before the full chain; at tt27 CG 25.3 dB, IIP3 -10.8 dBm, IRR 40 dB, over 15 corners the phase error is at most 1.83 deg and the VCO covers 3.6 GHz in 15/15; plus the three fixes from the external review and the LO-leakage requirement on k.",
   "tags": [
    "RX-5G",
    "Gilbert mixer",
    "LC VCO",
    "I/Q",
    "IHP SG13G2"
   ],
   "html": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.html",
   "html_en": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.en.html",
   "pdf": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.pdf",
   "pdf_en": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.en.pdf",
   "md": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.md",
   "md_en": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.en.md",
   "folder": "https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/04-rx5g-system",
   "yt": "Oxl2rz9yYqo",
   "yt_en": "ACcSzJu2jpM",
   "yt_up": {
    "zh": {
     "title": "[IHP SG13G2 實作練習] ch4：RX-5G 接收前端系統（I/Q、CG 25 dB、IRR 40 dB、15 角落）",
     "desc": "IHP SG13G2 開源 PDK 第四章：把 ch3 的 LNA 接上兩顆 Gilbert 混頻器、頂端偏壓的 LC VCO 與 RC-CR 正交 LO 鏈，在 ngspice 做全鏈暫態。typical CG 25.3／25.1 dB、IIP3 −10.8 dBm、IRR 40 dB；15 個角落 I/Q 相位誤差 ≤ 1.83°、VCO 15/15 涵蓋 3.6 GHz。也談沒有 MOS 雜訊模型時怎麼估系統 NF、Fable 審核抓到的三個問題，以及 LO 洩漏對電感互感 k 的要求。\n\n📄 PDF 教材：https://b95901149.github.io/IHP-SG13G2-Practice/chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.pdf\n📄 English PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.en.pdf\n教材本文與程式：https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/04-rx5g-system\n\n📚 完整課程與原始碼：https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 課程網頁（可切換中英文，英文介面播放英文版影片）：https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ 章節\n00:00 開場\n00:23 規格\n01:00 電源與偏壓\n01:29 方塊\n02:01 typical 結果\n02:35 雜訊\n03:02 審核\n03:27 角落\n03:59 LO 洩漏\n04:26 總結\n\n⚠️ 關於這支影片：本系列由作者在 Claude Code（Claude Opus 5.5）協助下完成，作者的角色是審核 AI 產出的內容。目標是熟悉整套開源工具鏈（IHP SG13G2 PDK、OpenVAF、ngspice、Xschem），不是做出高性能的晶片，數據請當作學習範例。\n🔊 旁白為 AI 合成語音（Microsoft Edge neural TTS，zh-TW），字幕直接內嵌在畫面上。本片另有英文配音版。\n\n#IHP #SG13G2 #開源EDA #RFIC #接收機 #AI輔助設計",
     "tags": "IHP, SG13G2, 開源 PDK, RF 接收機, Gilbert 混頻器, VCO, I/Q, IRR, IIP3, ngspice, 5G, n78, RFIC, 類比 IC, 教學",
     "video": "ch04_IHP_RX5G_System_zh.mp4",
     "seconds": "291.1",
     "thumb": "youtube/upload/ch04/zh/thumbnail.png",
     "srt": "youtube/upload/ch04/zh/subtitles.srt"
    },
    "en": {
     "title": "[IHP SG13G2 Practice] ch4: the RX-5G receiver system (I/Q, 25 dB CG, 40 dB IRR, 15 corners)",
     "desc": "Chapter 4 of the IHP SG13G2 open PDK course: the ch3 LNA connected to two Gilbert mixers, a top-biased LC VCO and an RC-CR quadrature LO chain, simulated as a full chain in ngspice. Typical CG 25.3/25.1 dB, IIP3 −10.8 dBm, IRR 40 dB; over 15 corners the I/Q phase error is ≤ 1.83° and the VCO covers 3.6 GHz in 15/15. Also: estimating system NF without a MOS noise model, three issues found by an outside review, and what LO leakage demands of the inductor coupling k.\n\n📄 PDF guide: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.en.pdf\n📄 Chinese PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.pdf\nGuide and code: https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/04-rx5g-system\n\n📚 Full course and source: https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 Course site (switch to English to get this version): https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ Chapters\n00:00 Intro\n00:24 Specs\n01:00 Rails and bias\n01:29 Blocks\n02:00 Typical results\n02:36 Noise\n03:02 Review\n03:26 Corners\n03:59 LO leakage\n04:29 Summary\n\n⚠️ About this video: the series was made with the help of Claude Code (Claude Opus 5.5); the author's role is to review what the AI produced. The goal is to learn the open-source tool chain (IHP SG13G2 PDK, OpenVAF, ngspice, Xschem), not to build a high-performance chip; treat the numbers as learning examples.\n🔊 Narration is an AI-generated voice (Microsoft Edge neural TTS, en-US); subtitles are burned into the picture. A Chinese-narrated version of this video is also available.\n\n#IHP #SG13G2 #OpenSourceEDA #RFIC #Receiver #AIassisted",
     "tags": "IHP, SG13G2, open source PDK, RF receiver, Gilbert mixer, VCO, I/Q, image rejection, IIP3, ngspice, 5G, n78, RFIC, analog IC, tutorial",
     "video": "ch04_IHP_RX5G_System_en.mp4",
     "seconds": "294.1",
     "thumb": "youtube/upload/ch04/en/thumbnail.png",
     "srt": "youtube/upload/ch04/en/subtitles.srt"
    }
   }
  },
  {
   "n": "05",
   "label": "RX-5G 佈局",
   "dir": "05-rx5g-layout",
   "guide": "GUIDE_RX5G_Layout_IHP",
   "title": "ch5：IHP SG13G2 的 RX-5G 全晶片佈局——平面規劃、電感互感、DRC／LVS 與佈局後反標",
   "short": "把 ch4 的接收前端畫成一顆 2600×1760 µm、17 個焊墊的晶片：先估電感互感再擺位，15 個區塊單元＋焊墊、ESD、封環與全晶片繞線，DRC 0 違規、LVS 相符（177 顆元件、76 條網）；佈局後 tt27 重調 V_TUNE 與 Cd／Rd，CG 17.4／17.1 dB（ch4 為 25.3／25.1）、IRR 33.6 dB，ss85／ff−40 只報數字；約 8 dB 增益缺口誠實列出。",
   "label_en": "RX-5G layout",
   "title_en": "ch5: The RX-5G full-chip layout in IHP SG13G2 — floorplan, inductor coupling, DRC/LVS and post-layout back-annotation",
   "short_en": "The ch4 receiver front end drawn as one 2600 x 1760 um chip with 17 pads: inductor coupling estimated before placement, 15 block cells plus pads, ESD, seal ring and full-chip routing, DRC 0 violations, LVS match (177 devices, 76 nets); after layout V_TUNE and Cd/Rd are retuned at tt27, giving CG 17.4/17.1 dB (ch4: 25.3/25.1) and IRR 33.6 dB, with ss85 / ff-40 as report-only numbers; the gain gap of about 8 dB is stated honestly.",
   "tags": [
    "RX-5G",
    "layout",
    "DRC/LVS",
    "post-layout",
    "IHP SG13G2"
   ],
   "html": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.html",
   "html_en": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.en.html",
   "pdf": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.pdf",
   "pdf_en": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.en.pdf",
   "md": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.md",
   "md_en": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.en.md",
   "folder": "https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/05-rx5g-layout",
   "yt": "y1tHgv_Meyg",
   "yt_en": "e93tjfYjabo",
   "yt_up": {
    "zh": {
     "title": "[IHP SG13G2 實作練習] ch5：RX-5G 全晶片佈局（DRC 0、LVS 相符、佈局後 CG 17 dB）",
     "desc": "IHP SG13G2 開源 PDK 第五章：把 ch4 的 RX-5G 接收前端畫成 2600×1760 µm 的完整晶片：15 個區塊單元、焊墊、ESD、封環、A* 繞線與電源。全晶片 DRC 0、LVS 相符；VCO 槽電感與其他電感的互感 k 最大 1.8×10⁻⁴。佈局後反標走線 RC、電感 L 與 k：CG 從 25.3 掉到 16.3 dB，重調 LNA 負載後 17.4 dB；也談 V_TUNE 的陷阱、rcheck、HBM 估算、填充示範與已知限制。\n\n📄 PDF 教材：https://b95901149.github.io/IHP-SG13G2-Practice/chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.pdf\n📄 English PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.en.pdf\n教材本文與程式：https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/05-rx5g-layout\n\n📚 完整課程與原始碼：https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 課程網頁（可切換中英文，英文介面播放英文版影片）：https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ 章節\n00:00 開場\n00:47 平面規劃\n01:17 互感 k\n01:49 區塊單元\n02:17 全晶片\n03:35 DRC／LVS\n04:10 審核\n04:42 佈局後反標\n06:06 rcheck 與 HBM\n06:32 填充\n06:56 總結\n\n⚠️ 關於這支影片：本系列由作者在 Claude Code（Claude Opus 5.5）協助下完成，作者的角色是審核 AI 產出的內容。目標是熟悉整套開源工具鏈（IHP SG13G2 PDK、OpenVAF、ngspice、Xschem），不是做出高性能的晶片，數據請當作學習範例。\n🔊 旁白為 AI 合成語音（Microsoft Edge neural TTS，zh-TW），字幕直接內嵌在畫面上。本片另有英文配音版。\n\n#IHP #SG13G2 #開源EDA #RFIC #晶片佈局 #AI輔助設計",
     "tags": "IHP, SG13G2, 開源 PDK, 晶片佈局, KLayout, DRC, LVS, 互感, ESD, HBM, 佈局後模擬, RFIC, 類比 IC, 教學",
     "video": "ch05_IHP_RX5G_Layout_zh.mp4",
     "seconds": "447.3",
     "thumb": "youtube/upload/ch05/zh/thumbnail.png"
    },
    "en": {
     "title": "[IHP SG13G2 Practice] ch5: RX-5G full-chip layout (DRC 0, LVS match, 17 dB post-layout gain)",
     "desc": "Chapter 5 of the IHP SG13G2 open PDK course: the ch4 RX-5G receiver front end drawn as a complete 2600 by 1760 micron chip: 15 block cells, pads, ESD, seal ring, A-star routing and power. Full-chip DRC 0 and LVS match; the largest coupling k between the VCO tank inductor and the other inductors is 1.8e-4. Post-layout back-annotation of route RC, inductance and k: CG falls from 25.3 to 16.3 dB, 17.4 dB after retuning the LNA load. Also the V_TUNE trap, rcheck, an HBM estimate, a fill demo and the known limits.\n\n📄 PDF guide: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.en.pdf\n📄 Chinese PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.pdf\nGuide and code: https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/05-rx5g-layout\n\n📚 Full course and source: https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 Course site (switch to English to get this version): https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ Chapters\n00:00 Intro\n00:46 Floorplan\n01:18 Mutual k\n01:53 Block cells\n02:21 Full chip\n03:42 DRC / LVS\n04:16 Review\n04:52 Back-annotation\n06:24 rcheck and HBM\n06:51 Fill\n07:12 Summary\n\n⚠️ About this video: the series was made with the help of Claude Code (Claude Opus 5.5); the author's role is to review what the AI produced. The goal is to learn the open-source tool chain (IHP SG13G2 PDK, OpenVAF, ngspice, Xschem), not to build a high-performance chip; treat the numbers as learning examples.\n🔊 Narration is an AI-generated voice (Microsoft Edge neural TTS, en-US); subtitles are burned into the picture. A Chinese-narrated version of this video is also available.\n\n#IHP #SG13G2 #OpenSourceEDA #RFIC #Layout #AIassisted",
     "tags": "IHP, SG13G2, open source PDK, chip layout, KLayout, DRC, LVS, mutual inductance, ESD, HBM, post-layout simulation, RFIC, analog IC, tutorial",
     "video": "ch05_IHP_RX5G_Layout_en.mp4",
     "seconds": "465.1",
     "thumb": "youtube/upload/ch05/en/thumbnail.png"
    }
   }
  }
 ],
 "usage": {}
};
