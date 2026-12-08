"""Figures for the ADS-vs-ngspice comparison (called from compare.py)."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

IMG = Path(__file__).resolve().parent / "img"
COL = {"ng": "black", "A": "#1f77b4", "B": "#d62728"}
LAB = {"ng": "ngspice (OSDI psp103 103.8.2)", "A": "ADS route A (PDK PSP103VA)", "B": "ADS route B (built-in psp103)"}
FLOOR = 1e-17        # plot floor for 'zero' errors


def _pl(x):
    return np.maximum(np.asarray(x, float), FLOOR)


def make(results, spec, ng):
    IMG.mkdir(exist_ok=True)
    RA, RB = results["routes"]["A"], results["routes"]["B"]

    # ---------------- Id-VGS
    fig, ax = plt.subplots(2, 3, figsize=(15, 8))
    for row, (key, ttl) in enumerate((("idvg_lv", "lv nmos w=10u l=0.13u ng=2, VDS=0.6 V"),
                                      ("idvg_hv", "hv nmos w=100u l=0.45u ng=10 m=2, VDS=0.85 V"))):
        a = RA["sweeps"][key]["_arrays"]
        b = RB["sweeps"][key]["_arrays"]
        x = a["x"]
        ax[row, 0].semilogy(x, np.abs(a["ids_ng"]), color=COL["ng"], lw=3, alpha=.35, label=LAB["ng"])
        ax[row, 0].semilogy(x, np.abs(a["ids_ads"]), "--", color=COL["A"], lw=1.6, label=LAB["A"])
        ax[row, 0].semilogy(x, np.abs(b["ids_ads"]), ":", color=COL["B"], lw=1.6, label=LAB["B"])
        ax[row, 0].set(xlabel="VGS (V)", ylabel="Id (A)", title="Id-VGS  " + ttl, ylim=(1e-13, None))
        ax[row, 0].legend(fontsize=7, loc="lower right")
        for col, (k, nm) in enumerate((("ids", "Id"), ("gm", "gm")), start=1):
            for r, arr, route in ((a, a, "A"), (b, b, "B")):
                n = np.abs(arr["ids_ng"]) > 1e-9
                kk = "ids" if k == "ids" else "gm"
                err = np.abs(arr[kk + "_ads"] - arr[kk + "_ng"]) / np.maximum(np.abs(arr[kk + "_ng"]), 1e-300)
                ax[row, col].semilogy(x[n], _pl(err[n]), color=COL[route], lw=1.5, label=f"route {route}")
            ax[row, col].axhline(1e-4, color="gray", ls="--", lw=1)
            ax[row, col].text(x[0], 1.3e-4, "route A limit 0.01 %", fontsize=7, color="gray")
            ax[row, col].set(xlabel="VGS (V)", ylabel=f"|{nm} ADS - ngspice| / |{nm} ngspice|",
                             title=f"relative error of {nm} (points with Id > 1 nA)", ylim=(1e-17, 1e-1))
            ax[row, col].legend(fontsize=7)
    for x_ in ax.flat:
        x_.grid(True, which="both", alpha=.3)
    fig.suptitle("ADS vs ngspice, IHP SG13G2 PSP103, mos_tt, 27 C   (error plateaus at 1e-17 = identical to double precision)")
    fig.tight_layout()
    fig.savefig(IMG / "ads_vs_ngspice_idvg.png", dpi=110)
    plt.close(fig)

    # ---------------- fT
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    c = RA["cases"]["T1"]["_arrays"]
    cb = RB["cases"]["T1"]["_arrays"]
    ax[0].loglog(c["f"], c["h21_ng"], color=COL["ng"], lw=3, alpha=.35, label=LAB["ng"])
    ax[0].loglog(c["f"], c["h21_ads"], "--", color=COL["A"], label=LAB["A"])
    ax[0].loglog(cb["f"], cb["h21_ads"], ":", color=COL["B"], label=LAB["B"])
    ax[0].axhline(1, color="gray", lw=1)
    ax[0].set(xlabel="f (Hz)", ylabel="|h21|", title="T1 |h21| (lv, VGS=VDS=0.6 V)", ylim=(0.3, 1e4))
    ax[0].legend(fontsize=7)
    names = ["T3_vg0.4", "T3_vg0.5", "T1", "T3_vg0.8", "T3_vg1.0"]
    names = [n for n in names if n in RA["cases"]]
    vgs = [spec["cases"][n]["vgs"] for n in names]
    for route, R in (("ng", None), ("A", RA), ("B", RB)):
        if R is None:
            y = [RA["cases"][n]["small_signal"]["ft"]["ng"] / 1e9 for n in names]
            ax[1].plot(vgs, y, "o-", color=COL["ng"], lw=3, alpha=.35, ms=9, label=LAB["ng"])
        else:
            y = [R["cases"][n]["small_signal"]["ft"]["ads"] / 1e9 for n in names]
            ax[1].plot(vgs, y, "x--" if route == "A" else "+:", color=COL[route], label=LAB[route])
    ax[1].set(xlabel="VGS (V)", ylabel="fT (GHz) from |h21|=1", title="fT vs VGS (VDS 0.6 V)")
    ax[1].legend(fontsize=7)
    allc = [n for n in RA["cases"] if "small_signal" in RA["cases"][n]]
    xs = np.arange(len(allc))
    for off, route, R in ((-0.2, "A", RA), (0.2, "B", RB)):
        ax[2].bar(xs + off, [_pl(R["cases"][n]["small_signal"]["ft"]["rel"]) for n in allc], 0.4, color=COL[route], label=f"route {route}")
    ax[2].set_yscale("log")
    ax[2].axhline(5e-3, color="gray", ls="--")
    ax[2].text(-0.4, 6e-3, "route A limit 0.5 %", fontsize=7, color="gray")
    ax[2].set_xticks(xs)
    ax[2].set_xticklabels(allc, rotation=60, fontsize=7)
    ax[2].set(ylabel="|fT ADS - fT ngspice| / fT ngspice", title="fT relative error per case", ylim=(1e-17, 1))
    ax[2].legend(fontsize=7)
    for x_ in ax:
        x_.grid(True, which="both", alpha=.3)
    fig.tight_layout()
    fig.savefig(IMG / "ads_vs_ngspice_ft.png", dpi=110)
    plt.close(fig)

    # ---------------- error overview
    fig, ax = plt.subplots(1, 2, figsize=(14, 5))
    cases = list(RA["cases"])
    xs = np.arange(len(cases))
    for k, mk in (("ids", "o"), ("gm", "s"), ("cgg", "^"), ("vth", "d")):
        for route, R, dx in (("A", RA, -0.12), ("B", RB, 0.12)):
            y = [_pl(R["cases"][n].get("headline", {}).get(k, {}).get("rel", FLOOR)) for n in cases]
            ax[0].semilogy(xs + dx, y, mk, color=COL[route], mfc="none" if route == "B" else COL[route], ms=6,
                           label=f"{k} route {route}")
    ax[0].axhline(1e-4, color="gray", ls="--")
    ax[0].set_xticks(xs)
    ax[0].set_xticklabels(cases, rotation=60, fontsize=7)
    ax[0].set(ylabel="relative error vs ngspice", title="op-point error per case (floor 1e-17 = identical)", ylim=(1e-17, 1e-1))
    ax[0].legend(fontsize=6, ncol=2)
    f = c["f"]
    for route, arr in (("A", c), ("B", cb)):
        S_ng, S_ads = arr["Sn"], arr["Sa"]
        for (i, j), ls in (((1, 0), "-"), ((0, 0), "--")):
            d = np.abs(20 * np.log10(np.abs(S_ads[:, i, j]) / np.abs(S_ng[:, i, j])))
            ax[1].semilogy(f, _pl(d), ls, color=COL[route], label=f"S{i + 1}{j + 1} route {route}")
    ax[1].axhline(0.05, color="gray", ls="--")
    ax[1].axvspan(1e8, 1e11, color="gray", alpha=.08)
    ax[1].set_xscale("log")
    ax[1].set(xlabel="f (Hz)  (shaded: 0.1-100 GHz acceptance band)", ylabel="|S| difference (dB)", title="T1 S-parameter difference, ADS - ngspice",
              ylim=(1e-12, 10))
    ax[1].legend(fontsize=7)
    for x_ in ax:
        x_.grid(True, which="both", alpha=.3)
    fig.tight_layout()
    fig.savefig(IMG / "ads_vs_ngspice_err.png", dpi=110)
    plt.close(fig)
