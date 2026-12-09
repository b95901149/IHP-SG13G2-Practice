#!/usr/bin/env python3
"""Render one chapter's narrated video in one language — runs inside WSL Ubuntu.

Plan (docs/PLAN.md §6): the Chinese and the English video are two independent videos, each with its own
narration and burned-in subtitles, rendered from one bilingual script (chapters/NN-*/tools/video_script.py).
Same method as the GF180 course: one scene = one picture + title; one sentence = one subtitle + one TTS clip;
ffmpeg joins the clips. Each language keeps its own pace (no cross-language timing alignment).

usage:   /root/.venvs/tts/bin/python tools/make_video.py --chapter 01 --lang zh      (or --lang en)
         --frames-only   render preview frames only (no TTS / ffmpeg), into youtube/videos/_preview/
outputs: youtube/upload/chNN/<lang>/<slug>_<lang>.mp4   (git-ignored; previews in youtube/videos/_preview/)
         youtube/upload/chNN/<lang>/{subtitles.srt, thumbnail.png, title.txt, description.txt, tags.txt}
needs:   ffmpeg (apt), edge-tts + pillow (python3 -m venv /root/.venvs/tts; pip install edge-tts pillow).
         edge-tts sends the narration text to Microsoft's online TTS service.
env:     TTS_VOICE_ZH (zh-TW-HsiaoChenNeural)  TTS_VOICE_EN (en-US-AndrewNeural)  TTS_RATE (+0%)
"""
from __future__ import annotations

import argparse
import importlib.util
import math
import os
import re
import shutil
import subprocess
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://b95901149.github.io/IHP-SG13G2-Practice/"
REPO = "https://github.com/b95901149/IHP-SG13G2-Practice"
W, H = 1920, 1080
TOP, BOTTOM = 96, 160
VOICES = {"zh": os.environ.get("TTS_VOICE_ZH", "zh-TW-HsiaoChenNeural"),
          "en": os.environ.get("TTS_VOICE_EN", "en-US-AndrewNeural")}
RATE = os.environ.get("TTS_RATE", "+0%")
EDGE_TTS = os.environ.get("EDGE_TTS") or shutil.which("edge-tts") or "/root/.venvs/tts/bin/edge-tts"
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
FONTS = {"zh": ("/mnt/c/Windows/Fonts/msjhbd.ttc", "/mnt/c/Windows/Fonts/msjh.ttc"),
         "en": ("/mnt/c/Windows/Fonts/segoeuib.ttf", "/mnt/c/Windows/Fonts/segoeui.ttf")}
FALLBACK = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
# site theme (assets/site.css): --ac #c2410c, --rf #c81e1e, dark background #120e0c
AC, RF, BG = (194, 65, 12), (200, 30, 30), (18, 14, 12)
INK, SOFT, LINE = (255, 255, 255), (255, 205, 180), (96, 72, 60)
SECTION_NAME = {"zh": {"0": "開場", "1": "準備環境", "2": "SG13G2 是什麼製程", "3": "快速找元件", "4": "快速查電晶體參數",
                       "5": "電晶體移植", "6": "Xschem 測試電路", "7": "ADS 交叉驗證", "9": "總結"},
                "en": {"0": "Intro", "1": "Prepare the environment", "2": "What SG13G2 is", "3": "Find a device",
                       "4": "Transistor parameters", "5": "Transistor transplant", "6": "Xschem testbench",
                       "7": "ADS cross-check", "9": "Summary"}}


class Ctx:
    def __init__(self, lang: str):
        self.lang = lang
        b, r = FONTS[lang]
        if not Path(b).exists():
            b, r = FALLBACK
        self.fb, self.fr = b, r
        self.cjk = ("/mnt/c/Windows/Fonts/msjhbd.ttc", "/mnt/c/Windows/Fonts/msjh.ttc")

    def font(self, size, bold=False, cjk=False):
        b, r = (self.cjk if cjk and Path(self.cjk[0]).exists() else (self.fb, self.fr))
        return ImageFont.truetype(b if bold else r, size)


NO_START = set("，。、；：？！）」』,.;:?!)%")


def wrap(text, fnt, width, draw):
    toks = re.findall(r"[A-Za-z0-9_./:\\\-+=*@%·×'’]+|\s+|.", text)
    lines, cur = [], ""
    for t in toks:
        if draw.textlength(cur + t, font=fnt) > width and cur.strip():
            if t[0] in NO_START:
                cur += t
                continue
            lines.append(cur.rstrip())
            cur = t.lstrip()
        else:
            cur += t
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def gradient_bar(im, box, c0, c1):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    for x in range(x0, x1):
        t = (x - x0) / max(1, x1 - x0 - 1)
        d.line([(x, y0), (x, y1 - 1)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c0, c1)))


