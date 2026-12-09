#!/usr/bin/env python3
"""floorplan.py - ch5 W5a: RX-5G full-chip floorplan, inductor coupling search, route length / R / C estimate.

Rules (docs/PLAN_RX5G.md section 1, handoff ch4): pads = PDK bondpad (80 um octagon), pitch >= 120 um, inside the sealring;
k(LT <-> Lg, Ld, Ls) <= 0.001 (differential LT loop, Neumann integral, tools/kextract.py); 30 um keep-out ring round inductors;
iqbuf next to mixers; isobuf next to RC-CR; RC-CR mirror-symmetric I (north) / Q (south) about the horizontal axis.

Method
  * template (all dimensions in um, origin = SW corner of the die):
      LNA core 250x250 at the west; Lg north of the core, Ld south of the core (pins facing the core), Ls east of the core;
      mixers I (north) / Q (south) east of Ls, iqbufs east of the mixers, RC-CR between the iqbufs on the axis, isobuf east of RC-CR.
  * the VCO unit (LT coil + VCO device block abutting the LT pin row) is searched over position and 4 orientations for each die
    height; candidates are ordered by die width and accepted when |k| <= 0.001 for the three LNA inductors at the nominal position
    AND at +-25 um displacements (no reliance on a fragile null).  lobuf, bias, biasq are placed greedily afterwards.
  * route lengths: A* on a 10 um grid, 4-neighbour, inductor keep-outs are obstacles, active blocks cost x3 (passable on thick metal).
  * R = Rsh * L / W (Rsh: typ of the PDK process spec 2.13: M4/M5 88 mohm/sq, TM1 18 mohm/sq); C = Sakurai-Tamaru line over plane
    C' = eps_ox (1.15 W/h + 2.80 (t/h)^0.222) with h, t from the PDK stack (same numbers as ch3 spiral.py/input_load.py), isolated line
    (no neighbour coupling, no shielding) -> upper bound for single lines.  L' (partial self inductance, report only) = mu0/2pi l (ln(2l/(W+t)) + 0.5).
Usage: python3 floorplan.py            (search + write data/floorplan.json, img/floorplan.png)
"""
from __future__ import annotations
import heapq, json, math, os, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
CH = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(CH.parent / "03-lna-design" / "tools"))
import kextract as kx
import spiral as sp

K_LIMIT = 1e-3
K_DESIGN = 5e-4      # selection margin (2x) because the model ignores shielding / fill / substrate
KEEP = 30.0          # inductor keep-out ring
GAP = 12.0           # min spacing between blocks
PAD_D = 80.0
PAD_PITCH = 120.0
PAD_INSET = 95.0     # pad centre from the die edge: edgeBox 25 + seal ~14 + clearance + 40 radius (see notes)
ESD_W, ESD_H = 45.0, 40.0      # diodevdd_2kv + diodevss_2kv pair incl. guard (estimate; PDK pcells have no fixed cell)
MARGIN = 195.0       # blocks start this far from the die edge on pad edges (pad + ESD band)
WEST_MARGIN = 185.0

IND = dict(Lg=("inductor2", 10, 2.1, 226.39, 3), Ld=("inductor2", 10, 2.1, 217.33, 3), Ls=("inductor2", 12, 2.1, 132.1, 1),
           LT=("inductor3", 6, 2.1, 97.82, 4))
SIZE = dict(lna=250.0, mix=122.0, iqbuf=122.0, rccr=71.0, iso=100.0, vco=212.0, lobuf=100.0, bias=100.0, biasq=100.0, decap=75.0)

# ---------------------------------------------------------------------------------------------------- metal stack
STACK = {  # name: (height of the bottom above substrate um, thickness um, sheet R ohm/sq typ)  process spec 2.13, stack = spiral.py H_TM2
    "TM1": (6.323, 2.0, 0.018), "M5": (4.983, 0.49, 0.088), "M4": (3.953, 0.49, 0.088)}
EOX = 3.9 * 8.854e-18 * 1e6    # F/um? (eps0 in F/um = 8.854e-18) -> F/um


def line_rc(layer, w, length):
    h, t, rs = STACK[layer]
    cp = 3.9 * 8.854e-18 * (1.15 * w / h + 2.80 * (t / h) ** 0.222)       # F/um
    R = rs * length / w
    C = cp * length
    L = 2e-7 * (length * 1e-6) * (math.log(2 * length / (w + t)) + 0.5) if length > 1 else 0.0
    return R, C * 1e15, L * 1e9      # ohm, fF, nH


