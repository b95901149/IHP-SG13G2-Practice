window.SITE = {
 "repo": "https://github.com/b95901149/IHP-SG13G2-Practice",
 "pages": "https://b95901149.github.io/IHP-SG13G2-Practice/",
 "feed": "https://b95901149.github.io/IHP-SG13G2-Practice/feed.xml",
 "follow_it": "",
 "planned": [
  {
   "n": "02",
   "title": "ch2：（規劃中）佈局、DRC 與 LVS",
   "title_en": "ch2: (planned) Layout, DRC and LVS"
  },
  {
   "n": "03",
   "title": "ch3：（規劃中）LNA 設計——從 ngspice 網表起步，含 SiGe HBT 選項",
   "title_en": "ch3: (planned) LNA design — starting from an ngspice netlist, with a SiGe HBT option"
  },
  {
   "n": "04",
   "title": "ch4：（規劃中）接收前端系統",
   "title_en": "ch4: (planned) Receiver front-end system"
  },
  {
   "n": "05",
   "title": "ch5：（規劃中）改善與迭代（v2 以後）",
   "title_en": "ch5+: (planned) Improvements and iterations (v2 onward)"
  }
 ],
 "updates": [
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
 "last_update": "2026-12-08 14:10",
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
     "srt": "youtube/upload/ch01/zh/subtitles.srt",
     "thumb": "youtube/upload/ch01/zh/thumbnail.png"
    },
    "en": {
     "title": "[IHP SG13G2 Practice] ch1: PDK tour, transistor transplant and Xschem (with an ADS cross-check)",
     "desc": "Chapter 1 of the IHP SG13G2 (130 nm SiGe BiCMOS) open PDK course: compile the PSP103 model for ngspice, a catalog of the 47 devices, one-line transistor look-ups, moving the GF180 LNA input transistor to IHP, a testbench in Xschem, and finally the same model cross-checked in Keysight ADS (agreeing to the 15th digit).\n\n📄 PDF guide: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.pdf\n📄 Chinese PDF: https://b95901149.github.io/IHP-SG13G2-Practice/chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.pdf\nGuide and code: https://github.com/b95901149/IHP-SG13G2-Practice/tree/main/chapters/01-pdk-xschem\n\n📚 Full course and source: https://github.com/b95901149/IHP-SG13G2-Practice\n🌐 Course site (switch to English to get this version): https://b95901149.github.io/IHP-SG13G2-Practice/\n\n⏱ Chapters\n00:00 Intro\n00:30 Prepare the environment\n01:42 What SG13G2 is\n02:24 Find a device\n03:26 Transistor parameters\n04:56 Transistor transplant\n07:14 Xschem testbench\n08:27 ADS cross-check\n10:50 Summary\n\n⚠️ About this video: the series was made with the help of Claude Code (Claude Opus 5.5); the author's role is to review what the AI produced. The goal is to learn the open-source tool chain (IHP SG13G2 PDK, OpenVAF, ngspice, Xschem), not to build a high-performance chip; treat the numbers as learning examples.\n🔊 Narration is an AI-generated voice (Microsoft Edge neural TTS, en-US); subtitles are burned into the picture. A Chinese-narrated version of this video is also available.\n\n#IHP #SG13G2 #OpenSourceEDA #ngspice #Xschem #RFIC #AIassisted",
     "tags": "IHP, SG13G2, SiGe BiCMOS, open source PDK, PSP103, OpenVAF, ngspice, Xschem, Keysight ADS, RFIC, LNA, analog IC, tutorial",
     "video": "ch01_IHP_PDK_Xschem_en.mp4",
     "seconds": "686.0",
     "srt": "youtube/upload/ch01/en/subtitles.srt",
     "thumb": "youtube/upload/ch01/en/thumbnail.png"
    }
   }
  }
 ],
 "usage": {}
};
