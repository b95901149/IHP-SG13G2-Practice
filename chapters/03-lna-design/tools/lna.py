#!/usr/bin/env python3
"""lna.py - ch3 LNA netlist generator (inductively degenerated cascode on sg13_lv_nmos, 1.2 V) + analyses.

Run inside WSL (python3, ngspice).  Everything here returns plain numbers; run_all.sh drives it.

Netlist (see build()):  pad(Cpad network) + ESD + RF DC block (rfcmim) -> Lg -> M1 gate (Rg), bias by a mirror replica through Rb;
M1 source -> Ls -> gnd; M2 cascode (gate = VDD, cmim bypass); load Ld || Cd to VDD; output Cout (rfcmim) + Cm to the 50 ohm port.
NOISE MODEL (sim only): PSP via OSDI 0.3 has no noise -> external channel noise 4kT*gamma*gm per transistor (Rn + CCCS) and a
real gate resistor Rg = Rsh*Wf/(3*L*ng) (Rsh = 7 ohm/sq, rsil/GatPoly, resistors_mod.lib rshspec).  gm comes from the .op in the same deck
(alter after op).  Induced gate noise neglected.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

import lab
import sim
import spiral as sp

GAMMA = 1.0
L_CH = 0.13
WF = 3.0           # finger width um
K_MIR = 10.0       # replica ratio
M2_RATIO = 0.5     # W2 = 0.5 W1 (same finger width)
RB = 20e3
CIN_WL = 60.0      # DC-block rfcmim 60x60 um
INDS = {"lg": dict(nr=3, w=10.0, s=2.1), "ls": dict(nr=1, w=12.0, s=2.1), "ld": dict(nr=3, w=10.0, s=2.1)}
PAD = {"cox_fF": None, "rsi": None, "csi_fF": None}


def pad_params():
    import input_load
    p = input_load.pad_c()
    return p["c_ox_fF"], p["rsi_ohm"], p["csi_fF"]


PAD["cox_fF"], PAD["rsi"], PAD["csi_fF"] = pad_params()


def cmim_wl(c_fF, wmin=3.0):
    """square MIM for capacitance c (cj 1.5 fF/um2 + cjsw 0.04 fF/um perimeter, model cmim_core CJ=1.5f? CJSW=40a)."""
    w = (-0.16 + math.sqrt(0.0256 + 6.0 * c_fF)) / 3.0
    return round(max(w, wmin), 2)


def rfcmim_wl(c_fF):
    return round(min(max(cmim_wl(c_fF), 7.0), 75.0), 2)


def spirals(p):
    out = {}
    for k, g in INDS.items():
        L = p[k + "_nH"] * 1e-9
        d = sp.d_for_L(L, g["w"], g["s"], g["nr"], snap=p.get("snap", False))
        out[k] = sp.Spiral("ind_" + k, g["w"], g["s"], d, g["nr"])
    return out


def build(p, gam=GAMMA, lvs=False, quiet=()):
    """returns (subckt text, dict of device info).  lvs=True: reference netlist (no noise model, no pad network, inductor lines)."""
    ind = spirals(p)
    ng = int(round(p["ng"] / 2) * 2)
    W1 = ng * WF
    ng2 = max(2, int(round(ng * M2_RATIO / 2) * 2))
    W2 = ng2 * WF
    rg = 7.0 * WF / (3.0 * L_CH * ng)
    cex = cmim_wl(max(p["cex_fF"], 20.0))
    cd, cm = cmim_wl(max(p["cd_fF"], 20)), cmim_wl(max(p["cm_fF"], 20))
    co = rfcmim_wl(p["cout_fF"])
    ng_ref = max(2, int(round(ng / K_MIR / 2) * 2))
    k_eff = ng / ng_ref
    L = []
    if not lvs:
        for k_, s_ in ind.items():
            L.append(s_.subckt(noisy=k_ not in quiet))
    L.append("* ports: rfin out vdd gnd iref(bias reference current input, diode-connected replica)")
    L.append(".subckt lna rfin out vdd gnd iref")
    L.append("* ---- pad + ESD (input load)")
    if not lvs:
        L.append(f"Cpox rfin pxs {PAD['cox_fF']:.5g}f")
        L.append(f"Rpsi pxs gnd {PAD['rsi']:.5g}")
        L.append(f"Cpsi pxs gnd {PAD['csi_fF']:.5g}f")
    if lvs:
        L.append("D1 rfin vdd diodevdd_2kv m=1")   # LVS style (as in ch2 zoo): device model names
        L.append("D2 gnd rfin diodevss_2kv m=1")
    else:
        L.append("Xesd1 vdd rfin gnd diodevdd_2kv")
        L.append("Xesd2 vdd rfin gnd diodevss_2kv")
    L.append("* ---- input: DC block, Lg, bias")
    if lvs:
        L.append(f"C1 rfin g0 gnd rfcmim w={CIN_WL:g}u l={CIN_WL:g}u wfeed=2u")
        L.append(ind["lg"].lvs_line("L1", "g0", "g", "gnd"))
    else:
        L.append(f"Xcin rfin g0 gnd cap_rfcmim w={CIN_WL:g}u l={CIN_WL:g}u")
        L.append("Xlg g0 g gnd ind_lg")
    L.append(f"Rb iref g {RB:g}" + (" noisy=0" if "rb" in quiet else ""))
    if lvs:
        L.append("C2 iref gnd cmim w=20u l=20u m=1")
    else:
        L.append("Xcbb iref gnd cap_cmim w=20u l=20u")
    mname = "sg13_lv_nmos"
    L.append(f"Xmr iref iref gnd gnd {mname} w={ng_ref * WF:g}u l={L_CH}u ng={ng_ref} m=1")
    L.append("* ---- core")
    L.append(f"Rg g gi {rg:.5g}" + (" noisy=0" if "rg" in quiet else ""))
    gate = "g" if lvs else "gi"
    L.append(f"Xm1 d1 {gate} s1 gnd {mname} w={W1:g}u l={L_CH}u ng={ng} m=1")
    if lvs:
        L.append(f"C3 g s1 cmim w={cex:g}u l={cex:g}u m=1")
        L.append(ind["ls"].lvs_line("L2", "s1", "gnd", "gnd"))
    else:
        L.append(f"Xcex g s1 cap_cmim w={cex:g}u l={cex:g}u")
        L.append("Xls s1 gnd gnd ind_ls")
    L.append(f"Xm2 d2 vdd d1 gnd {mname} w={W2:g}u l={L_CH}u ng={ng2} m=1")
    if lvs:
        L.append("C4 vdd gnd cmim w=20u l=20u m=1")
        L.append(ind["ld"].lvs_line("L3", "d2", "vdd", "gnd"))
        L.append(f"C5 d2 vdd cmim w={cd:g}u l={cd:g}u m=1")
        L.append(f"C6 d2 o1 gnd rfcmim w={co:g}u l={co:g}u wfeed=2u")
        L.append(f"C7 o1 gnd cmim w={cm:g}u l={cm:g}u m=1")
        L.append("R2 o1 out gnd rsil w=0.5u l=0.5u m=1" if False else "* out == o1")
    else:
        L.append("Xcg2 vdd gnd cap_cmim w=20u l=20u")
        L.append("Xld d2 vdd gnd ind_ld")
        L.append(f"Xcd d2 vdd cap_cmim w={cd:g}u l={cd:g}u")
        L.append(f"Xcout d2 out gnd cap_rfcmim w={co:g}u l={co:g}u")
        L.append(f"Xcm out gnd cap_cmim w={cm:g}u l={cm:g}u")
        L.append("* ---- sim-only noise model: i_n^2 = 4kT*gam*gm  (Rn = 1/(gam*gm), set after .op by alter)")
        for n_, a_, b_ in (("1", "d1", "s1"), ("2", "d2", "d1")):
            L.append(f"Vsn{n_} nn{n_} gnd 0")
            L.append(f"Rn{n_} nn{n_} gnd 1k" + (" noisy=0" if f"m{n_}" in quiet else ""))
            L.append(f"F{n_} {a_} {b_} Vsn{n_} 1")
    L.append(".ends lna")
    if lvs:
        L = [x for x in L if not x.startswith("* out ==")]
        L = [x.replace("rfcmim w", "rfcmim w") for x in L]
    info = {"ng": ng, "W1_um": W1, "ng2": ng2, "W2_um": W2, "rg_ohm": rg, "cex_wl_um": cex, "cd_wl_um": cd,
            "cm_wl_um": cm, "cout_wl_um": co, "ng_ref": ng_ref, "k_eff": k_eff, "inductors": {k: v.summary() for k, v in ind.items()}}
    return "\n".join(L), info


def op_gm_block(gam):
    """control lines: op, read gm of M1/M2, set the noise resistors."""
    return f"""op
