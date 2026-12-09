#!/usr/bin/env python3
"""report.py - netlists, inductor table/plots, all figures, final design block of ch3_results.json.  Run after opt.py/final.py/headroom.py."""
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import lab
import lna
import final
import spiral as sp

CH = lab.CH
IMG = CH / "img"
plt.rcParams.update({"font.size": 12, "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 150, "savefig.dpi": 150,
                     "axes.titlesize": 13, "legend.fontsize": 10})
C = {"typ": "#1f77b4", "red": "#d62728", "grn": "#2ca02c", "org": "#ff7f0e", "gry": "#7f7f7f"}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(IMG / name)
    plt.close(fig)


def netlists(p):
    body, info = lna.spec_body(p)
    (CH / "netlist" / "lna_sim.cir").write_text(
        "* ch3 LNA - final sim netlist body for tools/sim.py (tt27 spec run: op, S-parameters in 3.3-3.8 GHz with NF, mu 0.1-20 GHz).\n"
        "* Run: sim.run_corners(body, swsoa=True).  Noise model for the transistors is external (PSP via OSDI 0.3 has no noise): see lna.py.\n"
        + body.split("\n", 1)[1])
    (CH / "netlist" / "lna_lvs.cir").write_text(lna.build_lvs(p))
    return info


def inductors(p):
    ind = lna.spirals(p)
    f = np.logspace(8, math.log10(2e10), 300)
    out = {}
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for (k, s), col in zip(ind.items(), (C["typ"], C["red"], C["grn"])):
        d = s.summary()
        d["lvs_line"] = s.lvs_line({"lg": "L1", "ls": "L2", "ld": "L3"}[k], {"lg": "G0 G", "ls": "S1 VSS", "ld": "D2 VDD"}[k].split()[0],
                                   {"lg": "G0 G", "ls": "S1 VSS", "ld": "D2 VDD"}[k].split()[1])
        d["pcell_params"] = f"inductor2 w={s.w:g}u s={s.s:g}u d={s.d:g}u nr_r={s.nr}"
        out[k] = d
        ax[0].semilogx(f / 1e9, s.q(f), color=col, label=f"{k.upper()} {s.L*1e9:.2f} nH (Q(3.5G) = {d['Q_3p5GHz']:.1f})")
        ax[1].semilogx(f / 1e9, s.l_eff(f) * 1e9, color=col, label=f"{k.upper()} (SRF {d['srf_GHz']:.1f} GHz)")
    ax[0].axvline(3.5, color=C["gry"], ls="--")
    ax[0].set_xlabel("f (GHz)")
    ax[0].set_ylabel("Q")
    ax[0].set_ylim(0, 14)
    ax[0].legend()
    ax[0].set_title("Inductor Q (port 2 grounded)")
    ax[1].axvline(3.5, color=C["gry"], ls="--")
    ax[1].set_xlabel("f (GHz)")
    ax[1].set_ylabel("L_eff (nH)")
    ax[1].set_ylim(0, None)
    ax[1].legend()
    ax[1].set_title("Effective inductance")
    save(fig, "inductor_q_l.png")
    # skin effect plot
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    s = ind["lg"]
    ax.semilogx(f / 1e9, s.Rdc * sp.skin_k(f), "k--", label="skin-effect target")
    ax.semilogx(f / 1e9, s.z_series(f).real, color=C["typ"], label="2-branch ladder (series path only)")
    ax.set_xlabel("f (GHz)")
    ax.set_ylabel("R (ohm)")
    ax.legend()
    ax.set_title("Lg: R(f) ladder fit")
    save(fig, "inductor_skin_fit.png")
    lab.json_update("inductors", {"final": out, "verify_vs_pcell_tcl": sp.verify(),
                                  "note_default_estimate": "pcell default fields (33.303 pH / 577.7 mohm) are stale constants; the callback formula gives 35.24 pH / 589.6 mohm for w=2u s=2.1u d=15.48u nr=1",
                                  "sources": {"L_R": "callbacks/inductor_cb.tcl proc inductor_L (= lEstim/rEstim, inductors_code.py:72-73); Mohan et al. JSSC 1999",
                                              "stack": "see input_load.py sources", "skin": "R_sheet 11 mohm (SNAKETM2), t = 3 um (TTM2)",
                                              "substrate": "RSBLK 50 ohm cm; Rsi = rho/(4a), Csi = 4 eps_si a (estimates, not extracted)"}})
    return out