def carrier(d, y, x0, x1, amp, period, color, width=3):
    pts = [(x, y + amp * math.sin(2 * math.pi * (x - x0) / period)) for x in range(x0, x1, 4)]
    d.line(pts, fill=color, width=width)


def draw_table(im, ctx, rows, area):
    d = ImageDraw.Draw(im)
    ax0, ay0, ax1, ay1 = area
    aw, ah = ax1 - ax0, ay1 - ay0
    ncol = len(rows[0])
    cjk = ctx.lang == "zh"
    if cjk:  # Microsoft JhengHei lacks these two glyphs
        rows = [[str(c).replace("≈", "~").replace("−", "-") for c in r] for r in rows]
    for fs in range(56, 20, -2):
        f, fbold = ctx.font(fs, cjk=cjk), ctx.font(fs, True, cjk=cjk)
        pad = int(fs * 0.7)
        colw = [int(max(d.textlength(str(r[c]), font=fbold if (i == 0 or c == 0) else f) for i, r in enumerate(rows))) + 2 * pad
                for c in range(ncol)]
        rowh = int(fs * 1.9)
        if sum(colw) <= aw and rowh * len(rows) <= ah:
            break
    tw, th = sum(colw), rowh * len(rows)
    x0, y0 = ax0 + (aw - tw) // 2, ay0 + (ah - th) // 2
    for i, r in enumerate(rows):
        y = y0 + i * rowh
        if i == 0:
            gradient_bar(im, (x0, y, x0 + tw, y + rowh), AC, RF)
        else:
            d.rectangle((x0, y, x0 + tw, y + rowh), fill=(34, 27, 23) if i % 2 else (26, 21, 18))
        x = x0
        for c, cell in enumerate(r):
            fnt = fbold if (i == 0 or c == 0) else f
            col = INK if i == 0 else (SOFT if c == 0 else (235, 228, 222))
            d.text((x + pad, y + rowh / 2), str(cell), font=fnt, fill=col, anchor="lm")
            x += colw[c]
    d.rectangle((x0, y0, x0 + tw, y0 + th), outline=LINE, width=2)


