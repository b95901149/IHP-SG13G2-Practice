"""ch5 W5b-1: generate every block cell (layout/<name>.gds), its LVS reference netlist (lvs/<name>.cir) and data/blocks/<name>.json.

    bash tools/kl.sh tools/gen_blocks.py [-rd only=name,name]

The layout is generated FROM the ch4 LVS netlists (chapters/04-rx5g-system/netlist/<blk>_lvs.cir, rx.py = single source of truth):
every M/R/C/svaricap line becomes a placed pcell with the netlist's parameters and nets.
LVS choice: the inductors (L*) and the ESD diodes (D*, they live in the esd_pad cell) are removed from the reference netlist, so
the block is LVS'd *without* them and the nets of their terminals are exposed as ports (lna: g0 g s1 d2, vco: tc).
Inductors are their own cells (ind_lg/ind_ld/ind_ls/ind_lt), each LVS'd against its own `L` line.
Deviations from the ch4 netlist text: lna `Rb iref g 20000` is a bare R there -> drawn as rhigh (rx.py res() convention, 20 kOhm).
"""
import json
import os
import re
import sys

import pya

ROOT = globals().get("root") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lay_lib as LL  # noqa: E402
from lay_lib import Block, Dev, mos_dev, res_dev, cmim_dev, rfcmim_dev, svaricap_dev, tap_dev, sn, put_via  # noqa: E402
from zoo_lib import new_layout, pcell, L, label as zlabel, box as zbox  # noqa: E402

NETDIR = os.path.join(ROOT, "..", "04-rx5g-system", "netlist")
only = [s for s in (globals().get("only") or "").split(",") if s]


def num(s):
    s = s.strip()
    if s.endswith("u"):
        return float(s[:-1])
    return float(s)


def parse(path):
    devs = []
    for line in open(path):
        line = line.strip()
        if not line or line[0] in "*." :
            continue
        tok = line.split()
        pos = [t for t in tok if "=" not in t]
        kv = {t.split("=")[0]: t.split("=")[1] for t in tok if "=" in t}
        if tok[0][0] == "R" and "l" in kv:      # poly resistors: draw (and reference) l on the 5 nm grid
            l = round(float(kv["l"][:-1]) / 0.005) * 0.005
            line = re.sub(r"(?<= )l=[0-9.eE+-]+u", "l=%gu" % round(l, 3), line)
            kv["l"] = "%gu" % round(l, 3)
        if tok[0][0] == "C" and pos[-1] == "cmim":       # the LVS deck calls the MIM class cap_cmim (ch2)
            line = line.replace(" cmim ", " cap_cmim ")
        devs.append(dict(name=tok[0], pos=pos[1:], kv=kv, line=line))
    return devs


def ref_netlist(blk, devs, ports, drop, subst=None, name=None):
    out = ["* ch5 reference netlist for block %s: ch4 %s_lvs.cir minus %s" % (blk, name or blk, sorted(drop)),
           ".subckt %s %s" % (blk, " ".join(ports))]
    n = 0
    for d in devs:
        if d["name"] in drop:
            continue
        out.append((subst or {}).get(d["name"], d["line"]))
        n += 1
    out.append(".ends")
    open(os.path.join(ROOT, "lvs", blk + ".cir"), "w").write("\n".join(out) + "\n")
    return n


def make_dev(ly, d, extra_gnd="gnd"):
    k = d["name"][0]
    p, kv = d["pos"], d["kv"]
    model = p[-1]
    nm = d["name"]
    if k == "M":
        return mos_dev(ly, nm, model, num(kv["w"]), num(kv["l"]), int(kv["ng"]), dict(D=p[0], G=p[1], S=p[2], B=p[3]))
    if k == "R":
        return res_dev(ly, nm, model, num(kv["w"]), num(kv["l"]), dict(A=p[0], B=p[1]))
    if k == "C":
        if model in ("cmim", "cap_cmim"):
            return cmim_dev(ly, nm, num(kv["w"]), num(kv["l"]), dict(P=p[0], N=p[1]))
        if model == "rfcmim":
            return rfcmim_dev(ly, nm, num(kv["w"]), num(kv["l"]), num(kv["wfeed"]), dict(P=p[0], N=p[1], T=p[2]))
        if model == "sg13_hv_svaricap":
            return svaricap_dev(ly, nm, num(kv["w"]), num(kv["l"]), int(kv["Nx"]), dict(G1=p[0], W=p[1], G2=p[2]))
    raise ValueError(d["line"])


