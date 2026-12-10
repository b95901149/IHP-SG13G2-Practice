"""Video script for chapter 5 (RX-5G full-chip layout, IHP SG13G2): Chinese and English.

Same format as chapters/04-rx5g-system/tools/video_script.py: each scene = one picture (or table) + a title + narration
sentences (one sentence = one burned-in subtitle + one TTS clip). Every number is taken from
GUIDE_RX5G_Layout_IHP.md (data/postlayout_tt27.json, data/top_k.json, data/top_lengths.json, drc/rx_top.json, lvs/rx_top.json,
data/rcheck.json, data/hbm.json, data/density.json).

Rendered by tools/make_video.py (repo root):
    python3 tools/make_video.py --chapter 05 --lang zh
    python3 tools/make_video.py --chapter 05 --lang en
"""

META = {
    "slug": "ch05_IHP_RX5G_Layout",
    "tag": {"zh": "IHP SG13G2 PDK 實作練習 · ch5", "en": "IHP SG13G2 PDK Practice · ch5"},
    "card_sub": "IHP SG13G2 · full-chip layout · DRC 0 / LVS match · post-layout back-annotation",
    "yt_title": {
        "zh": "[IHP SG13G2 實作練習] ch5：RX-5G 全晶片佈局（DRC 0、LVS 相符、佈局後 CG 17 dB）",
        "en": "[IHP SG13G2 Practice] ch5: RX-5G full-chip layout (DRC 0, LVS match, 17 dB post-layout gain)",
    },
    "thumb": {
        "zh": ("ch5　IHP SG13G2", "RX-5G 全晶片佈局", "DRC 0　LVS 相符　k ≤ 2×10⁻⁴"),
        "en": ("ch5  IHP SG13G2", "RX-5G full-chip layout", "DRC 0, LVS match, k ≤ 2e-4"),
    },
    "summary": {
        "zh": "IHP SG13G2 開源 PDK 第五章：把 ch4 的 RX-5G 接收前端畫成 2600×1760 µm 的完整晶片：15 個區塊單元、焊墊、ESD、封環、"
              "A* 繞線與電源。全晶片 DRC 0、LVS 相符；VCO 槽電感與其他電感的互感 k 最大 1.8×10⁻⁴。"
              "佈局後反標走線 RC、電感 L 與 k：CG 從 25.3 掉到 16.3 dB，重調 LNA 負載後 17.4 dB；也談 V_TUNE 的陷阱、rcheck、HBM 估算、填充示範與已知限制。",
        "en": "Chapter 5 of the IHP SG13G2 open PDK course: the ch4 RX-5G receiver front end drawn as a complete 2600 by 1760 micron chip: "
              "15 block cells, pads, ESD, seal ring, A-star routing and power. Full-chip DRC 0 and LVS match; the largest coupling k between the VCO tank "
              "inductor and the other inductors is 1.8e-4. Post-layout back-annotation of route RC, inductance and k: CG falls from 25.3 to 16.3 dB, "
              "17.4 dB after retuning the LNA load. Also the V_TUNE trap, rcheck, an HBM estimate, a fill demo and the known limits.",
    },
    "tags": {
        "zh": "IHP, SG13G2, 開源 PDK, 晶片佈局, KLayout, DRC, LVS, 互感, ESD, HBM, 佈局後模擬, RFIC, 類比 IC, 教學",
        "en": "IHP, SG13G2, open source PDK, chip layout, KLayout, DRC, LVS, mutual inductance, ESD, HBM, post-layout simulation, RFIC, analog IC, tutorial",
    },
    "hashtags": {"zh": "#IHP #SG13G2 #開源EDA #RFIC #晶片佈局 #AI輔助設計",
                 "en": "#IHP #SG13G2 #OpenSourceEDA #RFIC #Layout #AIassisted"},
    "pdf": {"zh": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.pdf",
            "en": "chapters/05-rx5g-layout/GUIDE_RX5G_Layout_IHP.en.pdf"},
    "dir": "chapters/05-rx5g-layout",
    "preview_scenes": [5, 10, 12],
}