def frame(ctx, chdir, meta, pic, title, subtitle, path):
    lang = ctx.lang
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    gradient_bar(im, (0, 0, W, TOP), AC, RF)
    d.text((40, TOP // 2), title, font=ctx.font(46, True), fill=INK, anchor="lm")
    d.text((W - 40, TOP // 2), meta["tag"][lang], font=ctx.font(28), fill=(255, 225, 210), anchor="rm")
    area = (40, TOP + 24, W - 40, H - BOTTOM - 20)
    if pic is None:
        d.text((W // 2, H // 2 - 110), title, font=ctx.font(84, True), fill=INK, anchor="mm")
        d.text((W // 2, H // 2 + 10), meta["card_sub"], font=ctx.font(42), fill=SOFT, anchor="mm")
        carrier(d, H // 2 + 120, 360, W - 360, 26, 120, AC, 4)
    elif isinstance(pic, tuple) and pic[0] == "table":
        draw_table(im, ctx, pic[1][lang], area)
    else:
        src = Image.open(chdir / pic).convert("RGB")
        aw, ah = area[2] - area[0], area[3] - area[1]
        s = min(aw / src.width, ah / src.height, 2.4)
        nw, nh = int(src.width * s), int(src.height * s)
        src = src.resize((nw, nh), Image.LANCZOS)
        x0, y0 = area[0] + (aw - nw) // 2, area[1] + (ah - nh) // 2
        im.paste(src, (x0, y0))
        d.rectangle((x0 - 2, y0 - 2, x0 + nw + 1, y0 + nh + 1), outline=LINE, width=2)
    # subtitle band (always reserved, so pictures never sit under the burned-in text)
    d.rectangle((0, H - BOTTOM, W, H), fill=(0, 0, 0))
    d.line([(0, H - BOTTOM), (W, H - BOTTOM)], fill=AC, width=3)
    for fs in (42, 38, 34):
        fnt = ctx.font(fs)
        lines = wrap(subtitle, fnt, W - 160, d)
        if len(lines) <= 2:
            break
    lh = int(fs * 1.35)
    y = H - BOTTOM + (BOTTOM - lh * len(lines)) // 2 + lh // 2
    for ln in lines:
        d.text((W // 2, y), ln, font=fnt, fill=INK, anchor="mm")
        y += lh
    im.save(path)


def thumbnail(ctx, meta, path):
    tw, th = 1280, 720
    im = Image.new("RGB", (tw, th), BG)
    d = ImageDraw.Draw(im)
    gradient_bar(im, (0, 0, tw, 18), AC, RF)
    gradient_bar(im, (0, th - 18, tw, th), AC, RF)
    # Smith-chart hint on the right
    cx, cy, r = 1010, 360, 230
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(80, 52, 40), width=4)
    for k in (0.33, 0.6, 0.8):
        rr = r * (1 - k)
        d.ellipse((cx + r - 2 * rr, cy - rr, cx + r, cy + rr), outline=(80, 52, 40), width=3)
    d.line([(cx - r, cy), (cx + r, cy)], fill=(80, 52, 40), width=3)
    carrier(d, 600, 70, 760, 14, 70, AC, 4)
    l1, l2, l3 = meta["thumb"][ctx.lang]
    d.text((70, 150), l1, font=ctx.font(92, True), fill=INK, anchor="lm")
    y = 270
    for ln in wrap(l2, ctx.font(54, True), 820, d):
        d.text((70, y), ln, font=ctx.font(54, True), fill=SOFT, anchor="lm")
        y += 72
    d.rounded_rectangle((70, y + 20, 70 + d.textlength(l3, font=ctx.font(40, True)) + 48, y + 92), 14, fill=RF)
    d.text((94, y + 56), l3, font=ctx.font(40, True), fill=INK, anchor="lm")
    im.save(path)


def spoken(text, rules):
    for a, b in rules:
        text = re.sub(a, b, text)
    return text


def wav_seconds(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def tts(jobs, outdir, voice):
    """One mp3 per sentence via the edge-tts CLI (4 in parallel, retried), converted to wav for timing."""
    outdir.mkdir(parents=True, exist_ok=True)

    def one(job):
        i, text = job
        mp3, wav = outdir / f"{i}.mp3", outdir / f"{i}.wav"
        for attempt in range(6):
            r = subprocess.run([EDGE_TTS, "--voice", voice, f"--rate={RATE}", "--text", text, "--write-media", str(mp3)],
                               capture_output=True, text=True)
            if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 1000:
                break
            time.sleep(2 + 3 * attempt)
        else:
            raise SystemExit(f"edge-tts failed for {i} ({voice}): {r.stderr[-400:]}")
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "48000", "-ac", "1", str(wav)], check=True)

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, jobs))


def ts_srt(x):
    h, r = divmod(x, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)) % 1000:03d}"


def ts_yt(x):
    m, s = divmod(int(x), 60)
    return f"{m:02d}:{s:02d}"


def section_of(title, idx, last):
    m = re.match(r"(\d+)\.", title)
    return m.group(1) if m else ("0" if idx == 0 else ("9" if idx == last else None))


def description(meta, lang, chapters):
    if lang == "zh":
        head = [meta["summary"]["zh"], "",
                f"📄 PDF 教材：{SITE}{meta['pdf']['zh']}", f"📄 English PDF: {SITE}{meta['pdf']['en']}",
                f"教材本文與程式：{REPO}/tree/main/{meta['dir']}", "",
                f"📚 完整課程與原始碼：{REPO}", f"🌐 課程網頁（可切換中英文，英文介面播放英文版影片）：{SITE}", "", "⏱ 章節"]
        tail = ["",
                "⚠️ 關於這支影片：本系列由作者在 Claude Code（Claude Opus 5.5）協助下完成，作者的角色是審核 AI 產出的內容。"
                "目標是熟悉整套開源工具鏈（IHP SG13G2 PDK、OpenVAF、ngspice、Xschem），不是做出高性能的晶片，數據請當作學習範例。",
                "🔊 旁白為 AI 合成語音（Microsoft Edge neural TTS，zh-TW），字幕直接內嵌在畫面上。本片另有英文配音版。", "",
                meta["hashtags"]["zh"]]
    else:
        head = [meta["summary"]["en"], "",
                f"📄 PDF guide: {SITE}{meta['pdf']['en']}", f"📄 Chinese PDF: {SITE}{meta['pdf']['zh']}",
                f"Guide and code: {REPO}/tree/main/{meta['dir']}", "",
                f"📚 Full course and source: {REPO}", f"🌐 Course site (switch to English to get this version): {SITE}", "",
                "⏱ Chapters"]
        tail = ["",
                "⚠️ About this video: the series was made with the help of Claude Code (Claude Opus 5.5); the author's role is "
                "to review what the AI produced. The goal is to learn the open-source tool chain (IHP SG13G2 PDK, OpenVAF, "
                "ngspice, Xschem), not to build a high-performance chip; treat the numbers as learning examples.",
                "🔊 Narration is an AI-generated voice (Microsoft Edge neural TTS, en-US); subtitles are burned into the picture."
                " A Chinese-narrated version of this video is also available.", "",
                meta["hashtags"]["en"]]
    return "\n".join(head + [f"{ts_yt(t)} {name}" for t, name in chapters] + tail) + "\n"


def load_script(chapter):
    chdir = next(p for p in (ROOT / "chapters").glob(f"{chapter}-*") if p.is_dir())
    spec = importlib.util.spec_from_file_location("video_script", chdir / "tools" / "video_script.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return chdir, mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", default="01")
    ap.add_argument("--lang", choices=("zh", "en"), required=True)
    ap.add_argument("--frames-only", action="store_true")
    a = ap.parse_args()
    lang = a.lang
    chdir, S = load_script(a.chapter)
    meta, scenes = S.META, S.SCENES
    # a chapter script may define its own YouTube chapter names; otherwise use the chapter-1 dict above
    section_name = getattr(S, "SECTION_NAME", None) or SECTION_NAME
    spoken_rules = getattr(S, "SPOKEN", {}).get(lang, [])
    # a script may be single-language (e.g. ch2 is Chinese-only): fail early with a clear message
    missing = [t["zh"] if "zh" in t else str(t) for _, t, _ in scenes if lang not in t]
    missing += [str(i) for i, (_, _, tx) in enumerate(scenes) if lang not in tx]
    if missing or lang not in meta.get("yt_title", {}):
        raise SystemExit(f"chapter {a.chapter} has no '{lang}' version in its video_script.py "
                         f"({len(missing)} scene title/narration entries missing); add '{lang}' text or render another --lang")
    ctx = Ctx(lang)
    up = ROOT / "youtube" / "upload" / f"ch{a.chapter}" / lang
    vids = ROOT / "youtube" / "videos"
    up.mkdir(parents=True, exist_ok=True)
    vids.mkdir(parents=True, exist_ok=True)
    thumbnail(ctx, meta, up / "thumbnail.png")
    work = Path("/root/.cache/ihp_video") / f"{meta['slug']}_{lang}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    items = []
    for si, (pic, title, text) in enumerate(scenes):
        for k, s in enumerate(text[lang]):
            items.append((f"{si:02d}_{k}", si, pic, title[lang], s, k == len(text[lang]) - 1))
    if a.frames_only:
        pv = vids / "_preview"
        pv.mkdir(exist_ok=True)
        for i, si, pic, title, s, _ in items:
            if i.endswith("_0"):
                frame(ctx, chdir, meta, pic, title, s, pv / f"{lang}_{i}.png")
        print("frames ->", pv)
        return
    tts([(it[0], spoken(it[4], spoken_rules)) for it in items], work / "wav", VOICES[lang])
    seg_list, srt, chapters, t0, seen = [], [], [], 0.0, set()
    last = len(scenes) - 1
    for n, (i, si, pic, title, s, end_of_scene) in enumerate(items):
        sec = section_of(title, si, last)
        if sec is not None and sec not in seen:
            seen.add(sec)
            chapters.append((t0, section_name[lang].get(sec, title)))
        png = work / f"{i}.png"
        frame(ctx, chdir, meta, pic, title, s, png)
        dur = wav_seconds(work / "wav" / f"{i}.wav") + (0.8 if end_of_scene else 0.4)
        seg = work / f"{i}.mp4"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-framerate", "25", "-i", str(png),
                        "-i", str(work / "wav" / f"{i}.wav"), "-af", "apad", "-t", f"{dur:.3f}", "-c:v", "libx264",
                        "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "25", "-c:a", "aac", "-b:a", "160k",
                        "-ar", "48000", "-ac", "2", str(seg)], check=True)
        seg_list.append(f"file '{seg.as_posix()}'")
        srt.append(f"{n + 1}\n{ts_srt(t0)} --> {ts_srt(t0 + dur - 0.2)}\n{s}\n")
        if si in meta.get("preview_scenes", []) and i.endswith("_0"):
            pv = vids / "_preview"
            pv.mkdir(exist_ok=True)
            shutil.copy(png, pv / f"{lang}_{i}.png")
        t0 += dur
    (work / "list.txt").write_text("\n".join(seg_list), encoding="utf-8")
    mp4 = up / f"{meta['slug']}_{lang}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"),
                    "-c", "copy", "-movflags", "+faststart", str(mp4)], check=True)
    (up / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    (up / "title.txt").write_text(meta["yt_title"][lang], encoding="utf-8")
    (up / "tags.txt").write_text(meta["tags"][lang], encoding="utf-8")
    (up / "description.txt").write_text(description(meta, lang, chapters), encoding="utf-8")
    (up / "video_file.txt").write_text(mp4.name, encoding="utf-8")
    (up / "duration.txt").write_text(f"{t0:.1f}", encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(f"{mp4}  {t0:.1f} s  {mp4.stat().st_size / 1e6:.1f} MB  {len(items)} subtitles / {len(scenes)} scenes")


if __name__ == "__main__":
    main()
