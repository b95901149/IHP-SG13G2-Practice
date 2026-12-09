#!/usr/bin/env python3
"""spiral.py - octagonal inductor2 model: pcell L/R_dc + substrate C/R + skin effect, two netlists per inductor.

L and R_dc are the PDK pcell's own estimator expressions (callbacks/inductor_cb.tcl proc inductor_L, which fills the
lEstim/rEstim fields of inductors_code.py:72-73):
    ro = (nr(w+s)-s) / (d + nr(w+s) - s)                       fill ratio
    L  = mu0 * 0.5*1.07 * nr^2 * (d + nr(w+s) - s) * (ln(2.29/ro) + 0.19 ro^2)   (Mohan et al., JSSC 34(10) 1999)
    R  = (nr*(d + w + (nr-1)(s+w))*3.314 + 60u) / w * 0.01     (0.01 ohm/sq)
    (all lengths in metres, mu0 = 4*pi*1e-7 written as 3.1416*4e-7 exactly like the pcell)
pcell_check.tcl evaluates the very same Tcl expressions with tclsh; `python3 spiral.py --verify` compares.

Added here (not in the pcell):
  * substrate/oxide: C_ox to substrate of the TM2 trace (Sakurai-Tamaru line-over-plane, h = TM2 bottom height derived
    from the PDK stack, see input_load.py), split half per port; each port: C_ox in series with (R_si || C_si), where
    R_si = rho/(4a), C_si = 4 eps_si a, a = radius of the disc with the area of HALF the coil footprint, rho = 50 ohm cm.
  * turn-to-turn / underpass capacitance C_s across the ports (limits SRF).
  * skin effect: R(f) = R_dc * (t/delta)/(1-exp(-t/delta)), delta = sqrt(rho_m/(pi f mu0)), rho_m = 11 mohm*3 um
    (SNAKETM2 and TTM2 of the process spec), t = 3 um.  Realised by R0 + 2 parallel (R_i || L_i) blocks, corner
    frequencies 1.5 and 8 GHz, R_i from least squares over 0.1-20 GHz, L_dc = L0 + L1 + L2 = pcell L (unchanged).
"""
from __future__ import annotations

import math
import sys

import numpy as np

MU0 = 3.1416 * 4e-7                 # as written in the pcell
E0 = 8.854e-12
EOX_FF_UM = 3.9 * 8.854e-18 * 1e15  # fF/um
RHO_SI = 0.5                        # ohm m (50 ohm cm, RSBLK)
H_TM2 = 0.933 + 0.42 + 0.54 + 0.49 + 0.54 + 0.49 + 0.54 + 0.49 + 0.54 + 0.49 + 0.85 + 2.0 + 2.65  # um, input_load.py
H_TM2TM1 = 2.65                     # um (from CATOPMET2 = 13 aF/um2)
T_TM2 = 3.0                         # um
RHO_M = 11e-3 * 3e-6                # ohm m


def grid(x, g=0.01):
    return round(round(x / g) * g, 6)


def min_d(w, s, nr):                # utility_functions.inductor_minD (grid 0.01)
    s2 = math.sqrt(2)
    if nr == 1:
        return grid((s + w + w) * (1 + s2) / 2 + 0.02) * 2
    if nr == 2:
        return grid((grid(w / s2 + s / 2) + grid(s * 0.4143) + 0.02 + w) * 2 * (1 + s2) + 0.01)
    return grid(((grid(w / s2 + s / 2) + grid(s * 0.4143)) * 2 + 2 * s + 4 * w) * (1 + s2))


def pcell_LR(w, s, d, nr):
    """w,s,d in um -> (L [H], R_dc [ohm]) exactly the pcell estimator."""
    w, s, d = w * 1e-6, s * 1e-6, d * 1e-6
    ro = (nr * (w + s) - s) / (d + nr * (w + s) - s)
    L = MU0 * 0.5 * 1.07 * nr * nr * (d + nr * (w + s) - s) * (math.log(2.29 / ro) + 0.19 * ro * ro)
    R = (nr * (d + w + (nr - 1) * (s + w)) * 3.314 + 60e-6) / w * 0.01
    return L, R


