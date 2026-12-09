"""bias_table.py - full-chain .op at mos_tt@27 (SWSOA=1, nodesets from a plain op) -> data/bias_table.json (targets from design/bias_interface.md)."""
import json, sys
from collections import Counter, defaultdict
import rx, rxsim

def run(P=None, corner="mos_tt@27"):
    P = P or rx.params()
    net = rx.top(P, kick=False, ifload=True)
    ns = rxsim.nodesets(net, corner)
    probes = {
        "lnaout": "lnaout", "lna_d2": "xlna.d2", "lna_d1": "xlna.d1", "lna_g": "xlna.g", "iref": "iref", "vcmrf": "vcmrf", "vcmlo": "vcmlo", "vcmiq": "vcmiq",
        "vbt": "vbt", "vbp": "vbp", "vbq": "vbq", "mix_rfn": "xmi.rfn", "mix_rf_gate": "xmi.rf", "mix_n1": "xmi.n1", "mix_n2": "xmi.n2", "mix_tail": "xmi.tail",
        "mix_lopi": "xmi.lopi", "mix_ifp": "ifpi", "mix_ifn": "ifni", "mq_n1": "xmq.n1", "mq_ifp": "ifpq", "iqbuf_i_out": "i_op", "iqbuf_q_out": "q_op",
        "iso_out": "iso_p", "rcnet_i": "i_xp", "rcnet_q": "q_yp", "iqbuf_pre_out": "xib.pp", "iqbuf_i_bs": "xib.bs", "iqbuf_i_ps": "xib.ps", "iso_bs": "xiso.bs",
        "lobuf_gate": "xbuf.gp", "lobuf_drain": "xbuf.dp", "lobuf_bs": "xbuf.bs", "vco_tank": "tp", "vco_tc": "xvco.tc", "vco_vtune": "vtune",
    }
    ctl = ["op"]
    for k, n in probes.items():
        ctl.append(f"let v_{k} = v({n})\nprint v_{k}")
    for b in rx.SUPPLY_BLOCKS:
        ctl.append(f"let i_{b} = i(vs_{b})*1e3\nprint i_{b}")
    ctl += ["let i_lna = -i(vdd12)*1e3\nprint i_lna", "let i_vdd33_total = -i(vdd33)*1e3\nprint i_vdd33_total",
            "let vth_rf = @n.xmi.xrf1.nsg13_hv_nmos[vth]\nprint vth_rf", "let vth_lo = @n.xmi.xlo1.nsg13_hv_nmos[vth]\nprint vth_lo",
            "let vth_tm = @n.xmi.xtma.nsg13_hv_nmos[vth]\nprint vth_tm", "let vth_x = @n.xvco.xx1.nsg13_hv_nmos[vth]\nprint vth_x"]
    body = net + "\n" + ns + "\n.control\n" + "\n".join(ctl) + "\n.endc\n"
    r = rxsim.run(body, corner, swsoa=True, name="bias")
    return P, r

def soa_group(r):
    lv, hv = Counter(), Counter()
    for it in r["soa"]["items"]:
        (lv if "lv_" in it["device"] else hv)[it["type"]] += it["count"]
    worst = defaultdict(float)
    for it in r["soa"]["items"]:
        worst[(it["device"], it["type"])] = it["max_value"]
    return dict(lv=dict(lv), hv=dict(hv)), r["soa"]["items"]