SECTION_NAME = {
    "zh": {"0": "開場", "1": "平面規劃", "2": "互感 k", "3": "區塊單元", "4": "全晶片", "5": "DRC／LVS", "6": "審核",
           "7": "佈局後反標", "8": "rcheck 與 HBM", "9": "填充", "10": "總結"},
    "en": {"0": "Intro", "1": "Floorplan", "2": "Mutual k", "3": "Block cells", "4": "Full chip", "5": "DRC / LVS", "6": "Review",
           "7": "Back-annotation", "8": "rcheck and HBM", "9": "Fill", "10": "Summary"},
}

T_SPEC = {"zh": [["項目", "目標", "結果"],
                 ["全晶片 DRC", "0 違規", "0"],
                 ["全晶片 LVS", "相符", "相符，177 顆、76 條網"],
                 ["槽電感 ↔ Lg／Ld／Ls 的 k", "≤ 0.001", "最大 1.83×10⁻⁴"],
                 ["佈局後 CG、IRR", "報告值", "17.4 dB、33.6 dB"],
                 ["晶片面積", "報告值", "2600×1760 µm＝4.58 mm²"]],
          "en": [["Item", "Target", "Result"],
                 ["Full-chip DRC", "0 violations", "0"],
                 ["Full-chip LVS", "match", "match, 177 devices, 76 nets"],
                 ["Tank ↔ Lg / Ld / Ls coupling k", "≤ 0.001", "max 1.83e-4"],
                 ["Post-layout CG, IRR", "reported", "17.4 dB, 33.6 dB"],
                 ["Die area", "reported", "2600 × 1760 µm = 4.58 mm²"]]}
T_K = {"zh": [["電感對", "k"],
              ["LT–Lg", "−1.17×10⁻⁴"],
              ["LT–Ld", "−1.04×10⁻⁴"],
              ["LT–Ls", "−1.83×10⁻⁴"],
              ["Lg–Ls（LNA 內部，非洩漏路徑）", "−1.85×10⁻³"]],
       "en": [["Inductor pair", "k"],
              ["LT–Lg", "−1.17e-4"],
              ["LT–Ld", "−1.04e-4"],
              ["LT–Ls", "−1.83e-4"],
              ["Lg–Ls (inside the LNA, not a leakage path)", "−1.85e-3"]]}
T_BLOCKS = {"zh": [["單元", "大小（µm）", "DRC", "LVS"],
                   ["lna", "222.7 × 142.8", "0", "相符"],
                   ["mixer", "250.2 × 174.3", "0", "相符"],
                   ["iqbuf", "193.2 × 214.3", "0", "相符"],
                   ["vco", "162.2 × 94.9", "0", "相符"],
                   ["bias", "284.8 × 263.7", "0", "相符"]],
            "en": [["Cell", "Size (µm)", "DRC", "LVS"],
                   ["lna", "222.7 × 142.8", "0", "match"],
                   ["mixer", "250.2 × 174.3", "0", "match"],
                   ["iqbuf", "193.2 × 214.3", "0", "match"],
                   ["vco", "162.2 × 94.9", "0", "match"],
                   ["bias", "284.8 × 263.7", "0", "match"]]}
T_LEN = {"zh": [["路徑", "長度（µm）"],
                ["LNA 出 → 混頻器 I／Q", "740.4／740.4"],
                ["LO 四條", "411.7–421.0"],
                ["IF 四條", "711.8–713.8"],
                ["槽 → isobuf（tp／tn）", "246.3／216.1（未等長）"]],
         "en": [["Route", "Length (µm)"],
                ["LNA out → mixer I / Q", "740.4 / 740.4"],
                ["LO, four routes", "411.7–421.0"],
                ["IF, four routes", "711.8–713.8"],
                ["Tank → isobuf (tp / tn)", "246.3 / 216.1 (not matched)"]]}
T_REVIEW = {"zh": [["決策", "理由"],
                   ["LNA 出與 LO 的 I／Q 路徑強制等長 ±2 %", "長度差會變成相位誤差"],
                   ["4 個必修全採納", "不改會讓佈局後數字失真"],
                   ["IF 等長、局部去耦", "只做建議項中的這兩項"],
                   ["ptap 保護環、偏壓 RC 濾波", "列為已知限制"]],
            "en": [["Decision", "Reason"],
                   ["Equal-length LNA-out and LO I/Q routes, ±2 %", "a length gap becomes a phase error"],
                   ["All 4 must-fix items adopted", "otherwise the post-layout numbers mislead"],
                   ["IF matching, local decoupling", "the only two suggestions taken"],
                   ["ptap guard rings, bias RC filters", "listed as known limits"]]}
