"""ch5 W5b-2: full-chip assembly of the rx5g receiver.   bash tools/kl.sh tools/gen_top.py [-rd stage=place]

 * cells = the block GDS of gen_blocks.py (all labels removed, they would short same-name nets in the flat LVS), placed on a fixed
   floor plan (I mixer / iqbuf north of the axis y=A, Q south = exact mirror (R180 of the MY cell), iqnet + iso + vco on the axis);
 * every cell port (Metal3 track end on the cell edge) gets an "escape": Metal3 stub straight out of the cell to a grid column,
   Metal4 jog (or Metal5 jog for faces looking north/south) to a grid row -> a pin node of the maze router;
 * maze router on a 4 um grid: Metal4 vertical, Metal5 horizontal, TopMetal1 both ways (RF/LO nets only prefer TopMetal1);
   all geometry is built from the grid (pitch 4 um, wires <= 3 um) so spacing is DRC-clean by construction;
 * I/Q symmetric nets: only the I half is routed, the Q half is the mirror image about y=A (equal length by construction);
 * pads (15), ESD (esd_pad cells on the signal pads, esd_only next to the LNA input), sealring.
Outputs: layout/rx_top.gds, lvs/rx_top.cir, data/routes.json, data/top_info.json
"""
import heapq
import json
import math
import os
import sys
import time

import numpy as np
import pya

ROOT = globals().get("root") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lay_lib as LL                                  # noqa: E402
from lay_lib import put_via, sn                       # noqa: E402
from zoo_lib import L, new_layout, pcell        # noqa: E402

STAGE = globals().get("stage") or "all"
P = 4.0                     # router pitch
A = 880.0                   # mirror axis (y) = die centre (I/Q halves equidistant from their pad rows)
DW, DH = 2600.0, 1760.0     # die
INSET = 115.0              # pad centre to die edge (Pad.dR: >= 25 um pad opening to edge seal)
DX = 40.0                   # shift of the LO / mixer columns (tuning knob)
JA = int(round(A / P))      # axis row index
NX, NY = int(DW / P) + 1, int(DH / P) + 1
CLR = 3.0                   # obstacle margin around cells (um)

BLK = ["lna", "mixer", "vco", "lobuf", "isobuf", "iqnet", "iqbuf", "bias", "biasq", "esd_pad", "ind_lg", "ind_ld", "ind_ls",
       "ind_lt", "decap"]
INFO = {b: json.load(open(os.path.join(ROOT, "data", "blocks", b + ".json"))) for b in BLK}

LL._VC.clear()
ly = new_layout()
top = ly.create_cell("rx_top")
li = lambda k: ly.layer(*L[k])


def rect(layer, x1, y1, x2, y2):
    top.shapes(li(layer)).insert(pya.DBox(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))


# ------------------------------------------------------------------------------------------------ load cells
opt = pya.LoadLayoutOptions()
opt.cell_conflict_resolution = pya.LoadLayoutOptions.CellConflictResolution.RenameCell
CELL = {}
for b in BLK:
    ly.read(os.path.join(ROOT, "layout", b + ".gds"), opt)
    CELL[b] = ly.cell(b)
for k in ("Metal1T", "Metal2T", "Metal3T", "Metal4T", "Metal5T", "TopMetal1T", "TopMetal2T"):
    for c in ly.each_cell():
        c.shapes(li(k)).clear()


# ------------------------------------------------------------------------------------------------ extra cells
def make_pad_cells():
    """pad_only: bondpad + M3 trunk (as esd_pad without diodes);  esd_only: the two diodes of esd_pad without the bondpad"""
    pad = ly.create_cell("pad_only")
    ins = lambda c, pc, x, y: c.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, x, y)))
    bp = pcell(ly, "bondpad", {})
    bb = bp.dbbox()
    pad.insert(pya.DCellInstArray(bp.cell_index(), pya.DTrans(0, False, sn(0 - bb.left), sn(0 - bb.bottom))))
    for x in (45.0, 60.0):
        put_via(pad, "Metal3", "TopMetal1", x, 40.0, (3, 3), (3, 3))
    pad.shapes(li("Metal3")).insert(pya.DBox(35.0, 37.0, 135.0, 43.0))
    es = ly.create_cell("esd_only")
    def ins2(pc, x, y):
        b = pc.dbbox()
        dx, dy = sn(x - b.left), sn(y - b.bottom)
        es.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, dx, dy)))
        return dx, dy

    o1 = ins2(pcell(ly, "esd", dict(model="diodevdd_2kv")), 95, 48.0)
    o2 = ins2(pcell(ly, "esd", dict(model="diodevss_2kv")), 115, 48.0)
    M3 = lambda x1, y1, x2, y2: es.shapes(li("Metal3")).insert(pya.DBox(x1, y1, x2, y2))
    pad1 = (o1[0] - 0.32, o1[1] + 18.535)
    vdd1 = (o1[0] + 9.15, o1[1] + 18.99)
    pad2 = (o2[0] - 0.20, o2[1] + 18.535)
    vdd2 = (o2[0] + 4.86, o2[1] + 36.375)
    for p in (pad1, pad2, vdd1):
        put_via(es, "Metal2", "Metal3", p[0], p[1], (3, 6))
    put_via(es, "Metal1", "Metal3", vdd2[0], vdd2[1], (2, 2))
    M3(35.0, 37.0, 135.0, 43.0)
    for p in (pad1, pad2):
        M3(p[0] - 1.5, 37.0, p[0] + 1.5, p[1] + 1)
    M3(vdd1[0] - 3, 92.0, 135.0, 98.0)
    M3(vdd1[0] - 1.5, vdd1[1] - 1, vdd1[0] + 1.5, 93.0)
    M3(vdd2[0] - 1.5, vdd2[1] - 1, vdd2[0] + 1.5, 93.0)
    gx, gy = 104.0, 13.0
    zb = lambda k, x1, y1, x2, y2: es.shapes(li(k)).insert(pya.DBox(x1, y1, x2, y2))
    zb("Activ", gx, gy, gx + .78, gy + .78)
    zb("pSD", gx - .03, gy - .03, gx + .81, gy + .81)
    for cx in (.14, .48):
        for cy in (.14, .48):
            zb("Cont", gx + cx, gy + cy, gx + cx + .16, gy + cy + .16)
    zb("Metal1", gx + .14, gy + .09, gx + .64, gy + .69)
    put_via(es, "Metal1", "Metal3", gx + .39, gy + .39, (2, 2))
    M3(gx - 3, 10.0, 135.0, 16.0)
    CELL["pad_only"], CELL["esd_only"] = pad, es
    INFO["pad_only"] = dict(bbox_um=[0, 0, 135, 98], ports=[dict(net="sig", side="R", x=135.0, y=40.0, w=6.0)])
    INFO["esd_only"] = dict(bbox_um=[35, 0, 135, 98], ports=INFO["esd_pad"]["ports"])


make_pad_cells()


def make_clamp_cell():
    """power clamp: PDK nmoscl_2 (M3 bar VDD at local y 16.2..20.7, M3 bar VSS at y -3.0..-0.1); landings are added at chip level"""
    c = ly.create_cell("clamp")
    pc = pcell(ly, "esd", dict(model="nmoscl_2"))
    c.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, 0.0, 0.0)))
    CELL["clamp"] = c
    INFO["clamp"] = dict(bbox_um=[-2.25, -3.02, 34.96, 20.68], ports=[])


make_clamp_cell()

# ------------------------------------------------------------------------------------------------ floor plan
INST = {}      # name -> dict(cell, rot, mir, ox, oy, T)


def T_of(rot, mir):
    return pya.DTrans(rot, mir, 0.0, 0.0)


def place(name, cell, rot, mir, ref, at):
    """ref = ('port', pname) | ('bbox', 'sw'|'se'|'nw'|'ne') ; `at` = target (x, y) of that reference point (um)"""
    T = T_of(rot, mir)
    inf = INFO[cell]
    if ref[0] == "port":
        pp = [p for p in inf["ports"] if p["net"] == ref[1]][0]
        q = T * pya.DPoint(pp["x"], pp["y"])
    else:
        x1, y1, x2, y2 = inf["bbox_um"]
        pts = [T * pya.DPoint(x, y) for x in (x1, x2) for y in (y1, y2)]
        xs, ys = [p.x for p in pts], [p.y for p in pts]
        q = pya.DPoint(min(xs) if "w" in ref[1] else max(xs), min(ys) if "s" in ref[1] else max(ys))
    ox, oy = sn(at[0] - q.x), sn(at[1] - q.y)
    INST[name] = dict(cell=cell, rot=rot, mir=mir, ox=ox, oy=oy, T=pya.DTrans(rot, mir, ox, oy))
    return INST[name]


def mirror_inst(name, src):
    """Q copy of the I instance `src` (about y = A): R180 of the MY cell"""
    s = INST[src]
    assert s["rot"] == 2 and s["mir"]
    INST[name] = dict(cell=s["cell"], rot=2, mir=False, ox=s["ox"], oy=sn(2 * A - s["oy"]), T=pya.DTrans(2, False, s["ox"], sn(2 * A - s["oy"])))


MY = (2, True)
# ---- LNA group (west)
place("lna", "lna", 0, False, ("port", "out"), (630.0, A))
place("Lg", "ind_lg", 0, False, ("port", "a"), (445.0, A + 200.0))
place("Ld", "ind_ld", 2, False, ("port", "a"), (480.0, A - 190.0))
place("Ls", "ind_ls", 3, False, ("port", "a"), (720.0, A + 130.0))
# ---- mixers / iqbufs (MY at the north, R180 at the south)
place("mixI", "mixer", *MY, ("bbox", "nw"), (1060.0, A + 20.0 + 174.35))
place("ibI", "iqbuf", *MY, ("bbox", "nw"), (1410.0, A + 60.0 + 214.27))
place("iqn", "iqnet", 2, False, ("bbox", "sw"), (1740.0, A - 29.8))
place("vco", "vco", 0, False, ("bbox", "sw"), (2165.0, A + 25.4))
def _pp(nm, pn):
    pp = [p for p in INFO[INST[nm]["cell"]]["ports"] if p["net"] == pn][0]
    return INST[nm]["T"] * pya.DPoint(pp["x"], pp["y"])


YC = 0.5 * (_pp("vco", "tp").y + _pp("vco", "tn").y)            # tank axis (y of the vco tp/tn pair)
place("LT", "ind_lt", 1, False, ("port", "c"), (2143.0, YC))     # LT abutted to the VCO west face (terminals face east, a/b symmetric about c)
place("iso", "isobuf", *MY, ("bbox", "ne"), (2115.0, A - 91.0))    # south of LT
place("lobuf", "lobuf", 0, False, ("bbox", "sw"), (2190.0, A + 145.0))   # north of the vco
place("bias", "bias", *MY, ("bbox", "ne"), (1690.0, A - 300.0))
place("biasq", "biasq", 0, False, ("bbox", "sw"), (1722.0, A - 550.0))
DC33 = []
for r_ in range(6):                                       # VDD33 decap column (south of the vco, between the VDD33 rib and the GND rib)
    nm_ = "dc33_%d" % r_
    place(nm_, "decap", 0, False, ("bbox", "sw"), (2200.0, 330.0 + 90.0 * r_))
    DC33.append(nm_)
