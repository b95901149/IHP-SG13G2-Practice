#!/usr/bin/env python3
"""input_load.py - fixed RF input load of the LNA: pad + ESD (diodevdd_2kv / diodevss_2kv), written to
ch3_results.json["input_load"].  Run in WSL:  python3 input_load.py

Pad capacitance is calculated by hand (the PDK 'bondpad' ngspice model is an empty placeholder, C = 0).
Numbers from the PDK (cited per key in "sources"):
  pcell bondpad: octagon, diameter 80 um, TopMetal2 down to Metal3 (sg13g2_tech.json: bondpad_diameter/topMetal/bottomMetal)
  SG13G2 process spec Rev 1.2 sec 2.16/2.17: TMET1 .42, TMET2..5 .49, TTM1 2.0, TTM2 3.0 um; TILD1..4 .54, TILDTM1 .85 um;
  CAMET1SUB 37 aF/um2 (-> height of Metal1 over substrate), CATOPMET2 13 aF/um2 (-> TM1-TM2 oxide height);
  RSBLK (substrate resistivity) 50 ohm cm.
"""
import math

import lab

E0 = 8.854e-18  # F/um
ER_OX, ER_SI = 3.9, 11.9
EOX = ER_OX * E0 * 1e15  # fF/um  (eps_ox)


def pad_c(d_um=80.0, f=3.5e9):
    a = d_um / (1 + math.sqrt(2))                   # octagon side for width-across-flats d
    A = 2 * (1 + math.sqrt(2)) * a * a              # um2
    P = 8 * a                                       # um
    h_m1 = EOX / 0.037                              # um: Metal1 bottom over substrate from CAMET1SUB = 37 aF/um2
    h_m3 = h_m1 + 0.42 + 0.54 + 0.49 + 0.54         # Metal3 bottom: + TMET1 + TILD1 + TMET2 + TILD2
    h_tm2tm1 = EOX / 0.013                          # um from CATOPMET2 = 13 aF/um2
    t_stack = 0.49 + 0.54 + 0.49 + 0.54 + 0.49 + 0.85 + 2.0 + h_tm2tm1 + 3.0   # M3 bottom .. TM2 top
    c_area = EOX * A / h_m3                         # fF
    # Sakurai-Tamaru: C/eps = 1.15 W/h + 2.80 (t/h)^0.222 per unit length (line over plane); the 2nd term is the
    # fringe of BOTH edges -> per edge 1.40 (t/h)^0.222
    c_fr = EOX * 1.40 * (t_stack / h_m3) ** 0.222 * P
    c_ox = c_area + c_fr
    a_eq = math.sqrt(A / math.pi)                   # disc of equal area
    rsi = 0.5 / (4 * a_eq * 1e-6)                   # ohm : spreading R of a disc on a half space, rho = 50 ohm cm = 0.5 ohm m
    csi = 4 * ER_SI * E0 * 1e-6 * a_eq * 1e15 * 1e6 / 1e6  # fF : C = 4 eps a  (RC = rho*eps)
    csi = 4 * ER_SI * 8.854e-12 * a_eq * 1e-6 * 1e15
    w = 2 * math.pi * f
    zsi = 1 / (1 / rsi + 1j * w * csi * 1e-15)
    y = 1 / (1 / (1j * w * c_ox * 1e-15) + zsi)
    return {"shape": "octagon, d = 80 um (bondpad pcell default), TM2..M3 stacked",
            "area_um2": A, "perimeter_um": P, "h_metal3_over_substrate_um": h_m3, "h_tm2_tm1_um": h_tm2tm1,
            "stack_height_um": t_stack,
            "formula": "C_ox = eps_ox*A/h_M3 + eps_ox*1.40*(t/h)^0.222*P ; Zsub = Rsi || Csi with Rsi = rho/(4a), Csi = 4*eps_si*a (a = sqrt(A/pi))",
            "c_area_fF": c_area, "c_fringe_fF": c_fr, "c_ox_fF": c_ox, "rsi_ohm": rsi, "csi_fF": csi,
            "c_eq_3p5GHz_fF": y.imag / w * 1e15, "g_eq_3p5GHz_uS": y.real * 1e6,
            "r_shunt_eq_3p5GHz_ohm": (1 / y.real if y.real > 0 else float("inf"))}


