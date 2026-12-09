#!/usr/bin/env python3
"""kextract.py - Neumann double-integral mutual inductance of IHP inductor2/inductor3 centre-lines (numpy).

    M = mu0/4pi  oint oint  dl1 . dl2 / |r1 - r2|            (all polylines are open wires, planar, z ignored)

Geometry follows sg13g2_pycell_lib/ihp/inductors_code.py (octagon, flats on N/S/E/W, w, s, d = inner flat-to-flat diameter, nr):
  * the coil is TWO interleaved arms (left lead LA, right lead LB), each with nr half-turns; centre-line apothem shrinks by
    (w+s) per half-turn; both arms meet at the outermost ring: top centre for odd nr (inductor2), bottom centre for even nr and
    for inductor3 (there the tap LC is brought out through the bottom, y = 0..30 um).
  * ports/leads: vertical leads at x = +-x1 from y = 0 (pin row) up to the innermost bottom strip (underpass), x1 from the pcell.
  * local frame: origin = pcell origin (middle of the pin row), y up; coil centre at (0, yc), yc = 30 + w + d/2 + (nr-1)(w+s).
  * crossovers (TM1 bridges) are replaced by the ideal continuous spiral (< 1 turn of error in the near field only).
current direction convention: LA -> (outer ring / tap) -> LB (both arms circulate the same way: clockwise seen from +z).
Public API: centerline(kind, w, s, d, nr, origin, rot, mirror) -> dict(loop, a, b, ports, bbox);  Mutual(poly1, poly2).
Self checks: python3 kextract.py --selfcheck
"""
from __future__ import annotations
import math, sys, json
import numpy as np

MU0_4PI = 1e-7
T_TM2 = 3.0


# ------------------------------------------------------------------------------------------------ PDK geometry
def _grid(x, g=0.01):
    return round(round(x / g) * g, 6)


def pcell_x1(kind, w, s, d, nr):
    """x position of the +-lead centre lines (inductors_code.py end of genDeviceLayout)."""
    x_cross = w / math.sqrt(2) + s / 2
    x_via = x_cross + (s * 0.4143 + 0.01) + 0.01 + 0.01
    if kind == "inductor2":
        return (w + s) / 2 if nr in (1, 2) else x_via + w / 2 + s + w
    return w + s if nr == 2 else x_via + w / 2 + s + w


def _oct_r(theta, a):
    dlt = ((theta + math.pi / 8) % (math.pi / 4)) - math.pi / 8
    return a / math.cos(dlt)


def _angles(phi0, phi1, step_deg=3.0):
    """phi samples (clockwise sweep) incl. exact octagon vertices (theta = -90 - phi, vertices at 22.5 + 45k deg)."""
    n = max(2, int(math.ceil(math.degrees(phi1 - phi0) / step_deg)))
    ph = list(np.linspace(phi0, phi1, n + 1))
    k0, k1 = math.floor((math.degrees(phi0) - 22.5) / 45) , math.ceil((math.degrees(phi1) - 22.5) / 45)
    # vertices: -90 - phi = 22.5 + 45 j  ->  phi = -112.5 - 45 j deg (mod 360)
    for j in range(-int(k1) - 12, -int(k0) + 12):
        p = math.radians((-112.5 - 45 * j) % 360)
        for t in range(0, int(math.ceil((phi1 + 1) / (2 * math.pi))) + 1):
            q = p + 2 * math.pi * t
            if phi0 < q < phi1:
                ph.append(q)
    return np.array(sorted(set(round(x, 9) for x in ph)))


def coil(kind, w, s, d, nr):
    """local-frame centre-line polylines (um): dict(loop, a, b, ports, bbox, L_geom)."""
    x1 = pcell_x1(kind, w, s, d, nr)
    p = w + s
    ai = (d + w) / 2
    yc = 30 + w + d / 2 + (nr - 1) * p
    phi0 = math.atan(x1 / ai)
    phi1 = nr * math.pi
    ph = _angles(phi0, phi1)
    a_phi = ai - 0.5 * p + p * ph / math.pi
    th = -math.pi / 2 - ph
    r = np.array([_oct_r(t, a) for t, a in zip(th, a_phi)])
    armA = np.c_[r * np.cos(th), yc + r * np.sin(th)]
    armA[0, 0] = -x1                        # start exactly at the lead
    armA[-1, 0] = 0.0
    leadA = np.array([[-x1, 0.0], [-x1, armA[0, 1]]])
    A = np.vstack([leadA, armA[1:]])        # LA -> tap
    mir = lambda P: P * np.array([-1.0, 1.0])
    B = mir(A)[::-1]                        # tap -> LB
    loop = np.vstack([A, B[1:]])
    a_out = ai + (nr - 1) * p + w / 2
    return dict(loop=loop, a=A, b=B, ports={"LA": (-x1, 0.0), "LB": (x1, 0.0), "LC": (0.0, 0.0)}, x1=x1, yc=yc,
                outer=2 * a_out, bbox=(-a_out, 30.0, a_out, yc + a_out))


