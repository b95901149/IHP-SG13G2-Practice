"""Generate site-data.js, feed.xml and docs/CHANGELOG.md from one source of truth.
Run:  python3 tools/build_site_data.py      (re-run after adding a chapter, an update line or a YouTube ID)
Links to a chapter's html/pdf/md (and the .en versions) are only written when the file exists on disk,
so the site works while a chapter is still being written."""
import json, pathlib
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from xml.sax.saxutils import escape as xe

R = pathlib.Path(__file__).resolve().parents[1]
USER, REPO = "b95901149", "IHP-SG13G2-Practice"
REPO_URL = f"https://github.com/{USER}/{REPO}"
PAGES = f"https://{USER}.github.io/{REPO}/"
FEED = PAGES + "feed.xml"   # RSS built from UPDATES below; every UPDATES line becomes a feed item
# Email subscriptions: paste a follow.it subscribe-page link here and re-run. Empty = the site points to Blogtrottr.
FOLLOW_IT_URL = ""
# YouTube IDs (the 11 characters of https://youtu.be/<ID>). yt = Chinese (or the single multi-audio video),
# yt_en = separate English version if one is uploaded. Empty = "video in preparation".
YT_IDS = {"01": "hjQPt_4SmOo", "02": "_wOr1m0NQFU", "03": "MHMJzPh5Q-w", "04": "Oxl2rz9yYqo", "05": "y1tHgv_Meyg"}      # Chinese versions
YT_IDS_EN = {"01": "50gOQQKjeV0", "02": "wW8U0SypdP0", "03": "O-bws81AORo", "04": "ACcSzJu2jpM", "05": "e93tjfYjabo"}   # English versions

