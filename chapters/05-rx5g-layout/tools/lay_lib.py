"""ch5 layout library: PDK pcell wrappers (device footprints with defined terminals) + a deterministic "track router".

Run inside KLayout (klayout -zz -r ...). All lengths in micrometres, dbu = 0.001, everything snapped to the 5 nm grid.

Router scheme (DRC-clean by construction, no search):
  * devices are placed in rows (left to right, `gap` um between footprints, `row_gap` between rows);
  * every net of the block gets ONE horizontal Metal3 track in a channel above all rows (tracks stacked, 0.6 um apart);
  * every device terminal (an M1 bus / pad, or the M5 / TopMetal1 plate of a MIM) gets a PDK via_stack up to Metal2, a vertical
    Metal2 stub at a column x that is unique over the whole block (so stubs never touch each other), and a via_stack Metal2->Metal3
    where the stub meets its track.  Metal2 stubs and Metal3 tracks cross freely (different layers, vias only at the owner net);
  * ports = the track end at the left or right block edge (label on Metal3T), recorded in data/blocks/<name>.json.
Width rule (EM, rough): Metal3 track width = max(1.0, I[mA] * 1.0 um) (cap 8 um); Metal2 stub width = I_terminal * 1.0 um quantised to
0.5 um steps, 0.5 .. 2.0 um (I_terminal = net current / number of terminals of the net); via arrays are sized to the stub (n x n,
n = width/0.5).  Gate terminals carry no DC current (0.5 um stub, single via).
"""
import json
import math
import os
import sys

import pya

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zoo_lib import L, DBU, new_layout, pcell, region  # noqa: E402

G = 0.005
M2_GAP = 0.30           # extra spacing kept between neighbouring Metal2 stubs (rule is 0.21)
TRACK_GAP = 0.60        # Metal3 spacing between tracks
TRACK_MAX = 8.0
JUMP = 2.5              # M1 jumper reach (inside the device footprint) so that terminals can pick a free Metal2 column


def sn(v):
    return round(v / G) * G


def u(v):
    return int(round(v * 1000.0))


def _ceil_half(x):
    return math.ceil(x / 0.5 - 1e-9) * 0.5


# --------------------------------------------------------------------------------------------- via stacks (cached)
_VC = {}


def via_cell(ly, b, t, vn=(1, 1), vt1=(1, 1), vt2=(1, 1)):
    key = (id(ly), b, t, tuple(vn), tuple(vt1), tuple(vt2))
    if key not in _VC:
        _VC[key] = ly.create_cell("via_stack", "SG13_dev", dict(
            b_layer=b, t_layer=t, vn_columns=vn[0], vn_rows=vn[1], vt1_columns=vt1[0], vt1_rows=vt1[1],
            vt2_columns=vt2[0], vt2_rows=vt2[1]))
    return _VC[key]


def put_via(cell, b, t, x, y, vn=(1, 1), vt1=(1, 1), vt2=(1, 1)):
    pc = via_cell(cell.layout(), b, t, vn, vt1, vt2)
    bb = pc.dbbox()
    dx, dy = sn(x - (bb.left + bb.right) / 2.0), sn(y - (bb.bottom + bb.top) / 2.0)
    cell.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, dx, dy)))


def pad_size(ly, b, t, layer, vn, vt1=(1, 1), vt2=(1, 1)):
    """(w, h) of the stack's pad on `layer`"""
    pc = via_cell(ly, b, t, vn, vt1, vt2)
    bb = region(pc, layer).bbox()
    return bb.width() * DBU, bb.height() * DBU


# --------------------------------------------------------------------------------------------- device container
class Dev:
    """geometry in local coordinates (pcell origin = (0,0)); added to the block by Block.put()"""

    def __init__(self, name, model=""):
        self.name, self.model = name, model
        self.shapes, self.insts, self.terms = [], [], []
        self.bb = None

    def ext(self, x1, y1, x2, y2):
        if self.bb is None:
            self.bb = [x1, y1, x2, y2]
        else:
            b = self.bb
            self.bb = [min(b[0], x1), min(b[1], y1), max(b[2], x2), max(b[3], y2)]

    def box(self, layer, x1, y1, x2, y2):
        self.shapes.append((layer, x1, y1, x2, y2))
        self.ext(x1, y1, x2, y2)

    def inst(self, pc, rot=0):
        self.insts.append((pc, rot))
        b = pya.DTrans(rot, False, 0, 0) * pc.dbbox()
        self.ext(b.left, b.bottom, b.right, b.top)

    def term(self, net, role, x1, x2, y, layer="Metal1", maxc=1, maxr=1, bridge=None):
        self.terms.append(dict(net=net, role=role, x1=x1, x2=x2, y=y, layer=layer, maxc=maxc, maxr=maxr, dev=self.name, bridge=bridge))


