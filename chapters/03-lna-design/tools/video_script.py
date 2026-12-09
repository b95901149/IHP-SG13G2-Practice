"""Video script for chapter 3 (LNA): Chinese and English.

Same format as chapters/02-layout-drc-lvs/tools/video_script.py: each scene = one picture + a title + narration
sentences (one sentence = one burned-in subtitle + one TTS clip). Every number is taken from
GUIDE_LNA_Design_IHP.md (data/ch3_results.json, data/hbt_compare.json).

Rendered by tools/make_video.py (repo root):
    python3 tools/make_video.py --chapter 03 --lang zh
    python3 tools/make_video.py --chapter 03 --lang en
"""

META = {
    "slug": "ch03_IHP_LNA_Design",
    "tag": {"zh": "IHP SG13G2 PDK 實作練習 · ch3", "en": "IHP SG13G2 PDK Practice · ch3"},
    "card_sub": "IHP SG13G2 · sg13_lv_nmos 1.2 V · ngspice + OSDI · 15 corners",
    "yt_title": {
        "zh": "[IHP SG13G2 實作練習] ch3：3.5 GHz LNA 設計（1.2 V 疊接、NF 2.0 dB、15 角落全過）",
        "en": "[IHP SG13G2 Practice] ch3: a 3.5 GHz LNA (1.2 V cascode, 2.0 dB NF, all 15 corners pass)",
    },
    "thumb": {
        "zh": ("ch3　IHP SG13G2", "3.5 GHz LNA", "S21 17.5 dB　NF 2.0 dB　15/15 角落"),
        "en": ("ch3  IHP SG13G2", "3.5 GHz LNA", "S21 17.5 dB, NF 2.0 dB, 15/15 corners"),
    },
    "summary": {
        "zh": "IHP SG13G2 開源 PDK 第三章：用 ngspice 設計 5G n78 的電感源極退化疊接 LNA。1.2 V 的 sg13_lv_nmos、"
              "焊墊與 ESD 當固定輸入負載、用 pcell 公式自建電感模型、數值最佳化，S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB，"
              "15 個製程角落全部通過。也發現 PSP103 在 OSDI 0.3 下雜訊為 0，並附 SiGe HBT 對照表。",
        "en": "Chapter 3 of the IHP SG13G2 open PDK course: an inductively degenerated cascode LNA for 5G n78 in ngspice. "
              "1.2 V sg13_lv_nmos, pad and ESD as a fixed input load, inductor models from the pcell formulas, numerical "
              "optimisation: S11 −13.5 dB, S21 17.5 dB, NF 2.00 dB, all 15 process corners pass. Also: PSP103 has zero "
              "noise under OSDI 0.3, and a SiGe HBT comparison table.",
    },
    "tags": {
        "zh": "IHP, SG13G2, 開源 PDK, LNA, 低雜訊放大器, ngspice, PSP103, OSDI, 5G, n78, RFIC, 螺旋電感, SiGe HBT, 類比 IC, 教學",
        "en": "IHP, SG13G2, open source PDK, LNA, low noise amplifier, ngspice, PSP103, OSDI, 5G, n78, RFIC, spiral inductor, SiGe HBT, analog IC, tutorial",
    },
    "hashtags": {"zh": "#IHP #SG13G2 #開源EDA #LNA #RFIC #AI輔助設計",
                 "en": "#IHP #SG13G2 #OpenSourceEDA #LNA #RFIC #AIassisted"},
    "pdf": {"zh": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.pdf",
            "en": "chapters/03-lna-design/GUIDE_LNA_Design_IHP.en.pdf"},
    "dir": "chapters/03-lna-design",
    "preview_scenes": [4, 7, 9],
}

SECTION_NAME = {
    "zh": {"0": "開場", "1": "規格與架構", "2": "焊墊與 ESD", "3": "自建電感", "4": "1.2 V headroom",
           "5": "雜訊的坑", "6": "手算與最佳化", "7": "結果與角落", "8": "線性度與 SOA", "9": "總結"},
    "en": {"0": "Intro", "1": "Specs and topology", "2": "Pad and ESD", "3": "Inductor model", "4": "1.2 V headroom",
           "5": "The noise trap", "6": "Hand calc and optimiser", "7": "Results and corners", "8": "Linearity and SOA",
           "9": "Summary"},
}