DC12 = []
for c_, x_ in enumerate((700.0, 795.0)):                  # VDD12 decaps east of the LNA (rot 90: vdd south face, gnd north face)
    nm_ = "dc12_%d" % c_
    place(nm_, "decap", 1, False, ("bbox", "sw"), (x_, A - 140.0))
    DC12.append(nm_)
CLAMPS = {}                                               # name -> (rot, vdd landing target (x, y), gnd landing target (x, y))
CLAMPS["clampN"] = (2, (1425.0, 1480.0), (1425.0, 1516.0))
CLAMPS["clampS"] = (2, (1425.0, 244.0), (1425.0, 280.0))
CLAMPS["clampW"] = (3, (260.0, A + 230.0), (232.0, A + 230.0))
CLAMPG = {}                                               # name -> (ev, eg, T)  M3 extension lengths so that the landings reach the targets
for nm_, (rot_, tv_, tg_) in CLAMPS.items():
    d_ = (tg_[1] - tv_[1]) if rot_ == 2 else (tv_[0] - tg_[0])
    ev_ = eg_ = (d_ - 20.0) / 2.0
    assert ev_ >= 0, nm_
    if rot_ == 2:                     # chip = (ox - lx, oy - ly)
        ox_, oy_ = tv_[0] + 16.0, tv_[1] + 18.4 + ev_
    else:                             # chip = (ox + ly, oy - lx)
        ox_, oy_ = tv_[0] - 18.4 - ev_, tv_[1] + 16.0
    INST[nm_] = dict(cell="clamp", rot=rot_, mir=False, ox=sn(ox_), oy=sn(oy_), T=pya.DTrans(rot_, False, sn(ox_), sn(oy_)))
    CLAMPG[nm_] = (ev_, eg_)
INST["mixI"]["T"] = pya.DTrans(2, True, INST["mixI"]["ox"], INST["mixI"]["oy"])
mirror_inst("mixQ", "mixI")
mirror_inst("ibQ", "ibI")

# ---- pads: (name, cell, edge, centre coordinate along the edge, net)
PADS = [
    ("pGND_W2", "pad_only", "W", A - 300, "GND"), ("pGND_W1", "pad_only", "W", A - 150, "GND"), ("pRFIN", "pad_only", "W", A, "RFIN"),
    ("pGND_W3", "pad_only", "W", A + 150, "GND"), ("pVDD12", "pad_only", "W", A + 300, "VDD12"),
    ("pIF_IP", "esd_pad", "N", 977.0, "IF_IP"), ("pIF_IN", "esd_pad", "N", 1125.0, "IF_IN"),      # IF pads straddle the mixer escape columns (equal P/N run)
    ("pVDD33_N", "pad_only", "N", 1360.0, "VDD33"), ("pGND_N", "pad_only", "N", 1490.0, "GND"),
    ("pVTUNE", "esd_pad", "N", 1800.0, "VTUNE"),
    ("pIF_QP", "esd_pad", "S", 977.0, "IF_QP"), ("pIF_QN", "esd_pad", "S", 1125.0, "IF_QN"),
    ("pVDD33_S", "pad_only", "S", 1360.0, "VDD33"), ("pGND_S", "pad_only", "S", 1490.0, "GND"),
    ("pIBIAS", "esd_pad", "S", 1940.0, "IBIAS"),
    ("pLO_OUT", "esd_pad", "E", A + 220, "LO_OUT"), ("pGND_E", "pad_only", "E", A + 10, "GND"),
]
PADNET = {}
for nm, cell, edge, c, net in PADS:
    rot, xc, yc = {"W": (0, INSET, c), "E": (2, DW - INSET, c), "N": (3, c, DH - INSET), "S": (1, c, INSET)}[edge]
    T0 = T_of(rot, False)
    q = T0 * pya.DPoint(40.0, 40.0)
    ox, oy = sn(xc - q.x), sn(yc - q.y)
    INST[nm] = dict(cell=cell, rot=rot, mir=False, ox=ox, oy=oy, T=pya.DTrans(rot, False, ox, oy))
    PADNET[nm] = net
place("esd_rf", "esd_only", *MY, ("bbox", "sw"), (300.0, A - 170.0))      # supply ports face west (towards the pad-side ribs)
# ---- instantiate
for nm, d in INST.items():
    top.insert(pya.DCellInstArray(CELL[d["cell"]].cell_index(), d["T"]))


def bbox_of(nm):
    d = INST[nm]
    x1, y1, x2, y2 = INFO[d["cell"]]["bbox_um"]
    pts = [d["T"] * pya.DPoint(x, y) for x in (x1, x2) for y in (y1, y2)]
    return (min(p.x for p in pts), min(p.y for p in pts), max(p.x for p in pts), max(p.y for p in pts))


def ports_of(nm):
    """[(port name, x, y, dir(dx,dy), w)] in chip coordinates"""
    d = INST[nm]
    out = []
    sd = {"L": (-1, 0), "R": (1, 0), "B": (0, -1), "T": (0, 1)}
    for p in INFO[d["cell"]]["ports"]:
        q = d["T"] * pya.DPoint(p["x"], p["y"])
        v = sd[p["side"]]
        q2 = d["T"] * pya.DPoint(p["x"] + v[0], p["y"] + v[1])
        out.append((p["net"], q.x, q.y, (int(round(q2.x - q.x)), int(round(q2.y - q.y))), p["w"]))
    return out


# ------------------------------------------------------------------------------------------------ nets
RF = True
NETS = {}     # name -> dict(pins=[(inst,port)], rf=bool, w=width)


def net(name, pins, rf=False, w=1.0, pwr=False):
    NETS[name] = dict(pins=pins, rf=rf, w=w, pwr=pwr)


net("RFIN", [("pRFIN", "sig"), ("esd_rf", "sig"), ("lna", "rfin")], rf=True, w=2.0)
net("g0", [("lna", "g0"), ("Lg", "a")], rf=True, w=2.0)
net("g", [("lna", "g"), ("Lg", "b")], rf=True, w=2.0)
net("d2", [("lna", "d2"), ("Ld", "a")], rf=True, w=2.0)
net("s1", [("lna", "s1"), ("Ls", "a")], rf=True, w=2.0)
net("iref", [("bias", "iref"), ("lna", "iref")])
net("lnaout", [("lna", "out"), ("mixI", "rf"), ("mixQ", "rf")], rf=True, w=2.0)
net("IBIAS", [("pIBIAS", "sig"), ("bias", "ibias"), ("biasq", "ibias")])
net("vbt", [("bias", "vbt"), ("mixI", "vbt"), ("mixQ", "vbt")])
net("vbp", [("bias", "vbp"), ("vco", "vbp")])
net("vcmlo", [("bias", "vcmlo"), ("mixI", "vcmlo"), ("mixQ", "vcmlo")])
net("vcmrf", [("bias", "vcmrf"), ("mixI", "vcmrf"), ("mixQ", "vcmrf")])
net("vcmiq", [("bias", "vcmiq"), ("lobuf", "vcm"), ("iso", "vcm"), ("iqn", "vcm"), ("ibI", "vcm"), ("ibQ", "vcm")])
net("vbq", [("biasq", "vbq"), ("lobuf", "vbt"), ("iso", "vbq"), ("ibI", "vbq"), ("ibQ", "vbq")])
net("tp", [("vco", "tp"), ("LT", "b"), ("lobuf", "tp"), ("iso", "tp")], rf=True, w=2.0)     # LT.b (upper terminal) <-> vco.tp (upper port)
net("tn", [("vco", "tn"), ("LT", "a"), ("lobuf", "tn"), ("iso", "tn")], rf=True, w=2.0)
NOESC = {("vco", "tp"), ("vco", "tn"), ("LT", "a"), ("LT", "b")}      # drawn as 8 um TM1 leads (tank_leads), not by the router
net("tc", [("vco", "tc"), ("LT", "c")], rf=True, w=2.0)
net("iso_p", [("iso", "op"), ("iqn", "inp")], rf=True, w=1.0)
net("iso_n", [("iso", "on"), ("iqn", "inn")], rf=True, w=1.0)
net("i_xp", [("iqn", "xip"), ("ibI", "xp")], rf=True)
net("i_xn", [("iqn", "xin"), ("ibI", "xn")], rf=True)
net("q_yp", [("iqn", "yqp"), ("ibQ", "xp")], rf=True)
net("q_yn", [("iqn", "yqn"), ("ibQ", "xn")], rf=True)
net("i_op", [("ibI", "op"), ("mixI", "lop")], rf=True)
net("i_on", [("ibI", "on"), ("mixI", "lon")], rf=True)
net("q_op", [("ibQ", "op"), ("mixQ", "lop")], rf=True)
net("q_on", [("ibQ", "on"), ("mixQ", "lon")], rf=True)
net("IF_IP", [("mixI", "ifp"), ("pIF_IP", "sig")])
net("IF_IN", [("mixI", "ifn"), ("pIF_IN", "sig")])
net("IF_QP", [("mixQ", "ifp"), ("pIF_QP", "sig")])
net("IF_QN", [("mixQ", "ifn"), ("pIF_QN", "sig")])
net("LO_OUT", [("lobuf", "out"), ("pLO_OUT", "sig")], rf=True)
net("VTUNE", [("vco", "vtune"), ("pVTUNE", "sig")])
GWSET = {"lna", "Ls", "esd_rf", "dc12_0", "dc12_1", "pGND_W1", "pGND_W2", "pGND_W3", "clampW"}     # west ground tree (LNA, Ls, RF ESD, west pads)
ESDP = ("pIF_IP", "pIF_IN", "pIF_QP", "pIF_QN", "pLO_OUT", "pVTUNE", "pIBIAS")
GNDP = [("lna", "gnd"), ("mixI", "gnd"), ("mixQ", "gnd"), ("vco", "gnd"), ("lobuf", "gnd"), ("iso", "gnd"), ("iqn", "gnd"),
        ("ibI", "gnd"), ("ibQ", "gnd"), ("bias", "gnd"), ("biasq", "gnd"), ("Ls", "b"), ("esd_rf", "gnd")] + \
       [(p, "sig") for p in ("pGND_W1", "pGND_W2", "pGND_W3", "pGND_N", "pGND_S", "pGND_E")] + \
       [(p, "gnd") for p in ESDP] + [(c_, "gnd") for c_ in CLAMPS]
V33P = [("vco", "vdd"), ("lobuf", "vdd"), ("iso", "vdd"), ("ibI", "vdd"), ("ibQ", "vdd"), ("mixI", "vdd"), ("mixQ", "vdd"),
        ("bias", "vdd"), ("biasq", "vdd")] + [(p, "sig") for p in ("pVDD33_N", "pVDD33_S")] + \
       [(p, "vdd") for p in ESDP] + [("clampN", "vdd"), ("clampS", "vdd")]
