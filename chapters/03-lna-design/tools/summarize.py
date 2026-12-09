#!/usr/bin/env python3
"""summarize.py - spec check table + known limits + decisions -> ch3_results.json (last step of run_all.sh)."""
import lab

R = lab.json_get("lna")
T, C = R["typ_tt27"], R["corners"]
sw = R["soa_sweep"]
iip = [r["iip3_dbm"] for r in R["iip3"]["levels"]]
spec = {
    "s11_typ_band_worst_db": {"value": T["s11w"], "limit": -10, "pass": T["s11w"] <= -10},
    "s11_15corners_band_worst_db": {"value": C["s11_band_worst_db"], "corner": C["s11_band_worst_db_corner"], "limit": -10, "pass": C["s11_band_worst_db"] <= -10},
    "nf_typ_db_gamma1": {"value": T["nf35"], "limit": 2.5, "pass": T["nf35"] <= 2.5},
    "nf_15corners_max_db_gamma1": {"value": C["nf_max_db"], "limit": 2.5, "pass": C["nf_max_db"] <= 2.5},
    "nf_typ_db_gamma1p5": {"value": R["nf_gamma_sensitivity_tt27"]["1.5"], "limit": 2.5, "pass": R["nf_gamma_sensitivity_tt27"]["1.5"] <= 2.5},
    "s21_typ_db": {"value": T["s21c"], "limit": 15, "pass": T["s21c"] >= 15},
    "s21_15corners_min_db": {"value": C["s21_min_db"], "limit": 15, "pass": C["s21_min_db"] >= 15},
    "mu_min_0p1_20GHz_15corners": {"value": C["mu_min"], "limit": 1, "pass": C["mu_min"] > 1},
    "id_max_mA": {"value": C["id_max_mA"], "limit": 6, "pass": C["id_max_mA"] <= 6},
    "iip3_dbm_min_over_levels": {"value": min(iip), "limit": "report only (system target -11 dBm)", "pass": None},
    "soa_1p5V_at_minus20dBm": {"value": R["soa"]["max_terminal_or_pair_V"], "limit": 1.5, "pass": R["soa"]["pass_1p5V"]},
    "soa_swsoa_warnings_at_minus20dBm": {"value": R["soa"]["swsoa_total"], "limit": 0, "pass": R["soa"]["swsoa_total"] == 0},
    "soa_max_input_dbm_1p5V_and_0_warnings": {"value": sw["max_safe_input_dbm_for_1p5V_and_zero_warnings"], "limit": "report", "pass": None},
}
lab.json_update("spec_check", spec)
lab.json_update("known_limits", [
    {"id": "SOA_minus20dBm", "numbers": f"at -20 dBm (3.5 GHz) peak M2 drain voltage {R['soa']['max_terminal_or_pair_V']:.2f} V (worst corner ff@-40) > 1.5 V target; "
        f"{R['soa']['swsoa_total']} swsoa warnings, all M2 vdb > 1.6 V. 1.5 V and 0 warnings hold up to {sw['max_safe_input_dbm_for_1p5V_and_zero_warnings']} dBm "
        f"(zero warnings alone up to -27 dBm).",
     "cause": "the tuned cascode drain is a high-impedance node: V_d2 swing = sqrt(2 R_d P_out) with R_d ~ 0.8 kohm needed for the 15+ dB gain; 1.2 V + 0.8 V peak. "
              "Meeting 1.5 V at -20 dBm needs ~9 dB less gain (violates S21), so no fix was applied (one find-cause attempt = this analysis).",
     "mitigation": "limit LNA input (AGC / front-end switch) or accept hv-rated M2 in a later chapter"},
    {"id": "NF_noise_model", "numbers": "NF uses an external 4kT*gamma*gm channel-noise + explicit Rg model (gamma = 1; 2/3 -> %.2f dB, 1.5 -> %.2f dB)" % (
        R["nf_gamma_sensitivity_tt27"]["0.6666666666666666"], R["nf_gamma_sensitivity_tt27"]["1.5"]),
     "cause": "PSP noise unavailable in OSDI 0.3 (ngspice 45.2 + psp103.osdi): sg13_lv_nmos gives zero noise. Induced gate noise neglected; real NF likely slightly worse.",
     "mitigation": "none within the toolchain"},
    {"id": "NF_cross_check", "numbers": "sp-noise NF %.2f dB vs .noise with explicit 50 ohm source %.2f dB (T = 300 K) / %.2f dB (T0 = 290 K)" % (
        T["nf35"], R["noise_budget_tt27"]["nf_noise_analysis_Tsim_300K_db"], R["noise_budget_tt27"]["nf_noise_analysis_T0_290K_db"]),
     "cause": "different normalisation of the source temperature and of the correlation matrix; the sp method is exact on a resistive attenuator (error 5e-6 dB). Both < 2.5 dB.",
     "mitigation": "quote the sp value, mention the 0.1-0.2 dB spread"},
    {"id": "mu_margin", "numbers": "mu_min = %.5f (at 0.1 GHz edge, where S -> 0 and mu -> 1+); mu at 3.5 GHz = %.2f" % (C["mu_min"], lab.json_get("design")["mu_at_3p5GHz_tt27"]),
     "cause": "mu tends to 1 from above wherever the transmission and reflections vanish (low frequency); not a stability margin", "mitigation": "none needed"},
    {"id": "IIP3_level_dependence", "numbers": "IIP3 = %s dBm for -35/-30/-25/-20 dBm per tone (min %.1f)" % (", ".join("%.1f" % v for v in iip), min(iip)),
     "cause": "IM3 slope is not 3:1 (MOS g3 sign change / drain-node compression), so a single intercept is level dependent; the guide quotes the minimum", "mitigation": "none"},
    {"id": "layout_parasitics", "numbers": "no routing parasitics, no extracted inductor (spiral model is analytic); inductor substrate R/C are estimates",
     "cause": "pre-layout; ch5 re-checks with the real layout (openEMS optional)", "mitigation": "ch5"},
    {"id": "bias", "numbers": "ideal Iref into a diode replica; real bias block in ch4; replica mirror error from Vds mismatch is included (Id spread %.2f-%.2f mA over 15 corners)" % (C["id_min_mA"], C["id_max_mA"]),
     "cause": "scope", "mitigation": "ch4"},
])
lab.json_update("decisions", [
    "supply stays 1.2 V: cascode headroom has >0.28 V margin (headroom block); no resistive-feedback fallback",
    "rfcmim for DC block and output coupling; cmim for tank, bypass and Cex",
    "Nelder-Mead optimiser written in lab.py (no scipy in WSL); tt27 only, gamma = 1; inductor geometry classes fixed (nr, w), d solved per L then snapped to 0.01 um",
    "pad network (79.8 fF oxide cap in series with Rsi||Csi) used in simulation; ESD diodes as PDK subckts",
    "SOA warnings counted only in the transient (DC-op Newton excursions removed by .nodeset; op count reported separately = 0); AC/S-parameter runs are not counted (OSDI evaluates AC-perturbed values there)",
    "IIP3: two-tone transient 3.45/3.55 GHz at four levels, minimum reported",
])
print("summary written")