CH = [
 dict(n="01", label="PDK＋Xschem", dir="01-pdk-xschem", guide="GUIDE_PDK_Xschem_IHP",
  title="ch1：IHP SG13G2 PDK 元件導覽、電晶體移植與 Xschem 繪圖",
  short="PDK 元件目錄、一行指令查電晶體參數（PSP103，經 OSDI 載入 ngspice）、把 GF180 LNA 的電晶體（nfet_03v3 100u/0.28u nf=10 m=2）在 sg13_lv_nmos／sg13_hv_nmos 上重新調參數，用 Xschem 畫測試平台，並把同一個模型搬進 ADS 交叉驗證（兩邊差在小數點後第 15 位）。",
  label_en="PDK + Xschem", title_en="ch1: IHP SG13G2 PDK device tour, transistor transplant and Xschem schematics",
  short_en="A catalog of the PDK devices, one-line transistor lookups (PSP103 loaded into ngspice via OSDI), re-tuning the GF180 LNA transistor (nfet_03v3 100u/0.28u nf=10 m=2) on sg13_lv_nmos / sg13_hv_nmos, an Xschem testbench, and an ADS cross-check of the same model (the two agree to the 15th digit).",
  tags=["Xschem","PDK","IHP SG13G2","ngspice","PSP103"]),
 dict(n="02", label="佈局＋DRC＋LVS", dir="02-layout-drc-lvs", guide="GUIDE_Layout_DRC_IHP",
  title="ch2：IHP SG13G2 佈局、DRC 與 LVS——從元件到乾淨的 GDS",
  short="用 Python 呼叫 PDK 的 KLayout pcell 產生佈局，跑 PDK 自帶的 run_drc.py 與 run_lvs.py：RX-5G 接收器會用到的 16 種元件各放一顆（全元件 LVS 動物園）、再做 LNA 輸入級＋焊墊小區塊，DRC 0 個違規、LVS 相符；並決定 RF 路徑用 rfcmim、旁路用 cmim。",
  label_en="Layout + DRC + LVS", title_en="ch2: IHP SG13G2 layout, DRC and LVS — from devices to a clean GDS",
  short_en="Generate layout from the PDK's KLayout pcells in Python and check it with the PDK's own run_drc.py and run_lvs.py: one of each of the 16 device types the RX-5G receiver needs (an all-device LVS zoo), then an LNA input stage with its pad, with zero DRC violations and an LVS match; the RF path uses rfcmim, bypass uses cmim.",
  tags=["KLayout","DRC","LVS","pcell","IHP SG13G2"]),
 dict(n="03", label="LNA 設計", dir="03-lna-design", guide="GUIDE_LNA_Design_IHP",
  title="ch3：IHP SG13G2 的 3.5 GHz LNA——從 ngspice 網表到 15 個製程角落，含 SiGe HBT 側欄",
  short="1.2 V 的 sg13_lv_nmos 電感源極退化＋疊接 LNA（n78 頻段）：焊墊與 ESD 當固定輸入負載、用 pcell 公式自建電感模型、數值最佳化，S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB、15/15 角落通過；並記錄 PSP103 在 OSDI 下雜訊為 0 的坑與 SiGe HBT 對照表。",
  label_en="LNA design", title_en="ch3: A 3.5 GHz LNA in IHP SG13G2 — from an ngspice netlist to 15 process corners, with a SiGe HBT side note",
  short_en="A 1.2 V sg13_lv_nmos inductively degenerated cascode LNA for band n78: pad and ESD as a fixed input load, an inductor model built from the pcell formula, numerical optimisation, S11 -13.5 dB, S21 17.5 dB, NF 2.00 dB, 15/15 corners pass; plus the finding that PSP103 noise is zero under OSDI and a SiGe HBT comparison table.",
  tags=["LNA","ngspice","SiGe HBT","IHP SG13G2","PSP103"]),
 dict(n="04", label="RX-5G 系統", dir="04-rx5g-system", guide="GUIDE_RX5G_System_IHP",
  title="ch4：IHP SG13G2 的 RX-5G 接收前端——LNA＋I/Q 混頻器＋VCO 的全鏈系統模擬（電路層級）",
  short="把 ch3 的 LNA 接上兩顆 Gilbert 混頻器、頂端偏壓 LC VCO 與 RC-CR 正交 LO 鏈，只用 1.2 V 與 3.3 V 兩組電源，先做偏壓介面表再接全鏈；tt27 CG 25.3 dB、IIP3 −10.8 dBm、IRR 40 dB，15 角落相位誤差最大 1.83°、VCO 15/15 涵蓋 3.6 GHz；並記錄外部審核的三項修正與 LO 洩漏對 k 的要求。",
  label_en="RX-5G system", title_en="ch4: The RX-5G receiver front end in IHP SG13G2 — full-chain system simulation of LNA + I/Q mixers + VCO (circuit level)",
  short_en="The ch3 LNA connected to two Gilbert mixers, a top-biased LC VCO and an RC-CR quadrature LO chain on just two supplies (1.2 V and 3.3 V), with the bias-interface table made before the full chain; at tt27 CG 25.3 dB, IIP3 -10.8 dBm, IRR 40 dB, over 15 corners the phase error is at most 1.83 deg and the VCO covers 3.6 GHz in 15/15; plus the three fixes from the external review and the LO-leakage requirement on k.",
  tags=["RX-5G","Gilbert mixer","LC VCO","I/Q","IHP SG13G2"]),
 dict(n="05", label="RX-5G 佈局", dir="05-rx5g-layout", guide="GUIDE_RX5G_Layout_IHP",
  title="ch5：IHP SG13G2 的 RX-5G 全晶片佈局——平面規劃、電感互感、DRC／LVS 與佈局後反標",
  short="把 ch4 的接收前端畫成一顆 2600×1760 µm、17 個焊墊的晶片：先估電感互感再擺位，15 個區塊單元＋焊墊、ESD、封環與全晶片繞線，DRC 0 違規、LVS 相符（177 顆元件、76 條網）；佈局後 tt27 重調 V_TUNE 與 Cd／Rd，CG 17.4／17.1 dB（ch4 為 25.3／25.1）、IRR 33.6 dB，ss85／ff−40 只報數字；約 8 dB 增益缺口誠實列出。",
  label_en="RX-5G layout", title_en="ch5: The RX-5G full-chip layout in IHP SG13G2 — floorplan, inductor coupling, DRC/LVS and post-layout back-annotation",
  short_en="The ch4 receiver front end drawn as one 2600 x 1760 um chip with 17 pads: inductor coupling estimated before placement, 15 block cells plus pads, ESD, seal ring and full-chip routing, DRC 0 violations, LVS match (177 devices, 76 nets); after layout V_TUNE and Cd/Rd are retuned at tt27, giving CG 17.4/17.1 dB (ch4: 25.3/25.1) and IRR 33.6 dB, with ss85 / ff-40 as report-only numbers; the gain gap of about 8 dB is stated honestly.",
  tags=["RX-5G","layout","DRC/LVS","post-layout","IHP SG13G2"]),
]
APPX = []   # appendices (same fields as CH); an appendix is shown only once its folder exists in chapters/
APPX = [a for a in APPX if (R/"chapters"/a["dir"]).exists()]