def main(P=None):
    P, r = run(P)
    m = r["meas"]; g = lambda k: m.get("v_" + k)
    print(r["ok"], r["error"], f"{r['time']:.1f}s")
    ifdc = g("mix_ifp")
    table = [
        ("I1", "LNA out DC = VCM_RF (mixer RF gates); M2 drain at VDD12", "lnaout 1.5 V; d2 1.2 V", dict(lnaout=g("lnaout"), lna_d2=g("lna_d2"), vcmrf=g("vcmrf"))),
        ("I2", "mixer RF- DC = VCM_RF", "1.5 V", dict(rfn=g("mix_rfn"))),
        ("I3", "mixer n1/n2 (RF drain -> LO sources) RF Vds >= 0.5 V", "n1 ~1.4 V (Vds ~0.9)", dict(n1=g("mix_n1"), tail=g("mix_tail"), vds_rf=g("mix_n1") - g("mix_tail"), vgs_rf=g("lnaout") - g("mix_tail"), vth_rf=m.get("vth_rf"))),
        ("I4", "iqbuf out DC / mixer LO gate DC", "iqbuf 1.2-2.0 V; LO gate = VCM_LO 2.4 V", dict(iqbuf_i_out=g("iqbuf_i_out"), iqbuf_q_out=g("iqbuf_q_out"), lo_gate=g("mix_lopi"), vcmlo=g("vcmlo"))),
        ("I5", "mixer IF DC >= 2.0 V (LO pair headroom)", ">= 2.0 V", dict(ifp=ifdc, ifn=g("mix_ifn"), margin_to_vcmlo_minus_vth=g("vcmlo") - m.get("vth_lo", 0.7) - ifdc)),
        ("I6", "VCO tank DC (center-tap fed), vcmiq", "tank ~1.0 V; vcmiq ~1.6 V", dict(tank=g("vco_tank"), tc=g("vco_tc"), vcmiq=g("vcmiq"), vth_x=m.get("vth_x"))),
        ("I7", "LO test buffer gate vcm; drain DC", "gate 1.5 V", dict(gate=g("lobuf_gate"), drain=g("lobuf_drain"), tail_node=g("lobuf_bs"))),
        ("I8", "isobuf out / RC-CR nodes / iqbuf preamp", "iso 3.3-I*RDI; RC nodes = vcmiq", dict(iso_out=g("iso_out"), rcnet_i=g("rcnet_i"), rcnet_q=g("rcnet_q"), pre_out=g("iqbuf_pre_out"), iso_tail=g("iso_bs"), ib_tail=g("iqbuf_i_bs"), ib_pre_tail=g("iqbuf_i_ps"))),
        ("I9", "varicap bias = V_TUNE - V_tank", "-1.0 ... +2.3 V over V_TUNE 0-3.3", dict(vtune=g("vco_vtune"), bias=g("vco_vtune") - g("vco_tank"))),
        ("I10", "bias -> LNA IREF (MR diode Vgs); M1 Id", "Iref ~0.40 mA; Id M1 4.31 mA +-3 %", dict(iref_node=g("iref"), id_m1_ma=m.get("i_lna"), id_target_ma=4.31, err_pct=(m.get("i_lna") / 4.31 - 1) * 100)),
        ("I11", "bias -> tails (vbt for mixer/LO buffer, vbq for iso/iqbufs)", "100 uA ibias; diodes", dict(vbt=g("vbt"), vbq=g("vbq"), vbp=g("vbp"), ibias_ua=100.0)),
    ]
    branches = {k: m.get("i_" + k) for k in rx.SUPPLY_BLOCKS}
    branches["lna_vdd12"] = m.get("i_lna")
    rails = {"vdd33_ma_total": m.get("i_vdd33_total"), "vdd12_ma": m.get("i_lna")}
    rails["p_vdd33_mw"] = rails["vdd33_ma_total"] * 3.3
    rails["p_vdd12_mw"] = rails["vdd12_ma"] * 1.2
    rails["p_total_mw"] = rails["p_vdd33_mw"] + rails["p_vdd12_mw"]
    grp, items = soa_group(r)
    issues = []
    if ifdc is not None and ifdc < 2.0: issues.append(f"I5 IF DC {ifdc:.3f} V < 2.0 V target")
    vds_rf = g("mix_n1") - g("mix_tail"); vov_rf = (g("lnaout") - g("mix_tail")) - m.get("vth_rf", 0.7)
    if vds_rf < vov_rf: issues.append(f"I3 RF pair not saturated (Vds {vds_rf:.2f} < Vov {vov_rf:.2f})")
    if abs(m["i_lna"] / 4.31 - 1) > 0.03: issues.append("I10 M1 Id outside 4.31 mA +-3 %")
    out = dict(corner="mos_tt@27", method="full-chain .op, nodesets from a plain op, SWSOA=1", table=[dict(id=a, what=b, target=c, sim=d) for a, b, c, d in table],
               branch_currents_ma=branches, rails=rails, soa=dict(lv=grp["lv"], hv=grp["hv"], lv_total=sum(grp["lv"].values()), hv_total=sum(grp["hv"].values()),
                                                                     note="hv vdb/vsb limits in the PDK model card are 1.6 V (VDB_MAX/VSB_MAX) although hv devices are rated 3.3 V; counted as reported"),
               issues=issues, id_m1_ma=m.get("i_lna"))
    open("../data/bias_table.json", "w").write(json.dumps(out, indent=1))
    for t in out["table"]: print(t["id"], {k: (round(v, 3) if isinstance(v, float) else v) for k, v in t["sim"].items()})
    print("branches", {k: round(v, 3) for k, v in branches.items()}); print(rails); print("SOA lv", grp["lv"], "hv", grp["hv"]); print("issues", issues)
    lvit = [it for it in items if "lv_" in it["device"]]
    for it in lvit[:10]: print(it)


if __name__ == "__main__":
    main()