def _ptap(d, x, y):
    d.box("Activ", x, y, x + .78, y + .78)
    d.box("pSD", x - .03, y - .03, x + .81, y + .81)
    for cx in (.14, .48):
        for cy in (.14, .48):
            d.box("Cont", x + cx, y + cy, x + cx + .16, y + cy + .16)
    d.box("Metal1", x + .14, y + .09, x + .64, y + .69)


def _ntap(d, x, y):
    d.box("Activ", x, y, x + .78, y + .78)
    for cx in (.14, .48):
        for cy in (.14, .48):
            d.box("Cont", x + cx, y + cy, x + cx + .16, y + cy + .16)
    d.box("Metal1", x + .14, y + .09, x + .64, y + .69)


def tap_dev(ly, name, net, kind="p"):
    """stand-alone substrate (p) or n-well (n) tie with one M1 terminal"""
    d = Dev(name, "tap")
    if kind == "p":
        _ptap(d, 0, 0)
    else:
        d.box("NWell", -.45, -.45, 1.23, 1.23)
        _ntap(d, 0, 0)
    d.box("Metal1", .14 - JUMP, .09, .64 + JUMP, .69)
    d.term(net, "B", .14 - JUMP, .64 + JUMP, .39, "Metal1", 1, 1)
    d.ext(-.5, -.5, 1.3, 1.3)
    return d


# --------------------------------------------------------------------------------------------- MOS
MOSKIND = {"sg13_lv_nmos": "nmos", "sg13_lv_pmos": "pmos", "sg13_hv_nmos": "nmosHV", "sg13_hv_pmos": "pmosHV"}