# ---------------------------------------------------------------------------------------------------- geometry helpers
class Rect:
    def __init__(self, x0, y0, x1, y1, name="", kind=""):
        self.x0, self.y0, self.x1, self.y1, self.name, self.kind = x0, y0, x1, y1, name, kind

    @property
    def c(self):
        return ((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2)

    def infl(self, d):
        return Rect(self.x0 - d, self.y0 - d, self.x1 + d, self.y1 + d, self.name, self.kind)

    def hit(self, o, gap=0.0):
        return not (self.x1 + gap <= o.x0 or o.x1 + gap <= self.x0 or self.y1 + gap <= o.y0 or o.y1 + gap <= self.y0)

    def side(self, s):
        cx, cy = self.c
        return {"W": (self.x0, cy), "E": (self.x1, cy), "S": (cx, self.y0), "N": (cx, self.y1)}[s]

    def tup(self):
        return [round(self.x0, 2), round(self.y0, 2), round(self.x1, 2), round(self.y1, 2)]


def rect_c(cx, cy, w, h=None, name="", kind=""):
    h = h or w
    return Rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, name, kind)


def facing(a: Rect, b: Rect):
    (ax, ay), (bx, by) = a.c, b.c
    dx, dy = bx - ax, by - ay
    if abs(dx) * (a.y1 - a.y0 + b.y1 - b.y0) > abs(dy) * (a.x1 - a.x0 + b.x1 - b.x0):
        return ("E", "W") if dx > 0 else ("W", "E")
    return ("N", "S") if dy > 0 else ("S", "N")


# ---------------------------------------------------------------------------------------------------- the template
def fixed_blocks(H):
    ym = H / 2
    B, inds = {}, {}
    cx_core = WEST_MARGIN + SIZE["lna"] / 2
    cy_core = ym - 4.5
    B["lna"] = rect_c(cx_core, cy_core, SIZE["lna"], name="lna", kind="block")
    half = SIZE["lna"] / 2
    # Lg north, ports facing south: pin row 2 um above the core, g0 (LA, west) / g (LB, east)
    inds["Lg"] = kx.centerline(*IND["Lg"], origin=(cx_core, cy_core + half + 2), rot=0)
    inds["Ld"] = kx.centerline(*IND["Ld"], origin=(cx_core, cy_core - half - 2), rot=180)
    inds["Ls"] = kx.centerline(*IND["Ls"], origin=(cx_core + half + 2, cy_core - 45), rot=270)
    x = max(i["bbox"][2] for i in inds.values()) + KEEP + GAP
    xm = inds["Ls"]["bbox"][2] + KEEP + GAP
    m = SIZE["mix"]
    dy = SIZE["rccr"] / 2 + 30 + SIZE["iqbuf"] / 2
    B["mixi"] = Rect(xm, ym + dy - m / 2, xm + m, ym + dy + m / 2, "mixi", "block")
    B["mixq"] = Rect(xm, ym - dy - m / 2, xm + m, ym - dy + m / 2, "mixq", "block")
    xi = xm + m + 16
    q = SIZE["iqbuf"]
    B["ibi"] = Rect(xi, ym + dy - q / 2, xi + q, ym + dy + q / 2, "ibi", "block")
    B["ibq"] = Rect(xi, ym - dy - q / 2, xi + q, ym - dy + q / 2, "ibq", "block")
    r = SIZE["rccr"]
    B["rccr"] = Rect(xi, ym - r / 2, xi + r, ym + r / 2, "rccr", "block")
    s = SIZE["iso"]
    B["iso"] = Rect(xi + r + 15, ym - s / 2, xi + r + 15 + s, ym + s / 2, "iso", "block")
    return B, inds


def vco_unit(cx, cy, orient):
    """LT centred at (cx,cy); orient = direction (E/W/N/S) of the VCO device block.  Returns LT dict, VCO Rect."""
    rot = {"N": 180, "S": 0, "W": 270, "E": 90}[orient]      # pins face the device block (local +y = coil direction)
    yc = 30 + 6 + 97.82 / 2 + 3 * 8.1
    u = {"N": (0, 1), "S": (0, -1), "W": (-1, 0), "E": (1, 0)}[orient]
    ox, oy = cx + u[0] * yc, cy + u[1] * yc          # pin row = coil centre moved towards the devices
    lt = kx.centerline(*IND["LT"], origin=(ox, oy), rot=rot)
    v = SIZE["vco"]
    dc = (ox + u[0] * (2 + v / 2), oy + u[1] * (2 + v / 2))
    return lt, rect_c(dc[0], dc[1], v, name="vco", kind="block")


# ---------------------------------------------------------------------------------------------------- coupling
class KEval:
    def __init__(self, inds):
        self.W = {n: kx.Wire(i["loop"], 14.0) for n, i in inds.items()}
        self.inds = inds
        self.L = {n: kx.pcell_L(*IND[n][1:]) for n in ("Lg", "Ld", "Ls", "LT")}

    def k_loop(self, lt):
        w = kx.Wire(lt["loop"], 14.0)
        return {n: kx.mutual(w, self.W[n]) / math.sqrt(self.L["LT"] * self.L[n]) for n in ("Lg", "Ld", "Ls")}


def robust_k(ke, cx, cy, orient, d=25.0):
    worst = {n: 0.0 for n in ("Lg", "Ld", "Ls")}
    for dx, dy in ((0, 0), (d, 0), (-d, 0), (0, d), (0, -d)):
        lt, _ = vco_unit(cx + dx, cy + dy, orient)
        k = ke.k_loop(lt)
        for n in worst:
            worst[n] = max(worst[n], abs(k[n]))
        if max(worst.values()) > K_DESIGN:
            return worst, False
    return worst, True


