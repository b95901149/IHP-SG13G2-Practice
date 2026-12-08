"""Bilingual video script for chapter 1 — the single source for both the Chinese and the English video.

Each scene: one picture (img/ path, ads/img/ path, a table, or None for a title card), a title in both
languages, and the narration as a list of sentences per language. One sentence = one burned-in subtitle
+ one TTS clip. The two languages may have different sentence counts; scenes stay one-to-one.
Every number here is taken from GUIDE_PDK_Xschem_IHP.md (data/ch1_results.json, ads/data/*.json).

Rendered by tools/make_video.py (repo root):  python3 tools/make_video.py --chapter 01 --lang zh|en
"""

META = {
    "slug": "ch01_IHP_PDK_Xschem",
    "tag": {"zh": "IHP SG13G2 PDK 實作練習 · ch1", "en": "IHP SG13G2 PDK Practice · ch1"},
    "card_sub": "IHP SG13G2 · ngspice · OpenVAF · Xschem · ADS",
    "yt_title": {
        "zh": "[IHP SG13G2 實作練習] ch1：PDK 元件導覽、電晶體移植與 Xschem（含 ADS 交叉驗證）",
        "en": "[IHP SG13G2 Practice] ch1: PDK tour, transistor transplant and Xschem (with an ADS cross-check)",
    },
    "thumb": {
        "zh": ("ch1　IHP SG13G2", "PDK 導覽 · 電晶體移植 · Xschem", "ngspice × ADS 一致到 1e-15"),
        "en": ("ch1  IHP SG13G2", "PDK tour · transistor transplant · Xschem", "ngspice × ADS agree to 1e-15"),
    },
    "summary": {
        "zh": "IHP SG13G2（130 nm SiGe BiCMOS）開源 PDK 第一章：編譯 PSP103 模型給 ngspice、47 個元件的目錄、"
              "一行指令查電晶體參數、把 GF180 LNA 的輸入電晶體移植到 IHP，用 Xschem 畫測試電路，最後把同一個模型搬進 "
              "Keysight ADS 交叉驗證（兩邊一致到小數點後第 15 位）。",
        "en": "Chapter 1 of the IHP SG13G2 (130 nm SiGe BiCMOS) open PDK course: compile the PSP103 model for ngspice, "
              "a catalog of the 47 devices, one-line transistor look-ups, moving the GF180 LNA input transistor to IHP, "
              "a testbench in Xschem, and finally the same model cross-checked in Keysight ADS (agreeing to the 15th digit).",
    },
    "tags": {
        "zh": "IHP, SG13G2, SiGe BiCMOS, 開源 PDK, PSP103, OpenVAF, ngspice, Xschem, Keysight ADS, RFIC, LNA, 類比 IC, 教學",
        "en": "IHP, SG13G2, SiGe BiCMOS, open source PDK, PSP103, OpenVAF, ngspice, Xschem, Keysight ADS, RFIC, LNA, analog IC, tutorial",
    },
    "hashtags": {"zh": "#IHP #SG13G2 #開源EDA #ngspice #Xschem #RFIC #AI輔助設計",
                 "en": "#IHP #SG13G2 #OpenSourceEDA #ngspice #Xschem #RFIC #AIassisted"},
    "pdf": {"zh": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.pdf", "en": "chapters/01-pdk-xschem/GUIDE_PDK_Xschem_IHP.en.pdf"},
    "dir": "chapters/01-pdk-xschem",
    "preview_scenes": [8, 11, 18],
}

T_PROC = {
    "zh": [["項目", "GF180MCU D", "IHP SG13G2"],
           ["節點", "180 nm CMOS", "130 nm SiGe BiCMOS"],
           ["核心 NMOS", "nfet_03v3（3.3 V，Lmin 0.28 µm）", "sg13_lv_nmos（1.2 V，最大 1.5 V，Lmin 0.13 µm）"],
           ["高壓 NMOS", "nfet_06v0 等", "sg13_hv_nmos（3.3 V，Lmin 0.45 µm）"],
           ["MOS 模型", "BSIM4（ngspice 內建）", "PSP 103（OSDI，要先編譯）"],
           ["Finger 數", "nf", "ng（寫 nf 會被忽略）"]],
    "en": [["Item", "GF180MCU D", "IHP SG13G2"],
           ["Node", "180 nm CMOS", "130 nm SiGe BiCMOS"],
           ["Core NMOS", "nfet_03v3 (3.3 V, Lmin 0.28 µm)", "sg13_lv_nmos (1.2 V, max 1.5 V, Lmin 0.13 µm)"],
           ["High-voltage NMOS", "nfet_06v0 etc.", "sg13_hv_nmos (3.3 V, Lmin 0.45 µm)"],
           ["MOS model", "BSIM4 (built into ngspice)", "PSP 103 (OSDI, compile first)"],
           ["Finger count", "nf", "ng (nf is ignored)"]],
}
_TR = [["W (µm) × ng × m", "100 × 10 × 2", "100 × 10 × 2", "21.7 × 5 × 2", "87.8 × 18 × 2"],
       ["L (µm)", "0.28", "0.45", "0.13", "0.13"],
       ["VGS (V)", "0.900", "0.993", "0.775", "0.518"],
       ["Id (mA)", "3.961", "3.961", "3.961", "1.743"],
       ["gm (mS)", "22.67", "20.96", "22.67", "22.66"],
       ["Cgg (fF)", "262", "354", "61", "204"],
       ["fT (GHz)", "15.1", "10.9", "66.1", "19.7"],
       ["VDD − 2·Vdsat (V)", "1.313", "1.201", "0.621", "0.887"]]
T_TRANS = {"zh": [["", "0 GF180", "1 IHP hv", "2a IHP lv（同 gm、同 Id）", "2b IHP lv（gm/Id≈13）"]] + _TR,
           "en": [["", "0 GF180", "1 IHP hv", "2a IHP lv (same gm, Id)", "2b IHP lv (gm/Id≈13)"]] + _TR}
T_ROUTES = {
    "zh": [["路線", "ADS 用的模型", "能看出什麼"],
           ["A", "ADS 編譯 PDK 的 psp103.va（與 ngspice 同一份原始碼）", "只剩模擬器本身的差異"],
           ["B", "ADS 內建 psp103，搬入 PDK 模型卡參數", "模擬器 + 模型版本的差異"]],
    "en": [["Route", "Model used in ADS", "What it shows"],
           ["A", "ADS compiles the PDK's psp103.va (same source as ngspice)", "Only simulator differences"],
           ["B", "ADS built-in psp103, PDK card parameters copied in", "Simulator + model-version differences"]],
}
T_PIT = {
    "zh": [["坑", "後果", "正解"],
           ["內建 psp103 寫 version=103.11", "切到舊版程式碼，Id 差 12.9 %", "不要寫 version"],
           ["pmos 寫 type=-1", "被默默忽略，變成 nmos", "ADS 用 Gender=-1"],
           ["1 H 電感當 bias tee", "100 MHz 時 Cgg 多出 1.8e-4", "量測假象，不是模型差"]],
    "en": [["Pitfall", "Effect", "Fix"],
           ["Built-in psp103 with version=103.11", "Older code; Id off by 12.9 %", "Leave version out"],
           ["pmos written as type=-1", "Silently ignored; becomes an nmos", "Use Gender=-1 in ADS"],
           ["1 H inductor as the bias tee", "Cgg at 100 MHz off by 1.8e-4", "Measurement artifact, not the model"]],
}
T_SOA = {
    "zh": [["安全工作區參數", "lv", "hv"],
           ["swsoa（開關，PDK 預設 0）", "0", "0"],
           ["vgs_max、vgd_max、vgb_max、vds_max", "1.6 V", "3.0 V"],
           ["vdb_max、vsb_max", "1.6 V", "1.6 V"],
           ["VDS = 1.8 V 實測：ngspice／路線 A／路線 B", "警告／警告／無", "電流皆 380.6 µA"]],
    "en": [["SOA parameter", "lv", "hv"],
           ["swsoa (switch, PDK default 0)", "0", "0"],
           ["vgs_max, vgd_max, vgb_max, vds_max", "1.6 V", "3.0 V"],
           ["vdb_max, vsb_max", "1.6 V", "1.6 V"],
           ["Test at VDS = 1.8 V: ngspice / route A / route B", "warn / warn / none", "all 380.6 µA"]],
}

# (picture, {zh, en} title, {zh: [...], en: [...]})
#   picture: "img/x.png", ("table", T_X), or None (title card)
SCENES = [
    (None, {"zh": "PDK 元件導覽、電晶體移植與 Xschem", "en": "PDK tour, transistor transplant and Xschem"}, {
        "zh": ["歡迎來到 IHP SG13G2 PDK 實作練習第一章。",
               "這是 GF180 課程第一章的 IHP 版本：認識 PDK 元件、查電晶體參數、用 Xschem 畫電路圖，另外再多兩件事。",
               "第一，把 GF180 低雜訊放大器的輸入電晶體搬到 IHP，重新選尺寸和偏壓。",
               "第二，把同一個模型搬進 ADS，看兩個模擬器差多少。"],
        "en": ["Welcome to chapter 1 of the IHP SG13G2 PDK practice course.",
               "This is the IHP version of chapter 1 of the GF180 course: a tour of the PDK devices, quick transistor look-ups and a schematic in Xschem, plus two extras.",
               "First, we move the input transistor of the GF180 LNA to IHP, and re-size and re-bias it.",
               "Second, we move the same model into ADS and see how far apart two simulators are."]}),
    ("img/t01_env_check.png", {"zh": "1. 準備環境", "en": "1. Prepare the environment"}, {
        "zh": ["所有開源工具都在 Windows 的 WSL Ubuntu 裡執行：ngspice 45.2、OpenVAF 23.5、Xschem 3.4.4。",
               "IHP 比 GF180 多一個步驟。GF180 的電晶體用 BSIM4 模型，ngspice 內建；IHP 用的是 PSP 103，以 Verilog-A 原始碼發佈。",
               "所以要先用 OpenVAF 把它編譯成 OSDI 檔，ngspice 啟動時再載入。",
               "PDK 的 git 版本不含編譯好的檔案，要自己跑一次 openvaf-compile-va.sh。"],
        "en": ["All open-source tools run in WSL Ubuntu on Windows: ngspice 45.2, OpenVAF 23.5 and Xschem 3.4.4.",
               "IHP needs one step more than GF180. GF180 transistors use BSIM4, which is built into ngspice; IHP uses PSP 103, released as Verilog-A source code.",
               "So you first compile it into OSDI files with OpenVAF, and ngspice loads them when it starts.",
               "The git version of the PDK has no compiled files, so run openvaf-compile-va.sh once yourself."]}),
    ("img/t05_osdi_check.png", {"zh": "1. 確認模型載入", "en": "1. Check that the models loaded"}, {
        "zh": ["PDK 附的 .spiceinit 會載入六個模組：電晶體用的 psp103、三端電阻、MOS 變容器，以及兩種金屬電容。",
               "crosscheck.py 會啟動 ngspice、列出載入的元件，並搜尋錯誤訊息。結果是六個模組全部載入、零行錯誤。",
               "如果看到 unknown device，十之八九是 ngspice 沒讀到 .spiceinit。它只讀目前資料夾和家目錄裡的那一份。"],
        "en": ["The .spiceinit file shipped with the PDK loads six modules: psp103 for the transistors, a three-terminal resistor, the MOS varactor and two metal capacitors.",
               "crosscheck.py starts ngspice, lists the loaded devices and searches for error messages. Result: all six modules loaded, zero error lines.",
               "If you see unknown device, nine times out of ten ngspice did not read .spiceinit. It only reads the one in the current folder and the one in your home folder."]}),
    (("table", T_PROC), {"zh": "2. SG13G2 是什麼製程", "en": "2. What SG13G2 is"}, {
        "zh": ["IHP SG13G2 是 130 奈米的矽鍺 BiCMOS 製程。除了一般的 CMOS，還有很快的矽鍺 HBT，主要用在毫米波和高速通訊。",
               "核心電晶體 sg13_lv_nmos 額定 1.2 伏、最大 1.5 伏，最小通道長度 0.13 微米；3.3 伏的是 sg13_hv_nmos。",
               "最容易寫錯的是 finger 數：IHP 用 ng，寫 nf 會被忽略。GF180 的 nf 等於 10，在 IHP 要寫成 ng 等於 10。"],
        "en": ["IHP SG13G2 is a 130 nanometer silicon-germanium BiCMOS process. Besides ordinary CMOS it has fast SiGe HBTs, used mainly for millimeter-wave and high-speed links.",
               "Its core transistor, sg13_lv_nmos, is rated 1.2 volts, 1.5 volts maximum, with a minimum length of 0.13 micrometers. The 3.3 volt device is sg13_hv_nmos.",
               "The easiest mistake is the finger count: IHP calls it ng, and nf is silently ignored. So GF180's nf equals 10 becomes ng equals 10 on IHP."]}),
    ("img/t02_catalog_find.png", {"zh": "3. 快速找元件", "en": "3. Find a device quickly"}, {
        "zh": ["pdk_catalog.py 掃描 PDK 的 Xschem 符號庫，整理出 47 個符號：MOS 8 個、HBT 6 個、被動元件 14 個、ESD 6 個，其餘是二極體、MOS 電容和 pad 等。",
               "用 find 加關鍵字就能篩選，例如 nmos 1.2v；用 show 看單一元件的接腳、參數和模型。",
               "注意 inductor 只有電磁模型、沒有 ngspice 模型。之後的 LNA 章節會像 GF180 課程一樣，自己建電感的等效電路。"],
        "en": ["pdk_catalog.py scans the PDK's Xschem symbol library and finds 47 symbols: 8 MOS, 6 HBT, 14 passives, 6 ESD, and the rest diodes, MOS capacitors, a pad and helpers.",
               "Use find with keywords to filter, for example nmos 1.2v, and show to see one device's pins, parameters and model.",
               "Note that the inductor has only an electromagnetic model and no ngspice model. In the LNA chapter we will build its equivalent circuit ourselves, as in the GF180 course."]}),
    ("img/x01_pdk_tests_index.png", {"zh": "3. PDK 內建的測試電路", "en": "3. The PDK's built-in test circuits"}, {
        "zh": ["PDK 在 sg13g2_tests 資料夾裡附了一整套測試電路，每種元件一個。",
               "學一個新元件最快的方法，就是先打開它的測試電路，看別人怎麼接。"],
        "en": ["The PDK ships a full set of test circuits in the sg13g2_tests folder, one for each kind of device.",
               "The fastest way to learn a new device is to open its test circuit first and see how it is wired."]}),
    ("img/x02_pdk_test_lv_nmos.png", {"zh": "3. lv nmos 的直流測試電路", "en": "3. DC test circuit of the lv nmos"}, {
        "zh": ["這是 lv nmos 的直流測試電路。本章把 dc_lv_nmos 和 dc_hv_nmos 原封不動地跑一次，當作我們自己工具的對照組。"],
        "en": ["This is the DC test circuit of the lv nmos. In this chapter we run dc_lv_nmos and dc_hv_nmos unchanged, as a reference for our own tools."]}),
    ("img/t03_mos_quick_op.png", {"zh": "4. 快速查電晶體參數", "en": "4. Look up transistor parameters"}, {
        "zh": ["mos_quick.py 一行指令就能查工作點。這裡是寬 10 微米、長 0.13 微米、兩個 finger，閘極和汲極都是 0.6 伏。",
               "汲極電流 257 微安，轉導 2.49 毫西門子，gm 除以 Id 是 9.66。",
               "閘極總電容 14.2 飛法拉，fT 是 31.3 G 赫茲。"],
        "en": ["mos_quick.py looks up an operating point in one line. Here: 10 micrometers wide, 0.13 long, two fingers, and 0.6 volts on both gate and drain.",
               "Drain current 257 microamps, gm 2.49 millisiemens, and gm over Id 9.66.",
               "Total gate capacitance 14.2 femtofarads, and fT 31.3 gigahertz."]}),
    ("img/t03_mos_quick_op.png", {"zh": "4. 兩個 Vth、PSP 的變數名稱", "en": "4. Two Vth values; PSP variable names"}, {
        "zh": ["Vth 有兩個值：定電流法是 374 毫伏，模型輸出是 434 毫伏。Vth 沒有唯一的定義，比較時一定要說清楚用哪一種。",
               "PSP 的變數名稱和 BSIM4 不同，要寫成 @n.xm1.nsg13_lv_nmos。",
               "閘極總電容要用 cgg 加上兩個重疊電容，只取 cgg 會偏小。這些 mos_quick 都處理好了。"],
        "en": ["There are two Vth values: 374 millivolts by the constant-current method, and 434 from the model. Vth has no single definition, so always say which one you use.",
               "PSP variable names also differ from BSIM4: write @n.xm1.nsg13_lv_nmos.",
               "Total gate capacitance is cgg plus the two overlap terms; cgg alone is too small. mos_quick handles all of this."]}),
    ("img/mos_sweep_sg13_lv_nmos.png", {"zh": "4. 掃描偏壓", "en": "4. Sweep the bias"}, {
        "zh": ["加上 sweep 參數，就會掃描閘極電壓，畫出電流、gm 除以 Id 和 fT 三張圖。",
               "這顆 10 乘 0.13 微米的電晶體，gm 除以 Id 最高大約 27.9，出現在弱反轉。",
               "fT 最高大約 77 G 赫茲，在閘極 1.13 伏、電流 3.48 毫安的時候。GF180 的 nfet_03v3 大約只有 21 G 赫茲。"],
        "en": ["Add the sweep option and it sweeps the gate voltage, plotting current, gm over Id and fT.",
               "For this 10 by 0.13 micrometer transistor, gm over Id peaks at about 27.9, in weak inversion.",
               "fT peaks at about 77 gigahertz, at 1.13 volts on the gate and 3.48 milliamps. GF180's nfet_03v3 reaches only about 21 gigahertz."]}),
    ("img/t06_transplant.png", {"zh": "5. 電晶體移植：問題", "en": "5. Transistor transplant: the question"}, {
        "zh": ["GF180 RX-5G LNA 的輸入電晶體是 nfet_03v3：寬 100 微米、長 0.28 微米、10 個 finger、兩個並聯，偏壓 0.9 伏。",
               "同樣的電路架構搬到 IHP，電晶體該怎麼選、怎麼調？這不是比哪個製程比較好，而是看清楚哪些參數會變。",
               "我們比四個案例：0 是 GF180 基準，1 是 IHP 的 hv 元件。",
               "2a 用 lv 元件，讓 gm 和電流都相同；2b 也是 lv，但把 gm 除以 Id 提高到 13，走省電偏壓。"],
        "en": ["The input transistor of the GF180 RX-5G LNA is an nfet_03v3: 100 micrometers wide, 0.28 long, 10 fingers, two in parallel, biased at 0.9 volts.",
               "Moving the same circuit to IHP, how should we pick and tune the transistor? This is not about which process is better, but about seeing which parameters change.",
               "We compare four cases: 0 is the GF180 baseline, and 1 is the IHP hv device.",
               "2a uses the lv device with the same gm and current; 2b is lv too, but at gm over Id of 13, a low-power bias."]}),
    (("table", T_TRANS), {"zh": "5. 移植結果", "en": "5. Transplant results"}, {
        "zh": ["hv 元件不適合射頻：通道長度變成 0.45 微米、閘極電容變大，fT 只有 10.9 G 赫茲，比 GF180 還低。",
               "lv 元件用小很多的電晶體就能達到相同的 gm：總寬度從 200 微米降到 43.5 微米，閘極電容只有 61 飛法拉，fT 達到 66 G 赫茲。",
               "代價是本質增益掉到 15.8，電壓餘裕只剩 0.62 伏。",
               "2b 在相同的 22.7 毫西門子下只要 1.74 毫安，省下 56% 的電流。",
               "電晶體變大、fT 降到 19.7 G 赫茲，但仍高於 GF180。對 3.5 G 赫茲的 LNA，這通常是比較好的起點。"],
        "en": ["The hv device is not an RF choice: with L at 0.45 micrometers the gate capacitance grows, and fT is only 10.9 gigahertz, lower than GF180.",
               "The lv device reaches the same gm with a much smaller transistor: total width drops from 200 to 43.5 micrometers, gate capacitance is only 61 femtofarads, and fT reaches 66 gigahertz.",
               "The price: intrinsic gain falls to 15.8, and headroom to 0.62 volts.",
               "Case 2b reaches the same 22.7 millisiemens with only 1.74 milliamps, saving 56 percent of the current.",
               "The transistor grows and fT falls to 19.7 gigahertz, still above GF180. For a 3.5 gigahertz LNA this is usually the better starting point."]}),
    ("img/transplant_ft.png", {"zh": "5. 讀圖與下一步", "en": "5. Reading the plot, and what comes next"}, {
        "zh": ["這張是 fT 對電流密度。曲線用 gm 除以 2 pi 乘 Cgg，標記點用 AC 模擬的電流增益等於 1。兩種定義不同，所以標記通常略高於曲線。",
               "LNA 的輸入阻抗主要由 Cgs 決定。閘極電容從 262 變成 61 或 204 飛法拉，輸入匹配必須重做。",
               "另外 lv 元件最大 1.5 伏，電感負載的汲極會擺到 VDD 以上，疊接上管的電壓要小心，這是之後 LNA 章節的主要風險。"],
        "en": ["This is fT against current density. The curves use gm over 2 pi Cgg; the markers use the AC current gain equal to one. The definitions differ, so markers usually sit a bit above the curves.",
               "An LNA's input impedance is set mainly by Cgs. Gate capacitance goes from 262 to 61 or 204 femtofarads, so the input match must be redone.",
               "And the lv device tops out at 1.5 volts. With an inductor load the drain swings above VDD, so watch the cascode device's voltage. That is the main risk of the later LNA chapter."]}),
    ("img/x03_tb_complete.png", {"zh": "6. 用 Xschem 畫測試電路", "en": "6. Draw the testbench in Xschem"}, {
        "zh": ["接下來用 Xschem 畫測試電路。先 cd 到 xschem 資料夾再啟動，這裡的 xschemrc 會載入 PDK 的設定，符號庫 sg13g2_pr 就會出現在插入對話框。",
               "電路和 GF180 課程一樣：一顆 sg13_lv_nmos，寬 10 微米、長 0.13 微米、兩個 finger，閘極和汲極各接一個 0.6 伏的電壓源。",
               "MODELS 方塊載入 cornerMOSlv.lib 的 mos_tt；NGSPICE 方塊先算工作點，再掃描汲極電壓畫出曲線族。"],
        "en": ["Next, draw the testbench in Xschem. cd into the xschem folder first; its xschemrc loads the PDK's settings, so the sg13g2_pr symbol library appears in the Insert dialog.",
               "The circuit is the same as in the GF180 course: one sg13_lv_nmos, 10 micrometers wide, 0.13 long, two fingers, with a 0.6 volt source on the gate and on the drain.",
               "The MODELS block loads mos_tt from cornerMOSlv.lib. The NGSPICE block runs an operating point, then sweeps the drain voltage for a family of curves."]}),
    ("img/t07_netlist.png", {"zh": "6. 網表", "en": "6. The netlist"}, {
        "zh": ["按 Netlist 產生網表。M1 在網表裡是 XM1 開頭的子電路呼叫，finger 參數寫成 ng 等於 2，不是 nf。"],
        "en": ["Click Netlist to generate the netlist. M1 becomes a subcircuit call starting with XM1, and the finger parameter is ng equals 2, not nf."]}),
    ("img/x04_waves.png", {"zh": "6. 模擬與交叉驗證", "en": "6. Simulate and cross-check"}, {
        "zh": ["按 Simulate 執行，再載入波形，就能看到汲極電流對汲極電壓的曲線族。",
               "用不同方法算同一個數字，是模擬和量測最好的習慣：測試電路算出 257.328 微安，和 mos_quick 完全相同。",
               "PDK 原封不動的 dc_lv_nmos，和我們的工具也只差百萬分之一左右。"],
        "en": ["Click Simulate, then load the waves to see drain current against drain voltage.",
               "Computing the same number in different ways is the best habit in simulation and measurement: the testbench gives 257.328 microamps, exactly the same as mos_quick.",
               "And the PDK's untouched dc_lv_nmos agrees with our tool to about one part in a million."]}),
    (("table", T_ROUTES), {"zh": "7. 用 ADS 交叉驗證：兩條路線", "en": "7. Cross-check with ADS: two routes"}, {
        "zh": ["前面的數字都來自 ngspice。可不可信？最直接的方法，是把同一套模型搬進商用模擬器 Keysight ADS，用一樣的偏壓再算一次。",
               "IHP 並沒有自己發明模型，用的是業界標準的 PSP 103，再加上自家萃取的參數卡和幾個小修改。所以兩個模擬器算的其實是同一組方程式。",
               "路線 A 讓 ADS 編譯 PDK 的 Verilog-A，和 ngspice 是同一份原始碼；路線 B 用 ADS 內建的 psp103，把模型卡參數搬過去。",
               "搬模型時要注意：有些參數是 w、l、ng 的運算式，要翻成 ADS 語法，不能先算成數字；溫度和 gmin 兩邊也要一樣。"],
        "en": ["All numbers so far come from ngspice. Can we trust them? The most direct test is to move the same model into the commercial simulator Keysight ADS and compute again at the same bias.",
               "IHP did not invent its own model. It uses the industry-standard PSP 103, plus its own extracted parameter card and a few small changes. So both simulators solve the same equations.",
               "Route A has ADS compile the PDK's Verilog-A, the same source as ngspice. Route B uses ADS's built-in psp103 with the model-card parameters copied over.",
               "Watch out when porting: some parameters are expressions of w, l and ng and must be translated into ADS syntax, not pre-computed. Temperature and gmin must match too."]}),
    ("ads/img/ads_vs_ngspice_idvg.png", {"zh": "7. 結果：差在小數點後第 15 位", "en": "7. Result: they differ in the 15th digit"}, {
        "zh": ["結果非常一致。同一顆電晶體，兩條路線的電流和轉導相對誤差都在 10 的負 15 次方左右，fT 的誤差在 10 的負 9 次方。"],
        "en": ["The agreement is excellent. For the same transistor, both routes match current and gm to a relative error around ten to the minus fifteen, and fT to ten to the minus nine."]}),
    ("ads/img/ads_vs_ngspice_err.png", {"zh": "7. 結果：誤差", "en": "7. Result: the errors"}, {
        "zh": ["電流電壓掃描的最大誤差是 10 的負 10 次方；0.1 到 100 G 赫茲的 S 參數，最大只差 10 的負 8 次方 dB。",
               "小數點後第 15 位才不同，代表兩個模擬器解的是同一組方程式，差異只是浮點數的捨入。前提是模型和環境真的一樣。"],
        "en": ["The largest error over the I-V sweeps is ten to the minus ten, and S-parameters from 0.1 to 100 gigahertz differ by at most ten to the minus eight dB.",
               "Differing only in the fifteenth digit means both simulators solve the same equations; what is left is floating-point rounding. Provided the model and environment really are the same."]}),
    (("table", T_PIT), {"zh": "7. 踩到的坑", "en": "7. Pitfalls we hit"}, {
        "zh": ["過程中也踩到幾個坑。最嚴重的是在 ADS 內建模型寫 version 等於 103.11：它會切到舊版程式碼，電流差 12.9%。正解是不要寫 version。",
               "另一個是 pmos：ADS 不認 type 等於負 1，會默默把它當成 nmos，要改用 Gender 等於負 1。這些都寫進了可重用的抽取指南。"],
        "en": ["We also hit some pitfalls. The worst: writing version equals 103.11 on ADS's built-in model switches to older code, and the current moves by 12.9 percent. The fix is to leave version out.",
               "Another is pmos: ADS ignores type equals minus one and silently treats the device as an nmos. Use Gender equals minus one. All of this is in the reusable extraction guide."]}),
    (("table", T_SOA), {"zh": "7. 安全工作區參數", "en": "7. Safe-operating-area parameters"}, {
        "zh": ["路線 B 唯一少掉的是 7 個安全工作區參數。它們是 IHP 加在 PSP 上的擴充：電壓超過上限時印出警告，不改變任何電流。",
               "我們把汲極加到 1.8 伏實測：打開 swsoa 後，ngspice 和路線 A 都會警告，路線 B 不會；三邊的電流都是 380.6 微安。",
               "所以小訊號驗證用路線 B 就夠了；做大訊號設計時，用路線 A，或在 ngspice 打開 SWSOA，讓模擬器幫你抓過壓。"],
        "en": ["The only thing route B lacks is seven safe-operating-area parameters. They are an IHP extension to PSP: they print a warning when a voltage passes its limit, and change no current.",
               "We tested with 1.8 volts on the drain. With swsoa on, ngspice and route A both warn and route B does not. All three give 380.6 microamps.",
               "So route B is fine for small-signal checks. For large-signal design, use route A or turn on SWSOA in ngspice, so the simulator catches over-voltage for you."]}),
    (None, {"zh": "總結", "en": "Summary"}, {
        "zh": ["總結一下：IHP 的電晶體要先編譯 PSP 模型；finger 參數是 ng；lv 元件額定 1.2 伏、最大 1.5 伏。",
               "同樣的 gm，IHP 的 lv 元件小得多、快得多，但電壓餘裕和本質增益都變小，輸入匹配要重做。",
               "同一個模型在 ngspice 和 ADS 算出來一致到小數點後第 15 位，所以開源工具的結果是可信的。",
               "更多細節和練習題，請看教材。謝謝收看。"],
        "en": ["To sum up: IHP transistors need the PSP model compiled first; the finger parameter is ng; and the lv device is rated 1.2 volts, 1.5 volts maximum.",
               "For the same gm, the IHP lv device is much smaller and faster, but headroom and intrinsic gain shrink, and the input match must be redone.",
               "The same model gives the same answer in ngspice and ADS to the fifteenth digit, so the open-source results can be trusted.",
               "See the guide for details and exercises. Thanks for watching."]}),
]

# display text -> what the voice says (applied in order; longest / most specific first)
SPOKEN = {
    "zh": [
        (r"@n\.xm1\.nsg13_lv_nmos", "at n 點 x m 一 點 n S G 13 L V N MOS"),
        (r"sg13_lv_nmos", "S G 13 L V N MOS"), (r"sg13_hv_nmos", "S G 13 H V N MOS"), (r"sg13g2_tests", "S G 13 G 2 tests"),
        (r"sg13g2_pr", "S G 13 G 2 P R"), (r"dc_lv_nmos", "D C L V N MOS"), (r"dc_hv_nmos", "D C H V N MOS"),
        (r"nfet_03v3", "N fet 零三 V 三"), (r"openvaf-compile-va\.sh", "openvaf compile V A 點 sh"),
        (r"pdk_catalog\.py", "PDK catalog 點 py"), (r"mos_quick\.py", "MOS quick 點 py"), (r"mos_quick", "MOS quick"),
        (r"crosscheck\.py", "cross check 點 py"), (r"cornerMOSlv\.lib", "corner MOS L V 點 lib"), (r"mos_tt", "MOS T T"),
        (r"psp103", "P S P 103"), (r"PSP 103", "P S P 103"), (r"\.spiceinit", "點 spice init"), (r"xschemrc", "X schem R C"),
        (r"Xschem", "X schem"), (r"xschem", "X schem"), (r"ngspice", "N G spice"), (r"OpenVAF", "Open V A F"),
        (r"Verilog-A", "Verilog A"), (r"\bOSDI\b", "O S D I"), (r"\bBSIM4\b", "B SIM 4"), (r"\bWSL\b", "W S L"),
        (r"\bPDK\b", "P D K"), (r"\bADS\b", "A D S"), (r"\bHBT\b", "H B T"), (r"\bESD\b", "E S D"), (r"\bLNA\b", "L N A"),
        (r"RX-5G", "R X 5 G"), (r"\bSG13G2\b", "S G 13 G 2"), (r"\bIHP\b", "I H P"), (r"GF180", "G F 180"),
        (r"\bBiCMOS\b", "Bi CMOS"), (r"\bCMOS\b", "C MOS"), (r"\bMOS\b", "MOS"), (r"\bnmos\b", "N MOS"), (r"\bpmos\b", "P MOS"),
        (r"\bVth\b", "V T H"), (r"\bVDD\b", "V D D"), (r"\bCgg\b", "C G G"), (r"\bCgs\b", "C G S"), (r"\bcgg\b", "C G G"),
        (r"\bgm\b", "G M"), (r"\bId\b", "I D"), (r"\bfT\b", "F T"), (r"\bAC\b", "A C"), (r"\bdB\b", "D B"),
        (r"\bng\b", "N G"), (r"\bnf\b", "N F"), (r"\bcd\b", "C D"), (r"\bXM1\b", "X M 1"), (r"\bM1\b", "M 1"),
        (r"\bMODELS\b", "models"), (r"\bNGSPICE\b", "N G spice"), (r"\bgmin\b", "G min"), (r"\bswsoa\b", "S W SOA"),
        (r"\bSWSOA\b", "S W SOA"), (r"\bGender\b", "Gender"), (r"\bversion\b", "version"), (r"\bpi\b", "派"),
        (r"\bw、l、ng\b", "W、L、N G"), (r"\bpad\b", "pad"), (r"nmos 1\.2v", "N MOS 1.2 V"),
    ],
    "en": [
        (r"@n\.xm1\.nsg13_lv_nmos", "at n dot x m 1 dot n s g 13 l v n mos"),
        (r"sg13_lv_nmos", "S G 13 L V N-MOS"), (r"sg13_hv_nmos", "S G 13 H V N-MOS"), (r"sg13g2_tests", "S G 13 G 2 tests"),
        (r"sg13g2_pr", "S G 13 G 2 P R"), (r"dc_lv_nmos", "D C L V N-MOS"), (r"dc_hv_nmos", "D C H V N-MOS"),
        (r"nfet_03v3", "N-FET zero three V three"), (r"openvaf-compile-va\.sh", "openvaf compile V A dot S H"),
        (r"pdk_catalog\.py", "P D K catalog dot P Y"), (r"mos_quick\.py", "MOS quick dot P Y"), (r"mos_quick", "MOS quick"),
        (r"crosscheck\.py", "cross-check dot P Y"), (r"cornerMOSlv\.lib", "corner MOS L V dot lib"), (r"mos_tt", "MOS T T"),
        (r"psp103\.va", "P S P 103 dot V A"), (r"psp103", "P S P 103"), (r"PSP 103", "P S P 103"), (r"\bPSP\b", "P S P"),
        (r"\.spiceinit", "dot spice init"), (r"xschemrc", "X schem R C"), (r"Xschem", "X schem"), (r"xschem", "X schem"),
        (r"ngspice", "N G spice"), (r"OpenVAF", "Open V A F"), (r"\bOSDI\b", "O S D I"), (r"\bBSIM4\b", "B SIM 4"),
        (r"\bnmos\b", "N-MOS"), (r"\bpmos\b", "P-MOS"), (r"\bVth\b", "V T H"), (r"\bCgg\b", "C G G"), (r"\bCgs\b", "C G S"),
        (r"\bcgg\b", "C G G"), (r"\bgm\b", "G M"), (r"\bId\b", "I D"), (r"\bfT\b", "F T"), (r"\bng\b", "N G"), (r"\bnf\b", "N F"),
        (r"\bcd\b", "C D"), (r"\bXM1\b", "X M 1"), (r"\bgmin\b", "G min"), (r"\bswsoa\b", "S W SOA"), (r"\bSWSOA\b", "S W SOA"),
        (r"\bdB\b", "D B"), (r"RX-5G", "R X 5 G"), (r"\bSG13G2\b", "S G 13 G 2"), (r"\bpi\b", "pi"),
        (r"nmos 1\.2v", "N-MOS 1.2 V"), (r"\bI-V\b", "I V"), (r"\bMODELS\b", "models"), (r"\bNGSPICE\b", "N G spice"),
    ],
}