V12P = [("lna", "vdd"), ("Ld", "b"), ("esd_rf", "vdd"), ("pVDD12", "sig"), ("clampW", "vdd")]
GNDP += [(d_, "gnd") for d_ in DC33 + DC12]
V33P += [(d_, "vdd") for d_ in DC33]
V12P += [(d_, "vdd") for d_ in DC12]
net("GND", GNDP, w=3.0, pwr=True)
net("VDD33", V33P, w=3.0, pwr=True)
net("VDD12", V12P, w=3.0, pwr=True)

MIRROR = {"q_op": ("i_op", {}), "q_on": ("i_on", {}),
          "q_yn": ("i_xp", {("ibQ", "xn"): ("ibI", "xp")}), "q_yp": ("i_xn", {("ibQ", "xp"): ("ibI", "xn")}),
          "IF_QP": ("IF_IP", {}), "IF_QN": ("IF_IN", {})}
ORDER = ["RFIN", "lnaout", "g0", "g", "d2", "s1", "tp", "tn", "tc", "i_op", "i_on", "i_xp", "i_xn", "iso_p", "iso_n", "LO_OUT",
         "iref", "vbt", "vbp", "vcmlo", "vcmrf", "vcmiq", "vbq", "IBIAS", "IF_IP", "IF_IN", "VTUNE"]

# ------------------------------------------------------------------------------------------------ router grid
occ = np.zeros((3, NX, NY), dtype=np.int16)         # 0 free, -1 obstacle, k>0 net id
NID = {n: i + 1 for i, n in enumerate(NETS)}
IDN = {v: k for k, v in NID.items()}


def gi(x):
    return int(round(x / P))


def block_rect(x1, y1, x2, y2, m=CLR):
    i1, i2 = max(0, int(math.floor((x1 - m) / P)) + 1), min(NX - 1, int(math.ceil((x2 + m) / P)) - 1)
    j1, j2 = max(0, int(math.floor((y1 - m) / P)) + 1), min(NY - 1, int(math.ceil((y2 + m) / P)) - 1)
    if i2 >= i1 and j2 >= j1:
        occ[:, i1:i2 + 1, j1:j2 + 1] = -1


for nm in INST:
    if nm in ("mixQ",):
        pass
    block_rect(*bbox_of(nm))
for (x1, y1, x2, y2) in ((0, 0, 30, DH), (DW - 30, 0, DW, DH), (0, 0, DW, 30), (0, DH - 30, DW, DH)):
    block_rect(x1, y1, x2, y2, 0.0)

ITEMS = {n: [] for n in NETS}       # net -> list of ('w', layer, x1,y1,x2,y2, width) | ('v', layer_a, layer_b, x, y, width)
SPEC = {}
LAYN = ["Metal4", "Metal5", "TopMetal1"]


def nv(w):
    return 1 if w < 2.0 else (2 if w < 3.5 else 3)


def node_xy(l, i, j):
    return i * P, j * P


def free_for(l, i, j, nid):
    v = occ[l, i, j]
    return v == 0 or v == nid


# ---- escape spec assignment
NETOF = {}
for n, d in NETS.items():
    for pin in d["pins"]:
        NETOF[pin] = n

# ------------------------------------------------------------------------------------------------ W5c: supply network (TM2 ribs/buses)
def pxy(nm, pn):
    for (p, x, y, dr, w) in ports_of(nm):
        if p == pn:
            return x, y, dr, w
    raise KeyError((nm, pn))


def Yp(nm, pn):
    return pxy(nm, pn)[1]


def ceil_sqrt(v, per):
    return max(2, int(math.ceil(math.sqrt(max(v, 0.01) / per) - 1e-9)))


CURB = dict(lna=4.3, mixer=2.9, vco=4.1, lobuf=1.8, isobuf=3.7, iqnet=0.2, iqbuf=10.0, bias=1.0, biasq=0.5)       # DC supply current [mA] per block
CURI = {("Ls", "b"): 4.3, ("Ld", "b"): 4.3, ("pGND_E", "sig"): 6.0}
TABP = {"pVDD33_N", "pVDD33_S", "pGND_N", "pGND_S", "pVDD12", "pGND_W1", "pGND_W2", "pGND_W3"}    # pads wired by TM2 tabs straight into the bond pad
TREE = {"VDD33": "V33", "VDD12": "V12"}
HB = 10.0                                  # half width of the 20 um TM2 buses / ribs
VN_Y, GN_Y, VS_Y, GS_Y = 1480.0, 1516.0, 244.0, 280.0      # bus centre lines (north: GND outer / VDD inner; south: VDD outer / GND inner)
LC = {}


def Lset(inst, **kw):
    for p, c in kw.items():
        LC[(inst, p)] = float(c)


for i_ in ("mixI", "mixQ"):
    Lset(i_, gnd=1048.0, vdd=1024.0)
for i_ in ("ibI", "ibQ", "bias"):
    Lset(i_, gnd=1396.0, vdd=1372.0)
Lset("iqn", gnd=1728.0)
Lset("iso", gnd=1908.0, vdd=1880.0)
Lset("biasq", gnd=1908.0, vdd=1880.0)
for i_ in ("vco", "lobuf"):
    Lset(i_, gnd=2340.0, vdd=2364.0)
for i_ in DC33:
    Lset(i_, vdd=2180.0, gnd=2340.0)
Lset("lna", gnd=646.0, vdd=672.0)
Lset("Ls", b=698.0)
Lset("esd_rf", vdd=260.0, gnd=232.0)
Lset("Ld", b=A - 162.0)
for i_ in DC12:
    Lset(i_, vdd=A - 162.0, gnd=A - 15.0)
for nm_, cell_, edge_, c_, nt_ in PADS:
    if cell_ == "esd_pad":
        Lset(nm_, **({"N": dict(vdd=VN_Y, gnd=GN_Y), "S": dict(vdd=VS_Y, gnd=GS_Y), "E": dict(vdd=2364.0, gnd=2340.0)}[edge_]))
Lset("pGND_E", sig=2340.0)

LAND = {}                                  # (inst, port) -> dict
for n_ in ("GND", "VDD33", "VDD12"):
    for (inst_, port_) in NETS[n_]["pins"]:
        if inst_ in CLAMPS or inst_ in TABP:
            continue
        c_ = LC[(inst_, port_)]
        x_, y_, dr_, w_ = pxy(inst_, port_)
        if dr_[1] == 0:
            lx_, ly_ = c_, y_
            gap_ = (lx_ - x_) * dr_[0]
        else:
            lx_, ly_ = x_, c_
            gap_ = (ly_ - y_) * dr_[1]
        assert gap_ > 4.0, ("landing behind the face", inst_, port_, gap_)
        cell_ = INST[inst_]["cell"]
        cur_ = CURI.get((inst_, port_), CURB[cell_] if cell_ in CURB else 0.5)
        tree_ = "GW" if (n_ == "GND" and inst_ in GWSET) else ("GB" if n_ == "GND" else TREE[n_])
        LAND[(inst_, port_)] = dict(net=n_, tree=tree_, p0=(x_, y_), dir=dr_, w=w_, L=(lx_, ly_), I=cur_, stub=gap_)
for nm_ in CLAMPS:                          # clamp landings (M3 extension of the two bars)
    rot_, tv_, tg_ = CLAMPS[nm_]
    for pt_, tgt_, nt_ in (("vdd", tv_, "VDD12" if nm_ == "clampW" else "VDD33"), ("gnd", tg_, "GND")):
        tree_ = "V12" if nt_ == "VDD12" else ("V33" if nt_ == "VDD33" else ("GW" if nm_ == "clampW" else "GB"))
        LAND[(nm_, pt_)] = dict(net=nt_, tree=tree_, p0=tgt_, dir=(0, 0), w=3.0, L=tgt_, I=0.5, stub=0.0, clamp=True)
def _wst(d_):
    return max(d_["w"], math.ceil(d_["I"] / 1.8 * 2.0) / 2.0)


def _stubrect(d_):
    x_, y_ = d_["p0"]
    lx_, ly_ = d_["L"]
    hw_ = _wst(d_) / 2.0
    return (min(x_, lx_), y_ - hw_, max(x_, lx_), y_ + hw_) if d_["dir"][1] == 0 else (x_ - hw_, min(y_, ly_), x_ + hw_, max(y_, ly_))


def _hit(a_, b_, m=0.3):
    return a_[0] < b_[2] + m and b_[0] < a_[2] + m and a_[1] < b_[3] + m and b_[1] < a_[3] + m


for k_, d_ in LAND.items():                # move a landing stack along its rib when another net's stub runs through it
    d_["jog"] = 0.0
    if d_.get("clamp") or d_["dir"][1] != 0:
        continue
    others_ = [_stubrect(o_) for k2_, o_ in LAND.items() if o_["net"] != d_["net"] and not o_.get("clamp") and o_["dir"][1] == 0]
    for (p2_, q2_), n2_ in NETOF.items():            # signal escape corridors (stub from the port out to the escape column)
        if NETS[n2_]["pwr"] or (p2_, q2_) in NOESC:
            continue
        x2_, y2_, dr2_, w2_ = pxy(p2_, q2_)
        if dr2_[1] == 0:
            others_.append((min(x2_, x2_ + 28.0 * dr2_[0]), y2_ - w2_ / 2 - 0.3, max(x2_, x2_ + 28.0 * dr2_[0]), y2_ + w2_ / 2 + 0.3))
    lx_, ly_ = d_["L"]
    y0_ = d_["p0"][1]
    for sh_ in sorted((0.5 * k for k in range(-120, 121)), key=lambda v: (abs(v), v)):
        hs_ = 0.1 * ceil_sqrt(d_["I"], 0.4) + 0.6
        stack_ = (lx_ - hs_, y0_ + sh_ - hs_, lx_ + hs_, y0_ + sh_ + hs_)
        jog_ = (lx_ - _wst(d_) / 2, min(y0_, y0_ + sh_) - 0.0, lx_ + _wst(d_) / 2, max(y0_, y0_ + sh_))
        if not any(_hit(stack_, o_) or _hit(jog_, o_) for o_ in others_ if o_ != _stubrect(d_)):
            break
    else:
        raise AssertionError(("no free landing", k_, d_["p0"], d_["L"], sorted((round(o_[1], 1), round(o_[3], 1), round(o_[0]), round(o_[2])) for o_ in others_ if abs(o_[1] - y0_) < 70 and o_[0] < lx_ < o_[2])))
    d_["L"] = (lx_, y0_ + sh_)
    d_["jog"] = sh_
    d_["stub"] += abs(sh_)
for k_, d_ in LAND.items():
    d_["n"] = ceil_sqrt(d_["I"], 0.4) + (1 if d_["I"] >= 8.0 else 0)
    d_["m"] = ceil_sqrt(d_["I"], 1.4)
    d_["k"] = 1 if d_["I"] < 8.0 else 2


def res_rect(layers, x1, y1, x2, y2, nid, strict=True):
    for l_ in layers:
        for i in range(max(0, int(math.ceil(x1 / P))), min(NX - 1, int(math.floor(x2 / P))) + 1):
            for j in range(max(0, int(math.ceil(y1 / P))), min(NY - 1, int(math.floor(y2 / P))) + 1):
                if strict:
                    assert occ[l_, i, j] in (0, nid), ("reservation clash", l_, i, j, i * P, j * P, occ[l_, i, j], IDN.get(nid))
                if occ[l_, i, j] == 0:
                    occ[l_, i, j] = nid