# ---------------------------------------------------------------------------------------------------- placement
def free_slots(rects, W, H, size, gap=GAP, step=10.0, xlo=None, xhi=None, ylo=None, yhi=None):
    xlo = MARGIN if xlo is None else xlo
    xhi = W - MARGIN if xhi is None else xhi
    ylo = MARGIN if ylo is None else ylo
    yhi = H - MARGIN if yhi is None else yhi
    out = []
    x = xlo
    while x + size <= xhi:
        y = ylo
        while y + size <= yhi:
            r = Rect(x, y, x + size, y + size)
            if not any(r.hit(o, gap) for o in rects):
                out.append(r)
            y += step
        x += step
    return out


def place_free(rects, vco, W, H, ym):
    """lobuf near the east edge and the VCO, bias / biasq near the centre of the consumers.  returns dict or None."""
    res, taken = {}, list(rects)
    ex = lambda r: r.c
    targets = {"lobuf": [(W - MARGIN, vco.c[1], 1.0), (vco.c[0], vco.c[1], 1.5)],
               "bias": [(rects_by["mixi"].c[0] if False else 0, 0, 0)]}
    return None


def place_all(B, inds, lt, vco, W, H):
    ym = H / 2
    obst = [r.infl(0) for r in B.values()] + [vco] + [rect_from_bbox(i["bbox"]).infl(KEEP) for i in inds.values()] + [rect_from_bbox(lt["bbox"]).infl(KEEP)]
    placed = dict(B)
    placed["vco"] = vco
    cons = {"lobuf": [(vco.c, 2.0), ((W - MARGIN, vco.c[1]), 1.0)],
            "bias": [(B["mixi"].c, 1), (B["mixq"].c, 1), (B["lna"].c, 1), (vco.c, 1), (B["ibi"].c, 1)],
            "biasq": [(B["ibi"].c, 1), (B["ibq"].c, 1), (B["iso"].c, 1), (vco.c, 1)]}
    for name in ("lobuf", "bias", "biasq"):
        size = SIZE[name]
        slots = free_slots(obst, W, H, size)
        if not slots:
            return None
        best = min(slots, key=lambda r: sum(w * (abs(r.c[0] - p[0]) + abs(r.c[1] - p[1])) for p, w in cons[name]))
        best.name, best.kind = name, "block"
        placed[name] = best
        obst.append(best)
    return placed, obst


def rect_from_bbox(b):
    return Rect(b[0], b[1], b[2], b[3], kind="ind")


def search(ke, verbose=True):
    results = []
    Hs = [1285, 1325, 1365]
    for H in Hs:
        B, inds = fixed_blocks(H)
        # Lg/Ld/Ls wires are rebuilt for this H
        ke_h = KEval(inds)
        fixed = list(B.values()) + [rect_from_bbox(i["bbox"]).infl(KEEP) for i in inds.values()]
        wfix = max(r.x1 for r in B.values()) + MARGIN
        cands = []
        for orient in "EWNS":
            for cx in np.arange(450.0, 1500.0, 20.0):
                for cy in np.arange(MARGIN + 100, H - MARGIN - 100 + 1, 20.0):
                    lt, vco = vco_unit(cx, cy, orient)
                    ltk = rect_from_bbox(lt["bbox"]).infl(KEEP)
                    if cy < MARGIN or cy > H - MARGIN:
                        continue
                    if vco.y0 < MARGIN or vco.y1 > H - MARGIN or vco.x0 < MARGIN or ltk.y0 < MARGIN - KEEP or ltk.y1 > H - MARGIN + KEEP:
                        continue
                    if ltk.y0 < MARGIN - 10 or ltk.y1 > H - MARGIN + 10 or ltk.x0 < MARGIN - 10:
                        continue
                    if any(ltk.hit(o, 0) for o in fixed) or any(vco.hit(o, GAP) for o in fixed) or ltk.hit(vco, 0.01) and False:
                        continue
                    W = max(wfix, ltk.x1 + MARGIN - 10, vco.x1 + MARGIN)
                    cands.append((W, cx, cy, orient))
        cands.sort()
        found = 0
        t0 = time.time()
        for W, cx, cy, orient in cands:
            if found >= 14:
                break
            worst, ok = robust_k(ke_h, cx, cy, orient)
            if not ok:
                continue
            lt, vco = vco_unit(cx, cy, orient)
            pl = place_all(B, inds, lt, vco, W, H)
            Wf = W
            while pl is None and Wf < W + 400:
                Wf += 20.0
                pl = place_all(B, inds, lt, vco, Wf, H)
            if pl is None:
                continue
            found += 1
            plc = pl[0]
            man = lambda a, b: abs(a.c[0] - b.c[0]) + abs(a.c[1] - b.c[1])
            lo_d = (Wf - MARGIN - plc["lobuf"].x1) + abs(plc["lobuf"].c[1] - plc["vco"].c[1]) * 0.0
            score = Wf * H / 1e3 + 1.0 * lo_d + 2.0 * man(plc["vco"], plc["iso"]) + 1.0 * man(plc["vco"], plc["lobuf"])
            results.append(dict(H=H, W=Wf, area=Wf * H, cx=cx, cy=cy, orient=orient, k=worst, score=score))
            if verbose:
                print(f"H={H} cand W={Wf:.0f} LT=({cx:.0f},{cy:.0f}) {orient} kworst={max(worst.values()):.2e} ({time.time() - t0:.0f}s)", flush=True)
        if results and min(r["area"] for r in results) < Hs[0] * 1000:  # cannot beat
            pass
    results.sort(key=lambda r: r["score"])
    return results