def _xf(P, origin, rot, mirror):
    P = np.asarray(P, float)
    if mirror:
        P = P * np.array([-1.0, 1.0])
    c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return P @ np.array([[c, s_], [-s_, c]]) + np.asarray(origin, float)


def centerline(kind, w, s, d, nr, origin=(0.0, 0.0), rot=0.0, mirror=False):
    """Centre-line polylines placed at `origin` (um), rotated `rot` deg ccw (after optional x-mirror).
    keys: loop (LA->LB), a (LA->LC), b (LC->LB), ports {LA,LB,LC: (x,y)}, bbox (xmin,ymin,xmax,ymax of the coil footprint), center."""
    g = coil(kind, w, s, d, nr)
    out = {k: _xf(g[k], origin, rot, mirror) for k in ("loop", "a", "b")}
    out["ports"] = {k: tuple(_xf([v], origin, rot, mirror)[0]) for k, v in g["ports"].items()}
    cc = _xf([[0.0, g["yc"]]], origin, rot, mirror)[0]
    out["center"] = tuple(cc)
    h = g["outer"] / 2
    out["bbox"] = (cc[0] - h, cc[1] - h, cc[0] + h, cc[1] + h)       # octagon flats are on N/S/E/W: rot multiples of 90 keep it a square box
    out["outer"] = g["outer"]
    out["kind"] = kind
    return out


# ------------------------------------------------------------------------------------------------ Neumann integral
def discretize(poly, hmax=12.0):
    """2-point Gauss on every sub-segment -> points P (m,2), current elements D (m,2) [um]."""
    poly = np.asarray(poly, float)
    P, D = [], []
    g = 1 / (2 * math.sqrt(3))
    for p, q in zip(poly[:-1], poly[1:]):
        v = q - p
        L = float(np.hypot(*v))
        if L < 1e-9:
            continue
        n = max(1, int(math.ceil(L / hmax)))
        for i in range(n):
            a, b = p + v * i / n, p + v * (i + 1) / n
            m, h = (a + b) / 2, (b - a)
            for sgn in (-1, 1):
                P.append(m + sgn * g * h)
                D.append(h / 2)
    return np.array(P), np.array(D)


class Wire:
    def __init__(self, poly, hmax=12.0):
        self.poly = np.asarray(poly, float)
        self.P, self.D = discretize(self.poly, hmax)

    def shifted(self, dxy):
        w = Wire.__new__(Wire)
        w.poly, w.P, w.D = self.poly + dxy, self.P + dxy, self.D
        return w


def mutual(w1: Wire, w2: Wire, delta=0.0) -> float:
    """Henry. delta > 0 = filament-core regularisation (self inductance: pass the same wire twice)."""
    dx = w1.P[:, None, :] - w2.P[None, :, :]
    r = np.sqrt((dx ** 2).sum(-1) + delta ** 2)
    return float(MU0_4PI * 1e-6 * ((w1.D @ w2.D.T) / r).sum())


def self_L(poly, w, t=T_TM2, hmax=3.0):
    """thin-strip self inductance: kernel 1/sqrt(r^2 + delta^2), delta = 0.2231 (w+t)  (equals the Rosa/GMD straight-bar formula)."""
    W = Wire(poly, hmax)
    return mutual(W, W, delta=0.2231 * (w + t))


# ------------------------------------------------------------------------------------------------ pcell L (estimator)
MU0 = 3.1416 * 4e-7


def pcell_L(w, s, d, nr):
    w, s, d = w * 1e-6, s * 1e-6, d * 1e-6
    ro = (nr * (w + s) - s) / (d + nr * (w + s) - s)
    return MU0 * 0.5 * 1.07 * nr * nr * (d + nr * (w + s) - s) * (math.log(2.29 / ro) + 0.19 * ro * ro)


# ------------------------------------------------------------------------------------------------ self checks
def _ellipk(m):
    a, b = 1.0, math.sqrt(1 - m)
    for _ in range(40):
        a, b = (a + b) / 2, math.sqrt(a * b)
    return math.pi / (2 * a)


def _ellipe(m):
    """complete elliptic integral E(m) via AGM: E = K (1 - sum_n 2^(n-1) c_n^2), c_0^2 = m."""
    a, b = 1.0, math.sqrt(1 - m)
    ssum, p = m / 2, 1.0
    for _ in range(40):
        a, b, c = (a + b) / 2, math.sqrt(a * b), (a - b) / 2
        p *= 2
        ssum += p / 2 * c * c
    return _ellipk(m) * (1 - ssum)


