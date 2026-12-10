#!/usr/bin/env python3
"""backannot.py - ch5 W5d: post-layout RC / L / k back-annotation of the tt27 full chain from data/routes.json + data/top_k.json.

    python3 backannot.py            -> data/backannot_nets.json (per-net R, C, L)  and, after the run, data/backannot_rc.json
    python3 backannot.py --nets     only the per-net table (no simulation)

Per net (routes.json segments: net, layer, width_um, length_um, vias):
  R = sum over wire segments  Rsh(layer) * l / w   +   sum over via records  R_via(level) / n_cuts(array width)
      Rsh typ (process spec 2.13): M1 110, M2..M5 88, TM1 18, TM2 11 mohm/sq.  R_via (spec 2.14): Via1..Via4 9 ohm/cut typ (5..20);
      TopVia1/TopVia2: spec value not retrieved -> ASSUMED 3 ohm/cut (flagged).  Cuts: Via1-4 0.19 um at 0.41 pitch, TopVia1 0.42 at 0.84.
  C = sum  Sakurai-Tamaru line over plane  eps_ox (1.15 w/h + 2.80 (t/h)^0.222) * l   (h, t of the PDK stack as in floorplan.py), isolated line.
  L = sum over TopMetal1 (and, reported separately, all) segments of the partial self inductance of a rectangular bar
      L = mu0/2pi l [ln(2l/(w+t)) + 0.5 + 0.2235 (w+t)/l]   (per segment, series sum, no mutual terms).
Negative / zero widths (known routes.json bug) are CLAMPED: the median positive width of the same net+layer, else the layer default
(Metal3-5 2 um, TopMetal1 4 um) - counted in `clamped_segments`.
Tree nets: routes.json has no topology, so a branch gets share = branch length (data/top_lengths.json) / total net length of
R, C, L (capped at 1); nets without a branch length use the whole net.
Simulation: prelayout.py machinery (series R + L between the net and the instance pin, C/2 at both ends), plus K cards from top_k.json
(K = M / sqrt(L0_1 L0_2), M = k sqrt(L1 L2) with the pcell L, L_half = L_LT / (2 (1 + 0.85))).  Also the tank leads tp/tn -> LT as series R+L(+C).
"""
import json, math, statistics, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CH = HERE.parent
DATA = CH / "data"

RSH = {"Metal1": 0.110, "Metal2": 0.088, "Metal3": 0.088, "Metal4": 0.088, "Metal5": 0.088, "TopMetal1": 0.018, "TopMetal2": 0.011}
STACK = {"Metal3": (2.923, 0.49), "Metal4": (3.953, 0.49), "Metal5": (4.983, 0.49), "TopMetal1": (6.323, 2.0), "TopMetal2": (8.323, 3.0),
         "Metal1": (0.933, 0.42), "Metal2": (1.893, 0.49)}
DEF_W = {"Metal1": 1.0, "Metal2": 2.0, "Metal3": 2.0, "Metal4": 2.0, "Metal5": 2.0, "TopMetal1": 4.0, "TopMetal2": 4.0}
VIA = {  # level: (ohm per cut, cut size, pitch)
    "Via1": (9.0, 0.19, 0.41), "Via2": (9.0, 0.19, 0.41), "Via3": (9.0, 0.19, 0.41), "Via4": (9.0, 0.19, 0.41),
    "TopVia1": (3.0, 0.42, 0.84), "TopVia2": (3.0, 0.9, 1.8)}
ORDER = ["Metal1", "Metal2", "Metal3", "Metal4", "Metal5", "TopMetal1", "TopMetal2"]
LEVEL = ["Via1", "Via2", "Via3", "Via4", "TopVia1", "TopVia2"]    # level i connects ORDER[i] - ORDER[i+1]
EPS = 3.9 * 8.854e-18        # F/um


def via_levels(a, b):
    i, j = sorted((ORDER.index(a), ORDER.index(b)))
    return LEVEL[i:j]


def via_R(a, b, width):
    r = 0.0
    for lv in via_levels(a, b):
        rv, cut, pitch = VIA[lv]
        n = max(1, int((max(width, cut) - cut) / pitch) + 1) ** 2
        r += rv / n
    return r


def bar_L(l, w, t):
    """partial self inductance (H) of a rectangular bar, l, w, t in um."""
    if l <= 0.05:
        return 0.0
    return 2e-7 * l * 1e-6 * (math.log(2 * l / (w + t)) + 0.5 + 0.2235 * (w + t) / l)


def load_routes(path=None):
    return json.load(open(path or DATA / "routes.json"))["nets"]