# ---------------------------------------------------------------------------------------------------- pads / ESD
def make_pads(W, H, B, vco, placed):
    ym = H / 2
    pads = []
    add = lambda name, edge, pos, kind="sig": pads.append(dict(name=name, edge=edge, pos=pos, kind=kind))
    # west: GSG on the LNA core centre line
    yc = B["lna"].c[1]
    add("GND_W2", "W", yc - 240, "gnd")
    add("GND_W1", "W", yc - 120, "gnd")
    add("RFIN", "W", yc, "rf")
    add("GND_W3", "W", yc + 120, "gnd")
    add("VDD12", "W", yc + 240, "vdd12")
    xi, xq = B["mixi"].c[0], B["mixq"].c[0]
    add("IF_IP", "N", xi - 60); add("IF_IN", "N", xi + 60)
    add("IF_QP", "S", xi - 60); add("IF_QN", "S", xi + 60)
    add("VDD33_N", "N", xi + 220, "vdd33")
    add("VDD33_S", "S", xi + 220, "vdd33")
    # east: LO_OUT with a GND neighbour at the lobuf height; VTUNE near the VCO; IBIAS; GND
    lo = placed["lobuf"].c[1]
    east = [("LO_OUT", lo, "rf"), ("GND_E", lo + PAD_PITCH, "gnd")]
    vt = vco.c[1]
    east.append(("VTUNE", vt, "sig"))
    east.append(("IBIAS", placed["bias"].c[1], "sig"))
    # resolve overlaps on the east edge keeping LO_OUT/GND pair together, others pushed away
    taken = [lo, lo + PAD_PITCH]
    out = [east[0], east[1]]
    for name, y, k in east[2:]:
        for cand in sorted([y] + [y + s * PAD_PITCH * i for i in range(1, 12) for s in (-1, 1)], key=lambda v: abs(v - y)):
            if MARGIN - 40 <= cand <= H - MARGIN + 40 and all(abs(cand - t) >= PAD_PITCH for t in taken):
                taken.append(cand)
                out.append((name, cand, k))
                break
    for n, y, k in out:
        add(n, "E", y, k)
    # fix pad positions inside the die (centres between 140 and edge-140), N/S min pitch
    for p in pads:
        lim = (H if p["edge"] in "WE" else W) - 140
        p["pos"] = min(max(p["pos"], 140), lim)
    # pitch check per edge
    for e in "NSEW":
        v = sorted(p["pos"] for p in pads if p["edge"] == e)
        assert all(b - a >= PAD_PITCH - 1e-6 for a, b in zip(v, v[1:])), (e, v)
    for p in pads:
        e = p["edge"]
        p["xy"] = {"W": (PAD_INSET, p["pos"]), "E": (W - PAD_INSET, p["pos"]), "S": (p["pos"], PAD_INSET), "N": (p["pos"], H - PAD_INSET)}[e]
        p["esd"] = p["kind"] in ("sig", "rf") and p["name"] != "RFIN"
        if p["esd"]:
            inset = PAD_INSET + 40 + 5 + ESD_H / 2
            p["esd_xy"] = {"W": (inset, p["pos"]), "E": (W - inset, p["pos"]), "S": (p["pos"], inset), "N": (p["pos"], H - inset)}[e]
    return pads


# ---------------------------------------------------------------------------------------------------- routing
GRID = 10.0


def astar(obst_hard, soft, W, H, a, b):
    nx, ny = int(W / GRID) + 2, int(H / GRID) + 2
    ia = (int(round(a[0] / GRID)), int(round(a[1] / GRID)))
    ib = (int(round(b[0] / GRID)), int(round(b[1] / GRID)))
    hard, cost = obst_hard, soft
    pq = [(0.0, 0.0, ia, None)]
    best = {(ia, None): 0.0}
    came = {}
    h = lambda p: (abs(p[0] - ib[0]) + abs(p[1] - ib[1]))
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    while pq:
        f, g, p, d = heapq.heappop(pq)
        if p == ib:
            path = [p]
            k = (p, d)
            while k in came:
                k = came[k]
                path.append(k[0])
            return path[::-1]
        if best.get((p, d), 1e18) < g - 1e-9:
            continue
        for dd in dirs:
            q = (p[0] + dd[0], p[1] + dd[1])
            if not (0 <= q[0] < nx and 0 <= q[1] < ny):
                continue
            if hard[q[0], q[1]] and q != ib and q != ia:
                continue
            ng = g + cost[q[0], q[1]] + (0.6 if d is not None and dd != d else 0.0)
            kq = (q, dd)
            if ng < best.get(kq, 1e18):
                best[kq] = ng
                came[kq] = (p, d)
                heapq.heappush(pq, (ng + h(q), ng, q, dd))
    return None


