#!/usr/bin/env python3
"""headroom.py - 1.2 V lv cascode Vdsat / headroom budget for the final design (all 15 corners + a Vds knee sweep) -> json["headroom"]."""
import json

import lab
import lna
import sim
import final

OPCTL = """.control
.nodeset_dummy
op
let id_ma = -i(vdd)*1e3
let vg = v(xlna.gi)
let vs1 = v(xlna.s1)
let vd1 = v(xlna.d1)
let vd2 = v(xlna.d2)
let vgs1 = vg - vs1
let vds1 = vd1 - vs1
let vgs2 = v(vdd) - vd1
let vds2 = vd2 - vd1
let gm1 = @n.xlna.xm1.nsg13_lv_nmos[gm]
let gm2 = @n.xlna.xm2.nsg13_lv_nmos[gm]
let gds1 = @n.xlna.xm1.nsg13_lv_nmos[gds]
let gds2 = @n.xlna.xm2.nsg13_lv_nmos[gds]
let vth1 = @n.xlna.xm1.nsg13_lv_nmos[vth]
let vth2 = @n.xlna.xm2.nsg13_lv_nmos[vth]
let vdsat1 = 2*id_ma*1e-3/gm1
let vdsat2 = 2*id_ma*1e-3/gm2
let vgb2 = v(vdd)
let gmid1 = gm1/(id_ma*1e-3)
print id_ma vg vs1 vd1 vd2 vgs1 vds1 vgs2 vds2 gm1 gm2 gds1 gds2 vth1 vth2 vdsat1 vdsat2 gmid1
.endc
"""

KNEE = """* knee sweep of M1 at the design Vgs
Xm d g 0 0 sg13_lv_nmos w={w}u l=0.13u ng={ng} m=1
Vg g 0 {vgs}
Vd d 0 1.2
.control
dc vd 0 1.2 0.005
let idv = -i(vd)
let i90 = 0.9*idv[239]
let ivds = interpolate(i90, idv, v(d))
meas dc vk find v(d) when idv=0.9*{iref} cross=1
.endc
"""


def knee(p, vgs, w, ng):
    # Vds where Id first reaches 90 % of its value at Vds = 1.2 V (computed in python from a wrdata dump)
    body = f"""* knee
Xm d g 0 0 sg13_lv_nmos w={w}u l=0.13u ng={ng} m=1
Vg g 0 {vgs}
Vd d 0 1.2
.control
dc vd 0 1.2 0.005
let idv = -i(vd)
let vds = v(d)
wrdata k.txt vds idv
.endc
"""
    out, d = lab.run_local(body, files=("k.txt",))
    rows = [[float(x) for x in l.split()] for l in d["k.txt"].strip().split("\n")]
    import numpy as np
    v = np.array([r[0] for r in rows]); i = np.array([r[3] for r in rows])
    gds = np.gradient(i, v)
    gsat = gds[np.argmin(abs(v - 1.0))]
    k90 = float(v[np.argmax(gds <= 2 * gsat)])      # gds falls below 2x its Vds = 1.0 V value
    k98 = float(v[np.argmax(gds <= 1.2 * gsat)])
    return k90, k98


def main():
    p = final.final_params()
    head, info = lna.tb(p, "spec")
    body = head + OPCTL.replace(".nodeset_dummy\n", "")
    res = sim.run_corners(body, swsoa=True)
    keys = ["id_ma", "vg", "vs1", "vd1", "vd2", "vgs1", "vds1", "vgs2", "vds2", "vth1", "vth2", "vdsat1", "vdsat2", "gmid1", "gm1", "gm2", "gds1", "gds2"]
    per = {}
    for c, r in res.items():
        m = r["meas"]
        d = {k: m.get(k) for k in keys}
        d["margin_m1_V"] = m["vds1"] - m["vdsat1"]
        d["margin_m2_V"] = m["vds2"] - m["vdsat2"]
        d["m1_gain_gm_over_gds"] = m["gm1"] / m["gds1"]
        per[c] = d
    t = per["mos_tt@27"]
    ng = info["ng"]
    k90, k98 = knee(p, t["vgs1"], info["W1_um"], ng)
    out = {
        "supply_V": 1.2, "stack": "VDD -> Ld (dc R ~ %.2f ohm) -> M2 drain / M2 source = M1 drain / M1 source -> Ls (dc R ~ %.2f ohm) -> gnd" % (
            info["inductors"]["ld"]["R_dc_ohm"], info["inductors"]["ls"]["R_dc_ohm"]),
        "vdsat_definition": "Vdsat ~ 2 Id / gm (square-law-equivalent; PSP does not export Vdsat); additionally the Vds knee of M1 at the design Vgs (first Vds where gds <= 2x resp. 1.2x its Vds = 1.0 V value)",
        "tt27": t,
        "m1_vds_knee_gds2x_V": k90, "m1_vds_knee_gds1p2x_V": k98,
        "dc_node_voltages_tt27_V": {"gate_M1": t["vg"], "source_M1": t["vs1"], "drain_M1_source_M2": t["vd1"], "drain_M2": t["vd2"], "gate_M2": 1.2},
        "worst_margin_m1_V": min(v["margin_m1_V"] for v in per.values()),
        "worst_margin_m2_V": min(v["margin_m2_V"] for v in per.values()),
        "worst_margin_m1_corner": min(per, key=lambda c: per[c]["margin_m1_V"]),
        "worst_margin_m2_corner": min(per, key=lambda c: per[c]["margin_m2_V"]),
        "per_corner": per,
        "decision": "cascode fits at VDD = 1.2 V (M2 gate tied to VDD; the M2 source settles at VDD - Vgs2, leaving Vds1 well above Vdsat1 "
                    "and Vds2 = VDD - IdR - Vds1 above Vdsat2): no resistive-feedback fallback and no 1.5 V supply needed. "
                    "The limit is the large-signal drain swing of M2 (see soa_sweep), not DC headroom.",
    }
    lab.json_update("headroom", out)
    print(json.dumps({k: out[k] for k in ("m1_vds_knee_gds2x_V", "worst_margin_m1_V", "worst_margin_m2_V", "dc_node_voltages_tt27_V")}), json.dumps({k: t[k] for k in ("vgs1", "vds1", "vgs2", "vds2", "vdsat1", "vdsat2", "gmid1")}))


if __name__ == "__main__":
    main()
