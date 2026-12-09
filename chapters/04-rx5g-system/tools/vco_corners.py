"""vco_corners.py - VCO tuning curve in all 15 corners in ONE parallel pass (tank + isobuf + LO test buffer attached) -> data/vco_corners.json, img/vco_tuning.png"""
import json, sys, time, numpy as np
import rx, rxsim, vco_tb, sim

VTS = [0.0, 0.4, 0.8, 1.0, 1.2, 1.4, 1.65, 2.0, 2.5, 3.3]
TSTOP = 90e-9

def interp_vt(vts, fs, target=3.6e9):
    vts, fs = np.array(vts), np.array(fs)
    for i in range(len(vts) - 1):
        if (fs[i] - target) * (fs[i + 1] - target) <= 0 and fs[i] != fs[i + 1]:
            return float(vts[i] + (target - fs[i]) * (vts[i + 1] - vts[i]) / (fs[i + 1] - fs[i]))
    return None

def run(P=None, corners=None, vts=VTS, tstop=TSTOP):
    P = P or rx.params()
    cs = corners or [c["name"] for c in sim.ALL_CORNERS]
    jobs, meta = [], []
    for c in cs:
        for vt in vts:
            jobs.append(dict(body=vco_tb.bench(P, vt, tstop=tstop), corner=c, swsoa=False, name="vc")); meta.append((c, vt))
    t0 = time.time()
    res = rxsim.run_many(jobs, workers=30)
    out = {c: dict(vt=[], f=[], amp_se=[], vdc=[]) for c in cs}
    for (c, vt), r in zip(meta, res):
        try:
            d = vco_tb.analyse(r, tstop * 0.55)
        except Exception as e:
            d = dict(f=0.0, amp_se=0.0, vdc=0.0)
        out[c]["vt"].append(vt); out[c]["f"].append(d["f"]); out[c]["amp_se"].append(d["amp_se"]); out[c]["vdc"].append(d.get("vdc", 0))
        rxsim.cleanup(r)
    summ = {}
    for c in cs:
        f = np.array(out[c]["f"]); ok = f > 1e9
        vt36 = interp_vt(out[c]["vt"], f) if ok.all() else None
        summ[c] = dict(f_min_ghz=float(f[ok].min() / 1e9) if ok.any() else None, f_max_ghz=float(f[ok].max() / 1e9) if ok.any() else None,
                       vtune_3p6=vt36, covers_3p6=vt36 is not None and bool(ok.all()), amp_se_min=float(min(out[c]["amp_se"])), amp_se_max=float(max(out[c]["amp_se"])),
                       osc_all_points=bool(ok.all()), **out[c])
    return summ, time.time() - t0

if __name__ == "__main__":
    summ, dt = run()
    ncov = sum(v["covers_3p6"] for v in summ.values())
    worst = min(summ.items(), key=lambda kv: (kv[1]["f_max_ghz"] or 0) if kv[1]["f_max_ghz"] and kv[1]["f_max_ghz"] < 3.6 else 9)
    json.dump(dict(vts=VTS, tstop_s=TSTOP, method="free-running transient per (corner, V_TUNE); tank+isobuf+LO buffer attached; f from zero crossings in the last 40 ns", corners=summ, covered=f"{ncov}/15", elapsed_s=dt),
              open("../data/vco_corners.json", "w"), indent=1)
    for c, v in summ.items():
        print(c, "fmin %.3f fmax %.3f vt3p6 %s amp %.2f-%.2f" % (v["f_min_ghz"] or 0, v["f_max_ghz"] or 0, None if v["vtune_3p6"] is None else round(v["vtune_3p6"], 2), v["amp_se_min"], v["amp_se_max"]))
    print("covered", ncov, "of 15", f"{dt:.0f}s")