def mos_dev(ly, name, model, w, l, ng, nets):
    """nets = dict(D,G,S,B). S strips go to a bus below, D strips to a bus above, gate poly bar below + pad left, tap right.
    (S/D are interchangeable for LVS; strips 0,2,.. -> S, 1,3,.. -> D.)"""
    kind = MOSKIND[model]
    J = JUMP
    pc = pcell(ly, kind, dict(w="%gu" % w, l="%gu" % l, ng=str(ng)))
    d = Dev(name, model)
    d.inst(pc)
    t = lambda v: sn(v * DBU)
    m1 = sorted((p.bbox() for p in region(pc, "Metal1").each()), key=lambda b: b.left)
    S, D = m1[0::2], m1[1::2]
    poly = sorted((p.bbox() for p in region(pc, "GatPoly").each()), key=lambda b: b.left)
    act = region(pc, "Activ").bbox()
    ay1, ay2 = t(act.bottom), t(act.top)
    sy2 = ay1 - 0.95
    sy1 = sy2 - 0.80
    for s in S:
        d.box("Metal1", t(s.left), sy2, t(s.right), ay1)
    d.box("Metal1", t(S[0].left) - J, sy1, t(S[-1].right) + J, sy2)
    dy1 = ay2 + 0.25
    dy2 = dy1 + 0.80
    for s in D:
        d.box("Metal1", t(s.left), ay2, t(s.right), dy1)
    d.box("Metal1", t(D[0].left) - J, dy1, t(D[-1].right) + J, dy2)
    gcx = t(act.left) - 0.45
    by1, by2 = ay1 - 0.62, ay1 - 0.10
    cy = sn((by1 + by2) / 2)
    d.box("GatPoly", gcx - 0.30, by1, t(poly[-1].right), by2)
    d.box("Cont", gcx - .08, cy - .08, gcx + .08, cy + .08)
    d.box("Metal1", gcx - .25 - J, cy - .25, gcx + .25, cy + .25)
    d.term(nets["G"], "G", gcx - .25 - J, gcx + .25, cy, "Metal1", 1, 1)
    d.term(nets["S"], "S", t(S[0].left) - J, t(S[-1].right) + J, sn((sy1 + sy2) / 2), "Metal1", 4, 2)
    d.term(nets["D"], "D", t(D[0].left) - J, t(D[-1].right) + J, sn((dy1 + dy2) / 2), "Metal1", 4, 2)
    Wa = t(act.right) - t(act.left)
    if kind in ("nmos", "nmosHV") and Wa > 10.0:
        # latch-up rule (LU.b: any N+Activ within 20 um of a p-tap): M1 tap bar below the S bus with a tap every <= 30 um, linked to
        # the tap column right of the device (outside the S/D bus jumper reach)
        tapx = t(act.right) + J + 0.8
        by1 = sn(sy1 - 1.05)
        by2 = by1 + 0.6
        xa = t(act.left) - 0.45
        nt = int(math.ceil((tapx - xa) / 30.0)) + 1
        xs = [sn(xa + i * (tapx - xa) / (nt - 1)) for i in range(nt)]
        for x in xs:
            _ptap(d, x, sn(by1 - 0.09))
        d.box("Metal1", xs[0] + .14, by1, xs[-1] + .64, by2)
        d.box("Metal1", tapx + .14, by1, tapx + .64, ay1 + 0.69)
        _ptap(d, tapx, ay1)
        d.term(nets["B"], "B", xs[0] + .14, xs[-1] + .64, sn(by1 + 0.3), "Metal1", 4, 1)
        return d
    tapx = t(act.right) + 0.55
    tapy = ay1
    if kind in ("pmos", "pmosHV"):
        nb = region(pc, "NWell").bbox()
        d.box("NWell", t(nb.left), t(nb.bottom), tapx + .78 + .45, t(nb.top))
        _ntap(d, tapx, tapy)
    else:
        _ptap(d, tapx, tapy)
    d.box("Metal1", tapx + .14, tapy + .09, tapx + .64 + J, tapy + .69)
    d.term(nets["B"], "B", tapx + .14, tapx + .64 + J, tapy + .39, "Metal1", 1, 1)
    return d


# --------------------------------------------------------------------------------------------- resistor (rotated: ends left/right)
def res_dev(ly, name, model, w, l, nets):
    pc = pcell(ly, model, dict(w="%gu" % w, l="%gu" % l, Calculate="R"))
    d = Dev(name, model)
    d.inst(pc, rot=1)
    tr = pya.DTrans(1, False, 0, 0)
    pads = []
    for p in region(pc, "Metal1").each():
        b = tr * pya.DBox(p.bbox().left * DBU, p.bbox().bottom * DBU, p.bbox().right * DBU, p.bbox().top * DBU)
        pads.append(b)
    pads.sort(key=lambda b: b.left)
    for i, (b, net, role) in enumerate(zip(pads, (nets["A"], nets["B"]), "AB")):
        h = b.height()
        maxr = max(1, int((h - 0.21) / 0.41 + 1e-9) + 1)
        yc = sn(b.center().y)
        if i == 0:
            d.box("Metal1", sn(b.left) - JUMP, yc - 0.31, sn(b.right), yc + 0.31)
            d.term(net, role, sn(b.left) - JUMP, sn(b.right), yc, "Metal1", 1, min(maxr, 2))
        else:
            d.box("Metal1", sn(b.left), yc - 0.31, sn(b.right) + JUMP, yc + 0.31)
            d.term(net, role, sn(b.left), sn(b.right) + JUMP, yc, "Metal1", 1, min(maxr, 2))
    return d


# --------------------------------------------------------------------------------------------- MIM caps
def cmim_dev(ly, name, w, l, nets):
    """cmim: top plate TopMetal1 (PLUS) is contacted outside the plate through a TM1 bridge bar, bottom plate Metal5 (MINUS)
    inside the plate near the upper right corner."""
    pc = pcell(ly, "cmim", dict(w="%gu" % w, l="%gu" % l, Calculate="C"))
    d = Dev(name, "cmim")
    d.inst(pc)
    px, cy = -3.5, sn(l / 2)
    d.ext(px - 3.3, cy - 1.3, px + 1.3, cy + 1.3)
    d.term(nets["P"], "P", px - 2.0, px, cy, "TopMetal1", 2, 2, bridge=("TopMetal1", 1.0, 1.5))
    d.term(nets["N"], "N", 3.0, sn(w - 2.0), sn(l - 2.0), "Metal5", 4, 4)
    return d


