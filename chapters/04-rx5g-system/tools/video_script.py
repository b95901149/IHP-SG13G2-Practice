"""Video script for chapter 4 (RX-5G receiver system, circuit level): Chinese and English.

Same format as chapters/03-lna-design/tools/video_script.py: each scene = one picture + a title + narration
sentences (one sentence = one burned-in subtitle + one TTS clip). Every number is taken from
GUIDE_RX5G_System_IHP.md (data/ch4_typ.json, data/ch4_corners.json, data/lo_leak_k.json).

Rendered by tools/make_video.py (repo root):
    python3 tools/make_video.py --chapter 04 --lang zh
    python3 tools/make_video.py --chapter 04 --lang en
"""

META = {
    "slug": "ch04_IHP_RX5G_System",
    "tag": {"zh": "IHP SG13G2 PDK 實作練習 · ch4", "en": "IHP SG13G2 PDK Practice · ch4"},
    "card_sub": "IHP SG13G2 · LNA + I/Q mixers + LC VCO · ngspice full chain · 15 corners",
    "yt_title": {
        "zh": "[IHP SG13G2 實作練習] ch4：RX-5G 接收前端系統（I/Q、CG 25 dB、IRR 40 dB、15 角落）",
        "en": "[IHP SG13G2 Practice] ch4: the RX-5G receiver system (I/Q, 25 dB CG, 40 dB IRR, 15 corners)",
    },
    "thumb": {
        "zh": ("ch4　IHP SG13G2", "RX-5G 接收前端", "CG 25 dB　IRR 40 dB　I/Q 相位 ≤ 1.8°"),
        "en": ("ch4  IHP SG13G2", "RX-5G receiver", "CG 25 dB, IRR 40 dB, I/Q phase ≤ 1.8°"),
    },
    "summary": {
        "zh": "IHP SG13G2 開源 PDK 第四章：把 ch3 的 LNA 接上兩顆 Gilbert 混頻器、頂端偏壓的 LC VCO 與 RC-CR 正交 LO 鏈，"
              "在 ngspice 做全鏈暫態。typical CG 25.3／25.1 dB、IIP3 −10.8 dBm、IRR 40 dB；15 個角落 I/Q 相位誤差 ≤ 1.83°、"
              "VCO 15/15 涵蓋 3.6 GHz。也談沒有 MOS 雜訊模型時怎麼估系統 NF、Fable 審核抓到的三個問題，以及 LO 洩漏對電感互感 k 的要求。",
        "en": "Chapter 4 of the IHP SG13G2 open PDK course: the ch3 LNA connected to two Gilbert mixers, a top-biased LC VCO "
              "and an RC-CR quadrature LO chain, simulated as a full chain in ngspice. Typical CG 25.3/25.1 dB, IIP3 −10.8 dBm, "
              "IRR 40 dB; over 15 corners the I/Q phase error is ≤ 1.83° and the VCO covers 3.6 GHz in 15/15. Also: estimating "
              "system NF without a MOS noise model, three issues found by an outside review, and what LO leakage demands of the inductor coupling k.",
    },
    "tags": {
        "zh": "IHP, SG13G2, 開源 PDK, RF 接收機, Gilbert 混頻器, VCO, I/Q, IRR, IIP3, ngspice, 5G, n78, RFIC, 類比 IC, 教學",
        "en": "IHP, SG13G2, open source PDK, RF receiver, Gilbert mixer, VCO, I/Q, image rejection, IIP3, ngspice, 5G, n78, RFIC, analog IC, tutorial",
    },
    "hashtags": {"zh": "#IHP #SG13G2 #開源EDA #RFIC #接收機 #AI輔助設計",
                 "en": "#IHP #SG13G2 #OpenSourceEDA #RFIC #Receiver #AIassisted"},
    "pdf": {"zh": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.pdf",
            "en": "chapters/04-rx5g-system/GUIDE_RX5G_System_IHP.en.pdf"},
    "dir": "chapters/04-rx5g-system",
    "preview_scenes": [3, 6, 8],
}