# Planned chapters (title only): they get a tab, a card and a "planned" page.
PLANNED = [
 dict(n="06", title="ch6：（規劃中，選做）延伸——電感 EM 驗證、Monte Carlo、送廠檢查清單", title_en="ch6: (planned, optional) Extensions — inductor EM verification, Monte Carlo, tape-out checklist"),
]

# ---- update log (newest first; Taiwan time UTC+8). Add one line per site update: (time, 中文, English).
UPDATES = [
 ("2026-12-10 22:00",
  "第 5 章上線：IHP RX-5G 全晶片佈局（2600×1760 µm、17 焊墊），DRC 0 違規、LVS 相符（177 顆元件、76 條網）；佈局後 tt27 重調 V_TUNE 與 Cd／Rd，CG 17.4／17.1 dB（ch4 為 25.3／25.1）、IRR 33.6 dB，ss85／ff−40 只報數字；記錄約 8 dB 增益缺口與已知限制（中英文、PDF）；影片製作中",
  "Chapter 5 is online: the IHP RX-5G full-chip layout (2600 x 1760 um, 17 pads) with DRC 0 violations and an LVS match (177 devices, 76 nets); after layout V_TUNE and Cd/Rd are retuned at tt27, giving CG 17.4/17.1 dB (ch4: 25.3/25.1) and IRR 33.6 dB, with ss85 / ff-40 as report-only numbers; documents the gain gap of about 8 dB and the known limitations (Chinese and English, PDF); video in preparation"),
 ("2026-12-10 18:00",
  "第 4 章上線：IHP RX-5G 接收前端系統（LNA＋I/Q 混頻器＋VCO＋正交 LO 鏈，電路層級），tt27 CG 25.3 dB、IIP3 −10.8 dBm、IRR 40 dB，15 角落相位誤差最大 1.83°、VCO 15/15 涵蓋 3.6 GHz；記錄外部審核三項修正與 LO 洩漏對耦合係數 k 的要求（中英文、PDF）；影片製作中",
  "Chapter 4 is online: the IHP RX-5G receiver front-end system (LNA + I/Q mixers + VCO + quadrature LO chain, circuit level) with CG 25.3 dB, IIP3 -10.8 dBm and IRR 40 dB at tt27, a worst-case I/Q phase error of 1.83 deg and the VCO covering 3.6 GHz at 15/15 corners; documents the three fixes from the external review and the LO-leakage requirement on the coupling factor k (Chinese and English, PDF); video in preparation"),
 ("2026-12-10 12:00",
  "第 3 章上線：IHP 1.2 V 疊接 LNA（sg13_lv_nmos），S11 −13.5 dB、S21 17.5 dB、NF 2.00 dB、15/15 製程角落通過，附 SiGe HBT 對照側欄；記錄 PSP103 在 OSDI 下雜訊為 0 的發現，NF 改用外加雜訊模型（中英文、PDF）；影片製作中",
  "Chapter 3 is online: an IHP 1.2 V lv cascode LNA (sg13_lv_nmos) with S11 -13.5 dB, S21 17.5 dB, NF 2.00 dB and 15/15 process corners passing, plus a SiGe HBT side table; documents the finding that PSP103 noise is zero under OSDI, so NF uses an external noise model (Chinese and English, PDF); video in preparation"),
 ("2026-12-09 23:50",
  "第 2 章上線：IHP 佈局、DRC 與 LVS——用 Python 呼叫 PDK 的 KLayout pcell，16 種元件的全元件 LVS 動物園與 LNA 輸入級＋焊墊小區塊，DRC 0 個違規、LVS 相符（中英文、PDF）；影片製作中",
  "Chapter 2 is online: IHP layout, DRC and LVS — PDK KLayout pcells driven from Python, an all-device LVS zoo of 16 device types and an LNA input-stage + pad block, with zero DRC violations and an LVS match (Chinese and English, PDF); video in preparation"),
 ("2026-12-08 14:10",
  "第 1 章影片上線：中文版與英文版（各自配音、內嵌字幕）。網站切到英文時自動播放英文版",
  "Chapter 1 videos are live: a Chinese and an English version, each with its own narration and burned-in subtitles. Switching the site to English plays the English version"),
 ("2026-12-08 13:30",
  "影片改成中、英文各一支（各自內嵌字幕與配音），由每章的雙語腳本自動產生；第 1 章兩個版本已做好（約 11–12 分鐘），等上傳。新增 YouTube 上傳輔助頁 youtube/uploader.html",
  "Videos are now two separate versions per chapter, Chinese and English, each with its own narration and burned-in subtitles, rendered from one bilingual script; both chapter 1 videos (about 11-12 minutes) are rendered and await upload. New YouTube upload helper: youtube/uploader.html"),
 ("2026-12-08 12:30",
  "第 1 章第 7 節補充：說明 IHP 模型就是標準 PSP 103 加上自家參數卡與小修改，所以兩條路線本來就該一樣；新增 7.4 安全工作區（SOA）參數——這是 ADS 內建模型唯一少掉的東西，實測只影響過壓警告、不影響電流",
  "Chapter 1, section 7 expanded: the IHP model is standard PSP 103 plus IHP's own card and small code changes, which is why both routes agree; new 7.4 on the safe-operating-area (SOA) parameters, the one thing ADS's built-in model lacks; measured to affect only over-voltage warnings, never the current"),
 ("2026-12-08 11:05",
  "第 1 章新增第 7 節：同一個 IHP PSP103 模型搬進 Keysight ADS 交叉驗證（Verilog-A 與內建模型兩條路線），與 ngspice 差在 1e-15；抽取流程寫成 docs/MODEL_EXTRACTION_ngspice_to_ADS.md（中英文、PDF 更新）",
  "Chapter 1 gains section 7: the same IHP PSP103 model moved into Keysight ADS for a cross-check (Verilog-A and built-in routes), agreeing with ngspice to 1e-15; the extraction method is written up in docs/MODEL_EXTRACTION_ngspice_to_ADS.md (Chinese and English, PDFs updated)"),
 ("2026-12-07 23:58",
  "網站改用橘紅色 RF 主題（史密斯圖、載波線條、新圖示）；章節依 ch1、ch2、ch3… 順序排列，原 ch0 的 ngspice 網表起點併入 ch3",
  "New orange-and-red RF theme (Smith chart, carrier-wave line, new icon); chapters now run in order ch1, ch2, ch3…, with the former ch0 ngspice-netlist starting point folded into ch3"),
 ("2026-12-07 23:50",
  "第 1 章上線：IHP PDK 元件導覽、PSP103（OSDI）設定、電晶體移植（GF180 nfet_03v3 → IHP lv/hv nmos）與 Xschem 測試電路（中英文、PDF）",
  "Chapter 1 is online: IHP PDK device tour, PSP103 (OSDI) setup, transistor transplant (GF180 nfet_03v3 → IHP lv/hv nmos) and an Xschem testbench (Chinese and English, PDF)"),
 ("2026-12-07 23:21",
  "網站骨架上線；第 1 章製作中", "Site skeleton online; chapter 1 in progress"),
]
UPDATES_JS = [dict(date=d, zh=z, en=e) for d, z, e in UPDATES]