def d_for_L(L_target, w, s, nr, snap=True):
    lo, hi = min_d(w, s, nr), 600.0
    if pcell_LR(w, s, lo, nr)[0] > L_target:
        return lo
    for _ in range(60):
        mid = (lo + hi) / 2
        if pcell_LR(w, s, mid, nr)[0] < L_target:
            lo = mid
        else:
            hi = mid
    d = (lo + hi) / 2
    return grid(d) if snap else d


def skin_k(f, t=T_TM2 * 1e-6):
    delta = np.sqrt(RHO_M / (np.pi * np.asarray(f, float) * MU0))
    x = t / delta
    return x / (1 - np.exp(-x))


class Spiral:
    def __init__(self, name, w, s, d, nr):
        self.name, self.w, self.s, self.d, self.nr = name, w, s, d, nr
        self.L, self.Rdc = pcell_LR(w, s, d, nr)
        self.length_um = nr * (d + w + (nr - 1) * (s + w)) * 3.314 + 60
        self.d_out = d + 2 * (nr * (w + s) - s)
        self.footprint_um2 = 2 / (1 + math.sqrt(2)) * self.d_out ** 2
        t, h = T_TM2, H_TM2
        c_len = EOX_FF_UM * (1.15 * w / h + 2.80 * (t / h) ** 0.222)         # fF/um
        self.c_sub_total_fF = c_len * self.length_um
        a = math.sqrt(self.footprint_um2 / 2 / math.pi)                       # um, per port
        self.rsi = RHO_SI / (4 * a * 1e-6)
        self.csi_fF = 4 * 11.9 * 8.854e-12 * a * 1e-6 * 1e15
        self.cs_fF = EOX_FF_UM * w * w * nr / H_TM2TM1                        # underpass crossings
        if nr > 1:
            self.cs_fF += (nr - 1) / nr * EOX_FF_UM * (t / s) * self.length_um / 3
        # skin-effect ladder
        fs = np.logspace(8, math.log10(2e10), 40)
        taus = [1 / (2 * math.pi * 1.5e9), 1 / (2 * math.pi * 8e9)]
        A = np.array([[(2 * math.pi * f * tau) ** 2 / (1 + (2 * math.pi * f * tau) ** 2) for tau in taus] for f in fs])
        sol, *_ = np.linalg.lstsq(A, self.Rdc * (skin_k(fs) - 1), rcond=None)
        self.R_br = [max(float(v), 1e-4) for v in sol]
        self.L_br = [r * tau for r, tau in zip(self.R_br, taus)]
        self.L0 = self.L - sum(self.L_br)
        assert self.L0 > 0, "ladder L0 negative"

    # -- complex impedance/admittance of the model -------------------------------------------------
    def z_series(self, f):
        w = 2j * np.pi * np.asarray(f, float)
        z = self.Rdc + w * self.L0
        for r, l in zip(self.R_br, self.L_br):
            z = z + (r * w * l) / (r + w * l)
        return z

    def y_sub(self, f):
        w = 2j * np.pi * np.asarray(f, float)
        zsi = 1 / (1 / self.rsi + w * self.csi_fF * 1e-15)
        return 1 / (1 / (w * self.c_sub_total_fF / 2 * 1e-15) + zsi)

    def y11(self, f):      # port 2 grounded
        w = 2j * np.pi * np.asarray(f, float)
        return self.y_sub(f) + w * self.cs_fF * 1e-15 + 1 / self.z_series(f)

    def q(self, f):
        y = self.y11(f)
        return -y.imag / y.real

    def l_eff(self, f):    # series L seen with port 2 grounded
        y = self.y11(f)
        return (1 / y).imag / (2 * np.pi * np.asarray(f, float))

    def r_eff(self, f):
        return (1 / self.y11(f)).real

    def srf(self):
        f = np.logspace(8.5, 11.5, 3000)
        q = self.q(f)
        i = np.where(q < 0)[0]
        return float(f[i[0]]) if len(i) else float("inf")

    # -- netlists --------------------------------------------------------------------------------
    def subckt(self, noisy=True):
        nz = "" if noisy else " noisy=0"
        n, L = self.name, []
        L.append(f".subckt {n} p1 p2 sub")
        L.append(f"* pcell: w={self.w}u s={self.s}u d={self.d}u nr_r={self.nr}  L={self.L*1e9:.3f}n Rdc={self.Rdc:.3f}")
        L.append(f"R0 p1 a1 {self.Rdc:.5g}{nz}")
        L.append(f"L0 a1 a2 {self.L0:.5g}")
        L.append(f"R1 a2 a3 {self.R_br[0]:.5g}{nz}")
        L.append(f"L1 a2 a3 {self.L_br[0]:.5g}")
        L.append(f"R2 a3 p2 {self.R_br[1]:.5g}{nz}")
        L.append(f"L2 a3 p2 {self.L_br[1]:.5g}")
        L.append(f"Cs p1 p2 {self.cs_fF:.5g}f")
        for k in (1, 2):
            L.append(f"Cox{k} p{k} sx{k} {self.c_sub_total_fF / 2:.5g}f")
            L.append(f"Rsi{k} sx{k} sub {self.rsi:.5g}{nz}")
            L.append(f"Csi{k} sx{k} sub {self.csi_fF:.5g}f")
        L.append(f".ends {n}")
        return "\n".join(L)

    def lvs_line(self, inst, a, b, sub="VSS"):
        return f"{inst} {a} {b} {sub} inductor w={self.w:g}u s={self.s:g}u d={self.d:g}u nr_r={self.nr}"

    def summary(self, f0=3.5e9):
        return {"name": self.name, "w_um": self.w, "s_um": self.s, "d_um": self.d, "nr_r": self.nr,
                "L_dc_nH": self.L * 1e9, "R_dc_ohm": self.Rdc, "L_3p5GHz_nH": float(self.l_eff(f0)) * 1e9,
                "R_3p5GHz_ohm": float(self.r_eff(f0)), "Q_3p5GHz": float(self.q(f0)), "srf_GHz": self.srf() / 1e9,
                "c_sub_total_fF": self.c_sub_total_fF, "cs_fF": self.cs_fF, "rsi_ohm": self.rsi,
                "csi_fF": self.csi_fF, "length_um": self.length_um, "outer_diameter_um": self.d_out,
                "skin_ratio_3p5GHz": float(skin_k(f0)), "ladder_R_ohm": self.R_br, "ladder_L_nH": [x * 1e9 for x in self.L_br]}


