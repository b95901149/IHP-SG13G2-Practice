#!/usr/bin/env python3
"""hbt_compare.py - SiGe HBT npn13G2 vs sg13_lv_nmos (L=0.13u) as LNA input device at 3.5 GHz, same bias current.
Run in WSL:  python3 hbt_compare.py   (writes ../data/hbt_compare.json, ../img/hbt_vs_mos.png)

Method (all ngspice+OSDI via tools/sim.py, mos_tt@27, SWSOA=1, hbt_typ):
 * bias: DC sweep of Vbe/Vgs, log-interpolate to target Ic/Id, final op reports the actual current.
 * output is a short (H-source senses collector/drain current), so Y21 = Ic_ac, h21 = Y21/Y11.
 * gm = |Y21| @1 MHz; Cin = Im(Y11)/w @3.5 GHz (output shorted, includes Miller via Cgd/Cbc, rb);
   fT = 10 GHz * |h21(10 GHz)| (-20 dB/dec extrapolation); also gm/(2 pi Cin) given.
 * NFmin / Zopt: input = Vsrc - Rs - ideal series L or C (reactance X) - base/gate. `.noise` at 3.5 GHz,
   F = inoise^2 / (4kT Rs) over a grid of Rs x X (coarse, then a fine local grid); min of grid is reported.
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import sim

F0, T, KB = 3.5e9, 300.15, 1.380649e-23
W0 = 2 * math.pi * F0
IS = [1e-3, 2e-3, 4e-3, 6e-3]
VCE, VDS = 0.7, 0.6
DEV = {  # name: (instance line, bias-source name, bias value for DC sweep grid, supply V)
    "hbt": ("Xq d b 0 0 npn13G2 Nx=4", [0.70 + 0.01 * i for i in range(26)], VCE),
    "mos": ("Xm d b 0 0 sg13_lv_nmos w=80u l=0.13u ng=40 rfmode=1", [0.30 + 0.03 * i for i in range(31)], VDS),
}


def base(dev):
    inst, _, vd = DEV[dev]
    return f"""{inst}
vc d 0 dc {vd}
Hout out 0 vc 1
vin n1 0 dc 0 ac 1
Rs n1 n2 1m
Lx n2 n3 1f
Cx n3 b 1
Lb bb b 1k
vbb bb 0 dc 0.7
"""


def bias_body(dev):
    s = base(dev) + ".control\n"
    for k, v in enumerate(DEV[dev][1]):
        s += f"alter vbb dc = {v}\nop\nlet ic_{k} = -i(vc)\nprint ic_{k}\n"
    return s + ".endc\n"


def find_vb(dev, target, ics):
    xs = DEV[dev][1]
    for k in range(len(xs) - 1):
        a, b = ics[k], ics[k + 1]
        if a <= target <= b:
            return xs[k] + (xs[k + 1] - xs[k]) * (math.log(target / a) / math.log(b / a))
    raise RuntimeError(f"{dev}: {target} outside {ics}..{ics[-1]}")


def noise_pts(grid):
    s = ""
    for k, (r, x) in enumerate(grid):
        l, c = (x / W0, 1.0) if x >= 0 else (1e-15, 1 / (W0 * -x))
        s += (f"alter Rs = {r}\nalter Lx = {l}\nalter Cx = {c}\n"
              f"noise v(out) vin lin 1 3.5G 3.5G\nlet vn2_{k} = inoise_spectrum^2\n"
              f"let nf_{k} = 10*log10(vn2_{k}/(4*{KB}*{T}*{r}))\nprint nf_{k}\nprint vn2_{k}\n")
    return s


def ac_body(dev, vb, grid):
    s = base(dev).replace("dc 0.7", f"dc {vb}") + """.control