def rfcmim_dev(ly, name, w, l, wfeed, nets):
    """rfcmim: PLUS = TM1 feed (left), MINUS = Metal5 feed (right), TIE = Metal1 guard ring (substrate) -> nets P, N, T"""
    pc = pcell(ly, "rfcmim", dict(w="%gu" % w, l="%gu" % l, wfeed="%gu" % wfeed))
    d = Dev(name, "rfcmim")
    d.inst(pc)
    yc = sn(w / 2)
    d.term(nets["P"], "P", -3.6, -3.6, yc, "TopMetal1", 2, 2)
    d.term(nets["N"], "N", sn(w + 1.5), sn(w + 4.7), yc, "Metal5", 3, 3)
    d.term(nets["T"], "T", sn(w / 2 - 1.0), sn(w / 2 + 1.0), -4.6, "Metal1", 3, 3)
    return d


def svaricap_dev(ly, name, w, l, nx, nets):
    """nets = G1, W, G2 (substrate is the common p-substrate)"""
    pc = pcell(ly, "SVaricap", dict(l="%gu" % l, w="%gu" % w, Nx=nx))
    d = Dev(name, "sg13_hv_svaricap")
    d.inst(pc)
    d.term(nets["G1"], "G1", 1.0, 11.2, 0.14, "Metal1", 1, 1)
    d.term(nets["G2"], "G2", 1.0, 11.2, 4.63, "Metal1", 1, 1)
    d.box("Metal1", 0.29 - JUMP, 2.385 - 0.31, 0.49, 2.385 + 0.31)
    d.term(nets["W"], "W", 0.29 - JUMP, 0.49, 2.385, "Metal1", 1, 2)
    return d


# --------------------------------------------------------------------------------------------- block / router
class ColumnError(RuntimeError):
    def __init__(self, msg, dev):
        RuntimeError.__init__(self, msg)
        self.dev = dev


