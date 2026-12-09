"""tail_check.py - 15-corner .op (swsoa): Vds - Vdsat (OSDI vdss) and Id of every current-source tail -> data/tail_headroom.json"""
import json, sys
import rx, rxsim, sim

TAILS = {"mixer_I.tail_a": "xmi.xtma", "mixer_I.tail_b": "xmi.xtmb", "mixer_Q.tail_a": "xmq.xtma", "lobuf.tail": "xbuf.xtb", "iso.tail": "xiso.xtb",
         "iqbuf_I.pre_tail": "xib.xtp", "iqbuf_I.out_tail": "xib.xtb", "iqbuf_Q.pre_tail": "xqb.xtp", "iqbuf_Q.out_tail": "xqb.xtb"}
EXTRA = {"mixer_RF1": "xmi.xrf1", "mixer_LO1": "xmi.xlo1", "vco_MX1": "xvco.xx1"}

def body(P, corner):
    net = rx.top(P, kick=False)
    ns = rxsim.nodesets(net, corner)
    ctl = ["op"]
    for k, d in {**TAILS, **EXTRA}.items():
        path = "@n." + d.replace("x", "x", 1) + ".nsg13_hv_nmos"
        k2 = k.replace(".", "_").lower()
        for q in ("vds", "vdss", "ids", "vgs", "vth"):
            ctl.append(f"let {q}_{k2} = {path}[{q}]\nprint {q}_{k2}")
    return net + "\n" + ns + "\n.control\n" + "\n".join(ctl) + "\n.endc\n"

def run(P=None, corners=None):
    P = P or rx.params()
    cs = corners or [c["name"] for c in sim.ALL_CORNERS]
    res = rxsim.run_many([dict(body=body(P, c), corner=c, swsoa=True, name="tail") for c in cs])
    out = {}
    for c, r in zip(cs, res):
        m = r["meas"]; d = {}
        for k in {**TAILS, **EXTRA}:
            k2 = k.replace(".", "_").lower()
            d[k] = dict(vds=m.get("vds_" + k2), vdsat=m.get("vdss_" + k2), margin=(m.get("vds_" + k2, 0) - m.get("vdss_" + k2, 0)) if "vds_" + k2 in m else None, id_ma=m.get("ids_" + k2, 0) * 1e3 if "ids_" + k2 in m else None)
        out[c] = d
        rxsim.cleanup(r)
    return out

if __name__ == "__main__":
    out = run()
    json.dump(out, open("../data/tail_headroom.json", "w"), indent=1)
    names = list(next(iter(out.values())).keys())
    for k in names:
        ms = [(out[c][k]["margin"], c) for c in out if out[c][k]["margin"] is not None]
        tt = out["mos_tt@27"][k]
        print(f"{k:18s} tt27 vds {tt['vds']:.3f} vdsat {tt['vdsat']:.3f} id {tt['id_ma']:.3f} mA | min margin {min(ms)[0]:+.3f} at {min(ms)[1]}")