let id_ma = -i(vdd)*1e3
let gm1 = @n.xlna.xm1.nsg13_lv_nmos[gm]
let gm2 = @n.xlna.xm2.nsg13_lv_nmos[gm]
let cgg1_ff = @n.xlna.xm1.nsg13_lv_nmos[cgg]*1e15
let rn1v = 1/({gam}*gm1)
let rn2v = 1/({gam}*gm2)
alter r.xlna.rn1 = $&rn1v
alter r.xlna.rn2 = $&rn2v
print id_ma gm1 gm2 cgg1_ff
"""


def tb(p, analysis="spec", gam=GAMMA, quiet=()):
    core, info = build(p, gam, quiet=quiet)
    iref = p["id_mA"] * 1e-3 / info["k_eff"]
    head = f"* ch3 LNA testbench ({analysis})\n.include {lab.ESD_LIB}\n{core}\n"
    head += f"Vdd vdd 0 1.2\nIref 0 iref dc {iref:.6g}\n"
    if analysis in ("spec", "sparam"):
        head += "Xlna rfin out vdd 0 iref lna\nVp1 rfin 0 dc 0 ac 1 portnum 1 z0 50\nVp2 out 0 dc 0 portnum 2 z0 50\n"
    else:
        head += "Xlna rfin out vdd 0 iref lna\nRsrc rs rfin 50\nRl out 0 50\n"
        if analysis == "noise":
            head += "Vs rs 0 dc 0 ac 1\n"
    return head, info


SPEC_CTL = """.control
{opblk}
sp lin 51 3.3G 3.8G 1
let s11w = vecmax(db(s_1_1))
let s21c = db(s_2_1)[20]
let s21min = vecmin(db(s_2_1))
let s11c = db(s_1_1)[20]
let nf35 = real(nf[20])
let nfmax = vecmax(real(nf))
print s11w s11c s21c s21min nf35 nfmax
sp dec 25 0.1G 20G 0
let s11 = s_1_1
let s12 = s_1_2
let s21 = s_2_1
let s22 = s_2_2
let delta = s11*s22 - s12*s21
let mu = real((1 - abs(s11)*abs(s11)) / (abs(s22 - delta*conj(s11)) + abs(s12*s21)))
let mumin = vecmin(mu)
let s21wide_max = vecmax(db(s21))
print mumin s21wide_max
.endc
"""


def spec_body(p, gam=GAMMA):
    head, info = tb(p, "spec", gam)
    return head + SPEC_CTL.format(opblk=op_gm_block(gam)), info


def eval_spec(p, corner="mos_tt@27", gam=GAMMA):
    body, info = spec_body(p, gam)
    r = sim.run_one((body, sim.parse_corner(corner), True))
    return r, info


def cost(m, p):
    """penalty cost for the optimiser (tt27 numbers)."""
    if not m.get("s11w") and m.get("s11w") != 0:
        return 1e3
    c = 0.0
    c += max(0, m["s11w"] + 13.5) ** 2 * 1.0            # want S11 <= -13.5 dB over band (margin for corners)
    c += max(0, 17.5 - m["s21c"]) ** 2 * 1.0
    c += max(0, m["nf35"] - 2.0) ** 2 * 4.0
    c += max(0, m["id_ma"] - 5.8) ** 2 * 4.0
    c += max(0, 1.1 - m["mumin"]) ** 2 * 20.0
    c += 0.05 * m["nf35"] + 0.02 * max(m["id_ma"], 0)
    return c


KEYS = ["ng", "id_mA", "lg_nH", "ls_nH", "ld_nH", "cd_fF", "cout_fF", "cm_fF", "cex_fF"]
LO = [40, 2.5, 1.0, 0.05, 0.8, 30, 80, 30, 0]
HI = [300, 6.0, 5.0, 0.6, 5.0, 1500, 2500, 1500, 800]


def to_p(x):
    d = dict(zip(KEYS, [float(v) for v in x]))
    d["ng"] = int(round(d["ng"] / 2) * 2)
    return d


def main_opt(x0, iters=120):
    hist = []

    def f(x):
        p = to_p(x)
        try:
            r, _ = eval_spec(p)
            if not r["ok"] or "id_ma" not in r["meas"]:
                return 1e3
            c = cost(r["meas"], p)
        except Exception:
            c = 1e3
        hist.append(c)
        return c

    def log(it, fv, x):
        print(f"it {it} cost {fv:.3f} x {np.round(x, 3).tolist()}", flush=True)

    x, fx, path = lab.nelder_mead(f, x0, LO, HI, step=0.12, iters=iters, log=log)
    return to_p(x), fx, path, len(hist)


def build_lvs(p):
    """LVS reference netlist in the format of ch2 lvs_netlist.py (M/C/R/D/L lines, bondpad dropped, inductors as `inductor`)."""
    ind = spirals(dict(p, snap=True))
    ng = int(round(p["ng"] / 2) * 2)
    ng2 = max(2, int(round(ng * M2_RATIO / 2) * 2))
    cex, cd, cm = (cmim_wl(max(p[k], 20.0)) for k in ("cex_fF", "cd_fF", "cm_fF"))
    co = rfcmim_wl(p["cout_fF"])
    ng_ref = max(2, int(round(ng / K_MIR / 2) * 2))
    S = "VSS"
    L = ["* LNA reference netlist for KLayout LVS (generated by chapters/03-lna-design/tools/lna.py)",
         "* bondpad (no LVS device) and the sim-only noise sources / explicit Rg are not part of it",
         f".subckt lna_core RFIN OUT VDD {S} IREF",
         f"D1 VDD RFIN {S} diodevdd_2kv m=1",
         f"D2 VDD RFIN {S} diodevss_2kv m=1",
         f"C1 RFIN G0 {S} rfcmim w={CIN_WL:g}u l={CIN_WL:g}u wfeed=2u",
         ind["lg"].lvs_line("L1", "G0", "G", S),
         f"R1 IREF G {S} rhigh w=1u l=14u m=1 b=0   * ~{RB/1e3:g}k bias resistor (sim uses ideal {RB:g})",
         f"C2 IREF {S} cmim w=20u l=20u m=1",
         f"MR IREF IREF {S} {S} sg13_lv_nmos w={ng_ref*WF:g}u l={L_CH}u ng={ng_ref} m=1",
         f"M1 D1 G S1 {S} sg13_lv_nmos w={ng*WF:g}u l={L_CH}u ng={ng} m=1",
         f"C3 G S1 cmim w={cex:g}u l={cex:g}u m=1",
         ind["ls"].lvs_line("L2", "S1", S, S),
         f"M2 D2 VDD D1 {S} sg13_lv_nmos w={ng2*WF:g}u l={L_CH}u ng={ng2} m=1",
         f"C4 VDD {S} cmim w=20u l=20u m=1",
         ind["ld"].lvs_line("L3", "D2", "VDD", S),
         f"C5 D2 VDD cmim w={cd:g}u l={cd:g}u m=1",
         f"C6 D2 OUT {S} rfcmim w={co:g}u l={co:g}u wfeed=2u",
         f"C7 OUT {S} cmim w={cm:g}u l={cm:g}u m=1",
         ".ends lna_core"]
    return "\n".join(L) + "\n"