# ---- link only what exists on disk
def exists(p): return (R/p).exists()
def chapter(c, appendix=False):
    base = f"chapters/{c['dir']}/{c['guide']}"
    d = dict(c)
    for k in ("html", "pdf", "md"):
        if exists(f"{base}.{k}"): d[k] = f"{base}.{k}"
        if exists(f"{base}.en.{k}"): d[f"{k}_en"] = f"{base}.en.{k}"
    d["folder"] = f"{REPO_URL}/tree/main/chapters/{c['dir']}"
    d["yt"] = YT_IDS.get(c["n"]) or None
    if YT_IDS_EN.get(c["n"]): d["yt_en"] = YT_IDS_EN[c["n"]]
    # upload metadata written by tools/make_video.py (youtube/upload/chNN/{zh,en}/); read by youtube/uploader.html
    up = {}
    for lang in ("zh", "en"):
        u = R / "youtube" / "upload" / f"ch{c['n']}" / lang
        if (u / "title.txt").exists():
            rd = lambda f: (u / f).read_text(encoding="utf-8").strip() if (u / f).exists() else ""
            up[lang] = dict(title=rd("title.txt"), desc=rd("description.txt"), tags=rd("tags.txt"),
                            video=rd("video_file.txt"), seconds=rd("duration.txt"),
                            thumb=f"youtube/upload/ch{c['n']}/{lang}/thumbnail.png")
            if (u / "subtitles.srt").exists(): up[lang]["srt"] = f"youtube/upload/ch{c['n']}/{lang}/subtitles.srt"
    if up: d["yt_up"] = up
    if appendix: d["appendix"] = True
    return d