# --------------------------------------------------------------------------------------------- block specs
# rows: lists of device names ('TAP' = extra p-tap on gnd, 'TAPN' = n-tap on vdd).  Devices with m>1 are drawn as m copies.
# cur: net current [mA] (track width rule 1 um/mA, see lay_lib).  ports: net -> side
SPEC = {
    "lna": dict(
        rows=[["Ccin", "Ccout", "Ccg2", "Ccbb", "Ccd", "Ccex"], ["M1", "M2", "Mr", "Rb", "Rrd", "TAP"]],
        cur=dict(vdd=4.3, gnd=4.3, d1=4.3, d2=4.3, s1=4.3, out=0.2, rfin=0.2, g=0.05, g0=0.05, iref=0.4),
        ports=dict(rfin="L", g0="L", g="L", iref="L", out="R", d2="R", s1="R", vdd="R", gnd="R"),
        drop=["Llg", "Lls", "Lld", "Desd1", "Desd2"],
        subst={"Rb": "Rb iref g gnd rhigh w=1u l=14.0u m=1 b=0"}),
    "mixer": dict(
        rows=[["Rrbp", "Rrbn", "Rrlp", "Rrln", "Rrdeg", "Rrlp1p0", "Rrlp1p1", "Rrln1p0", "Rrln1p1", "TAP"],
              ["Ccrfn", "Cclop", "Cclon", "Cclp", "Ccln"],
              ["Mrf1", "Mrf2", "Mlo1", "Mlo2", "Mlo3", "Mlo4"], ["Mtma", "Mtmb"]],
        cur=dict(vdd=2.9, gnd=2.9, n1=1.45, n2=1.45, tail=1.45, tailb=1.45, ifp=1.45, ifn=1.45, rf=0.05, rfn=0.05),
        ports=dict(rf="L", lop="L", lon="L", vbt="L", vcmrf="L", vcmlo="L", ifp="R", ifn="R", vdd="R", gnd="R")),
    "vco": dict(
        rows=[["Mx1", "Mx2", "TAP"], ["Mpt"], ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"],
              ["C9", "C10", "C11", "C12", "C13", "C14", "C15", "C16"]],
        cur=dict(vdd=4.1, gnd=4.1, tc=4.1, tp=2.05, tn=2.05, vtune=0.05, vbp=0.05),
        ports=dict(tp="L", tn="L", tc="L", vtune="L", vbp="L", vdd="R", gnd="R"),
        drop=["Ltank"]),
    "lobuf": dict(
        rows=[["Rrbbp", "Rrbbn", "Rrdp", "Rrdn", "TAP"], ["Ccbip", "Ccbin", "Ccbo"], ["Mbp", "Mbn", "Mtb"]],
        cur=dict(vdd=1.8, gnd=1.8, bs=1.8, dp=0.9, dn=0.9, out=0.1),
        ports=dict(tp="L", tn="L", vcm="L", vbt="L", out="R", vdd="R", gnd="R")),
    "isobuf": dict(
        rows=[["Rrbbp", "Rrbbn", "Rrdpp0", "Rrdpp1", "Rrdnp0", "Rrdnp1", "TAP"], ["Ccbip", "Ccbin"], ["Mbp", "Mbn", "Mtb"]],
        cur=dict(vdd=3.7, gnd=3.7, bs=3.7, op=1.85, on=1.85),
        ports=dict(tp="L", tn="L", vcm="L", vbq="L", op="R", on="R", vdd="R", gnd="R")),
    "iqnet": dict(
        rows=[["Rrip", "Rrin", "Rrqp", "Rrqn", "TAP"], ["Ccip", "Ccin", "Ccqp", "Ccqn"]],
        cur=dict(),
        ports=dict(inp="L", inn="L", vcm="L", xip="R", xin="R", yqp="R", yqn="R", gnd="R")),
    "bias": dict(
        rows=[["Rrdiv1", "Rrdiv2", "Rrdiv3", "Rrvq1", "Rrvq2", "TAP"], ["Mr1", "Mc", "Mr2"], ["Mp1", "Mp2", "Mpl"],
              ["Ccml_0", "Ccml_1", "Ccmr_0", "Ccmr_1"], ["Ccmq_0", "Ccmq_1", "Ccvbt_0", "Ccvbt_1"], ["Ccpg_0", "Ccpg_1"]],
        cur=dict(vdd=1.0, gnd=1.0, ibias=0.1, iref=0.4, vbp=0.2, vbt=0.2, vcmlo=0.1, vcmrf=0.1, vcmiq=0.1),
        ports=dict(ibias="L", vbt="R", vbp="R", iref="R", vcmlo="L", vcmrf="L", vcmiq="L", vdd="R", gnd="R")),
    "biasq": dict(
        rows=[["Mc", "Mq1", "TAP"], ["Mp1", "Mpq"], ["Ccvq_0", "Ccvq_1"]],
        cur=dict(vdd=0.5, gnd=0.5, pg=0.1, vbq=0.2),
        ports=dict(ibias="L", vbq="R", vdd="R", gnd="R")),
    "iqbuf": dict(
        rows=[["Rrbbp", "Rrbbn", "Rrb2p", "Rrb2n", "Rrpp", "Rrpn", "TAP"], ["Rrdpp0", "Rrdpp1", "Rrdnp0", "Rrdnp1"],
              ["Ccdp", "Ccdn", "Ccd2p", "Ccd2n"], ["Mpp", "Mpn", "Mbp", "Mbn"], ["Mtp", "Mtb"]],
        cur=dict(vdd=10.0, gnd=10.0, ps=4.3, bs=5.7, pp=2.15, pn=2.15, op=2.85, on=2.85),
        ports=dict(xp="L", xn="L", vcm="L", vbq="L", op="R", on="R", vdd="R", gnd="R")),
}
SPEC["q_iqbuf"] = dict(SPEC["iqbuf"])
SPEC["q_iqbuf"]["same_as"] = "iqbuf"


