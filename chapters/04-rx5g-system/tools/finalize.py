"""finalize.py - merge W4b/W4c results into data/ch4_typ.json and draw img/corners_summary.png; prints the final summary numbers"""
import json, math
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path("../data"); typ = json.load(open(D / "ch4_typ.json")); cor = json.load(open(D / "ch4_corners.json"))["corners"]
tail = json.load(open(D / "tail_headroom.json")); leak = json.load(open(D / "lo_leak_k.json")); su = json.load(open(D / "vco_startup.json"))
nf = typ["nf"]; lna = typ["lna"]
f = np.array(lna["gain_curve_ghz"]); g = np.array(lna["gv_curve_db"])
g5 = float(np.interp(3.5, f, g)); g7 = float(np.interp(3.7, f, g))
Fl = 10 ** (nf["lna_nf_db"] / 10); Fs = 10 ** (nf["nf_sys_ssb_db"] / 10); Mx = Fs - Fl
F_img = Fl * (1 + 10 ** ((g7 - g5) / 10)) + Mx            # single IF channel, source+LNA noise of the image band folds in
F_iq = Fl + Mx / 2                                        # I/Q combined, image-rejected: mixer noise uncorrelated in I and Q
Fx2 = 10 ** (nf["sens_nf_sys_lo_noise_x2_db"] / 10); Mx2 = Fx2 - Fl
db = lambda x: 10 * math.log10(x)
typ["nf_variants"] = dict(
    single_if_channel_ssb_with_image_noise_db=db(F_img), iq_combined_image_rejected_db=db(F_iq), previous_style_single_channel_db=nf["nf_sys_ssb_db"],
    with_quad_noise_x2=dict(single_if_channel_ssb_with_image_noise_db=db(Fl * (1 + 10 ** ((g7 - g5) / 10)) + Mx2), iq_combined_db=db(Fl + Mx2 / 2), previous_style_db=nf["sens_nf_sys_lo_noise_x2_db"]),
    lna_gain_3p5_db=g5, lna_gain_3p7_image_db=g7,
    method="F_img = F_lna(1+G(3.7)/G(3.5)) + M ; F_iq = F_lna + M/2 ; previous = F_lna + M with M = F_sys,prev - F_lna (mixer+LO-chain noise referred to the LNA input, e_n bench)")
typ["lo_leakage"] = dict(k0_symmetric_floor_dbm=leak["k0"]["lo_leak_rfpad_dbm"], k0p01_tank_Lg_dbm=leak["lg"]["lo_leak_rfpad_dbm"], k0p01_tank_Ls_dbm=leak["ls"]["lo_leak_rfpad_dbm"],
                         k0p01_tank_Lg_and_Ls_dbm=leak["both"]["lo_leak_rfpad_dbm"],
                         note="k=0 value is the numerical floor of a perfectly symmetric netlist (no coupling path), not a prediction; k=0.01 couples both tank halves (same sign, worst case) to the LNA Lg (and/or Ls); leakage scales 20 dB/decade in k")
typ["vco_startup"] = su
typ["tail_headroom_15corner"] = dict(min_margin_v=min(v["margin"] for c in tail.values() for k, v in c.items() if k.split(".")[0].startswith(("mixer_I", "mixer_Q", "lobuf", "iso", "iqbuf")) and "tail" in k),
                                     detail="data/tail_headroom.json (Vds - Vdsat from OSDI vdss, 15 .op)")
typ["if_load"] = dict(RL_ohm=705, CL_pF=0.2, pole_ghz=1 / (2 * math.pi * 705 * 0.2e-12) / 1e9, note="CG measured at the IF (100 MHz) with the mixer RL (705 ohm per side, 5 um wide poly, 3 parallel segments where < 3 squares) in parallel with CL=0.2 pF; no further external load")
typ["m2_resistors"] = "mixer RL, isobuf RD, iqbuf RD/RDP/RDUM: w=5 um, up to 3 parallel strips to keep >=3 squares each (rx.py Ck.res hot=True). The PDK states only 'current density limited by contacts' (process spec 2.7/2.8), no mA/um number."
json.dump(typ, open(D / "ch4_typ.json", "w"), indent=1)
cs = list(cor.keys()); x = np.arange(len(cs)); lab = [c.replace("mos_", "") for c in cs]
fig, ax = plt.subplots(2, 3, figsize=(15, 7.5))
ax[0, 0].plot(x, [cor[c]["cg_i_db"] for c in cs], "o-", label="CG I"); ax[0, 0].plot(x, [cor[c]["cg_q_db"] for c in cs], "s-", label="CG Q"); ax[0, 0].axhline(25, ls="--", c="k", lw=.8)
ax[0, 0].set_title("conversion gain (dB), 25 dB = typical target"); ax[0, 0].legend()
ax[0, 1].bar(x, [cor[c]["phase_err_deg"] for c in cs]); ax[0, 1].axhline(3, ls="--", c="r"); ax[0, 1].set_title("I/Q phase error (deg), limit 3")
ax[0, 2].bar(x, [cor[c]["amp_ratio_db"] for c in cs]); ax[0, 2].set_title("Q/I amplitude ratio (dB)")
ax[1, 0].plot(x, [cor[c]["iip3_dbm"] for c in cs], "o-"); ax[1, 0].axhline(-11, ls="--", c="k", lw=.8); ax[1, 0].set_title("IIP3 (dBm), -11 = typical target")
ax[1, 1].bar(x, [cor[c]["irr_db"] for c in cs]); ax[1, 1].axhline(25, ls="--", c="g"); ax[1, 1].set_title("IRR (dB), 25 = stretch")
ax[1, 2].plot(x, [cor[c]["vtune"] for c in cs], "o-"); ax[1, 2].set_title("V_TUNE for 3.600 GHz (V)")
for a in ax.flat: a.set_xticks(x); a.set_xticklabels(lab, rotation=60, fontsize=8); a.grid(alpha=.3)
fig.suptitle("ch4 RX-5G full chain, 15 corners (real VCO, single tone -40 dBm; IIP3 two-tone -45/-40 dBm per tone)"); fig.tight_layout(); fig.savefig("../img/corners_summary.png", dpi=130)
a = lambda k: np.array([cor[c][k] for c in cs])
worst = cs[int(np.argmax(a("phase_err_deg")))]
print(json.dumps(dict(nf=typ["nf_variants"], phase_max=float(a("phase_err_deg").max()), worst=worst, cg_range=[float(min(a("cg_i_db").min(), a("cg_q_db").min())), float(max(a("cg_i_db").max(), a("cg_q_db").max()))],
                      iip3_range=[float(a("iip3_dbm").min()), float(a("iip3_dbm").max())], irr_min=float(a("irr_db").min()), irr_min_corner=cs[int(np.argmin(a("irr_db")))], amp_range=[float(a("amp_ratio_db").min()), float(a("amp_ratio_db").max())],
                      tail_min=typ["tail_headroom_15corner"]["min_margin_v"], lopk=[float(a("lo_gate_pk_v").min()), float(a("lo_gate_pk_v").max())],
                      i12=[float(a("i_vdd12_ma").min()), float(a("i_vdd12_ma").max())], i33=[float(a("i_vdd33_ma").min()), float(a("i_vdd33_ma").max())], flo_err_mhz=float(np.abs(a("f_lo_err_mhz")).max()),
                      cg_fail=[c for c in cs if min(cor[c]["cg_i_db"], cor[c]["cg_q_db"]) < 25], iip3_fail=[c for c in cs if cor[c]["iip3_dbm"] < -11], irr_fail=[c for c in cs if cor[c]["irr_db"] < 25]), indent=1))
