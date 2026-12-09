"""Bilingual video script for chapter 2 (Chinese and English).

Same format as chapters/01-pdk-xschem/tools/video_script.py: each scene = one picture + a title + narration
sentences (one sentence = one burned-in subtitle + one TTS clip). Scenes are one-to-one across languages. Every number is taken from GUIDE_Layout_DRC_IHP.md (data/ch2_results.json).

Rendered by tools/make_video.py (repo root):  python3 tools/make_video.py --chapter 02 --lang zh|en
"""

META = {
    "slug": "ch02_IHP_Layout_DRC_LVS",
    "tag": {"zh": "IHP SG13G2 PDK 實作練習 · ch2", "en": "IHP SG13G2 PDK Practice · ch2"},
    "card_sub": "IHP SG13G2 · KLayout pcell · run_drc.py · run_lvs.py",
    "yt_title": {
        "zh": "[IHP SG13G2 實作練習] ch2：佈局、DRC 與 LVS（16 種元件全部驗過）",
        "en": "[IHP SG13G2 Practice] ch2: layout, DRC and LVS (all 16 device types verified)",
    },
    "thumb": {
        "zh": ("ch2　IHP SG13G2", "佈局 · DRC · LVS", "16 種元件　DRC 0　LVS 相符"),
        "en": ("ch2  IHP SG13G2", "Layout · DRC · LVS", "16 device types, DRC 0, LVS match"),
    },
    "summary": {
        "zh": "IHP SG13G2 開源 PDK 第二章：用 Python 呼叫 PDK 的 KLayout pcell 產生佈局，跑 PDK 自帶的 run_drc.py 與 "
              "run_lvs.py。RX-5G 接收器會用到的 16 種元件各放一顆（全元件 LVS 動物園），再做一個 LNA 輸入級＋焊墊小區塊，"
              "DRC 0 個違規、LVS 相符；最後決定 RF 路徑用 rfcmim、旁路用 cmim。",
        "en": "Chapter 2 of the IHP SG13G2 open PDK course: layout from the PDK's KLayout pcells in Python, checked with the "
              "PDK's run_drc.py and run_lvs.py. One of each of the 16 device types the RX-5G receiver needs, plus a small "
              "LNA input stage with its pad: zero DRC violations and an LVS match. RF path uses rfcmim, bypass uses cmim.",
    },
    "tags": {
        "zh": "IHP, SG13G2, 開源 PDK, KLayout, DRC, LVS, pcell, 佈局, RFIC, LNA, 電感, MIM, 類比 IC, 教學",
        "en": "IHP, SG13G2, open source PDK, KLayout, DRC, LVS, pcell, layout, RFIC, LNA, inductor, MIM, analog IC, tutorial",
    },
    "hashtags": {"zh": "#IHP #SG13G2 #開源EDA #KLayout #RFIC #AI輔助設計",
                 "en": "#IHP #SG13G2 #OpenSourceEDA #KLayout #RFIC #AIassisted"},
    "pdf": {"zh": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.pdf",
            "en": "chapters/02-layout-drc-lvs/GUIDE_Layout_DRC_IHP.en.pdf"},
    "dir": "chapters/02-layout-drc-lvs",
    "preview_scenes": [3, 7, 10],
}

# YouTube chapter names, keyed by the number that starts a scene title ("0" = intro, "9" = summary)
SECTION_NAME = {
    "zh": {"0": "開場", "1": "整體流程", "2": "用 Python 呼叫 pcell", "3": "全元件 LVS 動物園", "4": "參考網表",
           "5": "LNA 輸入級＋焊墊", "6": "DRC", "7": "LVS", "8": "cmim 還是 rfcmim", "9": "總結"},
    "en": {"0": "Intro", "1": "Flow", "2": "Pcells from Python", "3": "Device zoo", "4": "Reference netlist",
           "5": "LNA input + pad", "6": "DRC", "7": "LVS", "8": "cmim or rfcmim", "9": "Summary"},
}