T_VT = {"zh": [["條件", "V_TUNE", "f_LO"],
               ["ch4 值，佈局前 RC 模型", "1.353 V", "3.562 GHz"],
               ["ch4 值，佈局後", "1.353 V", "3.447 GHz（無 IF 音）"],
               ["重新二分", "1.671 V", "3.5977 GHz"]],
        "en": [["Condition", "V_TUNE", "f_LO"],
               ["ch4 value, pre-layout RC model", "1.353 V", "3.562 GHz"],
               ["ch4 value, post-layout", "1.353 V", "3.447 GHz (no IF tone)"],
               ["Re-bisected", "1.671 V", "3.5977 GHz"]]}
T_RESULT = {"zh": [["項目", "ch4", "佈局後", "重調後"],
                   ["CG I／Q（dB）", "25.3／25.1", "16.3／16.0", "17.4／17.1"],
                   ["IRR（dB）", "40.0", "33.7", "33.6"],
                   ["相位誤差（°）", "0.26", "1.34", "1.35"],
                   ["RF 焊墊 LO 洩漏（dBm）", "−151", "−72.2", "−72.1"],
                   ["IIP3（dBm）", "−10.8", "約 −6.3", "約 −7.5"],
                   ["I(3.3 V)（mA）", "—", "32.7", "32.7"]],
            "en": [["Item", "ch4", "Post-layout", "After retune"],
                   ["CG I / Q (dB)", "25.3 / 25.1", "16.3 / 16.0", "17.4 / 17.1"],
                   ["IRR (dB)", "40.0", "33.7", "33.6"],
                   ["Phase error (°)", "0.26", "1.34", "1.35"],
                   ["LO leakage at RF pad (dBm)", "−151", "−72.2", "−72.1"],
                   ["IIP3 (dBm)", "−10.8", "about −6.3", "about −7.5"],
                   ["I(3.3 V) (mA)", "—", "32.7", "32.7"]]}
T_HBM = {"zh": [["焊墊", "保護", "PS 峰值（V，最佳／最差）"],
                ["RFIN", "遠端 esd_rf", "27.9／54.2"],
                ["IF_IP", "esd_pad", "17.7／35.6"],
                ["LO_OUT", "esd_pad", "35.9／50.5"],
                ["VDD33", "無", "3.6／25.2"]],
         "en": [["Pad", "Protection", "PS peak (V, best / worst)"],
                ["RFIN", "remote esd_rf", "27.9 / 54.2"],
                ["IF_IP", "esd_pad", "17.7 / 35.6"],
                ["LO_OUT", "esd_pad", "35.9 / 50.5"],
                ["VDD33", "none", "3.6 / 25.2"]]}

# (picture, {zh, en} title, {zh: [...], en: [...]})
T_ABL = {"zh": [["反標組", "只加這組", "只拿掉這組", "工作點"],
                ["LNA 內部 Lg／Ls／Ld 走線", "−4.5 dB", "−4.9 dB", "I(VDD12) 4.29 → 3.39 mA"],
                ["　其中 s1（源極 5.7 Ω）", "−2.6 dB", "", "電流鏡失配"],
                ["LO 鏈", "−2.2 dB", "−2.2 dB", "LO 1250 → 891 mV"],
                ["LNA 出到混頻器", "−1.7 dB", "−2.0 dB", "多 64 fF"],
                ["IF 與 LO_OUT", "−0.2 dB", "−0.2 dB", ""],
                ["電感互感 k", "0.0 dB", "0.0 dB", ""],
                ["修正候選（全反標）", "最多 +1.8 dB", "未採用", "要改 LNA 佈局"]],
         "en": [["Back-annotation group", "Add only", "Remove only", "Operating point"],
                ["LNA-internal Lg / Ls / Ld routes", "−4.5 dB", "−4.9 dB", "I(VDD12) 4.29 → 3.39 mA"],
                ["  of which s1 (5.7 Ω source)", "−2.6 dB", "", "mirror mismatch"],
                ["LO chain", "−2.2 dB", "−2.2 dB", "LO 1250 → 891 mV"],
                ["LNA out to the mixers", "−1.7 dB", "−2.0 dB", "+64 fF"],
                ["IF and LO_OUT", "−0.2 dB", "−0.2 dB", ""],
                ["Inductor coupling k", "0.0 dB", "0.0 dB", ""],
                ["Fix candidates (full deck)", "≤ +1.8 dB", "not adopted", "needs LNA layout change"]]}