SECTION_NAME = {
    "zh": {"0": "開場", "1": "規格", "2": "電源與偏壓", "3": "方塊", "4": "typical 結果", "5": "雜訊",
           "6": "審核", "7": "角落", "8": "LO 洩漏", "9": "總結"},
    "en": {"0": "Intro", "1": "Specs", "2": "Rails and bias", "3": "Blocks", "4": "Typical results", "5": "Noise",
           "6": "Review", "7": "Corners", "8": "LO leakage", "9": "Summary"},
}

T_SPEC = {"zh": [["項目", "規格", "結果"],
                 ["CG I／Q（typical）", "≥ 25 dB", "25.29／25.12 dB"],
                 ["IIP3 全鏈／lin_tb", "≥ −11 dBm", "−10.81／−10.76 dBm"],
                 ["I/Q 相位（15 角落）", "≤ 3°", "≤ 1.83°"],
                 ["IRR（typical）", "≥ 30 dB", "40.0 dB"],
                 ["VCO 涵蓋 3.6 GHz", "15/15", "15/15"]],
          "en": [["Item", "Spec", "Result"],
                 ["CG I / Q (typical)", "≥ 25 dB", "25.29 / 25.12 dB"],
                 ["IIP3 full chain / lin_tb", "≥ −11 dBm", "−10.81 / −10.76 dBm"],
                 ["I/Q phase (15 corners)", "≤ 3°", "≤ 1.83°"],
                 ["IRR (typical)", "≥ 30 dB", "40.0 dB"],
                 ["VCO covers 3.6 GHz", "15/15", "15/15"]]}
T_BIAS = {"zh": [["介面", "上游直流", "下游直流", "耦合"],
                 ["LNA → 混頻器 RF", "1.2 V（lv）", "1.55 V（hv）", "rfcmim"],
                 ["iqbuf → 混頻器 LO", "3.3 V − I·R", "2.3 V", "1 pF＋10 kΩ"],
                 ["VCO 槽 → isobuf", "≈ 1.0 V", "1.90 V", "cmim"],
                 ["VCO 槽 ↔ SVaricap", "≈ 1.0 V", "V_TUNE 0–3.3 V", "直接"]],
          "en": [["Interface", "Upstream DC", "Downstream DC", "Coupling"],
                 ["LNA → mixer RF", "1.2 V (lv)", "1.55 V (hv)", "rfcmim"],
                 ["iqbuf → mixer LO", "3.3 V − I·R", "2.3 V", "1 pF + 10 kΩ"],
                 ["VCO tank → isobuf", "≈ 1.0 V", "1.90 V", "cmim"],
                 ["VCO tank ↔ SVaricap", "≈ 1.0 V", "V_TUNE 0–3.3 V", "direct"]]}
T_VCO = {"zh": [["VCO 電流源位置", "問題"],
                ["1.2 V，NMOS 尾端", "Vth 0.70 V，尾端只剩約 0.3 V"],
                ["3.3 V，NMOS 尾端", "源極約 2.5 V，基體效應"],
                ["3.3 V，PMOS 接中心抽頭（採用）", "源極接地，槽直流約 1.0 V"]],
         "en": [["VCO current source", "Problem"],
                ["1.2 V, NMOS tail", "Vth 0.70 V leaves only ~0.3 V for the tail"],
                ["3.3 V, NMOS tail", "sources at ~2.5 V, body effect"],
                ["3.3 V, PMOS into the centre tap (chosen)", "sources grounded, tank DC ~1.0 V"]]}
T_NF = {"zh": [["定義", "系統 NF"],
               ["單一 IF 通道，含鏡像頻帶雜訊", "5.90 dB"],
               ["I/Q 合成（鏡像被抑制）", "3.06 dB"],
               ["只算訊號頻帶、單一混頻器", "3.90 dB"]],
        "en": [["Definition", "System NF"],
               ["One IF channel, image-band noise included", "5.90 dB"],
               ["I/Q combined (image rejected)", "3.06 dB"],
               ["Signal band only, one mixer", "3.90 dB"]]}
