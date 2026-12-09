#!/usr/bin/env python3
"""Render a text file as a terminal-style PNG:  term.py in.txt out.png "title" [width_px=1600]"""
import sys
from PIL import Image, ImageDraw, ImageFont

src, dst, title = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
lines = open(src, encoding="utf-8").read().rstrip("\n").split("\n")
lines = [l if len(l) <= 110 else l[:107] + "..." for l in lines]
FS = 26
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", FS)
lh = FS + 8
H = 70 + lh * len(lines) + 30
im = Image.new("RGB", (W, H), "#1e1e1e")
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 44], fill="#333333")
for i, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
    d.ellipse([16 + i * 30, 12, 34 + i * 30, 30], fill=c)
d.text((130, 8), title, font=font, fill="#cccccc")
y = 62
for l in lines:
    col = "#d4d4d4"
    if l.startswith("$"):
        col = "#7ec699"
    elif "CLEAN" in l or "MATCH" in l.upper() and "MISMATCH" not in l:
        col = "#4ec9b0"
    elif "MISMATCH" in l or "violation" in l.lower() and " 0 violation" not in l:
        col = "#f9c74f"
    d.text((20, y), l, font=font, fill=col)
    y += lh
im.save(dst)
print("term", dst, im.size)