def maxwell_coaxial(R1, R2, z):
    """analytic mutual of two coaxial circular loops (H); lengths in um."""
    R1, R2, z = R1 * 1e-6, R2 * 1e-6, z * 1e-6
    m = 4 * R1 * R2 / ((R1 + R2) ** 2 + z ** 2)
    k = math.sqrt(m)
    return 4 * math.pi * 1e-7 * math.sqrt(R1 * R2) * ((2 / k - k) * _ellipk(m) - 2 / k * _ellipe(m))


def circle(R, n=720, z0=(0, 0)):
    t = np.linspace(0, 2 * math.pi, n + 1)
    return np.c_[z0[0] + R * np.cos(t), z0[1] + R * np.sin(t)]


def selfcheck():
    res = {}
    # (a) coaxial circular loops: planar code, so use concentric (z=0) loops: z handled by the analytic formula only at z=0 limit
    #     -> loops R1=100, R2=150 concentric (z=0), and a 3D variant through a z-shifted kernel
    def mutual3(P1, D1, P2, D2, z):
        dx = P1[:, None, :] - P2[None, :, :]
        r = np.sqrt((dx ** 2).sum(-1) + z * z)
        return MU0_4PI * 1e-6 * ((D1 @ D2.T) / r).sum()
    cases = []
    for R1, R2, z in ((100, 150, 0.0), (100, 150, 60.0), (100, 100, 150.0), (50, 300, 100.0)):
        W1, W2 = Wire(circle(R1), 8.0), Wire(circle(R2), 8.0)
        num = mutual3(W1.P, W1.D, W2.P, W2.D, z)
        ana = maxwell_coaxial(R1, R2, z)
        cases.append(dict(R1=R1, R2=R2, z=z, M_num_pH=num * 1e12, M_ana_pH=ana * 1e12, err_pct=100 * (num / ana - 1)))
    res["coaxial_circles"] = cases
    res["coaxial_max_err_pct"] = max(abs(c["err_pct"]) for c in cases)
    # (b) dipole limit: identical octagon loops (a = 100 um apothem), centre distance D = 20 * size
    a = 100.0
    area = 8 * a * a * math.tan(math.pi / 8) * 1e-12
    oc = np.array([[ _oct_r(t, a) * math.cos(t), _oct_r(t, a) * math.sin(t)] for t in np.linspace(math.pi / 8, math.pi / 8 + 2 * math.pi, 400)])
    W1 = Wire(oc, 5.0)
    out = []
    for D in (4000.0, 8000.0):
        # coplanar side by side: M = -mu0 A^2 / (4 pi D^3); coaxial (z offset, planar kernel via 3D): M = +mu0 A^2 / (2 pi D^3)
        Wc = W1.shifted(np.array([D, 0.0]))
        Mcop = mutual(W1, Wc)
        ana_cop = -MU0_4PI * area * area / (D * 1e-6) ** 3
        Mco = mutual3(W1.P, W1.D, W1.P, W1.D, D)
        ana_co = 2 * MU0_4PI * area * area / (D * 1e-6) ** 3
        out.append(dict(D_um=D, coplanar_err_pct=100 * (Mcop / ana_cop - 1), coaxial_err_pct=100 * (Mco / ana_co - 1), M_cop_fH=Mcop * 1e15))
    res["octagon_dipole"] = out
    res["dipole_max_err_pct"] = max(max(abs(o["coplanar_err_pct"]), abs(o["coaxial_err_pct"])) for o in out)
    # (c) self inductance of the placed coils vs the PDK estimator (sanity of the centre-line geometry)
    chk = {}
    for name, kind, w, s, d, nr in (("Lg", "inductor2", 10, 2.1, 226.39, 3), ("Ld", "inductor2", 10, 2.1, 217.33, 3),
                                    ("Ls", "inductor2", 12, 2.1, 132.1, 1), ("LT", "inductor3", 6, 2.1, 97.82, 4)):
        c = centerline(kind, w, s, d, nr)
        Ln = self_L(c["loop"], w)
        Lp = pcell_L(w, s, d, nr)
        chk[name] = dict(L_neumann_nH=Ln * 1e9, L_pcell_nH=Lp * 1e9, ratio=Ln / Lp, outer_um=c["outer"])
        if kind == "inductor3":
            La, Lb = self_L(c["a"], w), self_L(c["b"], w)
            Mab = mutual(Wire(c["a"], 3.0), Wire(c["b"], 3.0))
            chk[name].update(L_half_nH=[La * 1e9, Lb * 1e9], k_ab=Mab / math.sqrt(La * Lb))
    res["self_L"] = chk
    return res


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        r = selfcheck()
        print(json.dumps(r, indent=1))
        json.dump(r, open(__file__.replace("tools/kextract.py", "data/kextract_selfcheck.json"), "w"), indent=1)