def build_block(name):
    shift = {}
    for it in range(40):
        try:
            return build_block1(name, shift)
        except LL.ColumnError as e:
            shift[e.dev] = shift.get(e.dev, 0.0) + 0.75
            print("  retry %s: %s -> shift %s" % (name, e, e.dev))
    raise RuntimeError("no column assignment for " + name)


def build_block1(name, shift):
    spec = SPEC[name]
    devs = parse(os.path.join(NETDIR, name + "_lvs.cir"))
    for i, d in enumerate(devs):          # lines replaced in the reference netlist are parsed in their replaced form
        if d["name"] in spec.get("subst", {}):
            tok = spec["subst"][d["name"]].split()
            devs[i] = dict(name=tok[0], pos=[t for t in tok if "=" not in t][1:],
                           kv={t.split("=")[0]: t.split("=")[1] for t in tok if "=" in t}, line=spec["subst"][d["name"]])
    byname = {d["name"]: d for d in devs}
    hdr = [l for l in open(os.path.join(NETDIR, name + "_lvs.cir")) if l.startswith(".subckt")][0].split()
    blk = Block(name, spec["cur"])
    rows = []
    placed = set()
    for r in spec["rows"]:
        row = []
        for nm in r:
            if nm == "TAP":
                row.append(tap_dev(blk.ly, "TAP_%d" % len(rows), "gnd"))
                continue
            d = byname[nm]
            m = int(d["kv"].get("m", 1))
            placed.add(nm)
            for i in range(m):
                dd = dict(d)
                dd["name"] = nm if m == 1 else "%s_m%d" % (nm, i)
                row.append(make_dev(blk.ly, dd))
        rows.append(row)
    missing = [d["name"] for d in devs if d["name"] not in placed and d["name"] not in spec.get("drop", [])]
    if missing:
        raise RuntimeError("%s: devices not placed: %s" % (name, missing))
    blk.place_rows(rows, shift=shift, gap=2.5)
    rec = blk.route(spec["ports"])
    ports = list(spec["ports"])
    n = ref_netlist(name, devs, ports, set(spec.get("drop", [])), spec.get("subst"), name)
    rec["n_ref_devices"] = n
    rec["ref_netlist"] = "lvs/%s.cir (ch4 %s_lvs.cir minus %s)" % (name, name, spec.get("drop", []))
    rec["ports_list"] = ports
    out = os.path.join(ROOT, "layout", name + ".gds")
    blk.ly.write(out)
    json.dump(rec, open(os.path.join(ROOT, "data", "blocks", name + ".json"), "w"), indent=1)
    print("%-8s %6.1f x %6.1f um  devs=%d  ports=%d" % (name, rec["size_um"][0], rec["size_um"][1], rec["n_devices"], len(rec["ports"])))