for k_, d_ in LAND.items():                # keep M4/M5/TopMetal1 pads of the landing stacks free of the router
    lx_, ly_ = d_["L"]
    nid_ = NID[d_["net"]]
    res_rect((0, 1), lx_ - 2.5, ly_ - 6.0, lx_ + 2.5, ly_ + 6.0, nid_, not d_.get("clamp"))
    res_rect((2,), lx_ - 6.0, ly_ - 6.0, lx_ + 6.0, ly_ + 6.0, nid_, not d_.get("clamp"))
BANC = {}                                  # instance -> set of grid columns used by supply landings (not available to signal escapes)
for (inst_, port_), d_ in LAND.items():
    if d_["dir"][1] == 0 and d_["dir"][0] != 0:
        BANC.setdefault(inst_, set()).add(gi(d_["L"][0]))

def Yp(nm, pn):
    d_ = LAND.get((nm, pn))
    return d_["L"][1] if d_ else pxy(nm, pn)[1]


# ---- TM2 ribs / buses: (x1, y1, x2, y2, tag)
RIB = {"V33": [], "GB": [], "V12": [], "GW": []}
BRIDGE = []                                # dict(tree, tm1=(x1,y1,x2,y2), st=[(x,y),..])


def R(tree, x1, y1, x2, y2, tag):
    RIB[tree].append((float(x1), float(y1), float(x2), float(y2), tag))


# east / centre: VDD33 (inner bus north, outer bus south) and GND (outer bus north, inner bus south), vertical ribs on the block faces
R("V33", 1014, VN_Y - HB, 2374, VN_Y + HB, "V_N")
R("V33", 912, VS_Y - HB, 2374, VS_Y + HB, "V_S")
R("V33", 2354, VS_Y - HB, 2374, VN_Y + HB, "ring_E")
R("V33", 1014, Yp("mixQ", "vdd") - 10, 1034, VN_Y + HB, "rib_mix")
R("V33", 1362, Yp("bias", "vdd") - 10, 1382, VN_Y + HB, "rib_iq")
R("V33", 1870, Yp("biasq", "vdd") - 10, 1890, VN_Y + HB, "rib_iso")
R("V33", 2170, Yp("dc33_0", "vdd") - 10, 2190, VN_Y + HB, "rib_dec")
R("V33", 1350, VN_Y, 1370, DH - INSET - 32.0, "tab_N")
R("V33", 1350, INSET + 32.0, 1370, VS_Y, "tab_S")
R("GB", 968, GS_Y - HB, 2350, GS_Y + HB, "G_S")
R("GB", 968, GS_Y - HB, 988, GN_Y + HB, "ring_W")
R("GB", 940, GN_Y - HB, 1344, GN_Y + HB, "G_N1")
R("GB", 1376, GN_Y - HB, 1900, GN_Y + HB, "G_N2")
BRIDGE.append(dict(tree="GB", tm1=(1332.0, GN_Y - HB, 1388.0, GN_Y + HB), st=[(1338.0, GN_Y), (1382.0, GN_Y)]))
R("GB", 1038, GS_Y - HB, 1058, max(Yp("mixI", "gnd"), Yp("mixQ", "gnd")) + 10, "rib_mix")
R("GB", 1386, GS_Y - HB, 1406, Yp("ibI", "gnd") + 10, "rib_iq")
R("GB", 1718, GS_Y - HB, 1738, Yp("iqn", "gnd") + 10, "rib_iqn")
R("GB", 1898, GS_Y - HB, 1918, max(Yp("iso", "gnd"), Yp("biasq", "gnd")) + 10, "rib_iso")
R("GB", 2330, GS_Y - HB, 2350, max(Yp("lobuf", "gnd"), Yp("pLO_OUT", "gnd"), Yp("pGND_E", "sig")) + 10, "rib_vco")
R("GB", 1480, GN_Y, 1500, DH - INSET - 32.0, "tab_N")
R("GB", 1480, INSET + 32.0, 1500, VS_Y - HB + 0.0 - 4.0, "tab_S_lo")
R("GB", 1480, VS_Y + HB + 4.0, 1500, GS_Y + HB, "tab_S_hi")
BRIDGE.append(dict(tree="GB", tm1=(1480.0, VS_Y - HB - 12.0, 1500.0, VS_Y + HB + 12.0), st=[(1490.0, VS_Y - HB - 8.0), (1490.0, VS_Y + HB + 8.0)]))
# west: LNA / Ls ground (GW) and VDD12 (V12)
R("GW", 222, A - 310, 242, A + 260, "Gw")
R("V12", 250, A - 172, 270, A + 310, "Vw")
R("V12", 250, A - 172, 900, A - 152, "V2bar")
R("V12", 662, A - 172, 682, A + 30, "V12e")
R("GW", 636, A - 5, 656, A + 185, "Ge")
R("GW", 688, A - 25, 708, A + 185, "Gp")
R("GW", 688, A - 25, 890, A - 5, "Gsbar")
R("GW", 276, A + 165, 708, A + 185, "Gnbar")
BRIDGE.append(dict(tree="GW", tm1=(226.0, A + 165, 294.0, A + 185), st=[(234.0, A + 175), (286.0, A + 175)]))
for yc_ in (A - 300, A - 150, A + 150):
    R("GW", INSET + 32.0, yc_ - 10, 232, yc_ + 10, "tab_W")
R("V12", INSET + 32.0, A + 300 - 10, 262, A + 300 + 10, "tab_V12")

# ---- checks: collisions with foreign TM2 (inductors, bond pads), spacing between rails
_tm2 = pya.Region(top.begin_shapes_rec(li("TopMetal2")))
for tr_, lst_ in RIB.items():
    for (x1_, y1_, x2_, y2_, tg_) in lst_:
        if tg_.startswith("tab"):
            continue
        rg_ = pya.Region(pya.Box(int(x1_ * 1000), int(y1_ * 1000), int(x2_ * 1000), int(y2_ * 1000))).sized(3000)
        assert (rg_ & _tm2).is_empty(), ("TM2 rib hits foreign TM2", tr_, tg_)
_allr = [(tr_, r_) for tr_, lst_ in RIB.items() for r_ in lst_]
for i_, (t1_, a_) in enumerate(_allr):
    for (t2_, b_) in _allr[i_ + 1:]:
        if t1_ == t2_:
            continue
        gx_ = max(a_[0] - b_[2], b_[0] - a_[2])
        gy_ = max(a_[1] - b_[3], b_[1] - a_[3])
        assert max(gx_, gy_) >= 3.9 or (gx_ < 0 and gy_ < 0 and False), ("TM2 spacing between rails", t1_, a_[4], t2_, b_[4], gx_, gy_)
for k_, d_ in LAND.items():                # every landing stack must sit inside a rib of its own rail, with margin
    lx_, ly_ = d_["L"]
    assert any(a_[0] + 3.5 <= lx_ <= a_[2] - 3.5 and a_[1] + 3.5 <= ly_ <= a_[3] - 3.5 for a_ in RIB[d_["tree"]]), ("landing outside its rib", k_, d_["L"], d_["tree"])
for b_ in BRIDGE:
    x1_, y1_, x2_, y2_ = b_["tm1"]
    res_rect((2,), x1_ - 4.0, y1_ - 4.0, x2_ + 4.0, y2_ + 4.0, NID[{"GB": "GND", "GW": "GND"}[b_["tree"]]], strict=False)

# ---- tank: LT abutted to the vco (terminals face the vco west face); 8 um TM1 leads, mirror symmetric about the tank axis
_ltp = {p[0]: p for p in ports_of("LT")}
_vp = {p[0]: p for p in ports_of("vco")}
XLT, XV = _ltp["c"][1], _vp["tp"][1]
assert _ltp["c"][3] == (1, 0) and _vp["tp"][3] == (-1, 0)
assert abs(_ltp["a"][2] + _ltp["b"][2] - 2 * _ltp["c"][2]) < 0.2 and _ltp["a"][2] < _ltp["b"][2] and _vp["tn"][2] < _vp["tp"][2]
XS, XVS = XLT + 9.0, XLT + 13.0
TANK = []                                  # ("r", layer, x1, y1, x2, y2) | ("v", a, b, x, y, kw)
SEED = {}
LEADLEN = {}
for tn_, ltn_ in (("tn", "a"), ("tp", "b")):
    yl_, yv_ = _ltp[ltn_][2], _vp[tn_][2]
    TANK.append(("r", "Metal3", XLT - 0.3, yl_ - 1.5, XS + 1.5, yl_ + 1.5))
    TANK.append(("r", "Metal3", XVS - 1.0, yv_ - 1.0, XV + 0.3, yv_ + 1.0))
    TANK.append(("r", "Metal3", XVS - 1.0, min(yv_, yl_) - 1.0, XVS + 1.0, max(yv_, yl_) + 1.0))
    for xx_ in (XS, XVS):
        TANK.append(("v", "Metal3", "TopMetal1", xx_, yl_, dict(vn=(3, 3), vt1=(2, 2))))
    TANK.append(("r", "TopMetal1", XS - 4.0, yl_ - 4.0, XVS + 4.0, yl_ + 4.0))
    LEADLEN[tn_] = abs(XV - XLT) + abs(yv_ - yl_)
    nid_ = NID[tn_]
    for xx_ in (XS, XVS):
        res_rect((0, 1), xx_ - 2.5, yl_ - 5.0, xx_ + 2.5, yl_ + 5.0, nid_, False)
        res_rect((2,), xx_ - 6.0, yl_ - 6.0, xx_ + 6.0, yl_ + 6.0, nid_, False)
    res_rect((2,), XS - 8.5, yl_ - 8.5, XVS + 8.5, yl_ + 8.5, nid_, False)
    BANC.setdefault("LT", set()).update(range(gi(XVS) - 1, gi(XVS) + 6))      # the LT.c escape must stay west of the tank lead stacks
    i_s, j_s = gi(0.5 * (XS + XVS)), gi(yl_)
    if abs(j_s * P - yl_) > 3.0:
        j_s += 1 if j_s * P < yl_ else -1
    assert abs(j_s * P - yl_) <= 3.0 and occ[2, i_s, j_s] == nid_, ("tank seed", tn_, i_s, j_s)
    SEED[tn_] = (2, i_s, j_s)