op
let ic_a = -i(vc)
print ic_a
ac lin 1 1Meg 1Meg
let gm = abs(i(vc))
print gm
ac lin 1 3.5G 3.5G
let cin = imag(-i(vin))/(2*pi*3.5e9)
print cin
ac lin 1 10G 10G
let h21 = abs(i(vc)/i(vin))
print h21
"""
    return s + noise_pts(grid) + ".endc\n"


def run(body):
    r = sim.run_corners(body, ["mos_tt@27"], swsoa=True)["mos_tt@27"]
    if not r["ok"]:
        raise RuntimeError(r["error"])
    return r


def grid_min(meas, grid):
    nf = [meas[f"nf_{k}"] for k in range(len(grid))]
    k = min(range(len(grid)), key=lambda i: nf[i])
    return k, nf[k], meas[f"vn2_{k}"]


def point(dev, vb):
    if dev == "mos":  # pass 0: gm/Cin/fT without noise elements; then explicit-noise grid (ngspice PSP has no noise)
        r = run(ac_body(dev, vb, [(50, 0)]))
        return mos_point(dev, vb, r["meas"], r["soa"]["total"])
    g1 = [(r, x) for r in (5, 8, 12, 18, 27, 40, 60, 90, 140, 220, 350, 550, 900, 1500) for x in range(-400, 401, 50)]
    r1 = run(ac_body(dev, vb, g1))
    k, _, _ = grid_min(r1["meas"], g1)
    r0, x0 = g1[k]
    g2 = [(r0 * f, x0 + dx) for f in (0.5, 0.65, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.8) for dx in (-40, -25, -12, 0, 12, 25, 40)]
    r2 = run(ac_body(dev, vb, g2))
    k2, nfmin, vn2 = grid_min(r2["meas"], g2)
    m = r2["meas"]
    ropt, xopt = g2[k2]
    ic = m["ic_a"]
    ft_h21 = 10e9 * m["h21"]
    return {"Vb_V": round(vb, 4), "I_mA": ic * 1e3, "gm_mS": m["gm"] * 1e3, "gm_over_I": m["gm"] / ic,
            "Cin_fF": m["cin"] * 1e15, "fT_h21_GHz": ft_h21 / 1e9,
            "fT_gm_Cin_GHz": m["gm"] / (2 * math.pi * m["cin"]) / 1e9,
            "NFmin_dB": nfmin, "Zopt_ohm": [ropt, xopt], "grid_edge_hit": bool(x0 in (-400, 400) or r0 in (5, 1500)),
            "vn_excess_nV_rtHz": 1e9 * math.sqrt(max(vn2 - 4 * KB * T * ropt, 0)),
            "soa": [r1["soa"]["total"], r2["soa"]["total"]]}


GAMMA, RSH_POLY, WF, LG, NG = 1.0, 7.0, 2e-6, 0.13e-6, 40  # RSNRSIL target 7.0 ohm/sq (process spec, RAG)
RG_MOS = RSH_POLY * WF / (3 * LG * NG)  # distributed gate resistance, ~0.9 ohm


def mos_noise_body(vb, gm, grid):
    """explicit noise model: channel i_n^2=4kT*gamma*gm via Rn=1/(gamma*gm) + 0V sense Vsn + F d 0 Vsn 1; noisy Rg in series with gate"""
    s = ac_body("mos", vb, grid).replace("Xm d b 0 0", "Xm d gg 0 0")
    extra = f"Rgx b gg {RG_MOS}\nRn nz 0 {1 / (GAMMA * gm)}\nVsn nz 0 dc 0\nFn d 0 Vsn 1\nvin n1 0"
    return s.replace("vin n1 0", extra, 1)


def mos_point(dev, vb, m0, soa):
    ic, ft = m0["ic_a"], 10e9 * m0["h21"]
    g1 = [(r, x) for r in (5, 8, 12, 18, 27, 40, 60, 90, 140, 220, 350, 550, 900, 1500) for x in range(-400, 401, 50)]
    r1 = run(mos_noise_body(vb, m0["gm"], g1))
    k, _, _ = grid_min(r1["meas"], g1)
    r0, x0 = g1[k]
    g2 = [(r0 * f, x0 + dx) for f in (0.5, 0.65, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.8) for dx in (-40, -25, -12, 0, 12, 25, 40)]
    r2 = run(mos_noise_body(vb, m0["gm"], g2))
    k2, nfmin, vn2 = grid_min(r2["meas"], g2)
    ropt, xopt = g2[k2]
    return {"Vb_V": round(vb, 4), "I_mA": ic * 1e3, "gm_mS": m0["gm"] * 1e3, "gm_over_I": m0["gm"] / ic, "Cin_fF": m0["cin"] * 1e15,
            "fT_h21_GHz": ft / 1e9, "fT_gm_Cin_GHz": m0["gm"] / (2 * math.pi * m0["cin"]) / 1e9,
            "NFmin_dB": nfmin, "Zopt_ohm": [ropt, xopt], "Rg_ohm": RG_MOS, "Rn_ohm": 1 / (GAMMA * m0["gm"]),
            "grid_edge_hit": bool(x0 in (-400, 400) or r0 in (5, 1500)),
            "vn_excess_nV_rtHz": 1e9 * math.sqrt(max(vn2 - 4 * KB * T * ropt, 0)), "soa": [soa, r1["soa"]["total"], r2["soa"]["total"]]}


def main():
    out = {"freq_GHz": 3.5, "temp_C": 27, "corner": "mos_tt@27 / hbt_typ", "swsoa": True,
           "bias": {"hbt": f"npn13G2 Nx=4 (4 emitters 0.07x0.9um, fixed), VCE={VCE} V", "mos": f"sg13_lv_nmos L=0.13u, ng=40 fingers, total W=80u (w is total width), rfmode=1, VDS={VDS} V"},
           "noise_method": "F=inoise^2/(4kTRs) over Rs x X grid (series ideal L/C) at 3.5 GHz, coarse 14x17 then fine 9x7; min of grid",
           "nfmin_method": {"hbt": "native VBIC noise, grid min", "mos": "psp103.osdi gives exactly 0 device noise in ngspice 45.2 (verified, rfmode 0 and 1), so explicit model: channel thermal i_n^2=4kT*gamma*gm via Rn=1/(gamma*gm) in loop with 0V sense Vsn and CCCS Fn d 0 Vsn 1 (gamma=1.0, gm from op/ac pass), plus noisy series gate resistance Rg=Rsh*Wf/(3*L*ng)=7 ohm/sq(RSNRSIL target, salicided GatPoly)*2u/(3*0.13u*40)~0.9 ohm; induced gate noise, flicker noise and bulk/substrate-network noise neglected; rfmode=1 kept (as in the gm/Cin/fT runs); same Rs x X grid method as HBT; gm/Cin/fT taken without Rg/Rn elements"}, "ft_method": "fT = 10 GHz*|h21(10 GHz)| from small-signal Y21/Y11, output shorted; gm/(2pi Cin) also given",
           "rows": {"hbt": {}, "mos": {}}}
    for dev in DEV:
        r = run(bias_body(dev))
        ics = [r["meas"][f"ic_{k}"] for k in range(len(DEV[dev][1]))]
        for i in IS:
            out["rows"][dev][f"{i*1e3:g}mA"] = p = point(dev, find_vb(dev, i, ics))
            print(dev, i, {k: p[k] for k in ("I_mA", "gm_mS", "Cin_fF", "fT_h21_GHz", "NFmin_dB", "Zopt_ohm")}, flush=True)
    out["soa_warning_counts"] = {d: sum(sum(v["soa"]) for v in out["rows"][d].values()) for d in DEV}
    out["hbt_rating"] = ("process spec (RAG): npn13G2 BVCEO min 1.4 / typ 1.6 V, BVCBO 3.8-4.8 V; model validity header: "
                         "Ic < 0.003*Nx A, Vce 0.4-2.0 V, Nx 1-10 (layout rules: Nx 1..4); VCE=0.7 V is inside")
    (HERE.parent / "data").mkdir(exist_ok=True)
    (HERE.parent / "data/hbt_compare.json").write_text(json.dumps(out, indent=1))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
    for dev, c in (("hbt", "C0"), ("mos", "C1")):
        rows = list(out["rows"][dev].values())
        x = [r["I_mA"] for r in rows]
        ax[0].plot(x, [r["fT_h21_GHz"] for r in rows], "o-", c=c, label=dev.upper())
        ax[1].plot(x, [r["NFmin_dB"] if dev == "hbt" else r["NFmin_dB"] for r in rows],
                   "o-" if dev == "hbt" else "s--", c=c, label=dev.upper() + ("" if dev == "hbt" else " (explicit noise model, gamma=1)"))
    ax[0].set(xlabel="I (mA)", ylabel="fT (GHz)", title="fT (h21=1 extrapolated)")
    ax[1].set(xlabel="I (mA)", ylabel="NFmin (dB)", title="NFmin @3.5 GHz (grid)")
    for a in ax: a.grid(alpha=.3); a.legend()
    fig.tight_layout(); (HERE.parent / "img").mkdir(exist_ok=True); fig.savefig(HERE.parent / "img/hbt_vs_mos.png", dpi=150)


if __name__ == "__main__":
    main()