SCENES = [
    (None, {"zh": "RX-5G 全晶片佈局", "en": "The RX-5G full-chip layout"}, {
        "zh": ["歡迎來到 IHP SG13G2 PDK 實作練習第五章。",
               "這一章把第四章的接收前端畫成一顆完整的晶片：區塊單元、焊墊、ESD、封環、繞線與電源。",
               "畫完之後，再把走線的電阻、電容、電感與互感帶回模擬，看規格還剩多少。"],
        "en": ["Welcome to chapter 5 of the IHP SG13G2 PDK practice course.",
               "In this chapter we draw the chapter 4 receiver front end as a complete chip: block cells, pads, ESD, seal ring, routing and power.",
               "Then we bring the route resistance, capacitance, inductance and mutual coupling back into simulation, to see how much of the spec is left."]}),
    (("table", T_SPEC), {"zh": "規格與結果", "en": "Targets and results"}, {
        "zh": ["佈局的驗收是兩個零和一個上限：DRC 零違規、LVS 相符，槽電感和其他電感的互感 k 不超過 0.001。",
               "這三項都過了。佈局後的增益與鏡像抑制是報告值，不是通過門檻，因為佈局本來就會讓增益變差。"],
        "en": ["Layout sign-off is two zeros and one ceiling: zero DRC violations, an LVS match, and a coupling k between the tank inductor and the others of at most 0.001.",
               "All three pass. Post-layout gain and image rejection are reported values, not pass criteria, because layout always costs some gain."]}),
    ("img/floorplan.png", {"zh": "1. 平面規劃", "en": "1. Floorplan"}, {
        "zh": ["動手畫之前，先在平面圖上擺放區塊，並搜尋電感位置，讓 VCO 槽電感和其他電感的 k 都低於 0.001。",
               "原因來自第四章：k 只要 0.01，LO 洩漏就到負 31 dBm，洩漏大約隨 k 每十倍增加 20 dB。",
               "這張是佈局前的規劃圖，不是最後的結果。最後的晶片比規劃大了兩倍多。"],
        "en": ["Before drawing anything, we place the blocks on a floorplan and search the inductor positions so that the coupling k between the VCO tank inductor and the others stays below 0.001.",
               "The reason comes from chapter 4: with a k of only 0.01, the LO leakage reaches minus 31 dBm, and it grows about 20 dB for every tenfold increase in k.",
               "This is the plan made before layout, not the final result. The final chip is more than twice as large as planned."]}),
    (("table", T_K), {"zh": "2. 電感互感 k", "en": "2. Inductor mutual coupling k"}, {
        "zh": ["互感用 Neumann 雙重積分算：把電感中心線當成細導線，對兩條線的每一小段做積分。",
               "我們先用同軸圓環與八角形偶極自我檢查，誤差在 0.2 % 以內。最後的佈局裡，槽電感與其他電感的 k 最大只有 1.8 乘十的負四次方。",
               "Lg 和 Ls 的 k 比較大，但它們同在 LNA 裡面，不是 LO 洩漏的路徑，這一項以 K 卡帶回模擬。"],
        "en": ["The mutual inductance comes from a Neumann double integral: the inductor centre line is treated as a thin wire, and every small segment of one is integrated against the other.",
               "We first check the code against coaxial circles and octagon dipoles, with errors within 0.2 percent. In the final layout the largest tank-to-inductor k is only 1.8 times ten to the minus four.",
               "Lg and Ls couple more strongly, but both sit inside the LNA and are not an LO leakage path; that coupling is brought back into simulation as a K card."]}),
    (("table", T_BLOCKS), {"zh": "3. 區塊單元", "en": "3. Block cells"}, {
        "zh": ["一共產生十五個單元，用 KLayout 的 Python 介面和 PDK 的 pcell 寫成產生器。",
               "好處是元件尺寸只有一個來源，改了就能重畫、重跑，也不會出現網表改了、佈局忘了改。",
               "每個單元先各自過 DRC 和 LVS，十五個都是零違規、相符。這樣全晶片出錯時，就知道錯在繞線。"],
        "en": ["Fifteen cells are generated in total, by a generator written with KLayout's Python interface and the PDK pcells.",
               "The benefit is a single source for the device sizes: change one and redraw, and the netlist and the layout can never drift apart.",
               "Each cell first passes DRC and LVS on its own, and all fifteen show zero violations and a match. So when the full chip fails, the fault must be in the routing."]}),
    ("img/rx_top.png", {"zh": "4. 全晶片組裝", "en": "4. Full-chip assembly"}, {
        "zh": ["全晶片是 2600 乘 1760 微米，十七個焊墊，IF、V_TUNE、偏壓與 LO 輸出各有一顆 PDK 的 ESD 單元，外面是封環。",
               "訊號線用 A 星演算法在三層金屬之間找路，電源用 TopMetal2 的 rib 分配，LNA 另用一組獨立的地。",
               "面積是 4.58 平方毫米，比規劃的 1.78 大很多：電感擺位、焊墊離封環的距離，都把晶片撐大。"],
        "en": ["The full chip is 2600 by 1760 microns with seventeen pads; the IF, V_TUNE, bias and LO output pads each carry a PDK ESD cell, and a seal ring runs around the edge.",
               "Signals are routed with an A-star search across three metal layers, power is distributed on TopMetal2 ribs, and the LNA gets its own separate ground.",
               "The area is 4.58 square millimetres, much more than the 1.78 planned: the inductor placement and the pad-to-seal-ring distance both stretch the die."]}),
    ("img/rx_top_zoom_lna.png", {"zh": "LNA 區域", "en": "The LNA region"}, {
        "zh": ["放大看 LNA 附近。輸入電感 Lg 接到 RFIN 焊墊，RFIN 的 ESD 放在 LNA 旁邊，避免輸入路徑再加長線。",
               "電源箝位用 PDK 的 nmoscl_2。要注意它在 ngspice 裡只是閘極接地的電晶體，不能模擬箝位動作，只當關斷電容。"],
        "en": ["Zoom in on the LNA. The input inductor Lg connects to the RFIN pad, and the RFIN ESD sits right next to the LNA so the input path does not grow a long wire.",
               "The power clamp is the PDK nmoscl_2. Be careful: in ngspice it is only a gate-grounded transistor, so it cannot simulate the clamping action and counts only as an off-state capacitor."]}),
    (("table", T_LEN), {"zh": "繞線長度", "en": "Route lengths"}, {
        "zh": ["兩個混頻器的 RF 輸入路徑完全等長，都是 740.4 微米；LO 的四條差在 2 % 以內，IF 的四條只差 2 微米。",
               "唯一沒有等長的是槽到 isobuf 的兩條，246 對 216 微米，列為已知限制。"],
        "en": ["The two mixer RF paths are exactly matched at 740.4 microns; the four LO routes agree within 2 percent, and the four IF routes differ by only 2 microns.",
               "The one exception is the pair from the tank to the isobuf, 246 against 216 microns, which is listed as a known limit."]}),
    (("table", T_REVIEW), {"zh": "5. 審核與必修改動", "en": "5. Review and the must-fix items"}, {
        "zh": ["全晶片 DRC 零違規、LVS 相符之後，把佈局交給另一個模型審核。審核的價值在於挑出規則全過、但數字會失真的問題。",
               "四個必修全部採納：電源樹電阻、VCO 槽電感緊貼、路徑資料裡的負寬度，以及加上電源箝位。",
               "建議項只做了 IF 等長和局部去耦。保護環和偏壓濾波，每項都要再畫一輪，預算不夠，列為已知限制。"],
        "en": ["After the full chip reached zero DRC violations and an LVS match, the layout went to another model for review. Its value is catching problems that pass every rule but distort the numbers.",
               "All four must-fix items were adopted: the power-tree resistance, a tank inductor placed tight against the VCO, a negative width in the route data, and the power clamps.",
               "Of the suggestions only IF matching and local decoupling were done. Guard rings and bias filters each need another layout round, which the budget did not allow, so they are known limits."]}),
    (("table", T_VT), {"zh": "6. 佈局後反標：V_TUNE 的陷阱", "en": "6. Back-annotation: the V_TUNE trap"}, {
        "zh": ["把走線的 RC、電感和互感帶回 ngspice 之後，第一次直接重跑，VCO 起振了，但頻率掉到 3.447 GHz，比 RF 還低。",
               "LO 比 RF 低，就沒有 IF 音可以量。原因是佈局加上去的槽電容讓頻率往下掉。",
               "所以佈局後第一件事不是量增益，而是重新找 V_TUNE。二分法找到 1.671 V，LO 回到 3.5977 GHz。"],
        "en": ["After bringing the route RC, the inductance and the mutual coupling back into ngspice, the first plain rerun oscillates, but the frequency drops to 3.447 gigahertz, below the RF.",
               "With the LO below the RF there is no IF tone to measure. The reason is the extra tank capacitance from the layout, which pulls the frequency down.",
               "So the first job after layout is not measuring gain but finding V_TUNE again. A bisection finds 1.671 volts, and the LO returns to 3.5977 gigahertz."]}),
    (("table", T_RESULT), {"zh": "7. 佈局後結果", "en": "7. Post-layout results"}, {
        "zh": ["佈局後轉換增益從 25.3 掉到 16.3 dB。把 LNA 的負載 Cd 和 Rd 重調一輪，回到 17.4 和 17.1 dB，IIP3 約負 7.5 dBm。",
               "鏡像抑制 33.6 dB，相位誤差 1.35 度，LO 洩漏負 72 dBm，和 k 推算的量級相符。",
               "剩下約 8 dB 的缺口，下一段用逐組拆解找出原因。"],
        "en": ["After layout the conversion gain falls from 25.3 to 16.3 dB. One retune of the LNA load, Cd and Rd, brings it back to 17.4 and 17.1 dB, with an IIP3 of about minus 7.5 dBm.",
               "Image rejection is 33.6 dB, the phase error is 1.35 degrees, and the LO leakage of minus 72 dBm matches the order of magnitude predicted from k.",
               "The remaining gap of about 8 dB is taken apart group by group in the next scene."]}),
    (("table", T_ABL), {"zh": "7b. 追查 8 dB：逐組拆解", "en": "7b. Chasing the 8 dB: group ablation"}, {
        "zh": ["我們把反標分成幾組，從乾淨的網表一次加一組，也從完整反標一次拿掉一組，每次都重新對準 LO。",
               "最大的是 LNA 自己的走線，約負 4.9 dB。源極到 Ls 多了 5.7 歐姆，電流鏡的參考管沒有對應的電阻，LNA 電流從 4.29 掉到 3.39 毫安；Lg 的走線又在 50 歐姆匹配迴路裡加了約 20 歐姆。",
               "LO 鏈負 2.2 dB，混頻器閘極的 LO 從 1250 掉到 891 毫伏；LNA 出線負 2.0 dB。",
               "修正候選最多拿回 1.8 dB，而且都要改 LNA 佈局，所以沒有採用。真正的修法是在 ch6 重新規劃，讓 Lg、Ls 緊貼 M1。"],
        "en": ["We split the back-annotation into groups, added one group at a time to the clean netlist, removed one group at a time from the full set, and re-tuned the LO each time.",
               "The largest is the LNA's own routing, about minus 4.9 dB. The source route to Ls adds 5.7 ohms that the mirror reference does not see, so the LNA current falls from 4.29 to 3.39 milliamps, and the Lg routes add about 20 ohms inside the 50 ohm match loop.",
               "The LO chain costs 2.2 dB, with the LO at the mixer gates falling from 1250 to 891 millivolts, and the LNA output routes cost 2.0 dB.",
               "The fix candidates recover at most 1.8 dB and all need an LNA layout change, so they were not adopted. The real fix is a new floor plan in ch6 that puts Lg and Ls right at M1."]}),
    (("table", T_HBM), {"zh": "8. rcheck 與 HBM 估算", "en": "8. rcheck and the HBM estimate"}, {
        "zh": ["rcheck 算每個焊墊到保護元件的走線電阻：七個有 ESD 單元的焊墊約 0.1 歐姆，十個只有焊墊的電源和地，3.8 到 12 歐姆。",
               "HBM 2 kV 的峰值焊墊電壓，是元件壓降加上電流乘走線電阻。箝位導通電阻 2 歐姆是假設值，所以這張表只報數字，不判過關。"],
        "en": ["The rcheck tool computes the route resistance from each pad to its protection: about 0.1 ohm for the seven pads with an ESD cell, and 3.8 to 12 ohms for the ten pad-only supply and ground pads.",
               "The HBM 2 kV peak pad voltage is the device drop plus current times route resistance. The 2 ohm clamp on-resistance is an assumption, so the table only reports numbers and does not pass or fail."]}),
    ("img/fill_mixer.png", {"zh": "9. 填充與密度 waiver", "en": "9. Fill and the density waiver"}, {
        "zh": ["IHP 對每一層有最低密度。我們用 PDK 的 filler 腳本，對混頻器示範：填充前九條密度規則違規，填充後零違規。",
               "全晶片沒有填充，各層密度只有 1 到 4 %。填充必須最後在最終 GDS 上做，所以 waiver 寫成 tape-out 時填充。"],
        "en": ["IHP sets a minimum density on every layer. We ran the PDK filler script on the mixer as a demo: nine density rule violations before the fill, none after.",
               "The full chip is not filled, and the layer densities are only 1 to 4 percent. Fill must be done last on the final GDS, so the waiver reads: fill at tape-out."]}),
    (None, {"zh": "10. 已知限制與總結", "en": "10. Known limits and summary"}, {
        "zh": ["總結：全晶片 DRC 零違規、LVS 相符，槽電感互感 k 小於 2 乘十的負四次方，佈局後增益 17 dB。",
               "已知限制包括：ss85 和 ff 負 40 度只報數字、沒有保護環和偏壓濾波、全晶片沒有填充、HBM 表有假設值，約 8 dB 的增益缺口已追到 LNA 內部走線，修正留給 ch6。謝謝收看。"],
        "en": ["To sum up: the full chip has zero DRC violations and an LVS match, the tank inductor coupling k is below 2 times ten to the minus four, and the post-layout gain is 17 dB.",
               "The known limits: the ss85 and ff minus 40 corners are report-only, there are no guard rings or bias filters, the chip has no fill, the HBM table rests on assumptions, and the 8 dB gain gap, now traced to the LNA's internal routing, is left for ch6. Thanks for watching."]}),
]