def net_rc(name, segs):
    clamped = 0
    pos = {}
    for s in segs:
        if s["width_um"] > 0 and not s["layer"].startswith("via"):
            pos.setdefault(s["layer"], []).append(s["width_um"])
    R = C = Lt = La = Ltot = 0.0
    via_r = 0.0
    nvia = 0
    by_layer = {}
    rpl_min = None
    for s in segs:
        ly = s["layer"]
        if ly.startswith("via:"):
            a, b = ly[4:].split("-")
            n = max(1, int(s.get("vias", 1)))
            via_r += via_R(a, b, s["width_um"]) / n
            nvia += n
            continue
        w = s["width_um"]
        if w <= 0:
            w = statistics.median(pos[ly]) if ly in pos else DEF_W.get(ly, 2.0)
            clamped += 1
        l = s["length_um"]
        if l <= 0:
            continue
        h, t = STACK.get(ly, (3.0, 0.5))
        R += RSH[ly] * l / w
        C += EPS * (1.15 * w / h + 2.80 * (t / h) ** 0.222) * l * 1e15
        lL = bar_L(l, w, t) * 1e9
        La += lL
        if ly == "TopMetal1":
            Lt += lL
        Ltot += l
        by_layer[ly] = by_layer.get(ly, 0.0) + l
        rpl = RSH[ly] / w
        rpl_min = rpl if rpl_min is None else min(rpl_min, rpl)
    return dict(length_um=round(Ltot, 2), R_wire_ohm=R, R_via_ohm=via_r, R_ohm=R + via_r, C_fF=C, L_tm1_nH=Lt, L_all_nH=La, vias=nvia,
                clamped_segments=clamped, by_layer_um=by_layer, R_per_um_widest=rpl_min)


def all_nets(routes=None):
    routes = routes or load_routes()
    return {n: net_rc(n, v["segments"]) for n, v in routes.items()}


# ---------------------------------------------------------------------------------------------------- simulation
# (instance prefix, node in the instance line, route net, branch key, gnd node, kind)  kind: "wire" = R+L+C pi, "lead" = tank lead (R+L+C/2 ends)
EDITS = [("Xlg", "g0", "g0", None, "gnd"), ("Xlg", "g", "g", None, "gnd"), ("Xld", "d2", "d2", None, "gnd"), ("Xls", "s1", "s1", None, "gnd"),
         ("Xmi", "lnaout", "lnaout", "lnaout_i", "0"), ("Xmq", "lnaout", "lnaout", "lnaout_q", "0"),
         ("Xtank", "tp", "tp", "tank_lt_tp", "gnd"), ("Xtank", "tn", "tn", "tank_lt_tn", "gnd"),
         ("Xiso", "tp", "tp", "tank_isobuf_tp", "0"), ("Xiso", "tn", "tn", "tank_isobuf_tn", "0"),
         ("Xbuf", "tp", "tp", "REST_tp", "0"), ("Xbuf", "tn", "tn", "REST_tn", "0"),
         ("Xph", "iso_p", "iso_p", None, "0"), ("Xph", "iso_n", "iso_n", None, "0"),
         ("Xib", "i_xp", "i_xp", None, "0"), ("Xib", "i_xn", "i_xn", None, "0"), ("Xqb", "q_yp", "q_yp", None, "0"), ("Xqb", "q_yn", "q_yn", None, "0"),
         ("Xmi", "i_op", "i_op", None, "0"), ("Xmi", "i_on", "i_on", None, "0"), ("Xmq", "q_op", "q_op", None, "0"), ("Xmq", "q_on", "q_on", None, "0"),
         ("Xmi", "ifpi", "IF_IP", None, "0"), ("Xmi", "ifni", "IF_IN", None, "0"), ("Xmq", "ifpq", "IF_QP", None, "0"), ("Xmq", "ifnq", "IF_QN", None, "0"),
         ("Xbuf", "lobo", "LO_OUT", None, "0")]


def branch_share(net, key, nets, tl):
    tot = nets[net]["length_um"]
    if key is None or tot <= 0:
        return 1.0
    if key.startswith("REST_"):
        n = key[5:]
        used = tl.get(f"tank_lt_{n}", 0) + tl.get(f"tank_isobuf_{n}", 0)
        return max(tot - used, 0.1 * tot) / tot
    return min(1.0, tl[key] / tot) if key in tl else 1.0


def net_table(nets=None):
    nets = nets or all_nets()
    tl = json.load(open(DATA / "top_lengths.json"))
    rows = []
    for ed in EDITS:
        inst, node, rn, key, gnd = ed
        if rn not in nets:
            continue
        s = branch_share(rn, key, nets, tl)
        d = nets[rn]
        rows.append(dict(inst=inst, node=node, route_net=rn, branch=key, share=round(s, 3), R_ohm=d["R_ohm"] * s, C_fF=d["C_fF"] * s, L_nH=d["L_tm1_nH"] * s,
                         L_all_nH=d["L_all_nH"] * s, length_um=d["length_um"]))
    return rows


