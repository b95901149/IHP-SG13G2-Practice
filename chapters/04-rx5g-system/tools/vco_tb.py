"""vco_tb.py - VCO tuning curve: tank + isobuf + LO test buffer attached, free-running transient, f / amplitude from zero crossings."""
import sys, json, numpy as np
import rx, rxsim

CTL = """.control
tran %g %g 0 %g
wrdata w.txt v(tp) v(tn) v(lobo)
op
let ivco=-i(vs_vco)*1e3
print ivco
let ilob=-i(vs_lobuf)*1e3
print ilob
.endc"""
def bench(P, vtune, tstop=60e-9, tstep=4e-12, tstart=0.0, full=True):
    """full=True: the whole receiver (no RF tone) so the tank sees every real load (isobuf + RC-CR + iqbufs + mixers + LO test buffer);
    full=False: tank + isobuf + LO buffer only (fast)"""
    if full:
        L = [rx.top(P, vtune=vtune, rf=None, kick=True)]
        L.append(CTL % (tstep, tstop, tstep))
        return "\n".join(L)
    L = [rx.ESD_INC, rx.lib(P, "sim", ["bias", "biasq", "vco", "lobuf", "isobuf"])]
    L += [f"Vdd33 vdd33 0 {P['vdd33']}", f"Ib vdd33 ibias {P['ibias']}", f"Vtune vtune 0 {vtune}"]
    L += [f"Vs_{b} vdd33 v_{b} 0" for b in ("bias", "biasq", "vco", "lobuf", "iso")]
    L += ["Xbias ibias iref vbt vbp vcmlo vcmrf vcmiq v_bias 0 bias", "Rir vdd33 iref 5k", "Xbq ibias vbq v_biasq 0 biasq",
          "Xvco tp tn v_vco vtune vbp 0 vco", "Xbuf tp tn lobo v_lobuf vcmrf vbt 0 lobuf", "Rlo lobo 0 50",
          "Xiso tp tn iso_p iso_n v_iso vcmiq vbq 0 isobuf", "Rip iso_p 0 100k", "Rin iso_n 0 100k",
          f"Ikick 0 tp pulse(0 {P['vco']['ikick']} 0.1n 20p 20p 0.2n 1)"]
    L.append(CTL % (tstep, tstop, tstep))
    return "\n".join(L)

def analyse(r, tfrom):
    a = rxsim.load(r, "w.txt")
    t, vp, vn = a[:, 0], a[:, 1], a[:, 3]
    v = vp - vn
    m = t >= tfrom
    t, v, vp, vn = t[m], v[m], vp[m], vn[m]
    idx = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    if len(idx) < 4:
        return dict(f=0.0, amp_se=float(np.ptp(vp) / 2), n=len(idx))
    tc = t[idx] - v[idx] * (t[idx + 1] - t[idx]) / (v[idx + 1] - v[idx])
    f = (len(tc) - 1) / (tc[-1] - tc[0])
    return dict(f=float(f), amp_se=float(np.ptp(vp) / 2), amp_diff=float(np.ptp(v) / 2), vdc=float((vp.mean() + vn.mean()) / 2), n=len(idx))

def sweep(P, vts, corner="mos_tt@27", tstop=60e-9):
    jobs = [dict(body=bench(P, vt, tstop), corner=corner, swsoa=False, name="vco") for vt in vts]
    out = []
    for vt, r in zip(vts, rxsim.run_many(jobs)):
        d = analyse(r, tstop * 0.6) if r["ok"] or "w.txt" in r["out"] else {}
        d["vt"] = vt; d["time"] = r["time"]; d["ok"] = r["ok"]
        d["i_vco_ma"] = r["meas"].get("ivco")
        out.append(d); rxsim.cleanup(r)
    return out

if __name__ == "__main__":
    P = rx.params()
    for d in sweep(P, [0.0, 0.5, 1.0, 1.65, 2.5, 3.3]):
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()})