ESD_BODY = """* esd small signal
.include {lib}
Vdd vdd 0 1.2
Vp pad 0 dc 0 ac 1
{inst}
.control
ac lin 1 3.5G 3.5G
let y = -i(vp)
let cf = imag(y)/(2*pi*3.5G)*1e15
let g_us = real(y)*1e6
print cf g_us
op
let ileak_a = i(vp)
print ileak_a
.endc
"""


def esd():
    res = {}
    for name, inst in (("vdd", "Xd pad_vdd_dummy"),):
        pass
    for name, sub in (("vdd", "diodevdd_2kv"), ("vss", "diodevss_2kv")):
        out, _ = lab.run_local(ESD_BODY.format(lib=lab.ESD_LIB, inst=f"Xd vdd pad 0 {sub}"), swsoa=True)
        m = lab.meas(out)
        res[name] = {"c_3p5GHz_fF": m["cf"], "g_3p5GHz_uS": m["g_us"], "leak_pA": abs(m.get("ileak_a", 0)) * 1e12}
    return res


def main():
    pad = pad_c()
    e = esd()
    f = 3.5e9
    w = 2 * math.pi * f
    c_tot = e["vdd"]["c_3p5GHz_fF"] + e["vss"]["c_3p5GHz_fF"] + pad["c_eq_3p5GHz_fF"]
    g_tot = (e["vdd"]["g_3p5GHz_uS"] + e["vss"]["g_3p5GHz_uS"] + pad["g_eq_3p5GHz_uS"]) * 1e-6
    b = w * c_tot * 1e-15
    z0 = 50.0
    # a perfect 50 ohm core behind the shunt load
    y = 1 / z0 + g_tot + 1j * b
    gam = (1 / z0 - y) / (1 / z0 + y)
    zin = 1 / y
    r_ser = z0 / (1 + (b * z0) ** 2)
    x_ser = -b * z0 ** 2 / (1 + (b * z0) ** 2)
    out = {
        "c_esd_vdd_fF": e["vdd"]["c_3p5GHz_fF"], "c_esd_vss_fF": e["vss"]["c_3p5GHz_fF"],
        "esd_conditions": "pad DC = 0 V (DC-blocked), VDD = 1.2 V: diodevdd reverse biased 1.2 V, diodevss zero biased; 3.5 GHz small signal",
        "esd_g_shunt_uS": e["vdd"]["g_3p5GHz_uS"] + e["vss"]["g_3p5GHz_uS"],
        "esd_series_r_ohm_model": {"vdd": 289.6 / 35, "vss": 200 / 35, "note": "ngspice divides rs by area (=35)"},
        "pad": pad, "c_pad_fF": pad["c_eq_3p5GHz_fF"], "c_pad_plate_fF": pad["c_ox_fF"],
        "c_total_shunt_fF": c_tot, "g_total_shunt_uS": g_tot * 1e6,
        "r_shunt_equiv_ohm": (1 / g_tot if g_tot > 0 else None),
        "shift_on_50ohm_match_3p5GHz": {
            "b_shunt_mS": b * 1e3, "s11_of_ideal_50ohm_core_dB": 20 * math.log10(abs(gam)),
            "zin_ohm": [zin.real, zin.imag], "series_equiv_r_ohm": r_ser, "series_equiv_x_ohm": x_ser,
            "note": "the LNA core must present Y = 1/50 - j*B (B above) behind the pad node; equivalently its series input "
                    "impedance is the conjugate of r_ser + j x_ser; the Lg+Ls+1/Cgs resonance is re-tuned by the optimiser"},
        "sources": {"bondpad_pcell": "libs.tech/klayout/python/sg13g2_pycell_lib/sg13g2_tech.json bondpad_diameter=80u, topMetal=TM2, bottomMetal=3",
                    "layer_data": "SG13G2_os_process_spec.pdf Rev 1.2 sec 2.16 (TMET*, TTM*, TILD*) and 2.17 (CAMET1SUB, CATOPMET2), RSBLK=50 ohm cm",
                    "esd_model": "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_esd.lib (diodevdd_2kv/diodevss_2kv, area 35)"},
    }
    lab.json_update("input_load", out)
    print({k: out[k] for k in ("c_esd_vdd_fF", "c_esd_vss_fF", "c_pad_fF", "c_pad_plate_fF", "c_total_shunt_fF", "r_shunt_equiv_ohm")})
    print(out["shift_on_50ohm_match_3p5GHz"])


if __name__ == "__main__":
    main()