T_REVIEW = {"zh": [["#", "問題", "修正後"],
                   ["M1", "尾端電流源 headroom 不夠", "15 角落最差 0.107 V"],
                   ["M2", "1 µm 寬多晶電阻流 mA", "5 µm 寬、並聯條"],
                   ["M3", "LO 洩漏 −140 dBm 不是結果", "改標下限，另跑 k = 0.01"]],
            "en": [["#", "Issue", "After the fix"],
                   ["M1", "Tail sources short of headroom", "worst of 15 corners 0.107 V"],
                   ["M2", "1 µm poly resistors carry mA", "5 µm wide, parallel strips"],
                   ["M3", "−140 dBm LO leakage is not a result", "relabelled floor, plus a k = 0.01 run"]]}
T_LEAK = {"zh": [["耦合", "RF 焊墊 LO 洩漏"],
                 ["k = 0（對稱下限）", "−151.2 dBm"],
                 ["槽 ↔ Lg，k = 0.01", "−31.0 dBm"],
                 ["槽 ↔ Ls，k = 0.01", "−46.4 dBm"],
                 ["槽 ↔ Lg，k = 0.001（推算）", "約 −51 dBm"]],
          "en": [["Coupling", "LO leakage at the RF pad"],
                 ["k = 0 (symmetry floor)", "−151.2 dBm"],
                 ["Tank ↔ Lg, k = 0.01", "−31.0 dBm"],
                 ["Tank ↔ Ls, k = 0.01", "−46.4 dBm"],
                 ["Tank ↔ Lg, k = 0.001 (scaled)", "about −51 dBm"]]}

