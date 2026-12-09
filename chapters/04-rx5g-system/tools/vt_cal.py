"""vt_cal.py - V_TUNE for f_LO = 3.600 GHz at one corner (bisection on the VCO bench, all loads)"""
import sys, numpy as np
import rx, rxsim, vco_tb

def vt_for(P, corner="mos_tt@27", target=3.6e9, lo=1.2, hi=1.65, n=4, tstop=100e-9, vts=None):
    for it in range(3):
        pts = list(np.linspace(lo, hi, n + 1)) if vts is None else vts
        jobs = [dict(body=vco_tb.bench(P, float(v), tstop=tstop), corner=corner, swsoa=False, name="vcal") for v in pts]
        fs = []
        for r in rxsim.run_many(jobs):
            fs.append(vco_tb.analyse(r, tstop * 0.5)["f"]); rxsim.cleanup(r)
        fs = np.array(fs)
        k = np.where((fs[:-1] - target) * (fs[1:] - target) <= 0)[0]
        if len(k) == 0:
            return None, pts, fs
        i = k[0]
        vt = pts[i] + (target - fs[i]) * (pts[i + 1] - pts[i]) / (fs[i + 1] - fs[i])
        lo, hi = max(pts[i], vt - 0.02), min(pts[i + 1], vt + 0.02)
        vts = None
        if abs(fs[i] - target) < 0.5e6 or abs(fs[i + 1] - target) < 0.5e6 or hi - lo < 0.005:
            pass
    return float(vt), pts, fs

if __name__ == "__main__":
    P = rx.params()
    c = sys.argv[1] if len(sys.argv) > 1 else "mos_tt@27"
    vt, pts, fs = vt_for(P, c)
    print(c, vt, np.round(np.array(fs) / 1e9, 4).tolist())