# --------------------------------------------------------------------------------------------- inductor cells
IND = {
    "ind_lg": ("inductor2", dict(w=10, s=2.1, d=226.39, nr=3), "Llg"),
    "ind_ld": ("inductor2", dict(w=10, s=2.1, d=217.33, nr=3), "Lld"),
    "ind_ls": ("inductor2", dict(w=12, s=2.1, d=132.1, nr=1), "Lls"),
    "ind_lt": ("inductor3", dict(w=6, s=2.1, d=97.82, nr=4), "Ltank"),
}


def build_inductor(name):
    kind, g, lname = IND[name]
    LL._VC.clear()
    ly = new_layout()
    top = ly.create_cell(name)
    pc = pcell(ly, kind, dict(w="%gu" % g["w"], s="%gu" % g["s"], d="%gu" % g["d"], nr_r=g["nr"]))
    bb = pc.dbbox()
    OX, OY = sn(-bb.left + 5.0), 20.0            # origin at bottom centre; 20 um margin below for the port stubs
    top.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, OX, OY)))
    lay = lambda k: ly.layer(*L[k])
    M3 = lay("Metal3")
    # TM1 feet: derive the two terminal stubs from the TopMetal1 polygons that start at y=-1 (pcell frame)
    tm1 = [p.bbox() for p in LL.region(pc, "TopMetal1").each() if p.bbox().bottom <= -900]
    tm1.sort(key=lambda b: b.left)
    pts = [(sn((b.left + b.right) / 2000.0), sn(0.0)) for b in tm1]
    top_t = "TopMetal1"
    if not pts:      # nr=1: single TM2 turn, the two feet are the TM2 polygon parts that start at y=-1 (x = +-7.05)
        xs = sorted({round(pp.x / 1000.0, 3) for q in LL.region(pc, "TopMetal2").each() for pp in q.each_point_hull() if pp.y == -1000})
        pts = [(sn((xs[0] + xs[1]) / 2.0), sn(0.0)), (sn((xs[2] + xs[3]) / 2.0), sn(0.0))]
        top_t = "TopMetal2"
    names = ["a", "b"] if kind == "inductor2" else ["a", "b"]
    for (x, y), nme in zip(pts, names):
        if top_t == "TopMetal1":
            put_via(top, "Metal3", "TopMetal1", OX + x, OY + y, (4, 4), (2, 2))
        else:
            put_via(top, "Metal3", "TopMetal2", OX + x, OY + y, (4, 4), (2, 2), (1, 1))
        top.shapes(M3).insert(pya.Box(LL.u(OX + x - 1.5), LL.u(OY - 14.0), LL.u(OX + x + 1.5), LL.u(OY + y + 1.0)))
        top.shapes(ly.layer(*L["Metal3T"])).insert(pya.Text(nme, LL.u(OX + x), LL.u(OY - 13.0)))
    ports = [dict(net=n, layer="Metal3", x=round(OX + x, 3), y=round(OY - 14.0, 3), w=3.0, side="B") for (x, y), n in zip(pts, names)]
    nets_l = "a b gnd"
    if kind == "inductor3":
        put_via(top, "Metal3", "TopMetal2", OX, OY + 0.0, (4, 4), (2, 2), (1, 1))
        top.shapes(M3).insert(pya.Box(LL.u(OX - 1.5), LL.u(OY - 14.0), LL.u(OX + 1.5), LL.u(OY + 1.0)))
        top.shapes(ly.layer(*L["Metal3T"])).insert(pya.Text("c", LL.u(OX), LL.u(OY - 13.0)))
        ports.append(dict(net="c", layer="Metal3", x=round(OX, 3), y=round(OY - 14.0, 3), w=3.0, side="B"))
        nets_l = "a c b gnd"
    # substrate tie
    tx, ty = OX + 12.0, OY - 12.0
    zbox(top, "Activ", tx, ty, tx + .78, ty + .78)
    zbox(top, "pSD", tx - .03, ty - .03, tx + .81, ty + .81)
    for cx in (.14, .48):
        for cy in (.14, .48):
            zbox(top, "Cont", tx + cx, ty + cy, tx + cx + .16, ty + cy + .16)
    zbox(top, "Metal1", tx + .14, ty + .09, tx + .64, ty + .69)
    zlabel(top, "Metal1T", tx + .39, ty + .39, "gnd")
    out = os.path.join(ROOT, "layout", name + ".gds")
    ly.write(out)
    ref = [l.strip() for l in open(os.path.join(NETDIR, {"ind_lg": "lna", "ind_ld": "lna", "ind_ls": "lna", "ind_lt": "vco"}[name] + "_lvs.cir"))
           if l.startswith(lname + " ")][0]
    toks = ref.split()
    # rebuild with this cell's nets
    kvs = " ".join(t for t in toks if "=" in t)
    model = [t for t in toks if "=" not in t][-1]
    open(os.path.join(ROOT, "lvs", name + ".cir"), "w").write(
        "* ch5 inductor cell %s\n.subckt %s %s\n%s %s %s %s\n.ends\n" % (name, name, nets_l.replace(" gnd", "") + " gnd", lname, nets_l, model, kvs))
    d = top.dbbox()
    rec = dict(name=name, bbox_um=[round(d.left, 3), round(d.bottom, 3), round(d.right, 3), round(d.top, 3)],
               size_um=[round(d.width(), 3), round(d.height(), 3)], ports=ports, n_devices=1, n_ref_devices=1,
               ref_netlist="lvs/%s.cir (%s of ch4 netlist)" % (name, lname), ports_list=[p["net"] for p in ports] + ["gnd"],
               note="ports are Metal3 pads at the bottom edge (y), connected through M3->TM1 (TM2 for tap c) via stacks")
    json.dump(rec, open(os.path.join(ROOT, "data", "blocks", name + ".json"), "w"), indent=1)
    print("%-8s %6.1f x %6.1f um" % (name, rec["size_um"][0], rec["size_um"][1]))