class Block:
    """rows of devices; above every row a channel with one Metal3 track per net used in that row; nets used in several rows are
    tied by a Metal4 trunk in the left (or right) margin; ports = Metal3 track ends at the left/right block edge."""

    def __init__(self, name, cur=None):
        _VC.clear()
        self.name = name
        self.ly = new_layout()
        self.top = self.ly.create_cell(name)
        self.cur = dict(cur or {})
        self.terms = []
        self.ndev = 0
        self.foot = None
        self.rowinfo = []
        self._row = 0

    def sh(self, key):
        return self.ly.layer(*L[key])

    def box(self, key, x1, y1, x2, y2):
        self.top.shapes(self.sh(key)).insert(pya.Box(u(x1), u(y1), u(x2), u(y2)))

    def label(self, key, x, y, text):
        self.top.shapes(self.sh(key)).insert(pya.Text(text, u(x), u(y)))

    def wt(self, n):
        return min(TRACK_MAX, max(1.0, sn(round(self.cur.get(n, 0.05) * 1.0, 1))))

    def put(self, d, x, y):
        b = d.bb
        ox, oy = sn(x - b[0] + G * 0.99), sn(y - b[1] + G * 0.99)
        for (layer, x1, y1, x2, y2) in d.shapes:
            self.box(layer, x1 + ox, y1 + oy, x2 + ox, y2 + oy)
        for pc, rot in d.insts:
            self.top.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(rot, False, ox, oy)))
        for t in d.terms:
            tt = dict(t)
            tt["x1"], tt["x2"], tt["y"] = t["x1"] + ox, t["x2"] + ox, t["y"] + oy
            tt["row"] = self._row
            if t.get("bridge"):
                tt["bridge"] = (t["bridge"][0], t["bridge"][1], t["bridge"][2] + ox)
            self.terms.append(tt)
        self.ndev += 1
        fp = (b[0] + ox, b[1] + oy, b[2] + ox, b[3] + oy)
        self.foot = fp if self.foot is None else (min(self.foot[0], fp[0]), min(self.foot[1], fp[1]),
                                                   max(self.foot[2], fp[2]), max(self.foot[3], fp[3]))
        return fp

    def place_rows(self, rows, gap=3.0, row_gap=3.5, chan_gap=3.5, x0=0.0, shift=None):
        y = 0.0
        for ri, r in enumerate(rows):
            self._row = ri
            x, top = x0, y
            for d in r:
                x += (shift or {}).get(d.name, 0.0)
                fp = self.put(d, x, y)
                x = fp[2] + gap
                top = max(top, fp[3])
            nets = sorted({t["net"] for d in r for t in d.terms}, key=lambda n: (self.wt(n), n))
            yy = top + chan_gap
            tr = {}
            for n in nets:
                w = self.wt(n)
                tr[n] = (sn(yy + w / 2.0), w)
                yy += w + TRACK_GAP
            chan_top = yy - TRACK_GAP
            self.rowinfo.append(dict(ytop=top, tracks=tr, chan_top=chan_top))
            y = chan_top + row_gap

    # ------------------------------------------------------------------ routing
    def _stackspec(self, t):
        n = int(round(t["ws"] / 0.5))
        lay = t["layer"]
        if lay == "Metal1":
            return "Metal1", "Metal2", (min(n, t["maxc"]), min(n, t["maxr"])), (1, 1)
        # stacks that contain Metal3/Metal4 pads: at least 2x2 (a 1x1 pad is below the min area when checked per cell in deep mode)
        c, r = max(2, min(n, t["maxc"])), max(2, min(n, t["maxr"]))
        if lay == "Metal5":
            return "Metal2", "Metal5", (c, r), (1, 1)
        if lay == "TopMetal1":
            return "Metal2", "TopMetal1", (c, r), (1, 1) if max(c, r) <= 2 else (2, 2)
        raise ValueError(lay)

    def route(self, ports):
        """ports = dict net -> 'L' | 'R'. Returns the JSON-able block record."""
        ly = self.ly
        nets = {}
        for t in self.terms:
            nets.setdefault(t["net"], []).append(t)
        for p in ports:
            if p not in nets:
                raise RuntimeError("%s: port net %s has no terminal" % (self.name, p))
        XL, XR = self.foot[0], self.foot[2]
        for n, ts in nets.items():
            I = self.cur.get(n, 0.05)
            for t in ts:
                t["ws"] = 0.5 if t["role"] == "G" else min(2.0, max(0.5, _ceil_half(I / len(ts))))
                b, tp, vn, vt1 = self._stackspec(t)
                t["spec"] = (b, tp, vn, vt1)
                n2 = max(2, int(round(t["ws"] / 0.5)))
                t["m2w"] = max(t["ws"], pad_size(ly, b, tp, "Metal2", vn, vt1)[0], pad_size(ly, "Metal2", "Metal3", "Metal2", (n2, n2))[0])
                t["padw"] = pad_size(ly, b, tp, t["layer"], vn, vt1)[0]
        # ---- Metal2 columns, unique within each row
        for ri in range(len(self.rowinfo)):
            occ = []
            allt = sorted((t for t in self.terms if t["row"] == ri), key=lambda t: (t["x2"] - t["x1"], t["x1"]))
            for t in allt:
                lo, hi = t["x1"] + t["padw"] / 2.0, t["x2"] - t["padw"] / 2.0
                if hi < lo:
                    lo = hi = (t["x1"] + t["x2"]) / 2.0
                pref = (lo + hi) / 2.0
                half = t["m2w"] / 2.0 + M2_GAP / 2.0
                found, k = None, 0
                while found is None and k * 0.05 <= (hi - lo) / 2.0 + 0.1:
                    for sgn in ((1,) if k == 0 else (1, -1)):
                        x = sn(pref + sgn * k * 0.05)
                        if x < lo - 1e-9 or x > hi + 1e-9:
                            continue
                        if all(x + half <= a + 1e-9 or x - half >= b_ - 1e-9 for a, b_ in occ):
                            found = x
                            break
                    k += 1
                if found is None:
                    raise ColumnError("%s: no free Metal2 column for %s.%s (net %s) in [%.2f,%.2f] row %d" % (
                        self.name, t["dev"], t["role"], t["net"], lo, hi, ri), t["dev"])
                t["x"] = found
                occ.append((found - half, found + half))
        # ---- trunks for nets that appear in several rows (and port nets stay M3 only if single-row)
        rows_of = {n: sorted({t["row"] for t in ts}) for n, ts in nets.items()}
        trunk = [n for n in sorted(nets) if len(rows_of[n]) > 1]
        left = [n for n in trunk if ports.get(n, "L") == "L"]
        right = [n for n in trunk if ports.get(n) == "R"]
        tx = {}
        xc = XL - 2.5
        for n in left:
            w = self.wt(n)
            tx[n] = sn(xc - w / 2.0)
            xc -= w + 0.6
        XLE = sn(min(xc, XL - 1.0) - 0.4)
        xc = XR + 2.5
        for n in right:
            w = self.wt(n)
            tx[n] = sn(xc + w / 2.0)
            xc += w + 0.6
        XRE = sn(max(xc, XR + 1.0) + 0.4)
        # ---- draw
        rec_ports = []
        first_row = {n: rows_of[n][0] for n in nets}
        for ri, info in enumerate(self.rowinfo):
            for n, (yt, w) in info["tracks"].items():
                ts = [t for t in nets[n] if t["row"] == ri]
                xs = []
                for t in ts:
                    b, tp, vn, vt1 = t["spec"]
                    x = t["x"]
                    put_via(self.top, b, tp, x, t["y"], vn, vt1)
                    n_ = max(2, int(round(t["ws"] / 0.5)))
                    self.box("Metal2", x - t["ws"] / 2.0, t["y"], x + t["ws"] / 2.0, yt)
                    put_via(self.top, "Metal2", "Metal3", x, yt, (n_, n_))
                    xs.append((x, pad_size(ly, "Metal2", "Metal3", "Metal3", (n_, n_))[0]))
                    if t.get("bridge"):
                        lay, hh, xt = t["bridge"]
                        self.box(lay, min(x, xt), t["y"] - hh, max(x, xt), t["y"] + hh)
                x1 = min(x - pw / 2.0 for x, pw in xs)
                x2 = max(x + pw / 2.0 for x, pw in xs)
                vn3 = max(1, min(4, int((w - 0.29) / 0.41) + 1))
                if n in tx:
                    pw3 = pad_size(ly, "Metal3", "Metal4", "Metal3", (vn3, vn3))[0]
                    if tx[n] < x1:
                        x1 = tx[n] - pw3 / 2.0
                    else:
                        x2 = tx[n] + pw3 / 2.0
                    put_via(self.top, "Metal3", "Metal4", tx[n], yt, (vn3, vn3))
                if n in ports and ri == first_row[n]:
                    if ports[n] == "L":
                        x1 = XLE
                    else:
                        x2 = XRE
                    rec_ports.append(dict(net=n, side=ports[n], layer="Metal3", x=XLE if ports[n] == "L" else XRE, y=yt, w=w))
                    self.label("Metal3T", (XLE + 1.0) if ports[n] == "L" else (XRE - 1.0), yt, n)
                self.box("Metal3", x1, yt - w / 2.0, x2, yt + w / 2.0)
        for n in trunk:
            w = self.wt(n)
            vn3 = max(1, min(4, int((w - 0.29) / 0.41) + 1))
            ph = pad_size(ly, "Metal3", "Metal4", "Metal4", (vn3, vn3))[1]
            ys = [self.rowinfo[ri]["tracks"][n][0] for ri in rows_of[n]]
            self.box("Metal4", tx[n] - w / 2.0, min(ys) - max(ph / 2.0, 0.3), tx[n] + w / 2.0, max(ys) + max(ph / 2.0, 0.3))
        bb = self.top.dbbox()
        return dict(name=self.name, bbox_um=[round(bb.left, 3), round(bb.bottom, 3), round(bb.right, 3), round(bb.top, 3)],
                    size_um=[round(bb.width(), 3), round(bb.height(), 3)], ports=sorted(rec_ports, key=lambda p: (p["side"], p["y"])),
                    n_devices=self.ndev, trunks=[dict(net=n, x=tx[n], layer="Metal4", w=self.wt(n)) for n in trunk],
                    track_w_um={n: self.wt(n) for n in sorted(nets)}, rows_y_um=[[round(r["ytop"], 2), round(r["chan_top"], 2)] for r in self.rowinfo])