def build_grids(W, H, placed, inds, lt, vco):
    nx, ny = int(W / GRID) + 2, int(H / GRID) + 2
    hard = np.zeros((nx, ny), bool)
    soft = np.ones((nx, ny))
    def fill(arr, r, val, mode):
        i0, i1 = max(0, int(math.floor(r.x0 / GRID))), min(nx, int(math.ceil(r.x1 / GRID)) + 1)
        j0, j1 = max(0, int(math.floor(r.y0 / GRID))), min(ny, int(math.ceil(r.y1 / GRID)) + 1)
        if mode == "set":
            arr[i0:i1, j0:j1] = val
        else:
            arr[i0:i1, j0:j1] = np.maximum(arr[i0:i1, j0:j1], val)
    for n, i in inds.items():
        fill(hard, rect_from_bbox(i["bbox"]).infl(KEEP - 6), True, "set")
    fill(hard, rect_from_bbox(lt["bbox"]).infl(KEEP - 6), True, "set")
    for n, r in placed.items():
        fill(soft, r, 3.0, "max")
    return hard, soft


def manh(path):
    return GRID * (len(path) - 1)


# ---------------------------------------------------------------------------------------------------- nets
def branches(placed, inds, lt, vco, pads):
    """(name, group, layer, width, endpoint A, endpoint B).  endpoint = ('blk', name[, side]) | ('port', ind, port) | ('pad', name)."""
    P = lambda n: ("pad", n)
    blk = lambda n, s=None: ("blk", n, s)
    prt = lambda i, p: ("port", i, p)
    L = []
    add = lambda *a: L.append(a)
    add("rfin", "rf", "TM1", 10, P("RFIN"), blk("lna", "W"))
    add("lnaout_i", "rf", "TM1", 8, blk("lna", "E"), blk("mixi", "W"))
    add("lnaout_q", "rf", "TM1", 8, blk("lna", "E"), blk("mixq", "W"))
    add("g0", "lead", "TM1", 10, blk("lna", "N"), prt("Lg", "LA"))
    add("g", "lead", "TM1", 10, blk("lna", "N"), prt("Lg", "LB"))
    add("d2", "lead", "TM1", 10, blk("lna", "S"), prt("Ld", "LA"))
    add("s1", "lead", "TM1", 10, blk("lna", "E"), prt("Ls", "LA"))
    add("tp", "tank", "TM1", 10, blk("vco", "LT"), prt("LT", "LA"))
    add("tn", "tank", "TM1", 10, blk("vco", "LT"), prt("LT", "LB"))
    add("tc", "tank", "TM1", 10, blk("vco", "LT"), prt("LT", "LC"))
    for n in ("p", "n"):
        add(f"t{n}_iso", "lo", "TM1", 6, blk("vco"), blk("iso"))
        add(f"t{n}_lob", "lo", "TM1", 6, blk("vco"), blk("lobuf"))
        add(f"iso_{n}", "lo", "TM1", 4, blk("iso"), blk("rccr"))
        add(f"i_x{n}", "lo", "TM1", 4, blk("rccr"), blk("ibi"))
        add(f"q_y{n}", "lo", "TM1", 4, blk("rccr"), blk("ibq"))
        add(f"i_o{n}", "lo", "TM1", 4, blk("ibi"), blk("mixi"))
        add(f"q_o{n}", "lo", "TM1", 4, blk("ibq"), blk("mixq"))
    add("ifpi", "if", "M5", 4, blk("mixi"), P("IF_IP"))
    add("ifni", "if", "M5", 4, blk("mixi"), P("IF_IN"))
    add("ifpq", "if", "M5", 4, blk("mixq"), P("IF_QP"))
    add("ifnq", "if", "M5", 4, blk("mixq"), P("IF_QN"))
    add("lobo", "lo", "TM1", 6, blk("lobuf"), P("LO_OUT"))
    add("vtune", "dc", "M5", 2, P("VTUNE"), blk("vco"))
    add("ibias", "dc", "M4", 2, P("IBIAS"), blk("bias"))
    for s in ("mixi", "mixq"):
        for n in ("vbt", "vcmrf", "vcmlo"):
            add(f"{n}_{s}", "bias", "M4", 1, blk("bias"), blk(s))
    add("vbp", "bias", "M4", 1, blk("bias"), blk("vco"))
    add("iref", "bias", "M4", 1, blk("bias"), blk("lna"))
    for s in ("ibi", "ibq", "iso", "lobuf", "rccr"):
        add(f"vcmiq_{s}", "bias", "M4", 1, blk("bias"), blk(s))
    for s in ("ibi", "ibq", "iso", "lobuf"):
        add(f"vbq_{s}", "bias", "M4", 1, blk("biasq"), blk(s))
    return L