# (picture, {zh, en} title, {zh: [...], en: [...]})
SCENES = [
    (None, {"zh": "RX-5G 接收前端系統", "en": "The RX-5G receiver system"}, {
        "zh": ["歡迎來到 IHP SG13G2 PDK 實作練習第四章。",
               "這一章把第三章的 LNA，接上兩顆 Gilbert 混頻器、一顆 LC VCO，和一條產生 I、Q 兩路的 LO 鏈。",
               "全部在 ngspice 裡做全鏈暫態，跑 15 個製程角落。佈局留給下一章。"],
        "en": ["Welcome to chapter 4 of the IHP SG13G2 PDK practice course.",
               "In this chapter we connect the chapter 3 LNA to two Gilbert mixers, an LC VCO, and an LO chain that makes the I and Q phases.",
               "Everything is simulated as a full chain transient in ngspice, over 15 process corners. Layout is left for the next chapter."]}),
    (("table", T_SPEC), {"zh": "1. 規格", "en": "1. Specs"}, {
        "zh": ["規格表的每一列都寫明怎麼量。轉換增益與 IIP3 在 typical 判定，I/Q 相位與 VCO 涵蓋範圍要 15 個角落全過。",
               "IIP3 用兩種方法量：理想 LO 的測試台，和接著真正 VCO 的全鏈。這是最後的結果，每一項都過了。",
               "雙音要選 3.49 和 3.51 GHz。如果用 3.45 和 3.55，三階產物轉到 IF 會剛好落在另一音的 IF 上，量出來是錯的。"],
        "en": ["Every row of the spec table says how it is measured. Conversion gain and IIP3 are judged at typical; the I/Q phase and the VCO coverage must pass in all 15 corners.",
               "IIP3 is measured two ways: a test bench with an ideal LO, and the full chain with the real VCO. These are the final results, and every item passes.",
               "Pick the two tones at 3.49 and 3.51 GHz. With 3.45 and 3.55, a third-order product lands exactly on the other tone's IF, and the measurement is wrong."]}),
    (("table", T_BIAS), {"zh": "2. 電源與偏壓介面表", "en": "2. Rails and the bias-interface table"}, {
        "zh": ["只用兩個電源：LNA 用 1.2 V，其他全部是 3.3 V 的 hv 元件。",
               "動手設計方塊之前，先寫一張偏壓介面表：每個交界的上游直流、下游直流、用什麼耦合。",
               "lv 的 LNA 和 hv 的混頻器之間只有交流相連，lv 元件永遠看不到 3.3 V。第一次全鏈直流模擬，只差一個點。"],
        "en": ["Only two rails: 1.2 volts for the LNA, and 3.3 volts for everything else, all hv devices.",
               "Before designing any block, we write a bias-interface table: the upstream DC, the downstream DC, and the coupling at every boundary.",
               "The lv LNA and the hv mixers are connected only through AC, so the lv devices never see 3.3 volts. The first full-chain DC run missed by only one point."]}),
    (("table", T_VCO), {"zh": "3. VCO：頂端偏壓", "en": "3. The VCO: top biased"}, {
        "zh": ["VCO 是 hv NMOS 交錯對，加上有中心抽頭的 inductor3 電感和 SVaricap 變容。",
               "電流源放哪裡？放底下的兩種做法都不行，所以改用 PMOS 電流源從 3.3 V 打進電感中心抽頭。",
               "調諧範圍 3.26 到 3.99 GHz。一個陷阱：中心抽頭電感的兩半如果互感方向寫反，電感幾乎抵消，VCO 完全不起振。"],
        "en": ["The VCO is an hv NMOS cross-coupled pair, with the centre-tapped inductor3 and SVaricap varactors.",
               "Where does the current source go? Both bottom-tail options fail, so a PMOS source from 3.3 volts feeds the inductor's centre tap.",
               "The tuning range is 3.26 to 3.99 GHz. One trap: if the mutual coupling of the two inductor halves has the wrong sign, the inductance almost cancels and the VCO never starts."]}),
    ("img/chain_if_waveforms.png", {"zh": "4. typical 全鏈結果", "en": "4. Typical full-chain results"}, {
        "zh": ["這是全鏈的 I、Q 兩路 IF 波形。轉換增益 25.3 和 25.1 dB，相位誤差 0.26 度，鏡像抑制 40 dB。",
               "LNA 的負載從 50 歐姆變成混頻器的閘極，增益太高，IIP3 只有負 13.7 dBm。",
               "在 LNA 電感上並一顆 300 歐姆電阻，拿增益換線性度，IIP3 變成負 10.8 dBm。增益和線性度都壓在規格線上。"],
        "en": ["These are the I and Q IF waveforms of the full chain. Conversion gain is 25.3 and 25.1 dB, the phase error is 0.26 degrees, and image rejection is 40 dB.",
               "The LNA load changed from 50 ohms to the mixer gates; the gain became too high, and IIP3 was only minus 13.7 dBm.",
               "A 300 ohm resistor across the LNA inductor trades gain for linearity, and IIP3 becomes minus 10.8 dBm. Both gain and linearity now sit right on the spec line."]}),
    (("table", T_NF), {"zh": "5. 系統雜訊指數", "en": "5. System noise figure"}, {
        "zh": ["PSP103 在我們的 OSDI 下沒有雜訊，所以混頻器每顆電晶體和電阻都外加雜訊源，用理想 LO 量混頻器的雜訊，再用 Friis 公式加上 LNA。",
               "同一個接收機有三個 NF，看你怎麼定義：單一路 IF 會收到鏡像頻帶的雜訊，是 5.9 dB；I、Q 合成後是 3.1 dB。"],
        "en": ["PSP103 has no noise under our OSDI, so every mixer transistor and resistor gets an external noise source; we measure the mixer with an ideal LO and add the LNA with the Friis formula.",
               "The same receiver has three noise figures depending on the definition: one IF channel also collects image-band noise and gives 5.9 dB; I and Q combined give 3.1 dB."]}),
    (("table", T_REVIEW), {"zh": "6. 外部審核", "en": "6. Outside review"}, {
        "zh": ["typical 全過之後，把網表和結果交給另一個模型審核。它說先別跑角落，有三個必修。",
               "尾端電流源的空間不夠、負載電阻太窄卻流毫安級電流、還有 LO 洩漏的數字其實沒有意義。",
               "三項都修了，修完重調一次，增益和 IIP3 又拉回規格線上。"],
        "en": ["After typical passed, the netlists and results went to another model for review. It said: don't run the corners yet, there are three must-fix items.",
               "The tail current sources lacked headroom, the load resistors were too narrow for milliamp currents, and the LO leakage number was meaningless.",
               "All three were fixed, then one re-tune brought gain and IIP3 back onto the spec line."]}),
    ("img/corners_summary.png", {"zh": "7. 15 個製程角落", "en": "7. Fifteen process corners"}, {
        "zh": ["每個角落先找出 3.6 GHz 的調諧電壓，再跑全鏈。I/Q 相位誤差最大 1.83 度，VCO 15 個角落都涵蓋 3.6 GHz。",
               "增益與 IIP3 在角落只報數字：85 度時增益最低到 20.9 dB，這是已知限制。",
               "鏡像抑制由振幅決定，不是相位：RC-CR 的相位永遠差 90 度，但兩路振幅會隨角落改變。"],
        "en": ["In each corner we first find the tuning voltage for 3.6 GHz, then run the full chain. The worst I/Q phase error is 1.83 degrees, and the VCO covers 3.6 GHz in all 15 corners.",
               "Gain and IIP3 are only reported in corners: at 85 degrees the gain drops as low as 20.9 dB, which is a known limit.",
               "Image rejection is set by amplitude, not phase: the RC-CR keeps exactly 90 degrees, but the two amplitudes drift with the corner."]}),
    (("table", T_LEAK), {"zh": "8. LO 洩漏與電感互感", "en": "8. LO leakage and inductor coupling"}, {
        "zh": ["完全對稱的電路，LO 漏到 RF 焊墊只有負 151 dBm，這只是數值下限。",
               "真正的路徑是 VCO 電感和 LNA 電感的磁耦合。k 只要 0.01，洩漏就到負 31 dBm。",
               "所以下一章做平面規劃時，VCO 電感和輸入電感 Lg 的 k 要壓到 0.001 左右。"],
        "en": ["In a perfectly symmetric circuit, the LO leaking to the RF pad is only minus 151 dBm, which is just a numerical floor.",
               "The real path is magnetic coupling between the VCO inductor and the LNA inductors. A k of only 0.01 gives minus 31 dBm.",
               "So in the next chapter's floor plan, the coupling between the VCO inductor and the input inductor Lg must be held to about 0.001."]}),
    (None, {"zh": "9. 總結", "en": "9. Summary"}, {
        "zh": ["總結：IHP 版的 RX-5G 接收前端，typical 增益 25 dB、IIP3 負 10.8 dBm、鏡像抑制 40 dB，15 個角落 I/Q 相位都在 2 度以內。",
               "預算檢查點也過了，所以下一章保留 I、Q 兩顆混頻器，做全晶片佈局與驗證。謝謝收看。"],
        "en": ["To sum up: the IHP RX-5G front end reaches 25 dB gain, minus 10.8 dBm IIP3 and 40 dB image rejection at typical, with the I/Q phase within 2 degrees in all 15 corners.",
               "The budget checkpoint passed too, so the next chapter keeps both I and Q mixers and does the full-chip layout and verification. Thanks for watching."]}),
]

