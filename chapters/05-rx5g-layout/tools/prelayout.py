#!/usr/bin/env python3
"""prelayout.py - ch5 W5a step 3: one tt27 full-chain run with floorplan route RC (pi sections) and floorplan k (K cards).
No retuning: same params / V_TUNE as ch4.  Output ../data/prelayout_rc.json.
Route RC (data/floorplan.json nets): series R + C/2 at each end, inserted at the instance pin that the net drives:
  LNA leads g0, g, d2, s1; lnaout_i/_q; LO: tp/tn -> isobuf and -> lobuf, iso_p/n, i_x*, q_y*, i_o*, q_o*; IF: if* (mixer pin -> load node).
Coupling: K between the L0 elements of the ind subckts, K = M / sqrt(L0_1 L0_2) so that the total mutual of the PDK coil pair is preserved
(M from kextract Neumann, signed, current direction p1 -> p2 = LA -> LB).  LT halves coupled separately (la->lc, lc->lb)."""
import json, re, sys, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
CH = HERE.parent
CH4 = CH.parent / "04-rx5g-system"
sys.path.insert(0, str(CH4 / "tools"))
sys.path.insert(0, str(CH.parent / "03-lna-design" / "tools"))
import rx, rxsim, fullchain as fc
import spiral as sp

FP = json.load(open(CH / "data" / "floorplan.json"))
NET = {n["net"]: n for n in FP["nets"]}
P = rx.params()
VT = json.load(open(CH4 / "logs" / "stage_vt.json"))["vtune_3p6_tt27"]

# (instance line prefix, node in that line, floorplan net, gnd node name in that scope)
EDITS = [("Xlg", "g0", "g0", "gnd"), ("Xlg", "g", "g", "gnd"), ("Xld", "d2", "d2", "gnd"), ("Xls", "s1", "s1", "gnd"),
         ("Xmi", "lnaout", "lnaout_i", "0"), ("Xmq", "lnaout", "lnaout_q", "0"),
         ("Xiso", "tp", "tp_iso", "0"), ("Xiso", "tn", "tn_iso", "0"), ("Xbuf", "tp", "tp_lob", "0"), ("Xbuf", "tn", "tn_lob", "0"),
         ("Xph", "iso_p", "iso_p", "0"), ("Xph", "iso_n", "iso_n", "0"),
         ("Xib", "i_xp", "i_xp", "0"), ("Xib", "i_xn", "i_xn", "0"), ("Xqb", "q_yp", "q_yp", "0"), ("Xqb", "q_yn", "q_yn", "0"),
         ("Xmi", "i_op", "i_op", "0"), ("Xmi", "i_on", "i_on", "0"), ("Xmq", "q_op", "q_op", "0"), ("Xmq", "q_on", "q_on", "0"),
         ("Xmi", "ifpi", "ifpi", "0"), ("Xmi", "ifni", "ifni", "0"), ("Xmq", "ifpq", "ifpq", "0"), ("Xmq", "ifnq", "ifnq", "0")]


def patch(net, use_rc=True):
    lines = net.split("\n")
    n_edit = 0
    for inst, node, fpnet, gnd in EDITS:
        for i, ln in enumerate(lines):
            tok = ln.split()
            if tok and tok[0] == inst and node in tok[1:-1]:
                d = NET[fpnet]
                new = f"{node}__{inst.lower()}"
                j = tok.index(node, 1)
                tok[j] = new
                ins = [f"Rrc_{inst}_{node} {node} {new} {max(d['R_ohm'], 1e-3):.5g}",
                       f"Crc_{inst}_{node}a {node} {gnd} {d['C_fF'] / 2:.5g}f", f"Crc_{inst}_{node}b {new} {gnd} {d['C_fF'] / 2:.5g}f"]
                lines[i:i + 1] = [" ".join(tok)] + ins
                n_edit += 1
                break
        else:
            raise RuntimeError(f"edit target not found: {inst} {node}")
    return "\n".join(lines), n_edit


def l0s():
    out = {}
    for n, key in (("Lg", "lg"), ("Ld", "ld"), ("Ls", "ls")):
        g = P["lna"][key]
        out[n] = sp.Spiral("x", g["w"], g["s"], g["d"], g["nr"]).L0
    t = P["vco"]["tank"]
    s = sp.Spiral("t", t["w"], t["s"], t["d"], t["nr"])
    Lb = [l / 2 for l in s.L_br]
    out["LTh"] = (s.L / 2 - sum(Lb)) / (1 + t["k"])
    return out


def kcards():
    M = {k: v * 1e-12 for k, v in FP["M_pH"].items()}
    L0 = l0s()
    names = {"Lg": "l.xlna.xlg.l0", "Ld": "l.xlna.xld.l0", "Ls": "l.xlna.xls.l0", "LTa": "l.xvco.xtank.l0a", "LTb": "l.xvco.xtank.l0b"}
    cards, kv = [], {}
    for n in ("Lg", "Ld", "Ls"):
        for h in ("a", "b"):
            k = M[f"LT{h}-{n}"] / math.sqrt(L0["LTh"] * L0[n])
            cards.append(f"Kt{h}{n} {names['LT' + h]} {names[n]} {k:.6g}")
            kv[f"LT{h}-{n}"] = k
    for a, b in (("Lg", "Ld"), ("Lg", "Ls"), ("Ld", "Ls")):
        k = M[f"{a}-{b}"] / math.sqrt(L0[a] * L0[b])
        cards.append(f"K{a}{b} {names[a]} {names[b]} {k:.6g}")
        kv[f"{a}-{b}"] = k
    return "\n".join(cards) + "\n", kv, L0


def main():
    orig = rx.top
    rx.top = lambda *a, **k: patch(orig(*a, **k))[0]
    net, n = patch(orig(P, vtune=VT, rf=[(3.5e9, -40)], kick=True))
    cards, kv, L0 = kcards()
    out, r, _ = fc.measure_cg(P, VT, swsoa=False, extra=cards)
    base = json.load(open(CH4 / "data" / "ch4_typ.json"))["full_chain"]
    res = dict(corner="mos_tt@27", vtune=VT, rc_edits=n, K_spice=kv, L0_nH={k: v * 1e9 for k, v in L0.items()},
               result={k: out[k] for k in ("flo_ghz", "fif_mhz", "cg_i_db", "cg_q_db", "phase_deg", "phase_err_deg", "amp_ratio_db", "irr_db", "lo_leak_rfpad_dbm", "i_vdd12_ma", "i_vdd33_ma", "tank_amp_se")},
               ch4_reference={k: base[k] for k in ("flo_ghz", "cg_i_db", "cg_q_db", "phase_deg", "phase_err_deg", "irr_db", "lo_leak_rfpad_dbm")},
               ok=r["ok"], err=rxsim.errs(r, 3), sim_time_s=r["time"],
               notes="route RC from floorplan.json (no ESD/pad capacitance on IF / LO / VTUNE; no tank-net RC), no retune, V_TUNE unchanged; LO frequency shifts with the added tank C")
    json.dump(res, open(CH / "data" / "prelayout_rc.json", "w"), indent=1)
    print(json.dumps(res["result"], indent=0))


if __name__ == "__main__":
    main()
