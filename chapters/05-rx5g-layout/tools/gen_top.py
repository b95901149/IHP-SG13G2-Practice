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
A = 1000.0                  # mirror axis (y)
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
place("mixI", "mixer", *MY, ("bbox", "nw"), (1020.0 + DX, A + 20.0 + 174.35))
place("ibI", "iqbuf", *MY, ("bbox", "nw"), (1370.0 + DX, A + 60.0 + 214.27))
place("iqn", "iqnet", 2, False, ("bbox", "sw"), (1700.0 + DX, A - 29.8))
place("iso", "isobuf", *MY, ("bbox", "sw"), (1860.0 + DX, A - 10.0))
place("vco", "vco", 0, False, ("bbox", "sw"), (2125.0 + DX, A + 25.4 - 0.0))
place("LT", "ind_lt", 0, False, ("bbox", "sw"), (2060.0 + DX, A + 200.0))
place("lobuf", "lobuf", 0, False, ("bbox", "sw"), (2125.0 + DX, A - 175.0))
place("bias", "bias", *MY, ("bbox", "ne"), (1650.0 + DX, A - 330.0))
place("biasq", "biasq", 0, False, ("bbox", "sw"), (1700.0 + DX, A - 470.0))
DC33 = []
for r_, y_ in enumerate((470.0, 620.0)):                 # VDD33 decap bank (south east, along the VDD33 / GND wiring)
    for c_, x_ in enumerate((1950.0, 2080.0, 2210.0)):
        nm_ = "dc33_%d%d" % (r_, c_)
        place(nm_, "decap", 0, False, ("bbox", "sw"), (x_ + DX, y_))
        DC33.append(nm_)
DC12 = []
for c_, x_ in enumerate((710.0, 840.0)):                  # VDD12 decaps next to the LNA
    nm_ = "dc12_%d" % c_
    place(nm_, "decap", 0, False, ("bbox", "sw"), (x_, 760.0))
    DC12.append(nm_)
INST["mixI"]["T"] = pya.DTrans(2, True, INST["mixI"]["ox"], INST["mixI"]["oy"])
mirror_inst("mixQ", "mixI")
mirror_inst("ibQ", "ibI")

# ---- pads: (name, cell, edge, centre coordinate along the edge, net)
PADS = [
    ("pGND_W2", "pad_only", "W", A - 300, "GND"), ("pGND_W1", "pad_only", "W", A - 150, "GND"), ("pRFIN", "pad_only", "W", A, "RFIN"),
    ("pGND_W3", "pad_only", "W", A + 150, "GND"), ("pVDD12", "pad_only", "W", A + 300, "VDD12"),
    ("pIF_IP", "esd_pad", "N", 1060.0 + DX, "IF_IP"), ("pIF_IN", "esd_pad", "N", 1190.0 + DX, "IF_IN"),
    ("pVDD33_N", "pad_only", "N", 1320.0 + DX, "VDD33"), ("pVTUNE", "esd_pad", "N", 1760.0 + DX, "VTUNE"),
    ("pIF_QP", "esd_pad", "S", 1060.0 + DX, "IF_QP"), ("pIF_QN", "esd_pad", "S", 1190.0 + DX, "IF_QN"),
    ("pVDD33_S", "pad_only", "S", 1320.0 + DX, "VDD33"), ("pIBIAS", "esd_pad", "S", 1900.0 + DX, "IBIAS"),
    ("pLO_OUT", "esd_pad", "E", A - 130, "LO_OUT"), ("pGND_E", "pad_only", "E", A + 80, "GND"),
]
PADNET = {}
for nm, cell, edge, c, net in PADS:
    rot, xc, yc = {"W": (0, INSET, c), "E": (2, DW - INSET, c), "N": (3, c, DH - INSET), "S": (1, c, INSET)}[edge]
    T0 = T_of(rot, False)
    q = T0 * pya.DPoint(40.0, 40.0)
    ox, oy = sn(xc - q.x), sn(yc - q.y)
    INST[nm] = dict(cell=cell, rot=rot, mir=False, ox=ox, oy=oy, T=pya.DTrans(rot, False, ox, oy))
    PADNET[nm] = net
