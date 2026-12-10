#!/usr/bin/env python3
"""postlayout_corners.py - ch5 W5d report-only corners (ss85, ff-40): post-layout RC+L+k deck with the tt27 retune
(Cd, Rd from data/postlayout_tt27.json); V_TUNE re-bisected per corner (<= 4 sims), then CG / phase / IRR / leak / IIP3.
Usage: python3 postlayout_corners.py mos_ss@85   -> data/postlayout_<tag>.json"""
import json, sys, copy
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; CH = HERE.parent; DATA = CH / "data"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(CH.parent / "04-rx5g-system" / "tools")); sys.path.insert(0, str(CH.parent / "03-lna-design" / "tools"))
import rx, rxsim, fullchain as fc, backannot as ba

CORNER = sys.argv[1]
TAG = CORNER.replace("mos_", "").replace("@", "").replace("-", "m")
tt = json.load(open(DATA / "postlayout_tt27.json"))
P = rx.params(); P["lna"]["cd"], P["lna"]["rd"] = tt["Cd"], tt["Rd"]
rows = ba.net_table(); cards, kv = ba.kcards(P)
orig = rx.top
rx.top = lambda *a, **k: ba.patch(orig(*a, **k), rows)
KEYS = ("cg_i_db", "cg_q_db", "phase_err_deg", "irr_db", "flo_ghz", "lo_leak_rfpad_dbm", "i_vdd12_ma", "i_vdd33_ma", "tank_amp_se")


def point(vt):
    r = fc.simulate(P, vt, [(3.5e9, -40)], 300e-9, corner=CORNER, swsoa=False, extra=cards)
    t, c = fc.cols(r)
    amp = float(np.ptp(c[4][t > 200e-9]) / 2)
    if amp < 0.05:
        return dict(osc=False, tank_amp_se=amp, err=rxsim.errs(r, 4)), r
    flo = fc.lo_freq_zc(t, c[4] - c[5], 200e-9, 300e-9)
    if flo < 3.52e9:
        return dict(osc=True, flo_ghz=flo / 1e9, tank_amp_se=amp, cg_i_db=None), r
    out, _, _ = fc.measure_cg(P, vt, r=r, corner=CORNER, swsoa=False, extra=cards)
    return dict(osc=True, **{k: out[k] for k in KEYS}), r


res = dict(corner=CORNER, Cd=tt["Cd"], Rd=tt["Rd"], deck="post-layout RC+L+k (backannot.py), tt27 retune values", steps=[])
vt = tt["V_TUNE"]; slope = 0.48e9
b, _ = point(vt); res["steps"].append(dict(vtune=vt, **b))
for _ in range(3):
    if not b["osc"] or (abs(b["flo_ghz"] * 1e9 - 3.6e9) < 8e6 and b.get("cg_i_db") is not None):
        break
    vt = vt + (3.6e9 - b["flo_ghz"] * 1e9) / slope
    b, _ = point(vt); res["steps"].append(dict(vtune=vt, **b))
res["V_TUNE"], res["result"] = vt, b
json.dump(res, open(DATA / f"postlayout_{TAG}.json", "w"), indent=1, default=str)
if b["osc"] and b.get("cg_i_db") is not None:
    try:
        _, ip = fc.tones_iip3(P, vt, [-35.0, -30.0, -25.0], corner=CORNER)
        res["iip3"] = ip
    except Exception as e:
        res["iip3"] = f"fail {e!r}"[:200]
json.dump(res, open(DATA / f"postlayout_{TAG}.json", "w"), indent=1, default=str)
print(TAG, json.dumps(dict(V_TUNE=vt, **b), default=str))
