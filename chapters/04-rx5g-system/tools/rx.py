#!/usr/bin/env python3
"""rx.py - ch4 RX-5G netlist generator (IHP SG13G2): single source of truth `D` + one function per block.

Every block function returns the text of one subckt in SIM style (X-instances of the PDK subckts, gate resistors, pi inductor models)
or in LVS style (device lines with PDK model names and pcell parameters, no gate R / parasitic networks), selected by mode="sim"|"lvs".
Rails: VDD12 (LNA, lv), VDD33 (everything else, hv), gnd.  Topology = GF180 v4 (08-rx5g-v4/tools/iq_design/blocks.py) with IHP devices.

Conventions
  * MOS: sim = lumped gate resistance Rg = 7 ohm/sq * (W/ng) / (3 L ng m) (poly sheet R as ch3) in front of the gate, then X<name> sg13_*_*mos.
  * cmim: sim/LVS = cap_cmim w=l (1.5 fF/um2 + 40 aF/um); NO bottom-plate parasitic (as ch3; bottom plate is on Metal5->substrate ~ 1 %, EM/extraction in ch6).
    Large values are split into parallel instances (<= 75 um side).  rfcmim only for the LNA RF-series caps (as ch3).
  * Resistors: rsil (R < 350), rppd (350..1.5k), rhigh (> 1.5k); sheet R and end R measured in tools/calib.py (R = (Rs*l + R0)/w).
  * Inductors: tools/spiral.py (ch3) pi model + skin ladder; the VCO tank is inductor3 (center tap) -> ind3 below.
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "03-lna-design" / "tools"))
import spiral as sp  # noqa: E402  (ch3, read-only)

# ----------------------------------------------------------------------------------------------- design values
D = {
    "f_rf": 3.5e9, "f_lo": 3.6e9, "vdd12": 1.2, "vdd33": 3.3, "ibias": 100e-6,
    "rsh_poly": 7.0,
    # ------------------------------------------------ LNA (ch3 final; only Cd / Cout / Cm changed in ch4)
    "lna": dict(
        m1=dict(w=258.0, l=0.13, ng=86), m2=dict(w=132.0, l=0.13, ng=44), mr=dict(w=24.0, l=0.13, ng=8),
        lg=dict(w=10, s=2.1, d=226.39, nr=3), ls=dict(w=12, s=2.1, d=132.1, nr=1), ld=dict(w=10, s=2.1, d=217.33, nr=3),
        cin_wl=60.0, cex=3.6, cd=11.0, cout=14.89, cm=None, rd=300.0, rb=20e3, cbb=20.0, cg2=20.0,
        pad=dict(cox_fF=79.847, rsi=3042.8, csi_fF=17.314)),
    # ------------------------------------------------ bias
    "bias": dict(
        mr1=dict(w=8.0, l=1.0, ng=2), mc=dict(w=8.0, l=1.0, ng=2),                      # NMOS ibias diode / copy
        mp1=dict(w=10.0, l=1.0, ng=2),                                                    # PMOS diode (pg)
        mp2=dict(w=10.0, l=1.0, ng=2),                                                    # -> vbt
        mpl=dict(w=10.26, l=1.0, ng=2, m=4),                                               # -> LNA IREF (x4 = 0.40 mA)
        mr2=dict(w=36.0, l=1.0, ng=6),                                                     # vbt diode
        rdiv1=30e3, rdiv2=22.5e3, rdiv3=46.5e3, rvq1=23.3e3, rvq2=31.7e3, cdec=10.0),
    "biasq": dict(mc=dict(w=8.0, l=1.0, ng=2), mp1=dict(w=10.0, l=1.0, ng=2), mpq=dict(w=10.0, l=1.0, ng=2, m=2),
                  mq1=dict(w=24.0, l=0.5, ng=6), cdec=10.0),
    # ------------------------------------------------ mixer (each of I and Q)
    "mixer": dict(
        mrf=dict(w=60.0, l=0.45, ng=12), mtm=dict(w=540.0, l=1.0, ng=54), mlo=dict(w=20.0, l=0.45, ng=4),
        rdeg=80.0, rl=705.0, cl=0.2, rbm=10e3, rbl=10e3, crfn=4.0, clo=1.0),
    # ------------------------------------------------ VCO
    "vco": dict(
        mx=dict(w=60.0, l=0.45, ng=6), mp=dict(w=40.0, l=1.0, ng=4, m=10),             # PMOS top current source (40 x mp1 -> 4 mA)
        tank=dict(w=6, s=2.1, d=97.82, nr=4, k=0.85),                                      # inductor3
        var=dict(w=3.74, l=0.3, nx=10, inst=16), ct=0.0, ikick=1e-3),
    # ------------------------------------------------ buffers
    "lobuf": dict(mb=dict(w=40.0, l=0.45, ng=4), mtb=dict(w=240.0, l=0.5, ng=24), rd=50.0, rdum=50.0, cbi=0.3, cbo=2.0, rbb=10e3),
    "isobuf": dict(mb=dict(w=70.0, l=0.45, ng=7), mt=dict(w=510.0, l=0.5, ng=51), rd=700.0, cbi=0.3, rbb=10e3),
    "iqnet": dict(rphi=426.0, cphi=0.10, rphq=413.0, cphq=0.10),
    "iqbuf": dict(mqp=dict(w=40.0, l=0.45, ng=4), mtp=dict(w=360.0, l=0.5, ng=36), rdp=1000.0, rdpq=1000.0,
                  mq=dict(w=40.0, l=0.45, ng=4), mt=dict(w=720.0, l=0.5, ng=72), rd=700.0, cdc=1.0, rbb=10e3),
    "v": dict(vtune=1.0),
}


def params():
    return copy.deepcopy(D)


# ----------------------------------------------------------------------------------------------- primitives
def g(x):
    return f"{x:.6g}"


def cmim_side(c_fF):
    """square MIM side [um] for capacitance c_fF (1.5 fF/um2 + 0.04 fF/um perimeter, ch3 formula)"""
    return round(max((-0.16 + math.sqrt(0.0256 + 6.0 * c_fF)) / 3.0, 3.0), 2)


class Ck:
    """collects the lines of one subckt in sim or lvs mode"""

    def __init__(self, mode, name, ports, P):
        self.mode, self.lines, self.P = mode, [], P
        self.name = name
        self.lines.append(f".subckt {name} {' '.join(ports)}")
        self.extra = []      # sub-library text (inductor models)

    @property
    def lvs(self):
        return self.mode == "lvs"

    def add(self, s):
        self.lines.append(s)

    def fet(self, name, d, gate, s, b, spec, p=False, rg=True):
        w, l, ng, m = spec["w"], spec["l"], spec["ng"], spec.get("m", 1)
        model = "sg13_hv_pmos" if p else "sg13_hv_nmos"
        if self.lvs:
            self.add(f"M{name} {d} {gate} {s} {b} {model} w={g(w)}u l={g(l)}u ng={ng} m={m}")
            return
        gi = gate
        if rg:
            wf = w / ng
            r = self.P["rsh_poly"] * wf / (3 * l * ng * m)
            gi = f"{name}_gi"
            self.add(f"R{name}g {gate} {gi} {r:.5g}")
        self.add(f"X{name} {d} {gi} {s} {b} {model} w={g(w)}u l={g(l)}u ng={ng} m={m}")

    def cap(self, name, a, b, c_pF=None, c_fF=None, rf=False):
        c = c_fF if c_fF is not None else c_pF * 1e3
        side = cmim_side(c)
        n = 1
        if side > 75.0:
            n = math.ceil((side / 75.0) ** 2 - 1e-9)
            side = cmim_side(c / n)
        for i in range(n):
            nm = name if n == 1 else f"{name}_{i}"
            if rf:
                side = min(max(side, 7.0), 75.0)
                if self.lvs:
                    self.add(f"C{nm} {a} {b} gnd rfcmim w={g(side)}u l={g(side)}u wfeed=2u")
                else:
                    self.add(f"X{nm} {a} {b} gnd cap_rfcmim w={g(side)}u l={g(side)}u")
            elif self.lvs:
                self.add(f"C{nm} {a} {b} cmim w={g(side)}u l={g(side)}u m=1")
            else:
                self.add(f"X{nm} {a} {b} cap_cmim w={g(side)}u l={g(side)}u")

    def capw(self, name, a, b, side, rf=False):
        """cap given by its square side [um] (LNA values carried over from ch3)"""
        if rf:
            self.add(f"C{name} {a} {b} gnd rfcmim w={g(side)}u l={g(side)}u wfeed=2u" if self.lvs else
                     f"X{name} {a} {b} gnd cap_rfcmim w={g(side)}u l={g(side)}u")
        else:
            self.add(f"C{name} {a} {b} cmim w={g(side)}u l={g(side)}u m=1" if self.lvs else
                     f"X{name} {a} {b} cap_cmim w={g(side)}u l={g(side)}u")

    def res(self, name, a, b, R, extra="", hot=False):
        """poly resistor; hot=True (DC mA through it): w = 5 um, parallel branches (<= 3) until >= 3 squares each; PDK gives no explicit
        mA/um limit (current density 'limited by contacts', process spec 2.7/2.8), so a wide strip is used."""
        if R < 350:
            mdl, rs, r0, w = "rsil", 6.92, 9.0, 1.0
        elif R < 1500:
            mdl, rs, r0, w = "rppd", 258.5, 70.0, 1.0
        else:
            mdl, rs, r0, w = "rhigh", 1416.0, 161.0, 1.0
        npar = 1
        if hot:
            w = 5.0
            while npar < 3 and ((R * npar * w - r0) / rs) / w < 3.0:
                npar += 1
        Re = R * npar
        l = max((Re * w - r0) / rs, 0.5)
        if mdl == "rhigh":
            l = max(l, 0.96)
        nseg = max(1, math.ceil(l / 60.0))
        l = l / nseg
        for p in range(npar):
            pn = name if npar == 1 else f"{name}p{p}"
            nodes = [a] + [f"{pn}_k{i}" for i in range(1, nseg)] + [b]
            for i in range(nseg):
                nm = pn if nseg == 1 else f"{pn}_{i}"
                if self.lvs:
                    self.add(f"R{nm} {nodes[i]} {nodes[i + 1]} gnd {mdl} w={g(w)}u l={g(l)}u m=1 b=0")
                else:
                    self.add(f"X{nm} {nodes[i]} {nodes[i + 1]} gnd {mdl} w={g(w)}u l={g(l)}u{extra}")

    def ind(self, name, a, b, key, geo):
        s = sp.Spiral(f"ind_{key}", geo["w"], geo["s"], geo["d"], geo["nr"])
        if self.lvs:
            self.add(s.lvs_line(f"L{name}", a, b, "gnd"))
        else:
            self.add(f"X{name} {a} {b} gnd ind_{key}")
            self.extra.append(s.subckt())
        return s

    def end(self):
        self.lines.append(f".ends {self.name}")
        return "\n".join(self.extra + self.lines)


# ----------------------------------------------------------------------------------------------- inductor3 model
def ind3_spiral(geo):
    return sp.Spiral("ind3_tank", geo["w"], geo["s"], geo["d"], geo["nr"])


def ind3_subckt(geo):
    """3-terminal center-tapped inductor (LA LC LB) = two coupled halves (mutual k) around the tap.
    Whole-coil pcell estimator (Mohan) gives L(LA-LB); each half carries half the turns/length:
        R_dc,half = R_dc/2, skin ladder R/L halved, L0 chosen so that  L(LA-LB) = 2 (L0h + Lbr_h) + 2 k L0h = L_pcell
    (k = 0.85, interleaved halves of one coil - an approximation, EM in ch6).  Substrate: Cox total split LA/LB c/4 each, tap c/2;
    Rsi/Csi per node scaled by the share; Cs (turn-turn) across LA-LB."""
    s = ind3_spiral(geo)
    k = geo.get("k", 0.85)
    Rh = s.Rdc / 2
    Rb = [r / 2 for r in s.R_br]
    Lb = [l / 2 for l in s.L_br]
    L0h = (s.L / 2 - sum(Lb)) / (1 + k)
    t = [".subckt ind3_tank la lc lb sub",
         f"* inductor3 w={geo['w']}u s={geo['s']}u d={geo['d']}u nr_r={geo['nr']}: L(LA-LB)={s.L * 1e9:.3f}n k={k} Rdc={s.Rdc:.3f}"]
    # half a: la -> lc ; half b is written lc -> lb so both L0 follow the series current direction la -> lc -> lb (positive k adds)
    t += [f"R0a la a1 {Rh:.5g}", f"L0a a1 a2 {L0h:.5g}", f"R1a a2 a3 {Rb[0]:.5g}", f"L1a a2 a3 {Lb[0]:.5g}",
          f"R2a a3 lc {Rb[1]:.5g}", f"L2a a3 lc {Lb[1]:.5g}"]
    t += [f"R2b lc b3 {Rb[1]:.5g}", f"L2b lc b3 {Lb[1]:.5g}", f"R1b b3 b2 {Rb[0]:.5g}", f"L1b b3 b2 {Lb[0]:.5g}",
          f"L0b b2 b1 {L0h:.5g}", f"R0b b1 lb {Rh:.5g}"]
    t.append(f"Kab L0a L0b {k}")
    t.append(f"Cs la lb {s.cs_fF:.5g}f")
    for node, share in (("la", 0.25), ("lb", 0.25), ("lc", 0.5)):
        n = "x" + node
        t += [f"Cox{node} {node} {n} {s.c_sub_total_fF * share:.5g}f", f"Rsi{node} {n} sub {s.rsi / (share * 2):.5g}",
              f"Csi{node} {n} sub {s.csi_fF * share * 2:.5g}f"]
    t.append(".ends ind3_tank")
    return "\n".join(t), s


# ----------------------------------------------------------------------------------------------- blocks
def lna(P, mode="sim"):
    a = P["lna"]
    c = Ck(mode, "lna", ["rfin", "out", "vdd", "gnd", "iref"], P)
    lv = lambda sp_: dict(sp_, m=1)
    nm = "sg13_lv_nmos"

    def lvfet(name, d, gt, s, b, spec, rg=False):
        w, l, ng = spec["w"], spec["l"], spec["ng"]
        if c.lvs:
            c.add(f"M{name} {d} {gt} {s} {b} {nm} w={g(w)}u l={g(l)}u ng={ng} m=1")
            return
        gi = gt
        if rg:
            gi = f"{name}_gi"
            c.add(f"R{name}g {gt} {gi} {P['rsh_poly'] * (w / ng) / (3 * l * ng):.5g}")
        c.add(f"Xm{name} {d} {gi} {s} {b} {nm} w={g(w)}u l={g(l)}u ng={ng} m=1")

    c.add("* ---- pad + ESD (input load)")
    if c.lvs:
        c.add("Desd1 vdd rfin gnd diodevdd_2kv m=1")
        c.add("Desd2 vdd rfin gnd diodevss_2kv m=1")  # ch5: was "gnd rfin gnd" (terminal-order bug, LVS text only; sim text unchanged)
    else:
        pd = a["pad"]
        c.add(f"Cpox rfin pxs {pd['cox_fF']:.5g}f")
        c.add(f"Rpsi pxs gnd {pd['rsi']:.5g}")
        c.add(f"Cpsi pxs gnd {pd['csi_fF']:.5g}f")
        c.add("Xesd1 vdd rfin gnd diodevdd_2kv")
        c.add("Xesd2 vdd rfin gnd diodevss_2kv")
    # DC block: rfcmim 60x60
    if c.lvs:
        c.add(f"Ccin rfin g0 gnd rfcmim w={g(a['cin_wl'])}u l={g(a['cin_wl'])}u wfeed=2u")
    else:
        c.add(f"Xcin rfin g0 gnd cap_rfcmim w={g(a['cin_wl'])}u l={g(a['cin_wl'])}u")
    c.ind("lg", "g0", "g", "lg", a["lg"])
    c.add(f"Rb iref g {g(a['rb'])}" if c.lvs else f"Rb iref g {g(a['rb'])}")
    c.capw("cbb", "iref", "gnd", a["cbb"])
    lvfet("r", "iref", "iref", "gnd", "gnd", a["mr"])
    c.add("* ---- core")
    lvfet("1", "d1", "g", "s1", "gnd", a["m1"], rg=True)
    c.capw("cex", "g", "s1", a["cex"])
    c.ind("ls", "s1", "gnd", "ls", a["ls"])
    lvfet("2", "d2", "vdd", "d1", "gnd", a["m2"])
    c.capw("cg2", "vdd", "gnd", a["cg2"])
    c.ind("ld", "d2", "vdd", "ld", a["ld"])
    c.capw("cd", "d2", "vdd", a["cd"])
    if a.get("rd"):
        c.res("rd", "d2", "vdd", a["rd"])          # ch4: shunt R across Ld lowers the tank Rp (gain/IIP3 trade into the mixer)
    c.capw("cout", "d2", "out", a["cout"], rf=True)
    if a.get("cm"):
        c.capw("cm", "out", "gnd", a["cm"])
    if not c.lvs:   # sim-only external channel noise 4kT*gamma*gm (ch3), Rn set by alter after .op
        c.add("Vsn1 nn1 gnd 0\nRn1 nn1 gnd 1k\nF1 d1 s1 Vsn1 1\nVsn2 nn2 gnd 0\nRn2 nn2 gnd 1k\nF2 d2 d1 Vsn2 1")
    return c.end()


def bias(P, mode="sim"):
    a = P["bias"]
    c = Ck(mode, "bias", ["ibias", "iref", "vbt", "vbp", "vcmlo", "vcmrf", "vcmiq", "vdd", "gnd"], P)
    c.res("rdiv1", "vdd", "vcmlo", a["rdiv1"])
    c.res("rdiv2", "vcmlo", "vcmrf", a["rdiv2"])
    c.res("rdiv3", "vcmrf", "gnd", a["rdiv3"])
    c.res("rvq1", "vdd", "vcmiq", a["rvq1"])
    c.res("rvq2", "vcmiq", "gnd", a["rvq2"])
    for n, node in (("cml", "vcmlo"), ("cmr", "vcmrf"), ("cmq", "vcmiq")):
        c.cap(n, node, "gnd", c_pF=a["cdec"])
    c.fet("r1", "ibias", "ibias", "gnd", "gnd", a["mr1"], rg=False)
    c.fet("c", "vbp", "ibias", "gnd", "gnd", a["mc"], rg=False)
    c.fet("p1", "vbp", "vbp", "vdd", "vdd", a["mp1"], p=True, rg=False)
    c.fet("p2", "vbt", "vbp", "vdd", "vdd", a["mp2"], p=True, rg=False)
    c.fet("pl", "iref", "vbp", "vdd", "vdd", a["mpl"], p=True, rg=False)
    c.fet("r2", "vbt", "vbt", "gnd", "gnd", a["mr2"], rg=False)
    c.cap("cvbt", "vbt", "gnd", c_pF=a["cdec"])
    c.cap("cpg", "vbp", "vdd", c_pF=a["cdec"])
    return c.end()


def biasq(P, mode="sim"):
    a = P["biasq"]
    c = Ck(mode, "biasq", ["ibias", "vbq", "vdd", "gnd"], P)
    c.fet("c", "pg", "ibias", "gnd", "gnd", a["mc"], rg=False)
    c.fet("p1", "pg", "pg", "vdd", "vdd", a["mp1"], p=True, rg=False)
    c.fet("pq", "vbq", "pg", "vdd", "vdd", a["mpq"], p=True, rg=False)
    c.fet("q1", "vbq", "vbq", "gnd", "gnd", a["mq1"], rg=False)
    c.cap("cvq", "vbq", "gnd", c_pF=a["cdec"])
    return c.end()


def mixer(P, mode="sim"):
    a = P["mixer"]
    c = Ck(mode, "mixer", ["rf", "lop", "lon", "ifp", "ifn", "vdd", "vbt", "vcmrf", "vcmlo", "gnd"], P)
    c.res("rbp", "vcmrf", "rf", a["rbm"])
    c.res("rbn", "vcmrf", "rfn", a["rbm"])
    c.cap("crfn", "rfn", "gnd", c_pF=a["crfn"])
    c.fet("rf1", "n1", "rf", "tail", "gnd", a["mrf"])
    c.fet("rf2", "n2", "rfn", "tailb", "gnd", a["mrf"])
    c.fet("tma", "tail", "vbt", "gnd", "gnd", a["mtm"], rg=False)
    c.fet("tmb", "tailb", "vbt", "gnd", "gnd", a["mtm"], rg=False)
    c.res("rdeg", "tail", "tailb", a["rdeg"])
    c.res("rlp", "lopi", "vcmlo", a["rbl"])
    c.res("rln", "loni", "vcmlo", a["rbl"])
    c.cap("clop", "lop", "lopi", c_pF=a["clo"])
    c.cap("clon", "lon", "loni", c_pF=a["clo"])
    c.fet("lo1", "ifp", "lopi", "n1", "gnd", a["mlo"])
    c.fet("lo2", "ifn", "loni", "n1", "gnd", a["mlo"])
    c.fet("lo3", "ifn", "lopi", "n2", "gnd", a["mlo"])
    c.fet("lo4", "ifp", "loni", "n2", "gnd", a["mlo"])
    c.res("rlp1", "vdd", "ifp", a["rl"], hot=True)
    c.res("rln1", "vdd", "ifn", a["rl"], hot=True)
    c.cap("clp", "ifp", "gnd", c_pF=a["cl"])
    c.cap("cln", "ifn", "gnd", c_pF=a["cl"])
    return c.end()


def vco(P, mode="sim"):
    a = P["vco"]
    c = Ck(mode, "vco", ["tp", "tn", "vdd", "vtune", "vbp", "gnd"], P)
    c.fet("x1", "tp", "tn", "gnd", "gnd", a["mx"])
    c.fet("x2", "tn", "tp", "gnd", "gnd", a["mx"])
    c.fet("pt", "tc", "vbp", "vdd", "vdd", a["mp"], p=True, rg=False)
    if c.lvs:
        t = a["tank"]
        c.add(f"Ltank tp tc tn gnd inductor3 w={g(t['w'])}u s={g(t['s'])}u d={g(t['d'])}u nr_r={t['nr']} m=1")
    else:
        txt, _ = ind3_subckt(a["tank"])
        c.extra.append(txt)
        c.add("Xtank tp tc tn gnd ind3_tank")
    v = a["var"]
    for n, node in (("v1", "tp"), ("v2", "tn")):
        pass
    # two SVaricap instances: each has two gates; (tp,tn) across one instance = two varactors in series with the well on vtune.
    # Use two instances (tp-tn) in parallel-equivalent: one instance, nx = total multiplier
    for i in range(v.get("inst", 1)):
        if c.lvs:
            c.add(f"C{i + 1} tp vtune tn gnd sg13_hv_svaricap l={g(v['l'])}u w={g(v['w'])}u Nx={v['nx']}")
        else:
            c.add(f"Xvar{i + 1} tp vtune tn gnd sg13_hv_svaricap l={g(v['l'])}u w={g(v['w'])}u Nx={v['nx']}")
    if a["ct"] > 0:
        c.cap("ct", "tp", "tn", c_pF=a["ct"])
    return c.end()


def lobuf(P, mode="sim"):
    a = P["lobuf"]
    c = Ck(mode, "lobuf", ["tp", "tn", "out", "vdd", "vcm", "vbt", "gnd"], P)
    c.cap("cbip", "tp", "gp", c_pF=a["cbi"])
    c.cap("cbin", "tn", "gn", c_pF=a["cbi"])
    c.res("rbbp", "vcm", "gp", a["rbb"])
    c.res("rbbn", "vcm", "gn", a["rbb"])
    c.fet("bp", "dp", "gp", "bs", "gnd", a["mb"])
    c.fet("bn", "dn", "gn", "bs", "gnd", a["mb"])
    c.fet("tb", "bs", "vbt", "gnd", "gnd", a["mtb"], rg=False)
    c.res("rdp", "vdd", "dp", a["rd"], hot=True)
    c.res("rdn", "vdd", "dn", a["rdum"], hot=True)
    c.cap("cbo", "dp", "out", c_pF=a["cbo"])
    return c.end()


def isobuf(P, mode="sim"):
    a = P["isobuf"]
    c = Ck(mode, "isobuf", ["tp", "tn", "op", "on", "vdd", "vcm", "vbq", "gnd"], P)
    c.cap("cbip", "tp", "gp", c_pF=a["cbi"])
    c.cap("cbin", "tn", "gn", c_pF=a["cbi"])
    c.res("rbbp", "vcm", "gp", a["rbb"])
    c.res("rbbn", "vcm", "gn", a["rbb"])
    c.fet("bp", "op", "gp", "bs", "gnd", a["mb"])
    c.fet("bn", "on", "gn", "bs", "gnd", a["mb"])
    c.fet("tb", "bs", "vbq", "gnd", "gnd", a["mt"], rg=False)
    c.res("rdp", "vdd", "op", a["rd"], hot=True)
    c.res("rdn", "vdd", "on", a["rd"], hot=True)
    return c.end()


def iqnet(P, mode="sim"):
    a = P["iqnet"]
    c = Ck(mode, "iqnet", ["inp", "inn", "xip", "xin", "yqp", "yqn", "vcm", "gnd"], P)
    c.res("rip", "inp", "xip", a["rphi"])
    c.res("rin", "inn", "xin", a["rphi"])
    c.cap("cip", "xip", "gnd", c_pF=a["cphi"])
    c.cap("cin", "xin", "gnd", c_pF=a["cphi"])
    c.cap("cqp", "inp", "yqp", c_pF=a["cphq"])
    c.cap("cqn", "inn", "yqn", c_pF=a["cphq"])
    c.res("rqp", "yqp", "vcm", a["rphq"])
    c.res("rqn", "yqn", "vcm", a["rphq"])
    return c.end()


def _iqbuf(P, mode, name, rdp):
    a = P["iqbuf"]
    c = Ck(mode, name, ["xp", "xn", "op", "on", "vdd", "vcm", "vbq", "gnd"], P)
    c.cap("cdp", "xp", "gp", c_pF=a["cdc"])
    c.cap("cdn", "xn", "gn", c_pF=a["cdc"])
    c.res("rbbp", "vcm", "gp", a["rbb"])
    c.res("rbbn", "vcm", "gn", a["rbb"])
    c.fet("pp", "pn", "gp", "ps", "gnd", a["mqp"])
    c.fet("pn", "pp", "gn", "ps", "gnd", a["mqp"])
    c.fet("tp", "ps", "vbq", "gnd", "gnd", a["mtp"], rg=False)
    c.res("rpp", "vdd", "pp", rdp, hot=True)
    c.res("rpn", "vdd", "pn", rdp, hot=True)
    c.cap("cd2p", "pp", "mp", c_pF=a["cdc"])
    c.cap("cd2n", "pn", "mn", c_pF=a["cdc"])
    c.res("rb2p", "vcm", "mp", a["rbb"])
    c.res("rb2n", "vcm", "mn", a["rbb"])
    c.fet("bp", "op", "mp", "bs", "gnd", a["mq"])
    c.fet("bn", "on", "mn", "bs", "gnd", a["mq"])
    c.fet("tb", "bs", "vbq", "gnd", "gnd", a["mt"], rg=False)
    c.res("rdp", "vdd", "op", a["rd"], hot=True)
    c.res("rdn", "vdd", "on", a["rd"], hot=True)
    return c.end()


def iqbuf(P, mode="sim"):
    return _iqbuf(P, mode, "iqbuf", P["iqbuf"]["rdp"])


def q_iqbuf(P, mode="sim"):
    return _iqbuf(P, mode, "q_iqbuf", P["iqbuf"]["rdpq"])


BLOCKS = dict(lna=lna, bias=bias, biasq=biasq, mixer=mixer, vco=vco, lobuf=lobuf, isobuf=isobuf, iqnet=iqnet, iqbuf=iqbuf,
              q_iqbuf=q_iqbuf)


def lib(P, mode="sim", which=None):
    which = which or list(BLOCKS)
    return "\n\n".join(BLOCKS[k](P, mode) for k in which)


# ----------------------------------------------------------------------------------------------- top level
ESD_INC = ".include /root/IHP-Open-PDK/ihp-sg13g2/libs.tech/ngspice/models/sg13g2_esd.lib"
SUPPLY_BLOCKS = ["bias", "biasq", "vco", "lobuf", "iso", "ib", "qb", "mi", "mq"]


def top(P, vtune=None, rf=None, kick=True, ifload=True):
    """Full-chain top netlist body (no .control).  rf = list of (freq, dBm available) tones from a 50-ohm source, or None.
    Every VDD33 consumer hangs on its own 0 V sense source Vs_<blk> (current monitor); LNA on Vdd12."""
    vt = P["v"]["vtune"] if vtune is None else vtune
    L = [ESD_INC, lib(P, "sim")]
    L += [f"Vdd12 vdd12 0 {P['vdd12']}", f"Vdd33 vdd33 0 {P['vdd33']}", f"Ib vdd33 ibias {g(P['ibias'])}", f"Vtune vtune 0 {g(vt)}"]
    L += [f"Vs_{b} vdd33 v_{b} 0" for b in SUPPLY_BLOCKS]
    L += ["Xbias ibias iref vbt vbp vcmlo vcmrf vcmiq v_bias 0 bias", "Xbq ibias vbq v_biasq 0 biasq",
          "Xlna rfin lnaout vdd12 0 iref lna"]
    tones = rf or []
    for i, (f, pdbm) in enumerate(tones):
        v = math.sqrt(2 * 50 * 1e-3 * 10 ** (pdbm / 10))        # peak at matched input
        L.append(f"Vrf{i} s{i} s{i + 1} dc 0 sin(0 {2 * v:.6e} {f})")
    L += [f"Vrfg s{len(tones)} 0 0", "Rs s0 rfin 50"]
    L += ["Xvco tp tn v_vco vtune vbp 0 vco",
          "Xbuf tp tn lobo v_lobuf vcmiq vbq 0 lobuf", "Rlo lobo 0 50",
          "Xiso tp tn iso_p iso_n v_iso vcmiq vbq 0 isobuf",
          "Xph iso_p iso_n i_xp i_xn q_yp q_yn vcmiq 0 iqnet",
          "Xib i_xp i_xn i_op i_on v_ib vcmiq vbq 0 iqbuf",
          "Xqb q_yp q_yn q_op q_on v_qb vcmiq vbq 0 q_iqbuf",
          "Xmi lnaout i_op i_on ifpi ifni v_mi vbt vcmrf vcmlo 0 mixer",
          "Xmq lnaout q_op q_on ifpq ifnq v_mq vbt vcmrf vcmlo 0 mixer"]
    if ifload:
        for n in ("ifpi", "ifni", "ifpq", "ifnq"):
            L += [f"Rld_{n} {n} 0 10k", f"Cld_{n} {n} 0 1p"]
    if kick:
        L.append("Ikick 0 tp pulse(0 1m 0.1n 20p 20p 0.2n 1)")
    return "\n".join(L)


if __name__ == "__main__":
    out = HERE.parent / "netlist"
    out.mkdir(exist_ok=True)
    P = params()
    (out / "rx_top_sim.cir").write_text("* ch4 full chain (sim); generated by rx.py\n" + top(P, rf=[(3.5e9, -40)]) + "\n")
    for k, f in BLOCKS.items():
        (out / f"{k}_lvs.cir").write_text(f"* ch4 {k} LVS-style netlist (rx.py)\n" + f(P, "lvs") + "\n")
    print("wrote", sorted(p.name for p in out.glob("*.cir")))