place("esd_rf", "esd_only", 0, False, ("bbox", "sw"), (250.0, A - 190.0))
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
net("tp", [("vco", "tp"), ("LT", "a"), ("lobuf", "tp"), ("iso", "tp")], rf=True, w=2.0)
net("tn", [("vco", "tn"), ("LT", "b"), ("lobuf", "tn"), ("iso", "tn")], rf=True, w=2.0)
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
GNDP = [("lna", "gnd"), ("mixI", "gnd"), ("mixQ", "gnd"), ("vco", "gnd"), ("lobuf", "gnd"), ("iso", "gnd"), ("iqn", "gnd"),
        ("ibI", "gnd"), ("ibQ", "gnd"), ("bias", "gnd"), ("biasq", "gnd"), ("Ls", "b"), ("esd_rf", "gnd")] + \
       [(p, "sig") for p in ("pGND_W1", "pGND_W2", "pGND_W3", "pGND_E")] + \
       [(p, "gnd") for p in ("pIF_IP", "pIF_IN", "pIF_QP", "pIF_QN", "pLO_OUT", "pVTUNE", "pIBIAS")]
V33P = [("vco", "vdd"), ("lobuf", "vdd"), ("iso", "vdd"), ("ibI", "vdd"), ("ibQ", "vdd"), ("mixI", "vdd"), ("mixQ", "vdd"),
        ("bias", "vdd"), ("biasq", "vdd")] + [(p, "sig") for p in ("pVDD33_N", "pVDD33_S")] + \
       [(p, "vdd") for p in ("pIF_IP", "pIF_IN", "pIF_QP", "pIF_QN", "pLO_OUT", "pVTUNE", "pIBIAS")]
V12P = [("lna", "vdd"), ("Ld", "b"), ("esd_rf", "vdd"), ("pVDD12", "sig")]
GNDP += [(d_, "gnd") for d_ in DC33 + DC12]
V33P += [(d_, "vdd") for d_ in DC33]
V12P += [(d_, "vdd") for d_ in DC12]
net("GND", GNDP, w=3.0, pwr=True)
net("VDD33", V33P, w=3.0, pwr=True)
net("VDD12", V12P, w=3.0, pwr=True)

MIRROR = {"q_op": ("i_op", {}), "q_on": ("i_on", {}),
          "q_yn": ("i_xp", {("ibQ", "xn"): ("ibI", "xp")}), "q_yp": ("i_xn", {("ibQ", "xp"): ("ibI", "xn")})}
ORDER = ["RFIN", "lnaout", "g0", "g", "d2", "s1", "tp", "tn", "tc", "i_op", "i_on", "i_xp", "i_xn", "iso_p", "iso_n", "LO_OUT",
         "iref", "vbt", "vbp", "vcmlo", "vcmrf", "vcmiq", "vbq", "IBIAS", "IF_IP", "IF_IN", "IF_QP", "IF_QN", "VTUNE",
         "VDD12", "VDD33", "GND"]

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


def auto_specs(nm):
    ports = ports_of(nm)
    faces = {}
    for (pn, x, y, dr, w) in ports:
        if (nm, pn) not in NETOF:
            continue
        faces.setdefault(dr, []).append((pn, x, y, w))
    for dr, lst in faces.items():
        used = set()
        if dr[1] == 0:
            lst.sort(key=lambda t: t[2])
            xe = lst[0][1]
            c0 = gi(xe) + (3 if dr[0] > 0 else -3)
            for k, (pn, x, y, w) in enumerate(lst):
                ci = c0 + dr[0] * k
                j0 = gi(y)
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
for nm in INST:
    if nm not in MIRPAIR:
        auto_specs(nm)
TW = {}
for q, (i, tw) in MIRROR.items():
    for k, v in tw.items():
        TW[k] = v
