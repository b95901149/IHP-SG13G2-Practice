"""k between the placed inductors (Neumann, kextract.py) -> data/top_k.json     python tools/top_k.py"""
import json
import math
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
import kextract as kx  # noqa: E402

IND = dict(Lg=("inductor2", 10, 2.1, 226.39, 3), Ld=("inductor2", 10, 2.1, 217.33, 3), Ls=("inductor2", 12, 2.1, 132.1, 1),
           LT=("inductor3", 6, 2.1, 97.82, 4))
CELL = dict(Lg="ind_lg", Ld="ind_ld", Ls="ind_ls", LT="ind_lt")
info = json.load(open(os.path.join(R, "data", "top_info.json")))["inst"]
inds = {}
for n, kind in IND.items():
    i = info[n]
    pj = json.load(open(os.path.join(R, "data", "blocks", CELL[n] + ".json")))
    xs = [p["x"] for p in pj["ports"] if p["net"] in ("a", "b")]
    ox_cell = sum(xs) / len(xs)
    x, y = ox_cell, 20.0
    if i["mir"]:
        y = -y
    a = math.radians(90 * i["rot"])
    cx, cy = x * math.cos(a) - y * math.sin(a) + i["ox"], x * math.sin(a) + y * math.cos(a) + i["oy"]
    inds[n] = kx.centerline(*kind, origin=(cx, cy), rot=90.0 * i["rot"], mirror=bool(i["mir"]))
    print(n, "centre", [round(v, 1) for v in inds[n]["center"]], "bbox", [round(v, 1) for v in inds[n]["bbox"]])
L = {n: kx.pcell_L(*IND[n][1:]) for n in IND}
Lh = L["LT"] / (2 * (1 + 0.85))
W = {n: kx.Wire(i["loop"], 10.0) for n, i in inds.items()}
wl, wa, wb = kx.Wire(inds["LT"]["loop"], 10.0), kx.Wire(inds["LT"]["a"], 10.0), kx.Wire(inds["LT"]["b"], 10.0)
k = {}
for n in ("Lg", "Ld", "Ls"):
    k["LT-" + n] = kx.mutual(wl, W[n]) / math.sqrt(L["LT"] * L[n])
    k["LTa-" + n] = kx.mutual(wa, W[n]) / math.sqrt(Lh * L[n])
    k["LTb-" + n] = kx.mutual(wb, W[n]) / math.sqrt(Lh * L[n])
for a_, b_ in (("Lg", "Ld"), ("Lg", "Ls"), ("Ld", "Ls")):
    k[a_ + "-" + b_] = kx.mutual(W[a_], W[b_]) / math.sqrt(L[a_] * L[b_])
k = {a: float("%.3g" % b) for a, b in k.items()}
json.dump(dict(k=k, L_pH={n: round(v * 1e12, 1) for n, v in L.items()}), open(os.path.join(R, "data", "top_k.json"), "w"), indent=1)
print(json.dumps(k, indent=1))
print("max |k(LT-L*)| = %.5f" % max(abs(v) for a, v in k.items() if a.startswith("LT")))