def best(name, L_nH, nrs=(1, 2, 3, 4), ws=(4, 6, 8, 10, 12, 15, 20), s=2.1, f0=3.5e9, d_max=300):
    """Geometry of maximum Q(3.5 GHz) for a target L (d snapped to the 0.01 um grid, outer diameter <= d_max)."""
    cand = None
    for nr in nrs:
        for w in ws:
            d = d_for_L(L_nH * 1e-9, w, s, nr)
            sp = Spiral(name, w, s, d, nr)
            if sp.d_out > d_max or abs(sp.L / (L_nH * 1e-9) - 1) > 0.03:
                continue
            q = float(sp.q(f0))
            if cand is None or q > cand[0]:
                cand = (q, sp)
    return cand[1]


def verify():
    import subprocess
    geos = [(2, 2.1, 15.48, 1), (6, 2.1, 40, 2), (10, 3, 60, 3), (8, 2.1, 80, 2), (12, 2.1, 120, 1)]
    args = " ".join(f"{w*1e-6:.10g} {s*1e-6:.10g} {d*1e-6:.10g} {n}" for w, s, d, n in geos)
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    out = subprocess.run(["tclsh", os.path.join(here, "pcell_check.tcl")] + args.split(), capture_output=True, text=True).stdout.split("\n")
    res = []
    for g, line in zip(geos, out):
        lt, rt = map(float, line.split())
        lp, rp = pcell_LR(*g)
        res.append({"w_s_d_nr": g, "L_py_nH": lp * 1e9, "L_tcl_nH": lt * 1e9, "R_py": rp, "R_tcl": rt,
                    "rel_err": max(abs(lp / lt - 1), abs(rp / rt - 1))})
    return res


if __name__ == "__main__":
    if "--verify" in sys.argv:
        for r in verify():
            print(r)