def endpoint_xy(ep, other, placed, inds, lt, pads, exclude=()):
    kind = ep[0]
    if kind == "pad":
        p = next(q for q in pads if q["name"] == ep[1])
        return p.get("esd_xy", p["xy"]), (65.0 if p.get("esd") else 40.0)
    if kind == "port":
        i = inds[ep[1]] if ep[1] in inds else lt
        return i["ports"][ep[2]], 0.0
    r = placed[ep[1]]
    side = ep[2]
    if side == "LT":
        side = facing(r, rect_from_bbox(lt["bbox"]))[0]
    elif side is None:
        o = other if isinstance(other, Rect) else rect_c(other[0], other[1], 1, 1)
        ex = set(exclude)
        sides = [facing(r, o)[0]] + [s for s in "EWNS" if s not in ex]
        side = next(s for s in sides if s not in ex)
    return r.side(side), 0.0


def route_all(W, H, placed, inds, lt, vco, pads):
    hard, soft = build_grids(W, H, placed, inds, lt, vco)
    out = []
    ltr = rect_from_bbox(lt["bbox"])
    for name, grp, layer, w, a, b in branches(placed, inds, lt, vco, pads):
        def ref(ep):
            if ep[0] == "blk":
                return placed[ep[1]]
            if ep[0] == "pad":
                p = next(q for q in pads if q["name"] == ep[1])
                return p.get("esd_xy", p["xy"])
            return (inds[ep[1]] if ep[1] in inds else lt)["ports"][ep[2]]
        # keep the VCO block from picking the LT-facing side for its non-tank pins
        exA = (facing(placed["vco"], ltr)[0],) if a[0] == "blk" and a[1] == "vco" and a[2] != "LT" else ()
        exB = (facing(placed["vco"], ltr)[0],) if b[0] == "blk" and b[1] == "vco" and b[2] != "LT" else ()
        pa, ea = endpoint_xy(a, ref(b), placed, inds, lt, pads, exA)
        pb, eb = endpoint_xy(b, ref(a), placed, inds, lt, pads, exB)
        path = astar(hard, soft, W, H, pa, pb)
        if path is None:
            raise RuntimeError(f"no route {name}")
        length = manh(path) + ea + eb
        R, C, Lh = line_rc(layer, w, length)
        out.append(dict(net=name, group=grp, layer=layer, width_um=w, length_um=round(length, 1), R_ohm=round(R, 4), C_fF=round(C, 3),
                        L_nH=round(Lh, 4), manhattan_um=round(abs(pa[0] - pb[0]) + abs(pa[1] - pb[1]) + ea + eb, 1),
                        from_=str(a), to=str(b), path=[(round(x * GRID, 1), round(y * GRID, 1)) for x, y in path]))
    return out


# ---------------------------------------------------------------------------------------------------- k table
def k_table(inds, lt):
    L = {n: kx.pcell_L(*IND[n][1:]) for n in ("Lg", "Ld", "Ls", "LT")}
    Lh = L["LT"] / (2 * (1 + 0.85))          # half-coil self inductance used by the ch4 subckt (k_ab 0.85)
    W = {n: kx.Wire(i["loop"], 10.0) for n, i in inds.items()}
    wl, wa, wb = kx.Wire(lt["loop"], 10.0), kx.Wire(lt["a"], 10.0), kx.Wire(lt["b"], 10.0)
    k, M = {}, {}
    for n in ("Lg", "Ld", "Ls"):
        m = kx.mutual(wl, W[n])
        M[f"LT-{n}"] = m
        k[f"LT-{n}"] = m / math.sqrt(L["LT"] * L[n])
        ma, mb = kx.mutual(wa, W[n]), kx.mutual(wb, W[n])
        M[f"LTa-{n}"], M[f"LTb-{n}"] = ma, mb
        k[f"LTa-{n}"] = ma / math.sqrt(Lh * L[n])
        k[f"LTb-{n}"] = mb / math.sqrt(Lh * L[n])
    for a, b in (("Lg", "Ld"), ("Lg", "Ls"), ("Ld", "Ls")):
        m = kx.mutual(W[a], W[b])
        M[f"{a}-{b}"] = m
        k[f"{a}-{b}"] = m / math.sqrt(L[a] * L[b])
    return k, M


