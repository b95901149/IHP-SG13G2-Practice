"""startup.py - VCO startup margin: loop gain gm*Rp/2 (gm of one cross-coupled NMOS from .op, Rp = diff tank parallel R = Q*w*L of the inductor3 coil incl. 2 half-coil Rs)
and a full-receiver transient at ss@85 with the tank R x1.3 (emulated by a differential shunt G = 0.3/Rp) -> still oscillates? -> data/vco_startup.json"""
import json, numpy as np
import rx, rxsim, vco_tb
P = rx.params(); vt = {"mos_tt@27": 1.3529, "mos_ss@85": 1.4394}
s = rx.ind3_spiral(P["vco"]["tank"]); w0 = 2 * np.pi * 3.6e9
Rp = float(s.q(3.6e9)) * w0 * float(s.l_eff(3.6e9))
out = dict(Rp_ohm=Rp, L_nH=float(s.l_eff(3.6e9)) * 1e9, Q=float(s.q(3.6e9)))
def op(c):
    net = rx.top(P, vtune=vt[c], rf=None, kick=False)
    ns = rxsim.nodesets(net, c)
    body = net + "\n" + ns + "\n.control\nop\nlet gm1=@n.xvco.xx1.nsg13_hv_nmos[gm]\nprint gm1\nlet id1=@n.xvco.xx1.nsg13_hv_nmos[ids]\nprint id1\n.endc\n"
    return rxsim.run(body, c, swsoa=False, name="gm")
jobs = []
for c in vt:
    net = rx.top(P, vtune=vt[c], rf=None, kick=False); ns = rxsim.nodesets(net, c)
    jobs.append(dict(body=net + "\n" + ns + "\n.control\nop\nlet gm1=@n.xvco.xx1.nsg13_hv_nmos[gm]\nprint gm1\nlet id1=@n.xvco.xx1.nsg13_hv_nmos[ids]\nprint id1\n.endc\n", corner=c, swsoa=False, name="gm"))
for c, r in zip(vt, rxsim.run_many(jobs)):
    gm = r["meas"]["gm1"]; out[c] = dict(gm_ms=gm * 1e3, id_ma=r["meas"]["id1"] * 1e3, loop_gain=gm * Rp / 2, loop_gain_Rx1p3=gm * Rp / 2 / 1.3)
    rxsim.cleanup(r)
c = "mos_ss@85"
b = vco_tb.bench(P, vt[c], tstop=90e-9).replace(".control", f"Rshunt tp tn {Rp / 0.3:.6g}\n.control", 1)
r = rxsim.run(b, c, swsoa=False, name="su"); d = vco_tb.analyse(r, 50e-9)
out["ss85_Rx1p3_tran"] = dict(f_ghz=d["f"] / 1e9, amp_se=d["amp_se"], oscillates=bool(d["f"] > 1e9 and d["amp_se"] > 0.2))
rxsim.cleanup(r)
print(json.dumps(out, indent=1)); json.dump(out, open("../data/vco_startup.json", "w"), indent=1)