def patch(net, rows):
    lines = net.split("\n")
    for r in rows:
        inst, node = r["inst"], r["node"]
        gnd = next(e[4] for e in EDITS if e[0] == inst and e[1] == node)
        for i, ln in enumerate(lines):
            tok = ln.split()
            if tok and tok[0] == inst and node in tok[1:-1]:
                new = f"{node}__{inst.lower()}"
                tok[tok.index(node, 1)] = new
                mid = f"{node}__m{inst.lower()}"
                ins = [f"Rba_{inst}_{node} {node} {mid} {max(r['R_ohm'], 1e-3):.5g}"]
                if r["L_nH"] > 1e-4:
                    ins.append(f"Lba_{inst}_{node} {mid} {new} {r['L_nH'] * 1e-9:.5g}")
                else:
                    ins.append(f"Rbb_{inst}_{node} {mid} {new} 1m")
                ins += [f"Cba_{inst}_{node}a {node} {gnd} {r['C_fF'] / 2:.5g}f", f"Cba_{inst}_{node}b {new} {gnd} {r['C_fF'] / 2:.5g}f"]
                lines[i:i + 1] = [" ".join(tok)] + ins
                break
        else:
            raise RuntimeError(f"edit target not found: {inst} {node}")
    return "\n".join(lines)


def kcards(P):
    import spiral as sp
    import prelayout as pl
    k = json.load(open(DATA / "top_k.json"))
    L = {n: v * 1e-12 for n, v in k["L_pH"].items()}
    Lh = L["LT"] / (2 * (1 + 0.85))
    L["LTa"] = L["LTb"] = Lh
    L0 = pl.l0s()
    l0 = {"Lg": L0["Lg"], "Ld": L0["Ld"], "Ls": L0["Ls"], "LTa": L0["LTh"], "LTb": L0["LTh"]}
    names = {"Lg": "l.xlna.xlg.l0", "Ld": "l.xlna.xld.l0", "Ls": "l.xlna.xls.l0", "LTa": "l.xvco.xtank.l0a", "LTb": "l.xvco.xtank.l0b"}
    cards, kv = [], {}
    for pair, kk in k["k"].items():
        a, b = pair.split("-")
        if a == "LT":          # loop value: informational only (the halves are coupled)
            continue
        M = kk * math.sqrt(L[a] * L[b])
        ks = M / math.sqrt(l0[a] * l0[b])
        cards.append(f"Kba_{a}_{b} {names[a]} {names[b]} {ks:.6g}")
        kv[pair] = ks
    return "\n".join(cards) + "\n", kv


def run(tag="tt27"):
    sys.path.insert(0, str(CH.parent / "04-rx5g-system" / "tools"))
    sys.path.insert(0, str(CH.parent / "03-lna-design" / "tools"))
    import rx, rxsim, fullchain as fc
    P = rx.params()
    vt = json.load(open(CH.parent / "04-rx5g-system" / "logs" / "stage_vt.json"))["vtune_3p6_tt27"]
    rows = net_table()
    orig = rx.top
    rx.top = lambda *a, **kw: patch(orig(*a, **kw), rows)
    cards, kv = kcards(P)
    out, r, _ = fc.measure_cg(P, vt, swsoa=False, extra=cards)
    base = json.load(open(CH / "data" / "prelayout_rc.json"))
    res = dict(corner="mos_tt@27", vtune=vt, K_spice=kv, edits=len(rows), ok=r["ok"], err=rxsim.errs(r, 3),
               result={k: out[k] for k in ("flo_ghz", "fif_mhz", "cg_i_db", "cg_q_db", "phase_deg", "phase_err_deg", "irr_db", "lo_leak_rfpad_dbm", "i_vdd12_ma", "i_vdd33_ma", "tank_amp_se")},
               prelayout_floorplan_rc=base["result"], ch4_reference=base["ch4_reference"],
               notes="routes.json widths clamped if <=0; V_TUNE and all components unchanged (no retune); no ESD / pad C on IF, LO, VTUNE")
    json.dump(res, open(DATA / f"backannot_rc.json", "w"), indent=1)
    return res


if __name__ == "__main__":
    nets = all_nets()
    rows = net_table(nets)
    json.dump(dict(nets={n: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()} for n, d in nets.items()},
                   sim_branches=[{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows],
                   clamped_total=sum(d["clamped_segments"] for d in nets.values()),
                   assumptions="see module docstring; TopVia1/2 3 ohm/cut assumed"), open(DATA / "backannot_nets.json", "w"), indent=1)
    if "--nets" not in sys.argv:
        r = run()
        print(json.dumps(r["result"], indent=0))
