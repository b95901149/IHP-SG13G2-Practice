"""corners.py - W4c: all 15 corners in ONE background pass.
  1) VCO sweep of the whole receiver (10 V_TUNE x 15 corners)  2) refine V_TUNE for 3.600 GHz (2 more points per corner)
  3) per corner: single-tone full chain (-40 dBm, swsoa) + two-tone (-45/-40 dBm per tone) -> CG_I/Q, amp ratio, phase err, IRR, f_LO, currents,
     lv peak voltages, LO-gate peaks, hv SOA by device, IIP3 -> data/ch4_corners.json, img/corners_summary.png
"""
import json, sys, time
from collections import Counter
from pathlib import Path
import numpy as np
import rx, rxsim, vco_tb, vco_corners, fullchain as F, lin_tb, sim, dsp

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"; IMG = HERE.parent / "img"
CORNERS = [c["name"] for c in sim.ALL_CORNERS]
PINS = [-45.0, -40.0]


def refine_vt(P, summ):
    jobs, meta = [], []
    for c in CORNERS:
        v0 = summ[c]["vtune_3p6"]
        if v0 is None:
            continue
        for dv in (-0.04, 0.04):
            jobs.append(dict(body=vco_tb.bench(P, v0 + dv, tstop=vco_corners.TSTOP), corner=c, swsoa=False, name="vr")); meta.append((c, v0 + dv))
    res = rxsim.run_many(jobs, workers=30)
    pts = {}
    for (c, vt), r in zip(meta, res):
        d = vco_tb.analyse(r, vco_corners.TSTOP * 0.55)
        pts.setdefault(c, []).append((vt, d["f"]))
        rxsim.cleanup(r)
    out = {}
    for c, p in pts.items():
        (v1, f1), (v2, f2) = p
        out[c] = float(v1 + (3.6e9 - f1) * (v2 - v1) / (f2 - f1)) if f1 > 1e9 and f2 > 1e9 and f1 != f2 else summ[c]["vtune_3p6"]
    return out


def one_tone_metrics(P, vt, c, r):
    out, r, (t, cc) = F.measure_cg(P, vt, corner=c, r=r)
    m = (t >= 100e-9)
    out["lv_peaks"] = dict(m2_drain_pk=float(np.max(cc[12][m])), m1_drain_pk=float(np.max(cc[13][m])), m1_gate_pk=float(np.max(cc[14][m])))
    out["lo_gate_pk_v"] = float(max(np.max(cc[k][m]) for k in (8, 9, 10, 11)))
    out["lo_gate_min_v"] = float(min(np.min(cc[k][m]) for k in (8, 9, 10, 11)))
    lv, hv, dev = Counter(), Counter(), Counter()
    for it in r["soa"]["items"]:
        (lv if "lv_" in it["device"] else hv)[it["type"]] += it["count"]
        if it["type"] != "vdb" and "lv_" not in it["device"]:
            dev[f"{it['device']}:{it['type']}"] += it["count"]
    out["soa"] = dict(lv=dict(lv), hv=dict(hv), hv_nonvdb_by_device=dict(dev), lv_total=sum(lv.values()))
    rxsim.cleanup(r)
    return out


def main():
    P = rx.params()
    t0 = time.time()
    summ, dt = vco_corners.run(P)
    ncov = sum(v["covers_3p6"] for v in summ.values())
    json.dump(dict(vts=vco_corners.VTS, tstop_s=vco_corners.TSTOP, corners=summ, covered=f"{ncov}/15", elapsed_s=dt,
                   method="free-running transient per (corner, V_TUNE) of the whole receiver without RF"), open(DATA / "vco_corners.json", "w"), indent=1)
    print("vco sweep", ncov, "/15", f"{dt:.0f}s", flush=True)
    vts = refine_vt(P, summ)
    print("refined vt", {c: round(v, 4) for c, v in vts.items()}, flush=True)
    jobs, meta = [], []
    for c in CORNERS:
        vt = vts[c]
        jobs.append(dict(body=F.deck(P, vt, [(F.F_RF, -40.0)], 300e-9, corner=c), corner=c, swsoa=True, name="c1")); meta.append((c, "one", None))
        for p in PINS:
            jobs.append(dict(body=F.deck(P, vt, [(3.49e9, p), (3.51e9, p)], 300e-9, corner=c), corner=c, swsoa=False, name="c2")); meta.append((c, "two", p))
    res = rxsim.run_many(jobs, workers=32)
    out = {c: dict(vtune=vts[c], two=[]) for c in CORNERS}
    for (c, kind, p), r in zip(meta, res):
        if kind == "one":
            out[c].update(one_tone_metrics(P, vts[c], c, r))
        else:
            t, cc = F.cols(r)
            ts, te = 300e-9 - 200e-9, 300e-9
            flo = F.lo_freq_zc(t, cc[4] - cc[5], ts, te)
            fa, fb = flo - 3.49e9, flo - 3.51e9
            a_ = dsp.lsq_tones(t, cc[0] - cc[1], [fa, fb, abs(2 * fa - fb), abs(2 * fb - fa)], ts, te)
            out[c]["two"].append(dict(p=p, f1=a_[0], f2=a_[1], im3_lo=a_[2], im3_hi=a_[3], flo=flo))
            rxsim.cleanup(r)
    for c in CORNERS:
        rows = out[c]["two"]
        try:
            io = lin_tb.iip3_from([dict(f1_if=r["f1"], f2_if=r["f2"], im3_lo=r["im3_lo"], im3_hi=r["im3_hi"]) for r in rows], PINS)
            out[c]["iip3_dbm"] = float(np.mean(io["iip3_each"]))
        except Exception as e:
            out[c]["iip3_dbm"] = None; out[c]["iip3_err"] = str(e)
        out[c]["f_lo_err_mhz"] = (out[c]["flo_ghz"] - 3.6) * 1e3
    json.dump(dict(corners=out, elapsed_s=time.time() - t0, pins_dbm=PINS), open(DATA / "ch4_corners.json", "w"), indent=1, default=float)
    print("done", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