def auto_specs(nm):
    ports = ports_of(nm)
    faces = {}
    for (pn, x, y, dr, w) in ports:
        if (nm, pn) not in NETOF or NETS[NETOF[(nm, pn)]]["pwr"] or (nm, pn) in NOESC:
            continue
        faces.setdefault(dr, []).append((pn, x, y, w))
    for dr, lst in faces.items():
        used = set()
        if dr[1] == 0:
            lst.sort(key=lambda t: t[2])
            xe = lst[0][1]
            c0 = gi(xe) + (3 if dr[0] > 0 else -3)
            cused = set()
            for k, (pn, x, y, w) in enumerate(lst):
                j0 = gi(y)
                base = c0 + dr[0] * k
                ci = next((c for c in [base] + [base + s_ * o_ for o_ in range(1, 8) for s_ in (1, -1)]
                           if c not in cused and c not in BANC.get(nm, ()) and 0 < c < NX and occ[0, c, j0] == 0), None)
                assert ci is not None, ("no escape column", nm, pn, base, j0, [int(occ[0, base + o_, j0]) for o_ in range(-4, 5)])
                cused.add(ci)
                cand = [j0 + s * o for o in range(0, 12) for s in ((1, -1) if o else (1,))]
                rj = next(j for j in cand if j not in used)
                used.add(rj)
                SPEC[(nm, pn)] = ("H", ci, rj)
        else:
            lst.sort(key=lambda t: t[1])
            ye = lst[0][2]
            r0 = gi(ye) + (3 if dr[1] > 0 else -3)
            for k, (pn, x, y, w) in enumerate(lst):
                rho = r0 + dr[1] * k
                g0 = gi(x)
                cand = [g0 + s * o for o in range(0, 12) for s in ((1, -1) if o else (1,))]
                gm = next(g for g in cand if g not in used)
                used.add(gm)
                SPEC[(nm, pn)] = ("V", rho, gm)


MIRPAIR = {"mixQ": "mixI", "ibQ": "ibI"}
PADMIR = {"pIF_QP": "pIF_IP", "pIF_QN": "pIF_IN"}
for nm in INST:
    if nm not in MIRPAIR and nm not in PADMIR:
        auto_specs(nm)
for nm, src in PADMIR.items():
    s_ = SPEC[(src, "sig")]
    assert s_[0] == "V"
    SPEC[(nm, "sig")] = ("V", 2 * JA - s_[1], s_[2])
TW = {}
for q, (i, tw) in MIRROR.items():
    for k, v in tw.items():
        TW[k] = v
for nm, src in MIRPAIR.items():
    for (pn, x, y, dr, w) in ports_of(nm):
        if (nm, pn) not in NETOF or NETS[NETOF[(nm, pn)]]["pwr"]:
            continue
        sp = TW.get((nm, pn), (src, pn))
        s = SPEC[sp]
        assert s[0] == "H", (nm, pn)
        SPEC[(nm, pn)] = ("H", s[1], 2 * JA - s[2])


for q_, p_ in (("yqn", "xip"), ("yqp", "xin")):          # Q outputs of the iqnet = mirror images of the I outputs
    s_ = SPEC[("iqn", p_)]
    assert s_[0] == "H" and s_[2] != JA
    SPEC[("iqn", q_)] = ("H", s_[1], 2 * JA - s_[2])


def port_xy(nm, pn):
    for (p, x, y, dr, w) in ports_of(nm):
        if p == pn:
            return x, y, dr, w


def build_escape(nm, pn, nid, w):
    """geometry + occupancy of one pin escape; returns the pin node (l,i,j)"""
    x, y, dr, pw = port_xy(nm, pn)
    s = SPEC[(nm, pn)]
    items = []
    if s[0] == "H":
        _, ci, rj = s
        cx = ci * P
        items.append(("w", "Metal3", x, y - pw / 2, cx, y + pw / 2, 0))
        items.append(("v", "Metal3", "Metal4", cx, y, w))
        items.append(("w", "Metal4", cx - w / 2, min(y, rj * P) - w / 2, cx + w / 2, max(y, rj * P) + w / 2, 0))
        lo, hi = sorted((int(math.ceil(y / P)), rj)) if y / P < rj else sorted((int(math.floor(y / P)), rj))
        for j in range(lo, hi + 1):
            assert occ[0, ci, j] in (0, nid), ("escape collision", nm, pn, ci, j, occ[0, ci, j])
            occ[0, ci, j] = nid
        node = (0, ci, rj)
    else:
        _, rho, gm = s
        ry = rho * P
        gx = gm * P
        items.append(("w", "Metal3", x - pw / 2, min(y, ry), x + pw / 2, max(y, ry), 0))          # vertical M3 stub out of the face
        items.append(("w", "Metal3", min(x, gx) - pw / 2, ry - pw / 2, max(x, gx) + pw / 2, ry + pw / 2, 0))   # short M3 jog onto the grid column
        items.append(("v", "Metal3", "Metal5", gx, ry, w))
        assert occ[1, gm, rho] in (0, nid), ("escape collision", nm, pn, gm, rho)
        occ[1, gm, rho] = nid
        node = (1, gm, rho)
    ITEMS[IDN[nid]].extend(items)
    return node


# ------------------------------------------------------------------------------------------------ A*
def mirror_node(n):
    return (n[0], n[1], 2 * JA - n[2])


def astar(nid, src, targets, cost, sym=None, win=40):
    """src node, targets set of nodes -> path (list from src to a target) | None.  sym = partner id (mirror image must be free too)"""
    tl = list(targets)
    tx1, tx2 = min(t[1] for t in tl), max(t[1] for t in tl)
    ty1, ty2 = min(t[2] for t in tl), max(t[2] for t in tl)
    ci1, ci2 = min(tx1, src[1]) - win, max(tx2, src[1]) + win
    cj1, cj2 = min(ty1, src[2]) - win, max(ty2, src[2]) + win
    tset = set(tl)
    cv, cvia = cost
    h = lambda n: (max(tx1 - n[1], 0, n[1] - tx2) + max(ty1 - n[2], 0, n[2] - ty2))
    g = {src: 0.0}
    prev = {}
    pq = [(h(src), 0.0, src)]
    while pq:
        f, gc, n = heapq.heappop(pq)
        if gc > g.get(n, 1e18):
            continue
        if n in tset:
            path = [n]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        l, i, j = n
        nb = []
        if l == 0:
            nb = [(0, i, j + 1), (0, i, j - 1)]
        elif l == 1:
            nb = [(1, i + 1, j), (1, i - 1, j)]
        else:
            nb = [(2, i + 1, j), (2, i - 1, j), (2, i, j + 1), (2, i, j - 1)]
        vias = [(l + 1, i, j)] if l == 0 else ([(l - 1, i, j), (l + 1, i, j)] if l == 1 else [(l - 1, i, j)])
        for m in nb + vias:
            ll, ii, jj = m
            if ii < ci1 or ii > ci2 or jj < cj1 or jj > cj2 or ii < 0 or jj < 0 or ii >= NX or jj >= NY or ll > 2:
                continue
            v = occ[ll, ii, jj]
            if not (v == 0 or v == nid):
                continue
            if sym is not None:
                jm = 2 * JA - jj
                if jm < 0 or jm >= NY:
                    continue
                vm = occ[ll, ii, jm]
                if not (vm == 0 or vm == nid or vm == sym):
                    continue
            c = cvia if ll != l else cv[ll]
            ng = gc + c
            if ng < g.get(m, 1e18):
                g[m] = ng
                prev[m] = n
                heapq.heappush(pq, (ng + h(m), ng, m))
    return None


def path_items(name, path, w, rf):
    """wire/via items of a node path"""
    out = []
    runs = []
    k = 0
    while k < len(path) - 1:
        a, b = path[k], path[k + 1]
        if a[0] != b[0]:
            out.append(("v", LAYN[min(a[0], b[0])], LAYN[max(a[0], b[0])], a[1] * P, a[2] * P, w))
            k += 1
            continue
        k2 = k + 1
        d = (b[1] - a[1], b[2] - a[2])
        while k2 < len(path) - 1 and path[k2 + 1][0] == a[0] and (path[k2 + 1][1] - path[k2][1], path[k2 + 1][2] - path[k2][2]) == d:
            k2 += 1
        e = path[k2]
        ww = 2.0 if a[0] == 2 else w
        ww = max(ww, 2.0) if a[0] == 2 else ww
        out.append(("w", LAYN[a[0]], min(a[1], e[1]) * P - ww / 2, min(a[2], e[2]) * P - ww / 2, max(a[1], e[1]) * P + ww / 2, max(a[2], e[2]) * P + ww / 2, 1))
        k = k2
    return out


def mark(nid, path, mirror_id=None):
    for (l, i, j) in path:
        assert occ[l, i, j] in (0, nid), ("mark clash", IDN[nid], (l, i, j), occ[l, i, j])
        occ[l, i, j] = nid
        if mirror_id:
            jm = 2 * JA - j
            assert occ[l, i, jm] in (0, mirror_id), ("mark clash(m)", IDN[mirror_id], (l, i, jm), occ[l, i, jm])
            occ[l, i, jm] = mirror_id


def mirror_items(items):
    out = []
    for it in items:
        if it[0] == "w":
            _, ly_, x1, y1, x2, y2, f = it
            out.append(("w", ly_, x1, 2 * A - y2, x2, 2 * A - y1, f))
        else:
            _, a, b, x, y, w = it
            out.append(("v", a, b, x, 2 * A - y, w))
    return out


def seglen(items):
    t = 0.0
    for it in items:
        if it[0] == "w" and it[6] == 1:
            t += max(it[4] - it[2], it[5] - it[3]) - (it[6] and 0)
    return t


PATHS = {}      # net -> list of (path nodes)


def route_all():
    res = {}
    T0 = time.time()
    # all escapes first
    PIN = {}
    for n in NETS:
        nid = NID[n]
        if NETS[n]["pwr"]:
            continue
        for (nm, pn) in NETS[n]["pins"]:
            if (nm, pn) in NOESC:
                PIN[(n, nm, pn)] = SEED[n]
                continue
            PIN[(n, nm, pn)] = build_escape(nm, pn, nid, NETS[n]["w"])
    JN = (2, gi(1240.0 + DX + 4), JA)       # junction of the lnaout trunk on the axis (TM1)
    occ[2, JN[1], JN[2]] = NID["lnaout"]
    for n in ORDER:
        if n in MIRROR:
            continue
        d = NETS[n]
        nid = NID[n]
        w, rf, pwr = d["w"], d["rf"], d["pwr"]
        cost = ([6.0, 6.0, 1.0] if rf else ([1.0, 1.0, 60.0] if not pwr else [1.0, 1.0, 40.0]), 3.0 if not rf else 4.0)
        pins = [PIN[(n, nm, pn)] for (nm, pn) in d["pins"] if (nm, pn) not in NOESC]
        if n in SEED:
            pins = [SEED[n]] + pins
        qn = None
        for q, (src, tw) in MIRROR.items():
            if src == n:
                qn = q
        if n == "lnaout":
            lna, mi, mq = pins
            tree = {JN}
            # trunk lna.out -> J (plain), branch mixI.rf -> J (symmetric)
            for src_pin, sym in ((lna, None), (mi, NID["lnaout"])):
                path = astar(nid, src_pin, tree if sym is None else {JN}, cost, sym=sym)
                assert path, ("no route", n, src_pin)
                mark(nid, path, sym)
                ITEMS[n].extend(path_items(n, path, w, rf))
                if sym:
                    ITEMS[n].extend(mirror_items(path_items(n, path, w, rf)))
                PATHS.setdefault(n, []).append(path)
                tree |= set(path)
            continue
        tree = {pins[0]}
        rest = pins[1:]
        while rest:
            tx = sorted(rest, key=lambda p: min(abs(p[1] - t[1]) + abs(p[2] - t[2]) for t in tree))
            pin = tx[0]
            rest.remove(pin)
            sym = NID[qn] if qn else None
            path = astar(nid, pin, tree, cost, sym=sym)
            if path is None:
                path = astar(nid, pin, tree, cost, sym=sym, win=400)
            assert path, ("no route", n, pin)
            mark(nid, path, NID[qn] if qn else None)
            ITEMS[n].extend(path_items(n, path, w, rf))
            PATHS.setdefault(n, []).append(path)
            if qn:
                PATHS.setdefault(qn, []).append([mirror_node(p) for p in path])
                ITEMS[qn].extend(mirror_items(path_items(n, path, w, rf)))
            tree |= set(path)
        print("routed %-8s pins=%d  %.0fs" % (n, len(pins), time.time() - T0))
        sys.stdout.flush()
    return PIN