def orientation_sensitivity(inds, lt):
    """what-if: rotate / mirror each LNA inductor about its own centre; k(LT loop) range."""
    L = {n: kx.pcell_L(*IND[n][1:]) for n in ("Lg", "Ld", "Ls", "LT")}
    wl = kx.Wire(lt["loop"], 12.0)
    out = {}
    for n in ("Lg", "Ld", "Ls"):
        ks = []
        kind, w, s, d, nr = IND[n]
        yc = kx.coil(kind, w, s, d, nr)["yc"]
        cc = np.array(inds[n]["center"])
        for rot in (0, 90, 180, 270):
            for mir in (False, True):
                v = kx._xf([[0.0, yc]], (0, 0), rot, mir)[0]
                c = kx.centerline(kind, w, s, d, nr, origin=tuple(cc - v), rot=rot, mirror=mir)
                ks.append(kx.mutual(wl, kx.Wire(c["loop"], 12.0)) / math.sqrt(L["LT"] * L[n]))
        out[n] = dict(min=min(ks), max=max(ks), max_abs=max(abs(x) for x in ks))
    return out


def decaps(placed, inds, lt, W, H, n=16):
    obst = list(placed.values()) + [rect_from_bbox(i["bbox"]).infl(KEEP) for i in inds.values()] + [rect_from_bbox(lt["bbox"]).infl(KEEP)]
    tiles = []
    s = SIZE["decap"]
    for r in free_slots(obst, W, H, s, gap=GAP, step=15.0):
        if not any(r.hit(t, GAP) for t in tiles):
            tiles.append(r)
            if len(tiles) >= n:
                break
    for i, t in enumerate(tiles):
        t.name, t.kind = f"decap{i}", "decap"
    # free area left (rough): die core area - blocks - keepouts
    return tiles


# ---------------------------------------------------------------------------------------------------- plot
def plot(path, W, H, placed, inds, lt, pads, routes, tiles):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle
    fig, ax = plt.subplots(figsize=(10, 10 * H / W + 0.3))
    ax.add_patch(Rectangle((0, 0), W, H, fill=False, ec="k", lw=2))
    ax.add_patch(Rectangle((40, 40), W - 80, H - 80, fill=False, ec="gray", lw=1, ls="--"))
    col = dict(lna="#9ecae1", mixi="#fdae6b", mixq="#fdd0a2", ibi="#a1d99b", ibq="#c7e9c0", rccr="#dadaeb", iso="#bcbddc", vco="#fcbba1",
               lobuf="#d9d9d9", bias="#fff7bc", biasq="#fee391")
    for n, r in placed.items():
        ax.add_patch(Rectangle((r.x0, r.y0), r.x1 - r.x0, r.y1 - r.y0, fc=col.get(n, "#eee"), ec="k", lw=0.8))
        ax.text(*r.c, n, ha="center", va="center", fontsize=7)
    for t in tiles:
        ax.add_patch(Rectangle((t.x0, t.y0), t.x1 - t.x0, t.y1 - t.y0, fc="#eeeeee", ec="#999", lw=0.4))
    for n, i in list(inds.items()) + [("LT", lt)]:
        b = i["bbox"]
        ax.add_patch(Rectangle((b[0] - KEEP, b[1] - KEEP), b[2] - b[0] + 2 * KEEP, b[3] - b[1] + 2 * KEEP, fill=False, ec="r", ls=":", lw=0.8))
        ax.plot(i["loop"][:, 0], i["loop"][:, 1], "r-", lw=0.6)
        ax.text(*i["center"], n, ha="center", va="center", color="r", fontsize=9)
    gc = dict(rf="b", lead="m", tank="r", lo="g", **{"if": "orange"}, dc="k", bias="#bbbb55")
    for r in routes:
        p = np.array(r["path"])
        ax.plot(p[:, 0], p[:, 1], "-", color=gc[r["group"]], lw=0.7, alpha=0.8)
    for p in pads:
        ax.add_patch(Circle(p["xy"], PAD_D / 2, fc="#ffe9a8" if p["kind"] in ("sig", "rf") else "#c9c9c9", ec="k", lw=0.6))
        ax.text(p["xy"][0], p["xy"][1], p["name"], ha="center", va="center", fontsize=5)
        if p.get("esd"):
            ax.add_patch(Rectangle((p["esd_xy"][0] - ESD_W / 2, p["esd_xy"][1] - ESD_H / 2) if p["edge"] in "NS" else (p["esd_xy"][0] - ESD_H / 2, p["esd_xy"][1] - ESD_W / 2),
                                   ESD_W if p["edge"] in "NS" else ESD_H, ESD_H if p["edge"] in "NS" else ESD_W, fc="#fbb4b9", ec="k", lw=0.4))
    ax.set_xlim(-20, W + 20); ax.set_ylim(-20, H + 20); ax.set_aspect("equal")
    ax.set_title(f"RX-5G floorplan  {W:.0f} x {H:.0f} um  ({W * H / 1e6:.2f} mm2)")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------------------------------- main