def smith(ax):
    th = np.linspace(0, 2 * np.pi, 400)
    ax.plot(np.cos(th), np.sin(th), "k", lw=1)
    for r in (0.2, 0.5, 1, 2, 5):
        c, rad = r / (1 + r), 1 / (1 + r)
        ax.plot(c + rad * np.cos(th), rad * np.sin(th), color=C["gry"], lw=0.5)
    for x in (0.2, 0.5, 1, 2, 5):
        for sgn in (1, -1):
            t = np.linspace(0, np.pi, 300)
            cx, cy, rad = 1, sgn / x, 1 / x
            xs, ys = cx + rad * np.cos(np.linspace(0, 2 * np.pi, 600)), cy + rad * np.sin(np.linspace(0, 2 * np.pi, 600))
            m = xs ** 2 + ys ** 2 <= 1.0001
            ax.plot(xs[m], ys[m], color=C["gry"], lw=0.5)
    ax.axhline(0, color=C["gry"], lw=0.5)
    ax.set_aspect("equal")
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.05, 1.05)
    ax.axis("off")


def figures(p, R, H):
    d = np.load(CH / "data" / "ch3_curves.npz")
    f1, f2 = d["f1"] / 1e9, d["f2"] / 1e9
    s11 = d["s11r"] + 1j * d["s11i"]
    # --- S11 / S21 / NF
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
    for a, y, yl, t in ((ax[0], 20 * np.log10(abs(s11)), "S11 (dB)", "Input match"), (ax[1], d["s21db"], "S21 (dB)", "Gain"),
                        (ax[2], d["nf"], "NF (dB)", "Noise figure (gamma = 1)")):
        a.plot(f1, y, color=C["typ"], lw=2)
        a.axvspan(3.3, 3.8, color=C["org"], alpha=0.15, label="n78 band")
        a.set_xlabel("f (GHz)")
        a.set_ylabel(yl)
        a.set_title(t)
    ax[0].axhline(-10, color=C["red"], ls="--", label="spec -10 dB")
    ax[1].axhline(15, color=C["red"], ls="--", label="spec 15 dB")
    ax[2].axhline(2.5, color=C["red"], ls="--", label="spec 2.5 dB")
    ax[2].plot(f1, d["nfmin"], color=C["grn"], lw=1, ls=":", label="NFmin")
    ax[2].set_ylim(0, 6)
    for a in ax:
        a.legend()
    save(fig, "s11_s21_nf.png")
    # --- Smith
    fig, ax = plt.subplots(figsize=(5.6, 5.6))
    smith(ax)
    ax.plot(s11.real, s11.imag, color=C["typ"], lw=2)
    m = (f1 >= 3.3) & (f1 <= 3.8)
    ax.plot(s11.real[m], s11.imag[m], color=C["org"], lw=4, label="3.3-3.8 GHz")
    i35 = np.argmin(abs(f1 - 3.5))
    ax.plot(s11.real[i35], s11.imag[i35], "ko", label="3.5 GHz")
    ax.add_patch(plt.Circle((0, 0), 10 ** (-10 / 20), fill=False, color=C["red"], ls="--"))
    ax.legend(loc="lower left")
    ax.set_title("S11, 0.5-10 GHz (red: |S11| = -10 dB)")
    save(fig, "smith_s11.png")
    # --- mu
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].semilogx(f2, d["mu"], color=C["typ"], lw=2)
    ax[0].axhline(1, color=C["red"], ls="--", label="mu = 1")
    ax[0].set_xlabel("f (GHz)")
    ax[0].set_ylabel("mu")
    ax[0].set_title("Stability factor mu, tt27 (0.1-20 GHz)")
    ax[0].legend()
    ax[1].semilogx(f2, d["s21d"], color=C["typ"], label="S21")
    ax[1].semilogx(f2, d["s12d"], color=C["red"], label="S12 (reverse isolation)")
    ax[1].set_xlabel("f (GHz)")
    ax[1].set_ylabel("dB")
    ax[1].legend()
    ax[1].set_title("Forward / reverse transmission")
    save(fig, "mu_stability.png")
    # --- corners
    pc = R["corners"]["per_corner"]
    names = sorted(pc)
    fig, ax = plt.subplots(2, 2, figsize=(14, 8.5))
    x = np.arange(len(names))
    lab_x = [n.replace("mos_", "") for n in names]
    for a, k, t, lim, up in ((ax[0, 0], "s11w", "S11 worst in 3.3-3.8 GHz (dB)", -10, True), (ax[0, 1], "s21c", "S21 at 3.5 GHz (dB)", 15, False),
                             (ax[1, 0], "nf35", "NF at 3.5 GHz (dB, gamma = 1)", 2.5, True)):
        v = [pc[n][k] for n in names]
        a.bar(x, v, color=[C["typ"] if "tt@27" in n else C["gry"] for n in names])
        a.axhline(lim, color=C["red"], ls="--")
        a.set_xticks(x)
        a.set_xticklabels(lab_x, rotation=70, fontsize=9)
        a.set_title(t)
        lo, hi = min(v + [lim]), max(v + [lim])
        a.set_ylim(lo - 0.1 * abs(hi - lo) - 0.5 if k == "s11w" else min(v) - 1, max(v) + 1 if k != "s11w" else 0)
    band = d["band"]
    for n, b in zip(d["band_names"], band):
        ax[1, 1].plot(d["band_f"] / 1e9, b[:, 0], color=C["typ"] if str(n) == "mos_tt@27" else C["gry"], lw=1.5 if str(n) == "mos_tt@27" else 0.7)
    ax[1, 1].axhline(-10, color=C["red"], ls="--")
    ax[1, 1].axvspan(3.3, 3.8, color=C["org"], alpha=0.15)
    ax[1, 1].set_xlabel("f (GHz)")
    ax[1, 1].set_ylabel("S11 (dB)")
    ax[1, 1].set_title("S11, 15 corners (blue = tt27)")
    save(fig, "corners.png")
    # --- inductor sensitivity
    S = R["inductor_sensitivity_tt27"]
    order = ["nominal", "lg_-10pct", "lg_+10pct", "ls_-10pct", "ls_+10pct", "ld_-10pct", "ld_+10pct", "all_-10pct", "all_+10pct"]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
    for a, k, t, lim in ((ax[0], "s11w", "S11 band worst (dB)", -10), (ax[1], "s21c", "S21 @ 3.5 GHz (dB)", 15), (ax[2], "nf35", "NF @ 3.5 GHz (dB)", 2.5)):
        v = [S[o][k] for o in order]
        a.bar(range(len(order)), v, color=[C["typ"]] + [C["org"] if "-" in o else C["grn"] for o in order[1:]])
        a.axhline(lim, color=C["red"], ls="--")
        a.set_xticks(range(len(order)))
        a.set_xticklabels([o.replace("pct", "%").replace("_", " ") for o in order], rotation=60, fontsize=9)
        a.set_title(t)
        if k != "s11w":
            a.set_ylim(min(v + [lim]) - 0.5, max(v + [lim]) + 0.5)
    save(fig, "inductor_sensitivity.png")
    # --- IIP3
    I = R["iip3"]["levels"]
    pin = np.array([r["pin_per_tone_dbm"] for r in I])
    fig, ax = plt.subplots(figsize=(6.5, 4.6))
    ax.plot(pin, [r["p_fund_dbm"] for r in I], "o-", color=C["typ"], label="fundamental")
    ax.plot(pin, [r["p_im3_dbm"] for r in I], "s-", color=C["red"], label="IM3")
    xx = np.linspace(-45, 0, 10)
    r0 = I[0]
    ax.plot(xx, r0["p_fund_dbm"] + (xx - r0["pin_per_tone_dbm"]), color=C["typ"], ls=":", label="1:1 line")
    ax.plot(xx, r0["p_im3_dbm"] + 3 * (xx - r0["pin_per_tone_dbm"]), color=C["red"], ls=":", label="3:1 line")
    ax.set_xlim(-45, 0)
    ax.set_ylim(-90, 20)
    ax.set_xlabel("input power per tone (dBm)")
    ax.set_ylabel("output power (dBm)")
    ax.set_title("Two-tone 3.45/3.55 GHz (tt27)")
    ax.legend()
    save(fig, "iip3_two_tone.png")
    # --- noise budget
    fr = R["noise_budget_tt27"]["fraction_of_output_noise"]
    ks = sorted(fr, key=fr.get)
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.barh(range(len(ks)), [100 * fr[k] for k in ks], color=C["typ"])
    ax.set_yticks(range(len(ks)))
    ax.set_yticklabels(ks)
    for i, k in enumerate(ks):
        ax.text(100 * fr[k] + 0.5, i, f"{100*fr[k]:.1f} %", va="center")
    ax.set_xlabel("share of output noise power at 3.5 GHz (%)")
    ax.set_title("Noise budget (gamma = 1, tt27)")
    save(fig, "noise_budget.png")
    # --- headroom
    t = H["tt27"]
    fig, ax = plt.subplots(figsize=(7, 4.6))
    lab_ = ["Vs1", "Vd1 (=Vs2)", "Vd2", "VDD"]
    vals = [t["vs1"], t["vd1"], t["vd2"], 1.2]
    ax.bar(lab_, vals, color=[C["gry"], C["typ"], C["typ"], C["org"]])
    ax.axhline(1.5, color=C["red"], ls="--", label="1.5 V design limit")
    ax.set_ylabel("DC voltage (V)")
    ax.set_title(f"DC node voltages tt27: Vds1 = {t['vds1']:.2f} V (Vdsat1 ~ {t['vdsat1']:.2f}), Vds2 = {t['vds2']:.2f} V (Vdsat2 ~ {t['vdsat2']:.2f})", fontsize=10)
    ax.legend()
    save(fig, "headroom.png")