T_SPEC = {"zh": [["項目", "規格", "結果（tt27）"],
                 ["S11（3.3–3.8 GHz）", "≤ −10 dB", "−13.5 dB"],
                 ["S21 @ 3.5 GHz", "≥ 15 dB", "17.5 dB"],
                 ["NF @ 3.5 GHz", "≤ 2.5 dB", "2.00 dB"],
                 ["μ（0.1–20 GHz）", "> 1", "1.00001（頻帶內 2.05）"],
                 ["電流", "≤ 6 mA", "4.31 mA"]],
          "en": [["Item", "Spec", "Result (tt27)"],
                 ["S11 (3.3–3.8 GHz)", "≤ −10 dB", "−13.5 dB"],
                 ["S21 at 3.5 GHz", "≥ 15 dB", "17.5 dB"],
                 ["NF at 3.5 GHz", "≤ 2.5 dB", "2.00 dB"],
                 ["μ (0.1–20 GHz)", "> 1", "1.00001 (2.05 in band)"],
                 ["Current", "≤ 6 mA", "4.31 mA"]]}
T_LOAD = {"zh": [["項目", "3.5 GHz 數值"],
                 ["diodevdd_2kv（逆偏 1.2 V）", "21.7 fF"],
                 ["diodevss_2kv（零偏）", "33.0 fF"],
                 ["焊墊氧化層電容（手算）", "79.8 fF"],
                 ["焊墊等效（經基板網路）", "15.7 fF ＋ 4.6 kΩ"],
                 ["總並聯電容", "70.4 fF"]],
          "en": [["Item", "Value at 3.5 GHz"],
                 ["diodevdd_2kv (1.2 V reverse)", "21.7 fF"],
                 ["diodevss_2kv (zero bias)", "33.0 fF"],
                 ["Pad oxide cap (by hand)", "79.8 fF"],
                 ["Pad equivalent (through substrate)", "15.7 fF + 4.6 kΩ"],
                 ["Total shunt C", "70.4 fF"]]}
T_HEAD = {"zh": [["", "Vgs", "Vds", "Vdsat", "餘裕"],
                 ["M1", "0.575 V", "0.51 V", "0.18 V", "0.33 V"],
                 ["M2", "0.69 V", "0.68 V", "0.24 V", "0.44 V"],
                 ["15 角落最差", "", "", "", "M1 0.28／M2 0.36 V"]],
          "en": [["", "Vgs", "Vds", "Vdsat", "Margin"],
                 ["M1", "0.575 V", "0.51 V", "0.18 V", "0.33 V"],
                 ["M2", "0.69 V", "0.68 V", "0.24 V", "0.44 V"],
                 ["Worst of 15 corners", "", "", "", "M1 0.28 / M2 0.36 V"]]}
T_NOISE = {"zh": [["步驟", "結果"],
                  ["MOS 接 1 kΩ，負載設 noisy=0", "輸出雜訊 = 0"],
                  ["原因（推測）", "OpenVAF 23.5 → OSDI 0.3，沒有雜訊介面"],
                  ["處理", "外加 4kTγgm（γ = 1）＋閘極電阻 Rg"],
                  ["敏感度", "γ = 2/3：1.81 dB；1：2.00 dB；1.5：2.27 dB"]],
           "en": [["Step", "Result"],
                  ["MOS with 1 kΩ load, load set noisy=0", "Output noise = 0"],
                  ["Likely cause", "OpenVAF 23.5 → OSDI 0.3, no noise interface"],
                  ["Workaround", "External 4kTγgm (γ = 1) + gate resistance Rg"],
                  ["Sensitivity", "γ = 2/3: 1.81 dB; 1: 2.00 dB; 1.5: 2.27 dB"]]}
T_OPT = {"zh": [["", "手算", "最佳化後"],
                ["M1 寬度", "540 µm", "258 µm"],
                ["Ls", "0.125 nH", "0.32 nH"],
                ["Lg", "12.5 nH", "4.51 nH"],
                ["Id", "5 mA", "4.31 mA"]],
         "en": [["", "Hand calc", "Optimised"],
                ["M1 width", "540 µm", "258 µm"],
                ["Ls", "0.125 nH", "0.32 nH"],
                ["Lg", "12.5 nH", "4.51 nH"],
                ["Id", "5 mA", "4.31 mA"]]}