# --------------------------------------------------------------------------------------------- decap + ESD pad
def build_decap():
    name = "decap"
    blk = Block(name, dict(vdd=3.0, gnd=3.0))
    side = 72.0       # 5184 um2 <= 5625 um2 (pcell cap limit 8 pF)
    d1 = cmim_dev(blk.ly, "Cdec", side, side, dict(P="vdd", N="gnd"))
    blk.place_rows([[d1, tap_dev(blk.ly, "TAP", "gnd")]], gap=2.5)
    rec = blk.route(dict(vdd="L", gnd="R"))
    open(os.path.join(ROOT, "lvs", name + ".cir"), "w").write(
        "* ch5 decap unit: cmim %gx%g um (%g um2), TM1 = vdd (VDD33), M5 = gnd\n.subckt decap vdd gnd\nCdec vdd gnd cap_cmim w=%gu l=%gu m=1\n.ends\n" % (
            side, side, side * side, side, side))
    blk.ly.write(os.path.join(ROOT, "layout", name + ".gds"))
    rec.update(n_ref_devices=1, ref_netlist="lvs/decap.cir", ports_list=["vdd", "gnd"], cap_area_um2=side * side)
    json.dump(rec, open(os.path.join(ROOT, "data", "blocks", name + ".json"), "w"), indent=1)
    print("decap    %6.1f x %6.1f um  area=%g" % (rec["size_um"][0], rec["size_um"][1], side * side))