LORD = {"Metal3": 0, "Metal4": 1, "Metal5": 2, "TopMetal1": 3}
LNM = {v: k for k, v in LORD.items()}


def merge_vias(its):
    """stacks of one net at the same point that share a cut layer -> one union stack (avoids overlapping Via4 arrays)"""
    groups = {}
    for it in its:
        if it[0] == "v":
            groups.setdefault((round(it[3], 3), round(it[4], 3)), []).append([LORD[it[1]], LORD[it[2]], it[5]])
    out = []
    for (x, y), lst in groups.items():
        lst.sort()
        merged = []
        for lo, hi, w in lst:
            for m in merged:
                if lo < m[1] and m[0] < hi:
                    m[0], m[1], m[2] = min(m[0], lo), max(m[1], hi), max(m[2], w)
                    break
            else:
                merged.append([lo, hi, w])
        changed = True
        while changed:
            changed = False
            for i in range(len(merged)):
                for j in range(i + 1, len(merged)):
                    a, b = merged[i], merged[j]
                    if a[0] < b[1] and b[0] < a[1]:
                        merged[i] = [min(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2])]
                        del merged[j]
                        changed = True
                        break
                if changed:
                    break
        for lo, hi, w in merged:
            out.append(("v", LNM[lo], LNM[hi], x, y, w))
    return [it for it in its if it[0] == "w"] + out


def emit():
    """draw all items"""
    n_v = 0
    for n in ITEMS:
        ITEMS[n] = merge_vias(ITEMS[n])
        for it in ITEMS[n]:
            if it[0] == "w":
                _, lyr, x1, y1, x2, y2, f = it
                rect(lyr, x1, y1, x2, y2)
            else:
                _, a, b, x, y, w = it
                k = nv(w)
                if LORD[b] - LORD[a] >= 2:      # intermediate layers carry only the via pad: keep it above the min-area rule
                    k = max(k, 2)
                kw = dict(vn=(k, k))
                if b == "TopMetal1" or a == "TopMetal1":
                    kw = dict(vn=(k, k), vt1=(1, 1))
                put_via(top, a, b, x, y, **kw)
                n_v += 1
    return n_v


def labels():
    lt = li("Metal3T")
    for nm, cell, edge, c, nt in PADS:
        d = INST[nm]
        q = d["T"] * pya.DPoint(110.0, 40.0)
        top.shapes(lt).insert(pya.DText(("p_" + nm[1:]) if nt in ("GND", "VDD33") else nt, q.x, q.y))


SUPSEG = []         # routes.json records of the supply / tank geometry
RS = dict(M3=0.088, TM2=0.011, TM1=0.018)        # ohm/sq (typ; TM1/TM2 = SG13G2 "snake" sheet values, M3 per PDK table)
RV = dict(V34=9.0, TV1=2.2, TV2=1.1)             # ohm per cut


def seg(net, layer, x1, y1, x2, y2, tag=""):
    w_, l_ = min(x2 - x1, y2 - y1), max(x2 - x1, y2 - y1)
    assert w_ > 0, ("zero width segment", net, layer, tag)
    SUPSEG.append(dict(net=net, layer=layer, width_um=round(w_, 3), length_um=round(l_, 3), vias=0, tag=tag))


def vseg(net, a, b, n):
    SUPSEG.append(dict(net=net, layer="via:%s-%s" % (a, b), width_um=0.0, length_um=0.0, vias=int(n)))


def emit_supply():
    TRN = {"GB": "GND", "GW": "GND", "V33": "VDD33", "V12": "VDD12"}
    for tr_, lst_ in RIB.items():
        for (x1_, y1_, x2_, y2_, tg_) in lst_:
            rect("TopMetal2", x1_, y1_, x2_, y2_)
            seg(TRN[tr_], "TopMetal2", x1_, y1_, x2_, y2_, tg_)
    for b_ in BRIDGE:
        rect("TopMetal1", *b_["tm1"])
        seg("GND", "TopMetal1", *b_["tm1"], tag="bridge")
        for (x_, y_) in b_["st"]:
            put_via(top, "TopMetal1", "TopMetal2", x_, y_, vt2=(3, 3))
            vseg("GND", "TopMetal1", "TopMetal2", 9)
    for (inst_, port_), d_ in LAND.items():
        lx_, ly_ = d_["L"]
        x_, y_ = d_["p0"]
        dr_ = d_["dir"]
        if d_.get("clamp"):
            continue
        hw_ = max(d_["w"], math.ceil(d_["I"] / 1.8 * 2.0) / 2.0) / 2.0
        d_["wstub"] = 2 * hw_
        pw_ = d_["w"] / 2.0
        if dr_[1] == 0:
            xa_ = x_ - 0.3 * dr_[0]
            rect("Metal3", min(xa_, x_), y_ - pw_, max(xa_, x_), y_ + pw_)
            rect("Metal3", min(x_, lx_), y_ - hw_, max(x_, lx_), y_ + hw_)
            if d_["jog"]:
                rect("Metal3", lx_ - hw_, min(y_, ly_) - hw_, lx_ + hw_, max(y_, ly_) + hw_)
            seg(d_["net"], "Metal3", min(x_, lx_), y_ - hw_, max(x_, lx_), y_ + hw_, "stub %s.%s" % (inst_, port_))
        else:
            ya_ = y_ - 0.3 * dr_[1]
            rect("Metal3", x_ - pw_, min(ya_, y_), x_ + pw_, max(ya_, y_))
            rect("Metal3", x_ - hw_, min(y_, ly_), x_ + hw_, max(y_, ly_))
            seg(d_["net"], "Metal3", x_ - hw_, min(y_, ly_), x_ + hw_, max(y_, ly_), "stub %s.%s" % (inst_, port_))
    drawn_ = []
    for (inst_, port_), d_ in LAND.items():
        lx_, ly_ = d_["L"]
        if not d_.get("clamp"):
            if any(n2_ == d_["net"] and abs(x2_ - lx_) < 8.0 and abs(y2_ - ly_) < 8.0 for (n2_, x2_, y2_) in drawn_):
                continue
            drawn_.append((d_["net"], lx_, ly_))
        if d_.get("clamp"):
            rot_ = INST[inst_]["rot"]
            ev_, eg_ = CLAMPG[inst_]
            ext_ = ev_ if port_ == "vdd" else eg_
            tx_, ty_ = d_["L"]
            if rot_ == 2:
                yb_ = ty_ + ext_ if port_ == "vdd" else ty_ - ext_      # bar centre
                rect("Metal3", tx_ - 2.0, min(ty_, yb_) - 2.0, tx_ + 2.0, max(ty_, yb_) + 2.0)
                seg(d_["net"], "Metal3", tx_ - 2.0, min(ty_, yb_) - 2.0, tx_ + 2.0, max(ty_, yb_) + 2.0, "clamp " + inst_)
            else:
                xb_ = tx_ - ext_ if port_ == "vdd" else tx_ + ext_
                rect("Metal3", min(tx_, xb_) - 2.0, ty_ - 2.0, max(tx_, xb_) + 2.0, ty_ + 2.0)
                seg(d_["net"], "Metal3", min(tx_, xb_) - 2.0, ty_ - 2.0, max(tx_, xb_) + 2.0, ty_ + 2.0, "clamp " + inst_)
        n_, m_, k_ = d_["n"], d_["m"], d_["k"]
        put_via(top, "Metal3", "TopMetal2", lx_, ly_, vn=(n_, n_), vt1=(m_, m_), vt2=(k_, k_))
        vseg(d_["net"], "Metal3", "TopMetal2", 2 * n_ * n_ + m_ * m_ + k_ * k_)
    # tank leads
    for t_ in TANK:
        if t_[0] == "r":
            rect(t_[1], *t_[2:])
            seg("tp" if abs(t_[3] + t_[5]) / 2 > YC else "tn", t_[1], *t_[2:], tag="tank lead")
        else:
            _, a_, b_, x_, y_, kw_ = t_
            put_via(top, a_, b_, x_, y_, **kw_)
            vseg("tp" if y_ > YC else "tn", a_, b_, 9 + 4)


def short_check():
    """M3 stubs / stacks of different supply nets must not touch each other"""
    R_ = []
    for (inst_, port_), d_ in LAND.items():
        lx_, ly_ = d_["L"]
        x_, y_ = d_["p0"]
        hw_ = d_.get("wstub", d_["w"]) / 2.0
        if not d_.get("clamp"):
            if d_["dir"][1] == 0:
                R_.append((d_["net"], min(x_, lx_), y_ - hw_, max(x_, lx_), y_ + hw_, "%s.%s" % (inst_, port_)))
                if d_["jog"]:
                    R_.append((d_["net"], lx_ - hw_, min(y_, ly_), lx_ + hw_, max(y_, ly_), "jog %s.%s" % (inst_, port_)))
            else:
                R_.append((d_["net"], x_ - hw_, min(y_, ly_), x_ + hw_, max(y_, ly_), "%s.%s" % (inst_, port_)))
        hq_ = 0.1 * d_["n"] + 0.6
        R_.append((d_["net"], lx_ - hq_, ly_ - hq_, lx_ + hq_, ly_ + hq_, "stack %s.%s" % (inst_, port_)))
    bad = 0
    for i, a_ in enumerate(R_):
        for b_ in R_[i + 1:]:
            if a_[0] != b_[0] and a_[1] < b_[3] + 0.3 and b_[1] < a_[3] + 0.3 and a_[2] < b_[4] + 0.3 and b_[2] < a_[4] + 0.3:
                print("SHORT?", a_[0], a_[5], b_[0], b_[5], [round(v, 1) for v in a_[1:5]], [round(v, 1) for v in b_[1:5]])
                bad += 1
    SIG = []
    for n_, its_ in ITEMS.items():
        for it_ in its_:
            if it_[0] == "w":
                SIG.append((it_[1], min(it_[2], it_[4]), min(it_[3], it_[5]), max(it_[2], it_[4]), max(it_[3], it_[5]), n_))
            else:
                for l_ in ("Metal3", "Metal4", "Metal5", "TopMetal1"):
                    if LORD[it_[1]] <= LORD[l_] <= LORD[it_[2]]:
                        SIG.append((l_, it_[3] - 1.2, it_[4] - 1.2, it_[3] + 1.2, it_[4] + 1.2, n_))
    for (inst_, port_), d_ in LAND.items():
        lx_, ly_ = d_["L"]
        x_, y_ = d_["p0"]
        hw_ = d_.get("wstub", d_["w"]) / 2.0
        S_ = []
        if not d_.get("clamp"):
            S_.append(("Metal3", ) + ((min(x_, lx_), y_ - hw_, max(x_, lx_), y_ + hw_) if d_["dir"][1] == 0 else (x_ - hw_, min(y_, ly_), x_ + hw_, max(y_, ly_))))
            if d_["jog"]:
                S_.append(("Metal3", lx_ - hw_, min(y_, ly_), lx_ + hw_, max(y_, ly_)))
        hs_ = 0.1 * d_["n"] + 0.6
        for l_, r_ in (("Metal3", hs_), ("Metal4", hs_), ("Metal5", hs_), ("TopMetal1", 5.0)):
            S_.append((l_, lx_ - r_, ly_ - r_, lx_ + r_, ly_ + r_))
        for sr_ in S_:
            for sg_ in SIG:
                if sr_[0] == sg_[0] and _hit(sr_[1:], sg_[1:5], 0.2):
                    print("SIGSHORT", d_["net"], inst_, port_, sr_[0], [round(v, 1) for v in sr_[1:]], sg_[5], [round(v, 1) for v in sg_[1:5]])
                    bad += 1
    print("short_check:", bad)