T_SOA = {"zh": [["每音輸入", "M2 汲極峰值", "SOA 警告"],
                ["−30 dBm", "1.46 V", "0"],
                ["−27 dBm", "1.57 V", "0"],
                ["−25 dBm", "1.66 V", "3866"],
                ["−20 dBm", "1.96 V", "38592"]],
         "en": [["Input", "M2 drain peak", "SOA warnings"],
                ["−30 dBm", "1.46 V", "0"],
                ["−27 dBm", "1.57 V", "0"],
                ["−25 dBm", "1.66 V", "3866"],
                ["−20 dBm", "1.96 V", "38592"]]}

# (picture, {zh, en} title, {zh: [...], en: [...]})
SCENES = [
    (None, {"zh": "3.5 GHz LNA 設計", "en": "A 3.5 GHz LNA"}, {
        "zh": ["歡迎來到 IHP SG13G2 PDK 實作練習第三章。",
               "這一章用 ngspice 設計接收器的第一顆方塊：3.5 GHz 的低雜訊放大器，也就是 LNA。",
               "電晶體是 1.2 V 的 sg13_lv_nmos，頻段是 5G 的 n78，3.3 到 3.8 GHz。"],
        "en": ["Welcome to chapter 3 of the IHP SG13G2 PDK practice course.",
               "In this chapter we design the first block of the receiver in ngspice: a 3.5 GHz low noise amplifier, the LNA.",
               "The transistor is the 1.2 volt sg13_lv_nmos, and the band is 5G n78, 3.3 to 3.8 GHz."]}),
    (("table", T_SPEC), {"zh": "1. 規格與架構", "en": "1. Specs and topology"}, {
        "zh": ["架構和 GF180 版一樣：電感源極退化，加一顆疊接管。",
               "源極電感產生一個不耗雜訊的實部來匹配 50 歐姆，疊接管把輸出和輸入隔開。",
               "規格表的每一列都寫明怎麼量，而且全部含焊墊和 ESD。這是最後的結果，每一項都過了。"],
        "en": ["The topology is the same as the GF180 version: inductive source degeneration plus a cascode transistor.",
               "The source inductor creates a noiseless real part to match 50 ohms, and the cascode isolates the output from the input.",
               "Every row of the spec table says how it is measured, and every row includes the pad and the ESD. These are the final results, and every item passes."]}),
    (("table", T_LOAD), {"zh": "2. 焊墊與 ESD", "en": "2. Pad and ESD"}, {
        "zh": ["LNA 的輸入直接接焊墊，焊墊上一定有 ESD 二極體，所以它們是 LNA 的一部分。",
               "ESD 二極體直接模擬 PDK 的模型；焊墊的模型是空的，只好用製程的層厚手算。",
               "焊墊下面是有電阻的矽基板，所以 80 fF 的氧化層電容，在 3.5 GHz 等效只剩 16 fF，外加 4.6 千歐姆的損耗。",
               "這些數字寫進結果檔，ch5 佈局時直接沿用。"],
        "en": ["The LNA input connects straight to a pad, and the pad always carries ESD diodes, so both are part of the LNA.",
               "The ESD diodes are simulated with the PDK model; the pad model is empty, so we compute its capacitance by hand from the layer stack.",
               "Under the pad is resistive silicon, so the 80 femtofarad oxide cap looks like only 16 femtofarads at 3.5 GHz, plus a 4.6 kilo-ohm loss.",
               "These numbers go into the results file, and ch5 reuses them for the layout."]}),
    ("img/inductor_q_l.png", {"zh": "3. 自建電感模型", "en": "3. The inductor model"}, {
        "zh": ["IHP 的 ngspice 模型裡沒有電感，所以我們自己建一個 spiral.py。",
               "電感值和直流電阻直接用 pcell 自帶的公式，和 PDK 的 Tcl 程式比對，誤差是十的負十六次方。",
               "再補上 pcell 沒有的兩件事：集膚效應，和對基板的電容。",
               "三顆電感的 Q 只有 6 到 8，等一下會看到，它們是雜訊的主角。"],
        "en": ["IHP's ngspice models have no inductor, so we build our own spiral.py.",
               "Inductance and DC resistance come straight from the pcell's own formulas, and match the PDK's Tcl code to ten to the minus sixteen.",
               "Then we add two things the pcell formula leaves out: the skin effect, and the capacitance to the substrate.",
               "The three inductors only reach a Q of 6 to 8, and as we will see, they dominate the noise."]}),
    (("table", T_HEAD), {"zh": "4. 1.2 V 疊得起兩顆嗎？", "en": "4. Can 1.2 V stack two transistors?"}, {
        "zh": ["計畫書最擔心的是：1.2 V 要疊兩顆電晶體，空間夠不夠。",
               "負載是電感，直流壓降幾乎是零，所以兩顆電晶體各有 0.5 到 0.7 V。",
               "15 個角落裡最差的餘裕還有 0.28 V，所以不需要備案。真正的限制在大訊號，後面會看到。"],
        "en": ["The plan's biggest worry: is 1.2 volts enough to stack two transistors?",
               "The load is an inductor with almost no DC drop, so each transistor gets 0.5 to 0.7 volts.",
               "The worst margin over all 15 corners is still 0.28 volts, so no fallback is needed. The real limit shows up at large signals, as we will see."]}),
    (("table", T_NOISE), {"zh": "5. 雜訊模擬的坑", "en": "5. The noise trap"}, {
        "zh": ["這一章最重要的一課，是一個模擬的坑。",
               "做 HBT 對照表時，MOS 的雜訊好得不合理。我們用最簡單的電路驗證：把負載電阻設成無雜訊，輸出雜訊竟然是零。",
               "原因推測是：我們的 OSDI 模型是 0.3 版，還沒有雜訊介面。",
               "所以改用外加的通道熱雜訊和閘極電阻，並報三種 γ 的敏感度。",
               "教訓是：數字再漂亮，也要用一個你知道答案的小電路驗一次。"],
        "en": ["The most important lesson of this chapter is a simulation trap.",
               "While building the HBT table, the MOS noise looked too good. A minimal test, with the load resistor made noiseless, gave exactly zero output noise.",
               "The likely cause: our OSDI model is version 0.3, which has no noise interface yet.",
               "So we add the channel thermal noise and the gate resistance as external elements, and report three values of gamma.",
               "The lesson: however good a number looks, check it once on a small circuit whose answer you know."]}),
    (("table", T_OPT), {"zh": "6. 手算與最佳化", "en": "6. Hand calculation and optimiser"}, {
        "zh": ["手算公式說：閘極電感要 12.5 nH。Q 是 8 的晶片電感，光這一顆就讓雜訊指數多 2 dB。",
               "所以交給數值最佳化：自己寫的 Nelder-Mead，1308 次模擬。",
               "最佳化器選了一半寬的電晶體、大一點的源極電感、小很多的閘極電感。",
               "把結果代回教科書公式，實部根本不是 50 歐姆。公式告訴你從哪裡開始、往哪個方向調，最後的數字交給模擬。"],
        "en": ["The hand formula asks for a 12.5 nanohenry gate inductor. With an on-chip Q of 8, that one inductor alone adds 2 dB of noise figure.",
               "So we hand it to a numerical optimiser: a Nelder-Mead we wrote ourselves, 1308 simulations.",
               "It chose a transistor half as wide, a larger source inductor, and a much smaller gate inductor.",
               "Put the result back into the textbook formula and the real part is nowhere near 50 ohms. The formula tells you where to start and which way to turn each knob; the final numbers come from simulation."]}),
    ("img/s11_s21_nf.png", {"zh": "7. 結果與角落", "en": "7. Results and corners"}, {
        "zh": ["這是最後的結果。頻帶內 S11 最差負 13.5 dB，3.5 GHz 的增益 17.5 dB，雜訊指數 2.00 dB。",
               "電流 4.31 mA，功耗大約 5 mW。"],
        "en": ["Here are the final results. In band, S11 is minus 13.5 dB at worst, the gain at 3.5 GHz is 17.5 dB, and the noise figure is 2.00 dB.",
               "The current is 4.31 milliamps, about 5 milliwatts."]}),
    ("img/noise_budget.png", {"zh": "7. 結果與角落", "en": "7. Results and corners"}, {
        "zh": ["雜訊預算：除了訊號源本身，最大的雜訊來源是閘極電感，佔 18%，是電晶體的兩倍。",
               "這跟 GF180 的結論一樣：晶片上的閘極電感是 LNA 雜訊的主角。"],
        "en": ["The noise budget: apart from the source itself, the biggest contributor is the gate inductor, 18 percent, twice the transistor.",
               "Same conclusion as in GF180: the on-chip gate inductor dominates the LNA noise."]}),
    ("img/corners.png", {"zh": "7. 結果與角落", "en": "7. Results and corners"}, {
        "zh": ["15 個製程角落全部通過：S11 最差負 12.1 dB，增益最低 16.6 dB，雜訊指數最高 2.05 dB。",
               "電感各偏 10% 也都過得了；只有三顆一起偏低 10% 時，S11 會到負 8.6 dB，列為已知限制。"],
        "en": ["All 15 process corners pass: S11 minus 12.1 dB at worst, the gain at least 16.6 dB, and the noise figure at most 2.05 dB.",
               "Each inductor alone can move 10 percent and still pass; only when all three are 10 percent low together does S11 reach minus 8.6 dB, which is a known limit."]}),
    (("table", T_SOA), {"zh": "8. 線性度與 SOA", "en": "8. Linearity and SOA"}, {
        "zh": ["雙音測試的 IIP3 隨輸入功率變，最差是負 10.4 dBm。",
               "大訊號時，疊接管的汲極擺幅很大。輸入負 30 dBm 以下，峰值 1.46 V，零個警告。",
               "到負 20 dBm 就衝到 1.96 V。要守住，增益得少 9 dB。我們選擇保留增益，把負 30 dBm 列為安全上限。"],
        "en": ["The two-tone IIP3 depends on the input level; the worst value is minus 10.4 dBm.",
               "At large signals the cascode drain swings hard. Up to minus 30 dBm the peak is 1.46 volts with zero warnings.",
               "At minus 20 dBm it reaches 1.96 volts. Holding the limit would cost 9 dB of gain, so we keep the gain and record minus 30 dBm as the safe input limit."]}),
    ("img/hbt_vs_mos.png", {"zh": "8. 側欄：SiGe HBT", "en": "8. Side note: SiGe HBT"}, {
        "zh": ["IHP 的招牌是 SiGe HBT。同樣電流下，npn13G2 的 gm 大兩倍，輸入電容小四倍，fT 高六到十倍。",
               "表上 MOS 的最小雜訊指數看起來比較好，但那是外加雜訊模型的結果，偏樂觀，不能直接比。"],
        "en": ["IHP's signature device is the SiGe HBT. At the same current, npn13G2 has twice the gm, a quarter of the input capacitance, and six to ten times the fT.",
               "The MOS minimum noise figure looks better in the table, but that comes from the external noise model and is optimistic, so the two are not directly comparable."]}),
    (None, {"zh": "9. 總結", "en": "9. Summary"}, {
        "zh": ["總結：1.2 V 的疊接 LNA，含焊墊和 ESD，S11 負 13.5 dB、增益 17.5 dB、雜訊指數 2.00 dB，15 個角落全部通過。",
               "已知限制有三個：MOS 雜訊用外加模型、大訊號上限負 30 dBm、三顆電感一起偏低會失配。",
               "下一章把這顆 LNA 接上混頻器和 VCO，做整個 RX-5G 接收前端。謝謝收看。"],
        "en": ["To sum up: a 1.2 volt cascode LNA, with pad and ESD, S11 of minus 13.5 dB, 17.5 dB of gain, 2.00 dB noise figure, and all 15 corners pass.",
               "Three known limits: the MOS noise uses an external model, the large-signal limit is minus 30 dBm, and all three inductors low together breaks the match.",
               "Next chapter, we connect this LNA to the mixer and the VCO, and build the whole RX-5G front end. Thanks for watching."]}),
]