site = dict(repo=REPO_URL, pages=PAGES, feed=FEED, follow_it=FOLLOW_IT_URL, planned=PLANNED,
            updates=UPDATES_JS, last_update=UPDATES[0][0],
            chapters=[chapter(c) for c in CH] + [chapter(a, True) for a in APPX],
            usage={})   # Claude-usage data: empty hides the usage section; fill it (and c["usage"]) to bring it back
(R/"site-data.js").write_text("window.SITE = " + json.dumps(site, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")

# ---- docs/CHANGELOG.md
(R/"docs").mkdir(exist_ok=True)
(R/"docs"/"CHANGELOG.md").write_text("# 更新紀錄 · Update log\n\n時間為台灣時間（UTC+8），最新在上。Taiwan time (UTC+8), newest first. Generated by `tools/build_site_data.py`.\n\n"
    "| 時間 Time | 更新內容 | What changed |\n|---|---|---|\n" + "".join(f"| {d} | {z} | {e} |\n" for d, z, e in UPDATES), encoding="utf-8")

# ---- feed.xml (RSS 2.0): one item per UPDATES line, English title, Chinese + English body
TW = timezone(timedelta(hours=8))
def rfc822(d): return format_datetime(datetime.strptime(d, "%Y-%m-%d %H:%M").replace(tzinfo=TW))
items = "".join(f"""  <item>
   <title>{xe(e)}</title>
   <link>{PAGES}#updates</link>
   <guid isPermaLink="false">ihp-sg13g2-practice-{d.replace(' ', 'T')}</guid>
   <pubDate>{rfc822(d)}</pubDate>
   <description>{xe(e + ' / ' + z)}</description>
  </item>
""" for d, z, e in UPDATES)
(R/"feed.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>IHP SG13G2 PDK Practice — updates</title>
  <link>{PAGES}</link>
  <atom:link href="{FEED}" rel="self" type="application/rss+xml"/>
  <description>New chapters and site changes of IHP SG13G2 PDK Practice, an RF chip flow with open-source tools. IHP SG13G2 PDK 實作練習的新章節與網站更新。</description>
  <language>en</language>
  <lastBuildDate>{rfc822(UPDATES[0][0])}</lastBuildDate>
{items} </channel>
</rss>
""", encoding="utf-8")
print("ok:", [c["n"] for c in site["chapters"]], "files linked:", {c["n"]: [k for k in ("html","pdf","md","html_en","pdf_en","md_en") if k in c] for c in site["chapters"]})