# Pronunciation fixes for TTS only (subtitles keep the original text)
SPOKEN = {
    "zh": [(r"\bSVaricap\b", "S Varicap"), (r"inductor3", "inductor 3"), (r"RC-CR", "R C C R"), (r"\bIIP3\b", "I I P 3"),
           (r"\bI/Q\b", "I Q"), (r"\bOSDI\b", "O S D I"), (r"\bdBm\b", "D B M"), (r"\bdB\b", "D B")],
    "en": [
        (r"\bSG13G2\b", "S G 13 G 2"), (r"RX-5G", "R X 5 G"), (r"\bSVaricap\b", "S varicap"), (r"inductor3", "inductor 3"),
        (r"RC-CR", "R C C R"), (r"\bOSDI\b", "O S D I"), (r"\bIIP3\b", "I I P 3"), (r"\bdBm\b", "D B M"), (r"\bdB\b", "D B"),
        (r"\bVCO\b", "V C O"), (r"\bLNA\b", "L N A"), (r"\bNMOS\b", "N-MOS"), (r"\bPMOS\b", "P-MOS"), (r"\bI/Q\b", "I Q"),
        (r"\bLO\b", "L O"), (r"\bIF\b", "I F"), (r"\bRF\b", "R F"), (r"\bPSP103\b", "P S P 103"), (r"\bNF\b", "N F"),
        (r"\blin_tb\b", "lin T B"), (r"\bLg\b", "L G"),
    ],
}