def main():
    p = final.final_params()
    info = netlists(p)
    ind = inductors(p)
    R = lab.json_get("lna")
    H = lab.json_get("headroom")
    figures(p, R, H)
    fp = {k: v for k, v in p.items() if k != "snap"}
    mu_curve = np.load(CH / "data" / "ch3_curves.npz")
    imin = int(np.argmin(mu_curve["mu"]))
    lab.json_update("design", {
        "supply_V": 1.2, "devices": "sg13_lv_nmos L = 0.13 um, rfmode = 0 (regular model, not rfnmos pcell)",
        "M1": {"W_um": info["W1_um"], "ng": info["ng"], "finger_um": lna.WF}, "M2": {"W_um": info["W2_um"], "ng": info["ng2"]},
        "id_target_mA": fp["id_mA"], "bias": f"ideal Iref = Id/{lna.K_MIR:g} into a diode-connected replica (W/{lna.K_MIR:g}); Rb = {lna.RB/1e3:g} k to the gate; ch4 builds the real bias",
        "inductors": ind, "caps": {"cin_rfcmim_wl_um": lna.CIN_WL, "cex_cmim_wl_um": info["cex_wl_um"], "cd_cmim_wl_um": info["cd_wl_um"],
                                    "cout_rfcmim_wl_um": info["cout_wl_um"], "cm_cmim_wl_um": info["cm_wl_um"],
                                    "cex_fF": fp["cex_fF"], "cd_fF": fp["cd_fF"], "cout_fF": fp["cout_fF"], "cm_fF": fp["cm_fF"],
                                    "bypass_cmim_um": "20x20 (VDD, replica node)"},
        "rg_ohm": info["rg_ohm"], "rg_formula": "Rg = Rsh*Wf/(3*L*ng), Rsh = 7 ohm/sq (resistors_mod.lib rshspec), Wf = 3 um finger",
        "noise_model": f"external 4kT*gamma*gm channel noise per transistor (Rn = 1/(gamma*gm) loop + CCCS), gamma = {lna.GAMMA}; subckt-internal elements Vsn/Rn/F in lna.build()",
        "optimised_vector_raw": fp,
        "mu_min_location_ghz_tt27": float(mu_curve["f2"][imin] / 1e9), "mu_at_3p5GHz_tt27": float(np.interp(3.5, mu_curve["f2"] / 1e9, mu_curve["mu"]))})
    print("report done")


if __name__ == "__main__":
    main()