# Pronunciation fixes for TTS only (subtitles keep the original text)
SPOKEN = {
    "zh": [(r"sg13_lv_nmos", "S G 13 L V N MOS"), (r"spiral\.py", "spiral 點 P Y"), (r"npn13G2", "N P N 13 G 2"),
           (r"\bfT\b", "f T"), (r"\bgm\b", "g m")],
    "en": [
        (r"spiral\.py", "spiral dot P Y"), (r"\bSG13G2\b", "S G 13 G 2"), (r"sg13_lv_nmos", "S G 13 L V N-MOS"),
        (r"RX-5G", "R X 5 G"), (r"GF180", "G F 180"), (r"npn13G2", "N P N 13 G 2"), (r"\bOSDI\b", "O S D I"),
        (r"\bIIP3\b", "I I P 3"), (r"\bdBm\b", "D B M"), (r"\bdB\b", "D B"), (r"\bS11\b", "S 1 1"), (r"\bfT\b", "f T"),
        (r"\bgm\b", "g m"), (r"\bHBT\b", "H B T"), (r"\bVCO\b", "V C O"), (r"\bSOA\b", "S O A"), (r"\bn78\b", "N 78"),
        (r"Nelder-Mead", "Nelder Mead"), (r"\bpcell's\b", "P cell's"), (r"\bpcell\b", "P cell"),
    ],
}