T_DIFF = {"zh": [["項目", "GF180 第二章", "IHP 第二章"],
                 ["產生電晶體", "gLayout", "PDK 的 KLayout pcell"],
                 ["DRC", "KLayout（GF180 deck）", "PDK 的 run_drc.py"],
                 ["LVS", "Magic＋Netgen", "PDK 的 run_lvs.py"],
                 ["參考網表", "Xschem", "Python（同一份元件清單）"],
                 ["元件", "電晶體＋MIM", "接收器會用的 16 種"]],
          "en": [["Item", "GF180 chapter 2", "IHP chapter 2"],
                 ["Transistors", "gLayout", "PDK KLayout pcells"],
                 ["DRC", "KLayout (GF180 deck)", "PDK run_drc.py"],
                 ["LVS", "Magic + Netgen", "PDK run_lvs.py"],
                 ["Reference netlist", "Xschem", "Python (same device list)"],
                 ["Devices", "Transistor + MIM", "All 16 the receiver uses"]]}
T_TRAP = {"zh": [["坑", "結果", "正解"],
                 ["cmim 沒給 Calculate=\"C\"", "pcell 重算 w、l", "指定 Calculate=\"C\""],
                 ["電阻沒給 Calculate=\"R\"", "長度被改掉", "指定 Calculate=\"R\""],
                 ["MOS 用 rfnmos pcell", "LVS 當成另一類元件", "一般 pcell（rfmode=0）"]],
          "en": [["Trap", "Effect", "Fix"],
                 ["cmim without Calculate=\"C\"", "Pcell recomputes w, l", "Set Calculate=\"C\""],
                 ["Resistor without Calculate=\"R\"", "Length gets changed", "Set Calculate=\"R\""],
                 ["MOS from the rfnmos pcell", "LVS sees another device class", "Plain pcell (rfmode=0)"]]}
T_NET = {"zh": [["元件", "網表寫法"],
                ["MOS", "M D G S B sg13_lv_nmos w= l= ng="],
                ["cmim", "C PLUS MINUS cap_cmim w= l="],
                ["rfcmim", "C PLUS MINUS sub! rfcmim w= l= wfeed="],
                ["電阻", "R A B sub! rsil w= l="],
                ["inductor2", "L A B sub! inductor w= s= d= nr_r="],
                ["inductor3", "L A C B sub! inductor3 w= s= d= nr_r="],
                ["bondpad", "不輸出"]],
         "en": [["Device", "Netlist line"],
                ["MOS", "M D G S B sg13_lv_nmos w= l= ng="],
                ["cmim", "C PLUS MINUS cap_cmim w= l="],
                ["rfcmim", "C PLUS MINUS sub! rfcmim w= l= wfeed="],
                ["Resistor", "R A B sub! rsil w= l="],
                ["inductor2", "L A B sub! inductor w= s= d= nr_r="],
                ["inductor3", "L A C B sub! inductor3 w= s= d= nr_r="],
                ["bondpad", "Not written"]]}
T_KL = {"zh": [["KLayout 0.30.0 的坑", "現象", "本章的處理"],
               ["版本檢查（PDK 要 0.30.5）", "run_*.py 拒絕執行", "pdk_run.py 在記憶體裡略過"],
               ["model 名稱大小寫", "非 MOS 元件全部不符", "LVS deck 複製一份，加一行轉小寫"],
               ["一個網路兩個標籤", "Netlist::write 當掉", "每個網路只放一個標籤"]],
        "en": [["KLayout 0.30.0 trap", "Symptom", "What ch2 does"],
               ["Version guard (PDK wants 0.30.5)", "run_*.py refuse to start", "pdk_run.py skips it in memory"],
               ["Model-name case", "Every non-MOS device mismatches", "Copy of the LVS deck, one line lower-cases"],
               ["Two labels on one net", "Netlist::write crashes", "One label per net"]]}
T_MIM = {"zh": [["項目", "cmim", "rfcmim"],
                ["端點", "2", "3（多基板端）"],
                ["模型", "理想電容＋55 mΩ", "串聯 L、R＋到基板的 Cox／Csub／Rsub"],
                ["有效範圍", "—", "w、l 7–75 µm"],
                ["外框面積比（7／30 µm）", "1", "4.96× ／ 1.75×"],
                ["用途（本案）", "旁路、去耦", "RF 路徑串聯電容"]],
         "en": [["Item", "cmim", "rfcmim"],
                ["Terminals", "2", "3 (adds substrate)"],
                ["Model", "Ideal C + 55 mΩ", "Series L, R + Cox / Csub / Rsub to substrate"],
                ["Valid range", "—", "w, l 7–75 µm"],
                ["Footprint ratio (7 / 30 µm)", "1", "4.96× / 1.75×"],
                ["Use in this design", "Bypass, decoupling", "Series caps in the RF path"]]}

