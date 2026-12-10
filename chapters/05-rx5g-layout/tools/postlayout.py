#!/usr/bin/env python3
"""postlayout.py - ch5 W5d: tt27 post-layout full chain: before / after one Cd,Rd (+V_TUNE) retune pass.  Output data/postlayout_tt27.json."""
import json, sys, copy
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; CH = HERE.parent; DATA = CH / "data"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(CH.parent / "04-rx5g-system" / "tools")); sys.path.insert(0, str(CH.parent / "03-lna-design" / "tools"))
import rx, rxsim, fullchain as fc, backannot as ba, dsp

P0 = rx.params()
VT0 = json.load(open(CH.parent / "04-rx5g-system" / "logs" / "stage_vt.json"))["vtune_3p6_tt27"]
rows = ba.net_table()
cards, kv = ba.kcards(P0)
orig = rx.top
rx.top = lambda *a, **k: ba.patch(orig(*a, **k), rows)
PINS = [-35.0, -30.0, -25.0]
KEYS = ("cg_i_db", "cg_q_db", "phase_err_deg", "irr_db", "flo_ghz", "lo_leak_rfpad_dbm", "i_vdd33_ma", "tank_amp_se")


def point(P, vt, r=None):
    r = r or fc.simulate(P, vt, [(3.5e9, -40)], 300e-9, extra=cards)
    t, c = fc.cols(r)
    amp = float(np.ptp(c[4][t > 200e-9]) / 2)
    if amp < 0.05:
        return dict(osc=False, tank_amp=amp, err=rxsim.errs(r, 4)), r
    flo = fc.lo_freq_zc(t, c[4] - c[5], 200e-9, 300e-9)
    if flo < 3.52e9:
        return dict(osc=True, flo_ghz=flo / 1e9, tank_amp_se=amp, cg_i_db=None, cg_q_db=None, note="LO below RF+20MHz: IF tone not measurable"), r
    out, _, _ = fc.measure_cg(P, vt, r=r, swsoa=False, extra=cards)
    return dict(osc=True, **{k: out[k] for k in KEYS}), r


def iip3(P, vt):
    try:
        rows_, res = fc.tones_iip3(P, vt, PINS, extra=None) if False else fc.tones_iip3(P, vt, PINS)
        return res
    except Exception as e:
        return f"fail {e!r}"[:200]


def main():
    res = dict(k_max_LT=json.load(open(DATA / "top_k.json")), K_spice=kv)
    P = copy.deepcopy(P0)
    vt = VT0
    b, _ = point(P, vt)
    res["lo_at_ch4_vtune"] = b
    if not b["osc"]:
        print("NO OSC", b); return
    f = b["flo_ghz"] * 1e9
    slope = 0.48e9
    for _ in range(3):      # V_TUNE re-bisect (secant with the ch4 slope), at most 3 sims
        if abs(f - 3.6e9) < 8e6 and b.get("cg_i_db") is not None:
            break
        vt = vt + (3.6e9 - f) / slope
        b, _ = point(P, vt)
        if not b["osc"]:
            print("NO OSC after vt", b); return
        f = b["flo_ghz"] * 1e9
    res["before_retune"] = b
    res["V_TUNE"] = vt
    json.dump(res, open(DATA / "postlayout_tt27.json", "w"), indent=1, default=str)
    res["before_retune"]["iip3_dbm"] = str(iip3(P, vt))
    # one Cd/Rd pass: 4 variants in parallel
    base = P["lna"]
    var = [(base["cd"] - 0.6, base["rd"]), (base["cd"] - 1.2, base["rd"]), (base["cd"] - 0.6, base["rd"] * 1.2), (base["cd"] - 1.2, base["rd"] * 1.2)]
    jobs, Ps = [], []
    for cd, rd in var:
        Pi = copy.deepcopy(P0); Pi["lna"]["cd"], Pi["lna"]["rd"] = cd, rd; Ps.append(Pi)
        jobs.append(dict(body=fc.deck(Pi, vt, [(3.5e9, -40)], 300e-9, extra=cards), corner="mos_tt@27", swsoa=False, name="rt"))
    runs = rxsim.run_many(jobs)
    cand = []
    for (cd, rd), Pi, r in zip(var, Ps, runs):
        m, _ = point(Pi, vt, r=r)
        m.update(cd=cd, rd=rd)
        cand.append((m, Pi))
    res["retune_candidates"] = [m for m, _ in cand]
    ok = [(min(m["cg_i_db"], m["cg_q_db"]), m, Pi) for m, Pi in cand if m["osc"] and m.get("cg_i_db") is not None]
    _, best, Pb = max(ok, key=lambda x: x[0])
    best["iip3_dbm"] = str(iip3(Pb, vt))
    res["after_retune"] = best
    res["Cd"], res["Rd"] = best["cd"], best["rd"]
    json.dump(res, open(DATA / "postlayout_tt27.json", "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("before_retune", "after_retune", "Cd", "Rd", "V_TUNE")}, default=str)[:1500])


main()