for nm, src in MIRPAIR.items():
    for (pn, x, y, dr, w) in ports_of(nm):
        if (nm, pn) not in NETOF:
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
        for (nm, pn) in NETS[n]["pins"]:
            if n in MIRROR and nm in MIRPAIR.values():
                pass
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
        pins = [PIN[(n, nm, pn)] for (nm, pn) in d["pins"]]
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
    labels()
    sr = pcell(ly, "sealring", dict(l="%du" % int(DW - 50), w="%du" % int(DH - 50)))
    top.insert(pya.DCellInstArray(sr.cell_index(), pya.DTrans(0, False, 0, 0)))
    ly.write(os.path.join(ROOT, "layout", "rx_top.gds"))
    # ------------------------------------------------------------------ route report
    rep = {}
    for n, its in ITEMS.items():
        segs = []
        for it in its:
            if it[0] == "w" and it[1] != "Metal3":
                _, lyr, x1, y1, x2, y2, f = it
                w_ = min(x2 - x1, y2 - y1)
                segs.append(dict(net=n, layer=lyr, width_um=round(w_, 3), length_um=round(max(x2 - x1, y2 - y1) - w_, 3), vias=0))
            elif it[0] == "w":
                _, lyr, x1, y1, x2, y2, f = it
                w_ = min(x2 - x1, y2 - y1)
                segs.append(dict(net=n, layer=lyr, width_um=round(w_, 3), length_um=round(max(x2 - x1, y2 - y1), 3), vias=0))
            else:
                segs.append(dict(net=n, layer="via:%s-%s" % (it[1], it[2]), width_um=it[5], length_um=0.0, vias=1))
        tot = {}
        for s in segs:
            if s["vias"]:
                tot["vias"] = tot.get("vias", 0) + 1
            else:
                tot[s["layer"]] = round(tot.get(s["layer"], 0.0) + s["length_um"], 2)
        rep[n] = dict(segments=segs, totals=tot, length_um=round(sum(v for k, v in tot.items() if k != "vias"), 2))
    json.dump(dict(nets=rep, mirror={q: s for q, (s, tw) in MIRROR.items()}, axis_y_um=A), open(os.path.join(ROOT, "data", "routes.json"), "w"), indent=1)
    json.dump(dict(inst={k: dict(cell=v["cell"], rot=v["rot"], mir=v["mir"], ox=v["ox"], oy=v["oy"], bbox=[round(c, 3) for c in bbox_of(k)])
                          for k, v in INST.items()},
                   die=[DW, DH], pads=[(a, b, c, d, e) for a, b, c, d, e in PADS]),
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
    insts = [(k, v) for k, v in SUB.items()] + [(p[0], "esd_pad") for p in PADS if p[1] == "esd_pad"] + [("esd_rf", "esd_only")] +         [(d_, "decap") for d_ in DC33 + DC12]
    ndev = 0
    for inst, sub in insts:
        if sub == "esd_only":
            ports, devs = ["sig", "vdd", "gnd"], ["Desd1 vdd sig gnd diodevdd_2kv m=1", "Desd2 vdd sig gnd diodevss_2kv m=1"]
        else:
            ports, devs = read_sub(sub)
        pm = {}
        for p in ports:
            if (inst, p) in NETOF:
                pm[p] = NETOF[(inst, p)]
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
                nn = 3
            elif ch == "C":
                nn = 3 if "rfcmim" in tk else 2
            elif ch == "L":
                nn = 4 if "inductor3" in tk else 3
                swap_l = INST[inst]["rot"] in (2, 3) and nn == 3
            else:
                raise RuntimeError("device " + ln)
            nodes = [pm.get(t, "%s_%s" % (inst, t)) for t in tk[1:1 + nn]]
            if ch == "L" and swap_l:      # the extractor numbers the inductor terminals by chip orientation: rot 180/270 swaps A and B
                nodes[0], nodes[1] = nodes[1], nodes[0]
            out.append(" ".join([nm[0] + inst + "_" + nm[1:]] + nodes + tk[1 + nn:]))
            ndev += 1
    out.append(".ends")
    open(os.path.join(ROOT, "lvs", "rx_top.cir"), "w").write("\n".join(out) + "\n")
    print("lvs/rx_top.cir: %d devices" % ndev)

    # ------------------------------------------------------------------ path lengths (um, centre line incl. escapes)
    def esc_len(nm, pn):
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
    LEN["tank_lt_tp"] = pdist("tp", ("vco", "tp"), ("LT", "a"))
    LEN["tank_lt_tn"] = pdist("tn", ("vco", "tn"), ("LT", "b"))
    LEN = {k: round(v, 1) for k, v in LEN.items()}
    json.dump(LEN, open(os.path.join(ROOT, "data", "top_lengths.json"), "w"), indent=1)
    print(json.dumps(LEN))

    pins = []
    for n, d in NETS.items():
        for (nm, pn) in d["pins"]:
            x, y, dr, w = port_xy(nm, pn)
            pins.append(dict(net=n, inst=nm, port=pn, x=round(x + dr[0] * 0.3, 3), y=round(y + dr[1] * 0.3, 3)))
    json.dump(pins, open(os.path.join(ROOT, "data", "top_pins.json"), "w"), indent=0)
    json.dump({n: [list(map(lambda v: round(v, 3) if isinstance(v, float) else v, it)) for it in its] for n, its in ITEMS.items()},
              open(os.path.join(ROOT, "data", "top_items.json"), "w"))