# (picture, {zh, en} title, {zh: [...], en: [...]})
SCENES = [
    (None, {"zh": "佈局、DRC 與 LVS", "en": "Layout, DRC and LVS"}, {
        "zh": ["歡迎來到 IHP SG13G2 PDK 實作練習第二章。",
               "這一章要把電路變成晶圓廠收的 GDS 檔，並通過兩道檢查：DRC 和 LVS。",
               "這也是 RX-5G 接收器移植的第一步：接收器會用到的每一種元件，我們先各放一顆，確認都能通過檢查。"],
        "en": ["Welcome to chapter 2 of the IHP SG13G2 PDK practice course.",
               "In this chapter we turn a circuit into the GDS file a foundry accepts, and pass two checks: DRC and LVS.",
               "It is also the first step of porting the RX-5G receiver: we place one of every device type the receiver needs, and make sure each one passes."]}),
    (("table", T_DIFF), {"zh": "1. 整體流程", "en": "1. The flow"}, {
        "zh": ["DRC 檢查圖形合不合製程規則，例如 Metal1 兩條線至少要隔 0.18 微米。",
               "LVS 從佈局認出元件、接成網表，再和你的電路圖比對。",
               "和 GF180 版最大的不同是：IHP 版全部用 KLayout，元件用 PDK 自帶的 pcell，DRC 和 LVS 也用 PDK 自帶的腳本。",
               "佈局和參考網表從同一份元件清單產生，避免手寫兩份對不起來。"],
        "en": ["DRC checks the shapes against the process rules; for example, two Metal1 lines must be at least 0.18 microns apart.",
               "LVS recognises the devices in the layout, builds a netlist, and compares it with your schematic.",
               "The big difference from the GF180 version: everything here runs in KLayout, with the PDK's own pcells and the PDK's own DRC and LVS scripts.",
               "The layout and the reference netlist come from one device list, so the two cannot drift apart."]}),
    (("table", T_TRAP), {"zh": "2. 用 Python 呼叫 pcell", "en": "2. Pcells from Python"}, {
        "zh": ["Pcell 是給參數就長出佈局的元件。我們用 Python 呼叫它，所以每一張佈局都能一行指令重產。",
               "第一次會踩的坑：MIM 電容和電阻要指定 Calculate 參數，不然 pcell 會自己重算尺寸。",
               "電晶體一律用一般的 MOS pcell，不用 rfnmos，否則 LVS 會把它當成另一類元件。"],
        "en": ["A pcell is a device that draws itself from its parameters. We call it from Python, so every layout can be regenerated with one command.",
               "The first trap: MIM capacitors and resistors need the Calculate parameter, or the pcell recomputes the size by itself.",
               "Transistors always use the plain MOS pcell, not rfnmos; otherwise LVS treats them as a different device class."]}),
    ("img/l01_zoo.png", {"zh": "3. 全元件 LVS 動物園", "en": "3. The device zoo"}, {
        "zh": ["這是全元件動物園：接收器會用到的 16 種元件各一顆，外面圍一圈 seal ring。",
               "有四種電晶體、兩種 MIM、三種電阻、變容、兩種電感、ESD 二極體、電源箝位和焊墊。",
               "結果：DRC 零個違規，LVS 相符，15 顆元件、39 個網路，2.1 秒跑完。沒有任何一種元件被剔除。"],
        "en": ["This is the device zoo: one of each of the 16 device types the receiver uses, surrounded by a seal ring.",
               "Four transistors, two MIM capacitors, three resistors, a varactor, two inductors, ESD diodes, a supply clamp and a bond pad.",
               "The result: zero DRC violations, and LVS matches: 15 devices and 39 nets in 2.1 seconds. No device type had to be dropped."]}),
    ("img/l04_inductor2.png", {"zh": "3. 全元件 LVS 動物園", "en": "3. The device zoo"}, {
        "zh": ["電感在 LVS 裡比的是幾何尺寸，不是電感值：線寬、間距、內徑和圈數。",
               "線寬、間距和內徑容許 5% 誤差。",
               "焊墊比較特別：LVS 不認它，模型也是空的，所以參考網表要把它拿掉，焊墊電容在第三章自己算。"],
        "en": ["For inductors, LVS compares geometry, not inductance: line width, spacing, inner diameter and number of turns.",
               "Width, spacing and diameter may differ by up to 5 percent.",
               "The bond pad is special: LVS does not extract it and its model is empty, so the reference netlist leaves it out, and we calculate the pad capacitance ourselves in chapter 3."]}),
    (("table", T_NET), {"zh": "4. 參考網表輸出器", "en": "4. The reference netlist writer"}, {
        "zh": ["參考網表由 lvs_netlist.py 產生，規則只有這幾條。",
               "電阻是三端元件，第三端接基板；中心抽頭電感的抽頭是第二端；焊墊不輸出。",
               "注意這是 LVS 用的網表。第三章模擬時，電感會換成 π 模型，所以接收器會有兩套網表，從同一份清單產生。"],
        "en": ["The reference netlist is written by lvs_netlist.py, and these are all of its rules.",
               "Resistors have three terminals, the third one is the substrate; the centre tap of the three-terminal inductor is terminal two; the bond pad is not written.",
               "Note that this netlist is for LVS only. For simulation in chapter 3 the inductors become pi models, so the receiver will have two netlists, both made from the same list."]}),
    ("img/l02_lna_in.png", {"zh": "5. LNA 輸入級＋焊墊", "en": "5. LNA input stage + pad"}, {
        "zh": ["第一個小區塊是 LNA 最前面那一段：焊墊、兩顆 ESD 二極體、隔直流電容、共源極電晶體和源極電感。",
               "尺寸現在不重要，第三章會重新設計。這裡要驗證的是這幾種元件接在一起時，檢查都能過。",
               "結果：DRC 零，LVS 相符，5 顆元件、6 個網路。"],
        "en": ["The first small block is the very front of the LNA: the pad, two ESD diodes, a DC-blocking capacitor, a common-source transistor and a source inductor.",
               "The sizes don't matter yet; chapter 3 designs them. What we check here is that these devices still pass when they are wired together.",
               "The result: DRC zero, LVS matches, with 5 devices and 6 nets."]}),
    ("img/t01_drc_clean.png", {"zh": "6. DRC", "en": "6. DRC"}, {
        "zh": ["DRC 用 PDK 的 run_drc.py，加上 no density 選項，跳過密度與填充規則。",
               "密度規則要求每層金屬在整顆晶片上佔一定比例，一百微米的小區塊不可能達到，要等第五章全晶片加填充再檢查。",
               "其餘的 maximal 規則全部檢查，兩份佈局各約 15 秒，違規都是零。"],
        "en": ["DRC uses the PDK's run_drc.py with the no-density option, which skips the density and fill rules.",
               "Density rules need each metal layer to cover a minimum share of the whole chip. A 100-micron block can never meet them; we check density on the full chip with fill in chapter 5.",
               "All the other maximal rules are checked. Each layout takes about 15 seconds, and both have zero violations."]}),
    ("img/l05_drc_bad.png", {"zh": "6. DRC", "en": "6. DRC"}, {
        "zh": ["再故意畫錯一次：加兩條間距只有 0.1 微米的 Metal1 線。",
               "DRC 剛好抓到一條違規，規則 M1.b，Metal1 最小間距 0.18 微米。",
               "在 KLayout 的 Marker Browser 點這條規則，就會跳到違規的位置。"],
        "en": ["Now we make one mistake on purpose: two Metal1 lines only 0.1 microns apart.",
               "DRC finds exactly one violation, rule M1.b, the 0.18-micron minimum Metal1 spacing.",
               "Click the rule in KLayout's Marker Browser, and the view jumps to the violation."]}),
    ("img/t02_lvs_match.png", {"zh": "7. LVS", "en": "7. LVS"}, {
        "zh": ["LVS 用 PDK 的 run_lvs.py，頂層的文字標籤當作接腳。",
               "報告列出每種元件在佈局和網表各幾顆，兩邊一樣，而且沒有對不上的網路，就是相符。"],
        "en": ["LVS uses the PDK's run_lvs.py, with the top-level text labels treated as pins.",
               "The report lists how many of each device are in the layout and in the netlist. When both sides agree and no net is left unmatched, LVS matches."]}),
    (("table", T_KL), {"zh": "7. LVS", "en": "7. LVS"}, {
        "zh": ["我們的 KLayout 是 0.30.0，PDK 要求 0.30.5 以上，差這幾版踩到三個坑。",
               "最麻煩的是 model 名稱大小寫：舊版讀網表時轉成大寫，萃取器用小寫，結果電晶體以外的元件全部不符。",
               "本章複製一份 LVS deck，加一行轉小寫解決。用 0.30.5 以上的版本應該不需要，但本章沒有驗證過。"],
        "en": ["Our KLayout is version 0.30.0, but the PDK asks for 0.30.5 or later, and the gap caused three traps.",
               "The worst is the case of model names: the old netlist reader turns them to upper case, the extractor uses lower case, so every device except the transistors mismatches.",
               "We fix it with a copy of the LVS deck plus one line that lower-cases the names. With 0.30.5 or later this should not be needed, but we have not verified that."]}),
    (("table", T_MIM), {"zh": "8. cmim 還是 rfcmim", "en": "8. cmim or rfcmim"}, {
        "zh": ["最後一個決定：RF 路徑的電容用哪一種 MIM。",
               "rfcmim 的模型多了對基板的寄生電容和損耗，在 3.5 GHz 會影響匹配和增益；cmim 只是理想電容。",
               "rfcmim 的外框比較大，但 30 微米時只多 75%。",
               "所以 RF 路徑的串聯電容用 rfcmim，電源旁路用 cmim。"],
        "en": ["One last decision: which MIM capacitor to use in the RF path.",
               "The rfcmim model includes the parasitic capacitance and loss to the substrate, which change matching and gain at 3.5 gigahertz; cmim is just an ideal capacitor.",
               "rfcmim has a bigger footprint, but at 30 microns it is only 75 percent larger.",
               "So the series capacitors in the RF path use rfcmim, and supply bypass uses cmim."]}),
    (None, {"zh": "9. 總結", "en": "9. Summary"}, {
        "zh": ["這一章用 PDK 的 pcell 和 KLayout 腳本，把接收器會用到的 16 種元件全部驗過 DRC 和 LVS。",
               "密度、填充和天線規則留到第五章全晶片再做。",
               "下一章設計低雜訊放大器：先算焊墊和 ESD 的輸入負載，再做電感退化疊接 LNA。",
               "教材、PDF 和所有腳本都在網站上，謝謝收看。"],
        "en": ["In this chapter, with the PDK's pcells and KLayout scripts, all 16 device types of the receiver passed DRC and LVS.",
               "Density, fill and antenna rules wait for the full chip in chapter 5.",
               "Next chapter: the low-noise amplifier. First we calculate the input load of the pad and the ESD diodes, then we design an inductively degenerated cascode LNA.",
               "The guide, the PDF and all the scripts are on the website. Thanks for watching."]}),
]

# Pronunciation fixes for TTS only (subtitles keep the original text)
SPOKEN = {
    "en": [
        (r"lvs_netlist\.py", "L V S netlist dot P Y"), (r"run_drc\.py", "run D R C dot P Y"), (r"run_lvs\.py", "run L V S dot P Y"),
        (r"\bSG13G2\b", "S G 13 G 2"), (r"RX-5G", "R X 5 G"), (r"GF180", "G F 180"), (r"\bGDS\b", "G D S"),
        (r"\brfnmos\b", "R F N-MOS"), (r"\brfcmim\b", "R F C MIM"), (r"\bcmim\b", "C MIM"), (r"\bM1\.b\b", "M 1 dot B"),
        (r"\bpcells\b", "P cells"), (r"\bpcell\b", "P cell"), (r"\bPcell\b", "P cell"),
    ],
}