def supply_report():
    """pad-to-block DC resistance (shortest path), JMAX checks"""
    JM = dict(M3=2.0, TM2=16.0, TM1=15.0, V34=0.4, TV1=1.4, TV2=10.0)       # mA/um, mA/cut (PDK documented values)
    out, issues, ok = {}, [], True
    for tr_, lst_ in RIB.items():
        nodes, edges = {}, []                                        # node id -> (rect idx, coord)
        par = {}

        def find(a):
            while par.setdefault(a, a) != a:
                par[a] = par[par[a]]
                a = par[a]
            return a

        def nd(ri, c):
            key = (ri, round(c, 2))
            nodes.setdefault(key, len(nodes))
            return key
        pts = {i: set() for i in range(len(lst_))}
        horiz = [(r[2] - r[0]) >= (r[3] - r[1]) for r in lst_]
        W_ = [min(r[2] - r[0], r[3] - r[1]) for r in lst_]

        def ax(i, x, y):
            return x if horiz[i] else y
        for i, r in enumerate(lst_):
            pts[i] |= {ax(i, r[0], r[1]), ax(i, r[2], r[3])}
        for i in range(len(lst_)):
            for j in range(i + 1, len(lst_)):
                a_, b_ = lst_[i], lst_[j]
                x1_, x2_ = max(a_[0], b_[0]), min(a_[2], b_[2])
                y1_, y2_ = max(a_[1], b_[1]), min(a_[3], b_[3])
                if x1_ <= x2_ and y1_ <= y2_:
                    cx_, cy_ = 0.5 * (x1_ + x2_), 0.5 * (y1_ + y2_)
                    pts[i].add(ax(i, cx_, cy_))
                    pts[j].add(ax(j, cx_, cy_))
                    par[find(nd(i, ax(i, cx_, cy_)))] = find(nd(j, ax(j, cx_, cy_)))
        loads = []       # (rect idx, coord, key, I, Rland, label, is_source)
        for (inst_, port_), d_ in LAND.items():
            if d_["tree"] != tr_:
                continue
            lx_, ly_ = d_["L"]
            ri_ = next(i for i, r in enumerate(lst_) if r[0] + 3.5 <= lx_ <= r[2] - 3.5 and r[1] + 3.5 <= ly_ <= r[3] - 3.5)
            c_ = ax(ri_, lx_, ly_)
            pts[ri_].add(c_)
            rst_ = RS["M3"] * d_["stub"] / max(d_.get("wstub", d_["w"]), 0.1)
            rv_ = 2 * RV["V34"] / d_["n"] ** 2 + RV["TV1"] / d_["m"] ** 2 + RV["TV2"] / d_["k"] ** 2
            isp_ = inst_.startswith("p") and port_ == "sig"
            loads.append((ri_, c_, d_["I"], rst_ + rv_, "%s.%s" % (inst_, port_), isp_, d_))
        for i, r in enumerate(lst_):                                   # pad tabs = sources
            if r[4].startswith("tab") and not r[4].endswith("hi"):
                if horiz[i]:
                    c_ = r[0] if r[0] < DW / 2 else r[2]
                else:
                    c_ = r[3] if r[3] > DH / 2 else r[1]
                pts[i].add(c_)
                loads.append((i, c_, 0.0, 0.0, "pad:" + r[4], True, None))
        for i in range(len(lst_)):
            sp_ = sorted(pts[i])
            for a_, b_ in zip(sp_, sp_[1:]):
                if b_ - a_ > 1e-6:
                    ra_ = RS["TM2"] * (b_ - a_) / W_[i]
                    edges.append((nd(i, a_), nd(i, b_), ra_, W_[i]))
        for (a_, b_, r_, w_) in edges:
            pass
        # union-find merge of crossing nodes + graph
        idx = {}
        for k_ in nodes:
            idx.setdefault(find(k_), len(idx))
        G = {}
        for (a_, b_, r_, w_) in edges:
            u_, v_ = idx[find(a_)], idx[find(b_)]
            G.setdefault(u_, []).append((v_, r_, (a_, b_)))
            G.setdefault(v_, []).append((u_, r_, (a_, b_)))
        for (a_, b_, r_, w_) in [(e[0], e[1], e[2], e[3]) for e in []]:
            pass
        # bridges (TM1) join GB ribs on both sides: add as resistors between the nearest nodes of the two stacks
        if tr_ in ("GB", "GW"):
            for b_ in BRIDGE:
                if (b_["tree"] == tr_):
                    (xa_, ya_), (xb_, yb_) = b_["st"]
                    na_ = [(abs(ax(i, xa_, ya_) - c_) + 0, i, c_) for i in range(len(lst_)) for c_ in pts[i]
                           if lst_[i][0] - 0.1 <= xa_ <= lst_[i][2] + 0.1 and lst_[i][1] - 0.1 <= ya_ <= lst_[i][3] + 0.1]
                    nb_ = [(abs(ax(i, xb_, yb_) - c_) + 0, i, c_) for i in range(len(lst_)) for c_ in pts[i]
                           if lst_[i][0] - 0.1 <= xb_ <= lst_[i][2] + 0.1 and lst_[i][1] - 0.1 <= yb_ <= lst_[i][3] + 0.1]
                    if na_ and nb_:
                        ia_, ib_ = min(na_)[1:], min(nb_)[1:]
                        ka_, kb_ = nd(ia_[0], ia_[1]), nd(ib_[0], ib_[1])
                        if ka_ in nodes and kb_ in nodes:
                            L_ = abs(xb_ - xa_) + abs(yb_ - ya_)
                            r_ = RS["TM1"] * L_ / 20.0 + 2 * RV["TV2"] / 9.0
                            u_, v_ = idx.get(find(ka_)), idx.get(find(kb_))
                            if u_ is not None and v_ is not None:
                                G.setdefault(u_, []).append((v_, r_, None))
                                G.setdefault(v_, []).append((u_, r_, None))
        src = [idx[find(nd(ri_, c_))] for (ri_, c_, I_, Rl_, lab_, isp_, d_) in loads if isp_]
        dist, prev = {s_: 0.0 for s_ in src}, {}
        pq = [(0.0, s_) for s_ in src]
        while pq:
            dd_, n_ = heapq.heappop(pq)
            if dd_ > dist.get(n_, 1e18):
                continue
            for (m_, r_, e_) in G.get(n_, []):
                if dd_ + r_ < dist.get(m_, 1e18):
                    dist[m_] = dd_ + r_
                    prev[m_] = (n_, r_, e_)
                    heapq.heappush(pq, (dd_ + r_, m_))
        worst, wl = 0.0, ""
        flow = {}
        for (ri_, c_, I_, Rl_, lab_, isp_, d_) in loads:
            if isp_ or d_ is None or d_.get("clamp") or d_["I"] <= 0.6 and lab_.startswith("dc"):
                pass
            n_ = idx[find(nd(ri_, c_))]
            if n_ not in dist:
                issues.append("rail %s: %s not connected to a pad" % (tr_, lab_))
                ok = False
                continue
            R_ = dist[n_] + Rl_
            if not isp_ and d_ is not None and not d_.get("clamp") and not lab_.startswith(("dc", "esd", "clamp", "pIF", "pLO", "pVT", "pIB")) and R_ > worst:
                worst, wl = R_, lab_
            cur_ = n_
            while cur_ in prev:
                p_, r_, e_ = prev[cur_]
                flow[(p_, cur_)] = flow.get((p_, cur_), 0.0) + I_
                cur_ = p_
        for (u_, v_), I_ in flow.items():
            pass
        # TM2 JMAX: crude (width of the narrowest rib x 16 mA/um) against the largest flow
        imax = max(flow.values()) if flow else 0.0
        wmin = min(W_)
        if imax > JM["TM2"] * wmin:
            ok = False
            issues.append("JMAX TM2 rail %s: %.1f mA > %.1f" % (tr_, imax, JM["TM2"] * wmin))
        out[tr_] = dict(R_ohm=round(worst, 4), worst_block=wl, I_total_mA=round(sum(l[2] for l in loads if not l[5] and l[6] is not None and not l[6].get("clamp")), 2),
                        I_max_segment_mA=round(imax, 2))
    for (inst_, port_), d_ in LAND.items():
        if d_.get("clamp"):
            continue
        w_ = d_.get("wstub", d_["w"])
        if d_["I"] > JM["M3"] * w_ + 1e-6:
            ok = False
            issues.append("JMAX M3 stub %s.%s: %.1f mA > %.1f (w=%.1f)" % (inst_, port_, d_["I"], JM["M3"] * w_, w_))
        if d_["I"] > JM["V34"] * d_["n"] ** 2 or d_["I"] > JM["TV1"] * d_["m"] ** 2 or d_["I"] > JM["TV2"] * d_["k"] ** 2:
            ok = False
            issues.append("JMAX via %s.%s" % (inst_, port_))
    return out, ok, issues
if STAGE == "place":
    for nm in INST:
        print(nm, [round(v, 1) for v in bbox_of(nm)])
    for nm in INST:
        pass
    sr = pcell(ly, "sealring", dict(l="%du" % int(DW - 50), w="%du" % int(DH - 50)))
    top.insert(pya.DCellInstArray(sr.cell_index(), pya.DTrans(0, False, 0, 0)))
    print("sealring bbox", sr.dbbox())
    ly.write(os.path.join(ROOT, "layout", "rx_top_place.gds"))
