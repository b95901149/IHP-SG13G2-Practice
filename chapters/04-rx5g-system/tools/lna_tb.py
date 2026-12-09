"""lna_tb.py - LNA with both mixer RF gates as load (LO gates at their DC level): S11 and voltage gain pad->mixer gate, M1 Id."""
import numpy as np, json, sys
import rx, rxsim

def bench(P, fstart=3.0e9, fstop=4.0e9, npts=21, extra=""):
    L = [rx.ESD_INC, rx.lib(P, "sim", ["lna", "bias", "mixer"])]
    L += [f"Vdd12 vdd12 0 {P['vdd12']}", f"Vdd33 vdd33 0 {P['vdd33']}", f"Ib vdd33 ibias {P['ibias']}",
          "Xbias ibias iref vbt vbp vcmlo vcmrf vcmiq vdd33 0 bias", "Xlna rfin lnaout vdd12 0 iref lna",
          "Vlo lo 0 1.45",
          "Xmi lnaout lo lo ifpi ifni vdd33 vbt vcmrf vcmlo 0 mixer", "Xmq lnaout lo lo ifpq ifnq vdd33 vbt vcmrf vcmlo 0 mixer",
          "Rld1 ifpi 0 10k\nRld2 ifni 0 10k\nRld3 ifpq 0 10k\nRld4 ifnq 0 10k",
          "Vs s 0 dc 0 ac 1", "Rs s rfin 50", extra]
    L.append(f""".control
op
let idm1 = -i(vdd12)*1e3
print idm1
ac lin {npts} {fstart} {fstop}
let gam = 2*v(rfin) - 1
let s11 = db(gam)
let gv = db(2*v(lnaout))
wrdata a.txt s11 gv
.endc""")
    return "\n".join(L)

def run(P, corner="mos_tt@27", **kw):
    r = rxsim.run(bench(P, **kw), corner, swsoa=False, name="lna")
    a = rxsim.load(r, "a.txt")
    f = a[:, 0]; s11 = a[:, 1]; gv = a[:, 3]
    res = dict(f=f, s11=s11, gv=gv, idm1=r["meas"].get("idm1"))
    rxsim.cleanup(r)
    return res

def summ(res, f0=3.5e9):
    f = res["f"]; band = (f >= 3.3e9 - 1) & (f <= 3.8e9 + 1)
    i0 = np.argmin(abs(f - f0))
    return dict(gv_3p5=float(res["gv"][i0]), gv_min=float(res["gv"][band].min()), gv_max=float(res["gv"][band].max()),
                gv_peak_f=float(f[np.argmax(res["gv"])] / 1e9), s11_max=float(res["s11"][band].max()), s11_3p5=float(res["s11"][i0]), idm1=res["idm1"])

if __name__ == "__main__":
    P = rx.params()
    # scan Cd (side) x Cout (side) from the ch3 values (Cm removed)
    import itertools
    cds = [float(x) for x in sys.argv[1].split(",")]
    rds = [None if x == "x" else float(x) for x in sys.argv[2].split(",")]
    couts = [float(x) for x in sys.argv[3].split(",")]
    combos = list(itertools.product(cds, rds, couts))
    jobs = []
    for cd, rd, co in combos:
        Q = rx.params(); Q["lna"]["cd"] = cd; Q["lna"]["cout"] = co; Q["lna"]["rd"] = rd
        jobs.append(dict(body=bench(Q), swsoa=False, name="lna"))
    for (cd, rd, co), r in zip(combos, rxsim.run_many(jobs)):
        a = rxsim.load(r, "a.txt"); res = dict(f=a[:, 0], s11=a[:, 1], gv=a[:, 3], idm1=r["meas"].get("idm1"))
        print(cd, rd, co, {k: round(v, 2) for k, v in summ(res).items()})


def nf_bench(P, gamma=1.0):
    b = bench(P).split(".control")[0]
    return b + f""".control
op
let gm1 = @n.xlna.xm1.nsg13_lv_nmos[gm]
let gm2 = @n.xlna.xm2.nsg13_lv_nmos[gm]
let rn1v = 1/({gamma}*gm1)
let rn2v = 1/({gamma}*gm2)
alter r.xlna.rn1 = $&rn1v
alter r.xlna.rn2 = $&rn2v
noise v(lnaout) Vs lin 11 3.3G 3.8G
setplot noise1
let kt4 = 4*1.380649e-23*300.15*50
let fnf = (inoise_spectrum*inoise_spectrum)/kt4
let nfdb = 10*log10(fnf)
let nf35 = nfdb[4]
let nfmax = vecmax(nfdb)
let nfmin = vecmin(nfdb)
print nf35 nfmax nfmin
.endc
"""

def lna_nf(P, corner="mos_tt@27", gamma=1.0):
    r = rxsim.run(nf_bench(P, gamma), corner, swsoa=False, name="lnanf")
    m = r["meas"]
    out = dict(nf_3p5_db=m.get("nf35"), nf_max_db=m.get("nfmax"), nf_min_db=m.get("nfmin"))
    if out["nf_3p5_db"] is None:
        out["err"] = rxsim.errs(r, 6) + r["out"][-500:]
    rxsim.cleanup(r)
    return out