def main():
    t0 = time.time()
    res = search(None)
    print("search done", time.time() - t0, flush=True)
    best = res[0]
    H, W = best["H"], best["W"]
    B, inds = fixed_blocks(H)
    lt, vco = vco_unit(best["cx"], best["cy"], best["orient"])
    placed, obst = place_all(B, inds, lt, vco, W, H)
    pads = make_pads(W, H, B, vco, placed)
    routes = route_all(W, H, placed, inds, lt, vco, pads)
    tiles = decaps(placed, inds, lt, W, H)
    k, M = k_table(inds, lt)
    sens = orientation_sensitivity(inds, lt)
    # overlap audit
    rects = [(n, r) for n, r in placed.items()] + [(f"keep_{n}", rect_from_bbox(i["bbox"]).infl(KEEP)) for n, i in inds.items()] + [("keep_LT", rect_from_bbox(lt["bbox"]).infl(KEEP))]
    ov = []
    ind_rects = {n: rect_from_bbox(i["bbox"]) for n, i in list(inds.items()) + [("LT", lt)]}
    for i, (a, ra) in enumerate(list(placed.items())):
        for b, rb in list(placed.items())[i + 1:]:
            if ra.hit(rb, GAP - 0.5):
                ov.append((a, b))
        for n, ri in ind_rects.items():
            if ra.infl(0).hit(ri.infl(KEEP)) and not ((a, n) in (('lna', 'Lg'), ('lna', 'Ld'), ('lna', 'Ls'), ('vco', 'LT'))):
                ov.append((a, n))
    names = list(ind_rects)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if ind_rects[a].hit(ind_rects[b], KEEP - 0.5):
                ov.append((a, b))
    core_area = sum((r.x1 - r.x0) * (r.y1 - r.y0) for r in placed.values()) + sum((i["bbox"][2] - i["bbox"][0]) ** 2 for i in list(inds.values()) + [lt])
    grp = {}
    for r in routes:
        grp.setdefault(r["group"], 0.0)
        grp[r["group"]] += r["length_um"]
    data = dict(
        die_um=[W, H], die_mm2=W * H / 1e6, pads=len(pads),
        assumptions=dict(pad_inset_um=PAD_INSET, pad_diameter_um=PAD_D, pad_pitch_um=PAD_PITCH, keepout_um=KEEP, block_gap_um=GAP, esd_pair_size_um=[ESD_W, ESD_H],
                         block_sizes_um=SIZE, sealring="PDK sealring, edgeBox 25 um; die outline = sealring outline (die size given incl. sealring)",
                         lna_core_note="handoff 0.26 mm2 incl. 3 inductors: 0.26 - (295^2+286^2+156^2) um2 = 0.067 mm2 -> 250x250 core (cap + devices), inductors placed separately",
                         metal_stack=STACK, Rsh_source="SG13G2 process spec 2.13 (typ): RSMET4/5 88 mohm/sq, RSTM1 18 mohm/sq (rag/query.py)",
                         C_model="Sakurai-Tamaru line over plane, isolated line, h/t from the PDK stack (spiral.py H_TM2 chain)"),
        blocks={n: r.tup() for n, r in placed.items()},
        inductors={n: dict(center=[round(v, 2) for v in i["center"]], outer_um=round(i["outer"], 2), bbox=[round(v, 2) for v in i["bbox"]],
                           ports={p: [round(v, 2) for v in xy] for p, xy in i["ports"].items()}) for n, i in list(inds.items()) + [("LT", lt)]},
        decap_tiles=[t.tup() for t in tiles], decap_units=len(tiles),
        pads_list=[dict(name=p["name"], edge=p["edge"], xy=[round(p["xy"][0], 1), round(p["xy"][1], 1)], esd=bool(p.get("esd")), kind=p["kind"]) for p in pads],
        k={a: round(v, 6) for a, v in k.items()}, M_pH={a: round(v * 1e12, 4) for a, v in M.items()},
        k_rule=dict(limit=K_LIMIT, pairs=["LT-Lg", "LT-Ld", "LT-Ls"], met=all(abs(k[p]) <= K_LIMIT for p in ("LT-Lg", "LT-Ld", "LT-Ls")),
                    robust_pm25um=best["k"], note="k = M / sqrt(L1 L2), pcell lEstim L; LT = differential loop la->lb; LTa/LTb halves use L_half = L_LT/(2(1+0.85))"),
        k_orientation_whatif=sens,
        search=dict(top=[{kk: (round(vv, 6) if isinstance(vv, float) else vv) for kk, vv in r.items() if kk != "k"} for r in res[:8]]),
        overlaps=ov, core_block_area_mm2=core_area / 1e6, route_length_um_by_group=grp,
        nets=[{kk: vv for kk, vv in r.items() if kk != "path"} for r in routes],
    )
    json.dump(data, open(CH / "data" / "floorplan.json", "w"), indent=1)
    json.dump({r["net"]: r["path"] for r in routes}, open(CH / "data" / "floorplan_routes.json", "w"))
    plot(CH / "img" / "floorplan.png", W, H, placed, inds, lt, pads, routes, tiles)
    print(json.dumps(dict(die=[W, H], LT=[best["cx"], best["cy"], best["orient"]], k={a: v for a, v in data["k"].items()}, overlaps=ov, pads=len(pads)), indent=0))


if __name__ == "__main__":
    main()