# Pronunciation fixes for TTS only (subtitles keep the original text)
SPOKEN = {
    "zh": [(r"\bSVaricap\b", "S Varicap"), (r"RC-CR", "R C C R"), (r"\bIIP3\b", "I I P 3"), (r"\bI/Q\b", "I Q"),
           (r"\bDRC\b", "D R C"), (r"\bLVS\b", "L V S"), (r"\bESD\b", "E S D"), (r"\bHBM\b", "H B M"),
           (r"\bdBm\b", "D B M"), (r"\bdB\b", "D B"), (r"\bV_TUNE\b", "V tune"), (r"nmoscl_2", "n m o s c l 2"),
           (r"\bGDS\b", "G D S"), (r"\bIF\b", "I F"), (r"\bLO\b", "L O")],
    "en": [
        (r"\bSG13G2\b", "S G 13 G 2"), (r"RX-5G", "R X 5 G"), (r"\bDRC\b", "D R C"), (r"\bLVS\b", "L V S"),
        (r"\bESD\b", "E S D"), (r"\bHBM\b", "H B M"), (r"\bGDS\b", "G D S"), (r"\bIIP3\b", "I I P 3"),
        (r"\bdBm\b", "D B M"), (r"\bdB\b", "D B"), (r"\bVCO\b", "V C O"), (r"\bLNA\b", "L N A"), (r"\bI/Q\b", "I Q"),
        (r"\bLO\b", "L O"), (r"\bIF\b", "I F"), (r"\bRF\b", "R F"), (r"\bV_TUNE\b", "V tune"), (r"nmoscl_2", "n m o s c l 2"),
        (r"\bLg\b", "L G"), (r"\bLs\b", "L S"), (r"\bpcells?\b", "P cells"), (r"\bppm\b", "P P M"),
    ],
}
