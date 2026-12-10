#!/usr/bin/env python3
"""ablate.py - ch5: attribute the post-layout CG loss (tt27) to back-annotation groups.
Configs: none (pre-layout ideal wiring), add-one group, remove-one group, full.  V_TUNE re-bisected per config (secant, <= 4 rounds,
all configs in parallel per round).  Original Cd/Rd (no retune).  Also records operating points: RF amplitude at lnaout (3.5 GHz),
LO amplitude at the I-mixer gates (xmi.lopi - xmi.loni), tank amplitude, I(VDD12), I(VDD33).
Groups (backannot.EDITS rows / K cards):
  a  LNA-out routes to the I/Q mixers          (Xmi/Xmq lnaout)
  b  LO chain: tank leads, tank->isobuf/lobuf, isobuf->RC-CR, RC-CR->iqbuf, iqbuf->mixer LO   (Xtank, Xiso, Xbuf tp/tn, Xph, Xib, Xqb, Xmi/Xmq i_o*/q_o*)
  d  IF outputs + LO_OUT                        (ifp*/ifn*, lobo)
  e  inductor k (K cards)
  f  LNA-internal nets (g0, g, d2, s1)
  c  GND_W/GND_B merge, shared rails: NOT in the back-annotated deck (ideal rails/grounds) -> 0 by construction.
Usage: python3 ablate.py [fix]   -> data/ablate_tt27.json"""
import json, sys, copy
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; CH = HERE.parent; DATA = CH / "data"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(CH.parent / "04-rx5g-system" / "tools")); sys.path.insert(0, str(CH.parent / "03-lna-design" / "tools"))
import rx, rxsim, fullchain as fc, backannot as ba, dsp

P0 = rx.params()
VT_PRE = json.load(open(CH.parent / "04-rx5g-system" / "logs" / "stage_vt.json"))["vtune_3p6_tt27"]
ROWS = ba.net_table()
CARDS, _ = ba.kcards(P0)
G_ROW = {"a": lambda r: r["node"] == "lnaout",
         "b": lambda r: r["inst"] in ("Xtank", "Xiso", "Xbuf", "Xph", "Xib", "Xqb") and r["node"] != "lobo" or r["node"] in ("i_op", "i_on", "q_op", "q_on"),
         "d": lambda r: r["node"] in ("ifpi", "ifni", "ifpq", "ifnq", "lobo"),
         "f": lambda r: r["node"] in ("g0", "g", "d2", "s1")}
GROUPS = ["a", "b", "d", "e", "f"]
assert sum(any(G_ROW[g](r) for g in G_ROW) for r in ROWS) == len(ROWS), "every edit row must belong to one group"
orig = rx.top


def body(groups, vt, P=P0, rscale=None):
    rows = [r for r in ROWS if any(G_ROW[g](r) for g in groups if g in G_ROW) or r["node"] in groups]
    if rscale:
        rows = [dict(r, R_ohm=r["R_ohm"] * rscale.get(r["node"], 1.0)) for r in rows]
    rx.top = (lambda *a, **k: ba.patch(orig(*a, **k), rows)) if rows else orig
    try:
        return fc.deck(P, vt, [(3.5e9, -40)], 300e-9, extra=CARDS if "e" in groups else "")
    finally:
        rx.top = orig


def measure(r, P, vt, groups):
    t, c = fc.cols(r)
    m = t > 200e-9
    amp = float(np.ptp(c[4][m]) / 2)
    if amp < 0.05:
        return dict(osc=False, tank_amp_se=amp)
    flo = fc.lo_freq_zc(t, c[4] - c[5], 200e-9, 300e-9)
    out = dict(osc=True, flo_ghz=flo / 1e9, tank_amp_se=amp)
    f, a = dsp.spectrum(t, c[7], 200e-9, 300e-9, window="hann")
    out["v_lnaout_rf_mv"] = dsp.tone(f, a, 3.5e9, 15e6) * 1e3
    f, a = dsp.spectrum(t, c[8] - c[9], 200e-9, 300e-9, window="hann")
    out["v_lo_mixI_diff_mv"] = dsp.tone(f, a, flo, 15e6) * 1e3
    out["i_vdd12_ma"] = float(np.mean(c[15][m]) * 1e3); out["i_vdd33_ma"] = float(np.mean(c[16][m]) * 1e3)
    if flo > 3.52e9:
        cg, _, _ = fc.measure_cg(P, vt, r=r, swsoa=False)
        out.update(cg_i_db=cg["cg_i_db"], cg_q_db=cg["cg_q_db"], irr_db=cg["irr_db"])
    return out


def run(configs, P=P0, slope=0.48e9, vt0=None):
    st = {}
    for name, g in configs.items():
        g, Pc, rs = (g if isinstance(g, tuple) else (g, P, None))
        st[name] = dict(groups=g, P=Pc, rscale=rs, vt=(vt0 or {}).get(name, VT_PRE), hist=[])
    for rnd in range(4):
        todo = [n for n, s in st.items() if not s.get("done")]
        if not todo:
            break
        res = rxsim.run_many([dict(body=body(st[n]["groups"], st[n]["vt"], st[n]["P"], st[n]["rscale"]), corner="mos_tt@27", swsoa=False, name="ab") for n in todo])
        for n, r in zip(todo, res):
            s = st[n]
            m = measure(r, s["P"], s["vt"], s["groups"]); m["vtune"] = s["vt"]; s["hist"].append(m)
            if not m["osc"]:
                s["done"] = True; continue
            if abs(m["flo_ghz"] * 1e9 - 3.6e9) < 8e6 and "cg_i_db" in m:
                s["done"] = True; continue
            s["vt"] = s["vt"] + (3.6e9 - m["flo_ghz"] * 1e9) / slope
        print("round", rnd, {n: round(st[n]["hist"][-1].get("flo_ghz", 0), 4) for n in todo}, flush=True)
    return {n: dict(groups=s["groups"], rscale=s["rscale"], lna=s["P"]["lna"]["mr"], result=s["hist"][-1], steps=len(s["hist"])) for n, s in st.items()}


if __name__ == "__main__":
    cfg = {"none": []}
    cfg.update({f"+{g}": [g] for g in GROUPS})
    cfg.update({f"-{g}": [x for x in GROUPS if x != g] for g in GROUPS})
    cfg["full"] = list(GROUPS)
    res = run(cfg)
    full = res["full"]["result"].get("cg_i_db"); none = res["none"]["result"].get("cg_i_db")
    table = {}
    for g in GROUPS:
        add = res[f"+{g}"]["result"].get("cg_i_db"); rem = res[f"-{g}"]["result"].get("cg_i_db")
        table[g] = dict(add_one_db=None if add is None or none is None else add - none, remove_one_db=None if rem is None or full is None else full - rem)
    json.dump(dict(note=__doc__, configs=res, attribution_cg_i=table, group_c="not modelled in the back-annotated deck: 0 dB by construction"),
              open(DATA / "ablate_tt27.json", "w"), indent=1, default=str)
    print(json.dumps(table, indent=1))