else:
    PIN = route_all()
    nvias = emit()
    emit_supply()
    short_check()
    labels()
    sr = pcell(ly, "sealring", dict(l="%du" % int(DW - 50), w="%du" % int(DH - 50)))
    top.insert(pya.DCellInstArray(sr.cell_index(), pya.DTrans(0, False, 0, 0)))
    ly.write(os.path.join(ROOT, "layout", "rx_top.gds"))
    # ------------------------------------------------------------------ route report
    rep = {}
    for n, its in ITEMS.items():
        segs = []
        for it in its:
            if it[0] == "w":
                _, lyr, x1, y1, x2, y2, f = it
                dx_, dy_ = abs(x2 - x1), abs(y2 - y1)
                w_ = min(dx_, dy_)
                assert w_ > 0, ("zero-width segment", n, it)
                segs.append(dict(net=n, layer=lyr, width_um=round(w_, 3), length_um=round(max(dx_, dy_), 3), vias=0))
            else:
                segs.append(dict(net=n, layer="via:%s-%s" % (it[1], it[2]), width_um=it[5], length_um=0.0, vias=1))
        tot = {}
        for s in segs:
            if s["vias"]:
                tot["vias"] = tot.get("vias", 0) + 1
            else:
                tot[s["layer"]] = round(tot.get(s["layer"], 0.0) + s["length_um"], 2)
        segs += [s_ for s_ in SUPSEG if s_["net"] == n]
        tot = {}
        for s in segs:
            if s["vias"]:
                tot["vias"] = tot.get("vias", 0) + s["vias"]
            else:
                tot[s["layer"]] = round(tot.get(s["layer"], 0.0) + s["length_um"], 2)
        rep[n] = dict(segments=segs, totals=tot, length_um=round(sum(v for k, v in tot.items() if k != "vias"), 2))
    json.dump(dict(nets=rep, mirror={q: s for q, (s, tw) in MIRROR.items()}, axis_y_um=A), open(os.path.join(ROOT, "data", "routes.json"), "w"), indent=1)
    RAIL, JOK, JISS = supply_report()
    json.dump(dict(inst={k: dict(cell=v["cell"], rot=v["rot"], mir=v["mir"], ox=v["ox"], oy=v["oy"], bbox=[round(c, 3) for c in bbox_of(k)])
                          for k, v in INST.items()},
                   die=[DW, DH], pads=[(a, b, c, d, e) for a, b, c, d, e in PADS], rail=RAIL, jmax_ok=JOK, jmax_issues=JISS,
                   tank_leads_um={k: round(v, 2) for k, v in LEADLEN.items()}, decaps=len(DC33) + len(DC12), clamps=len(CLAMPS)),
              open(os.path.join(ROOT, "data", "top_info.json"), "w"), indent=1)
    print("rx_top.gds written, vias", nvias)

    # ------------------------------------------------------------------ reference netlist (flat, bondpads filtered)
    def read_sub(name):
        txt = open(os.path.join(ROOT, "lvs", name + ".cir")).read().splitlines()
        ports, devs, on = [], [], False
        for ln in txt:
            ln = ln.strip()
            if ln.lower().startswith(".subckt"):
                ports = ln.split()[2:]
                on = True
            elif ln.lower().startswith(".ends"):
                on = False
            elif on and ln and not ln.startswith("*"):
                devs.append(ln)
        return ports, devs

    SUB = dict(lna="lna", mixI="mixer", mixQ="mixer", vco="vco", lobuf="lobuf", iso="isobuf", iqn="iqnet", ibI="iqbuf", ibQ="iqbuf",
               bias="bias", biasq="biasq", Lg="ind_lg", Ld="ind_ld", Ls="ind_ls", LT="ind_lt")
    out = ["* ch5 rx_top reference netlist (flat; generated by gen_top.py from the block netlists lvs/<blk>.cir; bondpads have no LVS device)"]
    pinnets = ["RFIN", "IF_IP", "IF_IN", "IF_QP", "IF_QN", "LO_OUT", "VTUNE", "IBIAS", "VDD12", "VDD33", "GND"]
    out.append(".subckt rx_top " + " ".join(pinnets))
    insts = [(k, v) for k, v in SUB.items()] + [(p[0], "esd_pad") for p in PADS if p[1] == "esd_pad"] + [("esd_rf", "esd_only")] +         [(d_, "decap") for d_ in DC33 + DC12] + [(c_, "clamp") for c_ in CLAMPS]
    ndev = 0
    for inst, sub in insts:
        if sub == "clamp":
            ports, devs = ["vdd", "gnd"], ["Dcl vdd gnd nmoscl_2 m=1"]
        elif sub == "esd_only":
            ports, devs = ["sig", "vdd", "gnd"], ["Desd1 vdd sig gnd diodevdd_2kv m=1", "Desd2 vdd sig gnd diodevss_2kv m=1"]
        else:
            ports, devs = read_sub(sub)
        pm = {}
        for p in ports:
            if (inst, p) in NETOF:
                pm[p] = NETOF[(inst, p)]
                if False:
                    pm[p] = "GND"
            elif p == "gnd":
                pm[p] = "GND"
            else:
                raise RuntimeError("unconnected port %s.%s" % (inst, p))
        for ln in devs:
            tk = ln.split()
            nm, mod = tk[0], tk[1:]
            ch = nm[0].upper()
            if ch == "M":
                nn = 4
            elif ch == "R":
                nn = 3
            elif ch == "D":
                nn = 2 if "nmoscl_2" in tk else 3
            elif ch == "C":
                nn = 3 if "rfcmim" in tk else 2
            elif ch == "L":
                nn = 4 if "inductor3" in tk else 3
                swap_l = INST[inst]["rot"] in ((2, 3) if nn == 3 else ())
            else:
                raise RuntimeError("device " + ln)
            nodes = [pm.get(t, "%s_%s" % (inst, t)) for t in tk[1:1 + nn]]
            if ch == "L" and swap_l:      # the extractor numbers the inductor terminals by chip orientation: rot 180/270 swaps A and B
                i1_, i2_ = (0, 2) if nn == 4 else (0, 1)
                nodes[i1_], nodes[i2_] = nodes[i2_], nodes[i1_]
            out.append(" ".join([nm[0] + inst + "_" + nm[1:]] + nodes + tk[1 + nn:]))
            ndev += 1
    out.append(".ends")
    open(os.path.join(ROOT, "lvs", "rx_top.cir"), "w").write("\n".join(out) + "\n")
    print("lvs/rx_top.cir: %d devices" % ndev)

    # ------------------------------------------------------------------ path lengths (um, centre line incl. escapes)
    def esc_len(nm, pn):
        if (nm, pn) in NOESC:
            return 0.0
        x, y, dr, w = port_xy(nm, pn)
        s = SPEC[(nm, pn)]
        if s[0] == "H":
            return abs(s[1] * P - x) + abs(s[2] * P - y)
        return abs(s[1] * P - y) + abs(s[2] * P - x)

    def dist(netn, a, b):
        import collections
        g = collections.defaultdict(list)
        for path in PATHS[netn]:
            for p, q in zip(path, path[1:]):
                d = 0.0 if p[0] != q[0] else P
                g[p].append((q, d))
                g[q].append((p, d))
        na, nb = PIN[(netn if netn not in MIRROR else MIRROR[netn][0], a[0], a[1])] if False else None, None
        return g

    def pin_node(n, nm, pn):
        if (nm, pn) in NOESC:
            return SEED[n]
        s = SPEC[(nm, pn)]
        return (0, s[1], s[2]) if s[0] == "H" else (1, s[2], s[1])

    def pdist(netn, a, b):
        import collections
        g = collections.defaultdict(list)
        paths = list(PATHS[netn])
        if netn == "lnaout":
            paths = paths + [[mirror_node(p) for p in PATHS[netn][1]]]
        for path in paths:
            for p, q in zip(path, path[1:]):
                d = 0.0 if p[0] != q[0] else P
                g[p].append((q, d))
                g[q].append((p, d))
        s, t = pin_node(netn, *a), pin_node(netn, *b)
        D = {s: 0.0}
        pq = [(0.0, s)]
        while pq:
            dd, n = heapq.heappop(pq)
            if dd > D.get(n, 1e18):
                continue
            for m, w_ in g[n]:
                if dd + w_ < D.get(m, 1e18):
                    D[m] = dd + w_
                    heapq.heappush(pq, (dd + w_, m))
        return D[t] + esc_len(*a) + esc_len(*b)

    LEN = {}
    LEN["lnaout_i"] = pdist("lnaout", ("lna", "out"), ("mixI", "rf"))
    LEN["lnaout_q"] = pdist("lnaout", ("lna", "out"), ("mixQ", "rf"))
    for q, (src, tw) in MIROR if False else MIRROR.items():
        pass
    def net_len(n):
        pa, pb = NETS[n]["pins"][:2]
        return pdist(n, pa, pb)
    LEN["i_xp"], LEN["i_xn"], LEN["q_yp"], LEN["q_yn"] = [net_len(n) for n in ("i_xp", "i_xn", "q_yp", "q_yn")]
    LEN["i_op"], LEN["i_on"], LEN["q_op"], LEN["q_on"] = [net_len(n) for n in ("i_op", "i_on", "q_op", "q_on")]
    LEN["lo_i"] = LEN["i_xp"] + LEN["i_op"]
    LEN["lo_q"] = LEN["q_yp"] + LEN["q_op"]
    LEN["lo_i_n"] = LEN["i_xn"] + LEN["i_on"]
    LEN["lo_q_n"] = LEN["q_yn"] + LEN["q_on"]
    LEN["tank_isobuf_tp"] = pdist("tp", ("vco", "tp"), ("iso", "tp"))
    LEN["tank_isobuf_tn"] = pdist("tn", ("vco", "tn"), ("iso", "tn"))
    for n_ in ("tp", "tn"):      # seed node sits mid-lead: add the half of the lead to each tank branch
        mid_ = abs(SEED[n_][1] * P - 0.5 * (XV + XLT)) + abs(SEED[n_][2] * P - _vp[n_][2]) * 0.0
        for k_ in ("tank_isobuf_" + n_,):
            LEN[k_] += LEADLEN[n_] * 0.5
    LEN["tank_lt_tp"] = LEADLEN["tp"]
    LEN["tank_lt_tn"] = LEADLEN["tn"]
    for q_, n_ in (("IF_IP", "IF_IP"), ("IF_IN", "IF_IN"), ("IF_QP", "IF_QP"), ("IF_QN", "IF_QN")):
        LEN["if_" + q_] = pdist(n_, NETS[n_]["pins"][0], NETS[n_]["pins"][1])
    LEN = {k: round(v, 1) for k, v in LEN.items()}
    json.dump(LEN, open(os.path.join(ROOT, "data", "top_lengths.json"), "w"), indent=1)
    print(json.dumps(LEN))

    pins = []
    for n, d in NETS.items():
        for (nm, pn) in d["pins"]:
            if nm in CLAMPS:
                continue
            x, y, dr, w = port_xy(nm, pn)
            pins.append(dict(net=n, inst=nm, port=pn, x=round(x + dr[0] * 0.3, 3), y=round(y + dr[1] * 0.3, 3)))
    json.dump(pins, open(os.path.join(ROOT, "data", "top_pins.json"), "w"), indent=0)
    json.dump({n: [list(map(lambda v: round(v, 3) if isinstance(v, float) else v, it)) for it in its] for n, its in ITEMS.items()},
              open(os.path.join(ROOT, "data", "top_items.json"), "w"))