def build_esd_pad():
    """bondpad + diodevdd_2kv + diodevss_2kv, geometry of the ch2 lna_in block (DRC/LVS verified there), core side = M3 trunk"""
    name = "esd_pad"
    LL._VC.clear()
    ly = new_layout()
    top = ly.create_cell(name)
    lay = lambda k: ly.layer(*L[k])

    def M3(x1, y1, x2, y2):
        top.shapes(lay("Metal3")).insert(pya.Box(LL.u(x1), LL.u(y1), LL.u(x2), LL.u(y2)))

    def inst(pc, x, y):
        b = pc.dbbox()
        dx, dy = sn(x - b.left), sn(y - b.bottom)
        top.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, dx, dy)))
        return dx, dy

    inst(pcell(ly, "bondpad", {}), 0, 0)
    XR = 135.0
    # pad -> M3 trunk through two M3->TopMetal1 stacks (TM1 plate of the bondpad)
    for x in (45.0, 60.0):
        put_via(top, "Metal3", "TopMetal1", x, 40.0, (3, 3), (3, 3))
    M3(35.0, 37.0, XR, 43.0)
    o1 = inst(pcell(ly, "esd", dict(model="diodevdd_2kv")), 95, 48.0)
    o2 = inst(pcell(ly, "esd", dict(model="diodevss_2kv")), 115, 48.0)
    pad1 = (o1[0] - 0.32, o1[1] + 18.535)
    vdd1 = (o1[0] + 9.15, o1[1] + 18.99)
    pad2 = (o2[0] - 0.20, o2[1] + 18.535)
    vdd2 = (o2[0] + 4.86, o2[1] + 36.375)
    for p in (pad1, pad2, vdd1):
        put_via(top, "Metal2", "Metal3", p[0], p[1], (3, 6))
    put_via(top, "Metal1", "Metal3", vdd2[0], vdd2[1], (2, 2))
    for p in (pad1, pad2):
        M3(p[0] - 1.5, 37.0, p[0] + 1.5, p[1] + 1)
    RY1, RY2 = 92.0, 98.0
    M3(vdd1[0] - 3, RY1, XR, RY2)
    M3(vdd1[0] - 1.5, vdd1[1] - 1, vdd1[0] + 1.5, RY1 + 1)
    M3(vdd2[0] - 1.5, vdd2[1] - 1, vdd2[0] + 1.5, RY1 + 1)
    # gnd rail + substrate tie
    gx, gy = 104.0, 13.0
    zbox(top, "Activ", gx, gy, gx + .78, gy + .78)
    zbox(top, "pSD", gx - .03, gy - .03, gx + .81, gy + .81)
    for cx in (.14, .48):
        for cy in (.14, .48):
            zbox(top, "Cont", gx + cx, gy + cy, gx + cx + .16, gy + cy + .16)
    zbox(top, "Metal1", gx + .14, gy + .09, gx + .64, gy + .69)
    put_via(top, "Metal1", "Metal3", gx + .39, gy + .39, (2, 2))
    M3(gx - 3, 10.0, XR, 16.0)
    lt = lay("Metal3T")
    top.shapes(lt).insert(pya.Text("sig", LL.u(XR - 1), LL.u(40.0)))
    top.shapes(lt).insert(pya.Text("vdd", LL.u(XR - 1), LL.u(95.0)))
    top.shapes(lt).insert(pya.Text("gnd", LL.u(XR - 1), LL.u(13.0)))
    open(os.path.join(ROOT, "lvs", name + ".cir"), "w").write(
        "* ch5 ESD pad cell: bondpad (no LVS device) + diodevdd_2kv + diodevss_2kv; layout/terminal order as ch2 lna_in\n"
        ".subckt esd_pad sig vdd gnd\nDesd1 vdd sig gnd diodevdd_2kv m=1\nDesd2 vdd sig gnd diodevss_2kv m=1\n.ends\n")
    ly.write(os.path.join(ROOT, "layout", name + ".gds"))
    d = top.dbbox()
    ports = [dict(net="sig", side="R", layer="Metal3", x=XR, y=40.0, w=6.0), dict(net="vdd", side="R", layer="Metal3", x=XR, y=95.0, w=6.0),
             dict(net="gnd", side="R", layer="Metal3", x=XR, y=13.0, w=6.0)]
    rec = dict(name=name, bbox_um=[round(d.left, 3), round(d.bottom, 3), round(d.right, 3), round(d.top, 3)],
               size_um=[round(d.width(), 3), round(d.height(), 3)], ports=ports, n_devices=3, n_ref_devices=2,
               ref_netlist="lvs/esd_pad.cir", ports_list=["sig", "vdd", "gnd"],
               note="bondpad centre (40,40.005); port 'sig' also reachable on TopMetal2 (pad)")
    json.dump(rec, open(os.path.join(ROOT, "data", "blocks", name + ".json"), "w"), indent=1)
    print("esd_pad  %6.1f x %6.1f um" % (rec["size_um"][0], rec["size_um"][1]))


if __name__ == "__main__":
    todo = only or (["lna", "mixer", "vco", "lobuf", "isobuf", "iqnet", "bias", "biasq", "iqbuf", "ind_lg", "ind_ld", "ind_ls", "ind_lt",
                     "decap", "esd_pad"])
    for n in todo:
        if n in SPEC and n != "q_iqbuf":
            build_block(n)
        elif n == "q_iqbuf":
            pass
        elif n in IND:
            build_inductor(n)
        elif n == "decap":
            build_decap()
        elif n == "esd_pad":
            build_esd_pad()
