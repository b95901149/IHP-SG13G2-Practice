#!/usr/bin/env python3
"""final.py - run every LNA analysis for the final design and write ch3_results.json (+ data/ch3_curves.npz for the plots).
usage (WSL): python3 final.py   -> needs data/ch3_results.json["design_opt"] from opt.py"""
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

import lab
import lna
import sim

CH = lab.CH
KB = 1.380649e-23


def final_params():
    p = dict(lab.json_get("design_opt")["final_params_raw"])
    p["snap"] = True
    return p


def worst(res, key, fn):
    vals = {c: r["meas"][key] for c, r in res.items() if key in r["meas"]}
    c = fn(vals, key=vals.get)
    return vals[c], c


# ---------------------------------------------------------------------------------------------- corners
def corners(p):
    body, info = lna.spec_body(p)
    res = sim.run_corners(body, swsoa=True)
    out = {"per_corner": {c: {k: r["meas"].get(k) for k in ("s11w", "s11c", "s21c", "s21min", "nf35", "nfmax", "mumin", "id_ma")}
                          for c, r in res.items()},
           "all_ok": all(r["ok"] for r in res.values())}
    for k, fn, nm in (("s11w", max, "s11_band_worst_db"), ("s21c", min, "s21_min_db"), ("nf35", max, "nf_max_db"),
                      ("mumin", min, "mu_min"), ("id_ma", max, "id_max_mA")):
        v, c = worst(res, k, fn)
        out[nm] = v
        out[nm + "_corner"] = c
    out["id_min_mA"] = min(r["meas"]["id_ma"] for r in res.values())
    out["s21_max_db"] = max(r["meas"]["s21c"] for r in res.values())
    out["s11_corners_failing"] = [c for c, r in res.items() if r["meas"]["s11w"] > -10]
    return out, info


# ---------------------------------------------------------------------------------------------- noise
NOISE_CTL = """.control
{opblk}
ac lin 3 3.4G 3.6G
let hm = abs(v(out))[1]
print hm
noise v(out) vs lin 1 3.5G 3.5G

print onoise_spectrum
.endc
"""


def noise_run(p, corner="mos_tt@27", gam=lna.GAMMA, quiet=()):
    head, _ = lna.tb(p, "noise", gam, quiet=quiet)
    out, _ = lab.run_local(head + NOISE_CTL.format(opblk=lna.op_gm_block(gam)), corner)
    return lab.meas(out)


def noise_budget(p):
    T0, T = 290.0, 300.15
    base = noise_run(p)
    h2 = base["hm"] ** 2
    tot = base["onoise_spectrum"] ** 2
    nf_noise = 10 * math.log10(tot / (4 * KB * T0 * 50 * h2))
    groups = {"M1 channel (4kT*gamma*gm)": ("m1",), "M2 channel": ("m2",), "M1 gate resistance Rg": ("rg",),
              "Lg (R + substrate loss)": ("lg",), "Ls (R + substrate loss)": ("ls",), "Ld (R + substrate loss)": ("ld",),
              "bias resistor Rb": ("rb",)}
    contrib = {}
    for name, q in groups.items():
        m = noise_run(p, quiet=q)
        contrib[name] = tot - m["onoise_spectrum"] ** 2
    src = 4 * KB * T * 50 * h2
    contrib = {"source 50 ohm": src, **contrib}
    contrib["other (pad/ESD substrate, MIMs, Rsi of others)"] = tot - sum(contrib.values())
    frac = {k: v / tot for k, v in contrib.items()}
    return {"nf_noise_analysis_T0_290K_db": nf_noise, "nf_noise_analysis_Tsim_300K_db": 10 * math.log10(tot / (4 * KB * T * 50 * h2)),
            "onoise_nV_rtHz": base["onoise_spectrum"] * 1e9, "fraction_of_output_noise": frac,
            "note": "contributions by ablation (noisy=0) of one group at a time; powers add because sources are uncorrelated"}


PAD_CHECK = """* resistor-only NF check: 6 dB T pad
Vp1 rfin 0 dc 0 ac 1 portnum 1 z0 50
R1 rfin a 16.614
R2 a 0 66.93
R3 a out 16.614
Vp2 out 0 dc 0 portnum 2 z0 50
.control
sp lin 3 3.4G 3.6G 1
let s21db = db(s_2_1)[1]
let nfdb = real(nf[1])
print s21db nfdb
.endc
"""


def nf_method_check():
    out, _ = lab.run_local(PAD_CHECK)
    m = lab.meas(out)
    return {"attenuator": "matched 6.0 dB T pad, 50 ohm ports", "s21_db": m["s21db"], "nf_sp_db": m["nfdb"],
            "expected_nf_db": -m["s21db"], "error_db": m["nfdb"] + m["s21db"],
            "note": "ngspice `sp ... 1` NF uses T0 = 290 K for the source; for a passive matched network NF = loss"}


# ---------------------------------------------------------------------------------------------- transient
def tran_body(p, tones, pdbm, tstop, extra="", rt="1e-4"):
    head, info = lna.tb(p, "tran")
    A = math.sqrt(8 * 50 * 1e-3 * 10 ** (pdbm / 10))
    src = ""
    if len(tones) == 1:
        src = f"Vs1 rs 0 sin(0 {A:.6g} {tones[0]:.6g})\n"
    else:
        src = f"Vs1 rs a sin(0 {A:.6g} {tones[0]:.6g})\nVs2 a 0 sin(0 {A:.6g} {tones[1]:.6g})\n"
    ctl = f""".options reltol={rt} abstol=1e-14 vntol=1e-8
.nodeset v(xlna.d2)=1.2 v(xlna.d1)=0.6 v(xlna.gi)=0.5 v(xlna.g)=0.5 v(iref)=0.5 v(vdd)=1.2
.control
op
let id_ma = -i(vdd)*1e3
print id_ma
echo TRANSTART
tran 10p {tstop:.6g} 0 10p
{extra}
.endc
"""
    return head + src + ctl


SOA_EXTRA = """let vg1pk = vecmax(abs(v(xlna.gi)))
let vs1pk = vecmax(abs(v(xlna.s1)))
let vd1pk = vecmax(abs(v(xlna.d1)))
let vd2pk = vecmax(abs(v(xlna.d2)))
let vgs1pk = vecmax(abs(v(xlna.gi)-v(xlna.s1)))
let vds1pk = vecmax(abs(v(xlna.d1)-v(xlna.s1)))
let vgd1pk = vecmax(abs(v(xlna.gi)-v(xlna.d1)))
let vgs2pk = vecmax(abs(v(vdd)-v(xlna.d1)))
let vds2pk = vecmax(abs(v(xlna.d2)-v(xlna.d1)))
let vgd2pk = vecmax(abs(v(vdd)-v(xlna.d2)))
let vpad = vecmax(abs(v(rfin)))
let vout = vecmax(abs(v(out)))
print vg1pk vs1pk vd1pk vd2pk vgs1pk vds1pk vgd1pk vgs2pk vds2pk vgd2pk vpad vout
"""


def _tran_corner(args):
    body, c = args
    out, _ = lab.run_local(body, c)
    i = out.find("TRANSTART")
    op_part, tr_part = (out[:i], out[i:]) if i >= 0 else (out, "")
    return c, {"meas": lab.meas(out), "soa_op": sim.soa_summary(op_part), "soa_tran": sim.soa_summary(tr_part), "ok": "no such vector" not in out}


def soa(p, pdbm=-20.0):
    body = tran_body(p, (3.5e9,), pdbm, 30e-9, SOA_EXTRA)
    with mp.Pool(15) as pool:
        res = dict(pool.map(_tran_corner, [(body, c["name"]) for c in sim.ALL_CORNERS]))
    keys = ["vg1pk", "vs1pk", "vd1pk", "vd2pk", "vgs1pk", "vds1pk", "vgd1pk", "vgs2pk", "vds2pk", "vgd2pk", "vpad", "vout"]
    peaks = {c: {k: r["meas"].get(k) for k in keys} for c, r in res.items()}
    worst_k = {k: max(((c, v[k]) for c, v in peaks.items() if v[k] is not None), key=lambda t: t[1]) for k in keys}
    pk = max(v for _, v in worst_k.values())
    n_tr = {c: r["soa_tran"]["total"] for c, r in res.items()}
    n_op = {c: r["soa_op"]["total"] for c, r in res.items()}
    items = {c: r["soa_tran"]["items"][:4] for c, r in res.items() if r["soa_tran"]["items"]}
    return {"pin_dbm": pdbm, "tone_hz": 3.5e9, "window": "30 ns transient, step 10 ps, 15 corners",
            "peak_abs_terminal_voltage_worst_V": {k: {"corner": c, "V": v} for k, (c, v) in worst_k.items()},
            "max_terminal_or_pair_V": pk, "limit_design_V": 1.5, "pass_1p5V": pk <= 1.5,
            "swsoa_transient_warnings_per_corner": n_tr, "swsoa_total": sum(n_tr.values()),
            "swsoa_dc_op_newton_warnings_per_corner": n_op, "swsoa_op_total": sum(n_op.values()),
            "swsoa_items_sample_transient": items}


IIP3_EXTRA = """linearize v(out)
wrdata tt.txt v(out)
"""


def iip3(p, f1=3.45e9, f2=3.55e9, levels=(-35.0, -30.0, -25.0, -20.0)):
    rows = []
    for pin in levels:
        body = tran_body(p, (f1, f2), pin, 120e-9, IIP3_EXTRA, rt="1e-6")
        out, data = lab.run_local(body, "mos_tt@27", files=("tt.txt",))
        arr = np.array([[float(x) for x in l.split()] for l in data["tt.txt"].strip().split("\n")])
        t, v = arr[:, 0], arr[:, 1]
        m = t >= 20e-9
        t, v = t[m], v[m]
        n = int(round(100e-9 / 10e-12))
        t, v = t[:n], v[:n]
        spec = np.abs(np.fft.rfft(v)) * 2 / len(v)
        df = 1 / (len(v) * 10e-12)
        amp = lambda f: spec[int(round(f / df))]
        dbm = lambda a: 10 * math.log10(a * a / 100 / 1e-3)
        pf, pim = dbm(0.5 * (amp(f1) + amp(f2))), dbm(0.5 * (amp(2 * f1 - f2) + amp(2 * f2 - f1)))
        rows.append({"pin_per_tone_dbm": pin, "p_fund_dbm": pf, "p_im3_dbm": pim, "gain_db": pf - pin,
                     "iip3_dbm": pin + (pf - pim) / 2, "oip3_dbm": pf + (pf - pim) / 2})
    return {"method": "two-tone transient 3.45/3.55 GHz (tt27, 50 ohm source/load, 100 ns FFT window = integer cycles, "
                      "reltol 1e-4), IIP3 = Pin + (P_fund - P_IM3)/2 per level; IM3 at 3.35 / 3.65 GHz",
            "levels": rows, "iip3_dbm": rows[0]["iip3_dbm"], "iip3_spread_dbm": max(r["iip3_dbm"] for r in rows) - min(r["iip3_dbm"] for r in rows)}


# ---------------------------------------------------------------------------------------------- inductor sensitivity
def sens(p):
    base, _ = lna.eval_spec(p)
    rows = {"nominal": base["meas"]}
    for k in ("lg_nH", "ls_nH", "ld_nH"):
        for s in (0.9, 1.1):
            q = dict(p)
            q[k] = p[k] * s
            r, _ = lna.eval_spec(q)
            rows[f"{k[:2]}_{'+' if s > 1 else '-'}10pct"] = r["meas"]
    for s in (0.9, 1.1):
        q = dict(p)
        for k in ("lg_nH", "ls_nH", "ld_nH"):
            q[k] = p[k] * s
        r, _ = lna.eval_spec(q)
        rows[f"all_{'+' if s > 1 else '-'}10pct"] = r["meas"]
    return {k: {x: v.get(x) for x in ("s11w", "s11c", "s21c", "nf35", "mumin", "id_ma")} for k, v in rows.items()}


# ---------------------------------------------------------------------------------------------- curves for the plots
CURVE_CTL = """.control
{opblk}
sp dec 40 0.5G 10G 1
let fr = frequency
let s11r = real(s_1_1)
let s11i = imag(s_1_1)
let s21db = db(s_2_1)
let s22r = real(s_2_2)
let s22i = imag(s_2_2)
let nfdb = real(nf)
let nfmindb = real(nfmin)
wrdata c1.txt s11r s11i s21db s22r s22i nfdb nfmindb
sp dec 60 0.1G 20G 0
let s11 = s_1_1
let s12 = s_1_2
let s21 = s_2_1
let s22 = s_2_2
let delta = s11*s22 - s12*s21
let mu = real((1 - abs(s11)*abs(s11)) / (abs(s22 - delta*conj(s11)) + abs(s12*s21)))
let s21d = db(s21)
let s12d = db(s12)
wrdata c2.txt mu s21d s12d
.endc
"""

BAND_CTL = """.control
{opblk}
sp lin 41 3.0G 4.0G 1
let s11db = db(s_1_1)
let s21db = db(s_2_1)
let nfdb = real(nf)
wrdata c3.txt s11db s21db nfdb
.endc
"""


def _band(args):
    p, c = args
    head, _ = lna.tb(p, "spec")
    out, data = lab.run_local(head + BAND_CTL.format(opblk=lna.op_gm_block(lna.GAMMA)), c, files=("c3.txt",))
    a = np.array([[float(x) for x in l.split()] for l in data["c3.txt"].strip().split("\n")])
    return c, a[:, [1, 3, 5]]


def curves(p):
    head, _ = lna.tb(p, "spec")
    out, d = lab.run_local(head + CURVE_CTL.format(opblk=lna.op_gm_block(lna.GAMMA)), files=("c1.txt", "c2.txt"))
    parse = lambda s: np.array([[float(x) for x in l.split()] for l in s.strip().split("\n")])
    c1, c2 = parse(d["c1.txt"]), parse(d["c2.txt"])
    f1, f2 = c1[:, 0], c2[:, 0]
    with mp.Pool(8) as pool:
        bands = dict(pool.map(_band, [(p, c["name"]) for c in sim.ALL_CORNERS]))
    names = sorted(bands)
    np.savez_compressed(CH / "data" / "ch3_curves.npz", f1=f1, s11r=c1[:, 1], s11i=c1[:, 3], s21db=c1[:, 5], s22r=c1[:, 7], s22i=c1[:, 9],
                        nf=c1[:, 11], nfmin=c1[:, 13], f2=f2, mu=c2[:, 1], s21d=c2[:, 3], s12d=c2[:, 5],
                        band_f=np.linspace(3e9, 4e9, 41), band_names=np.array(names),
                        band=np.stack([bands[n] for n in names]))


def main():
    p = final_params()
    res = {}
    r, info = corners(p)
    res["corners"] = r
    typ, _ = lna.eval_spec(p)
    res["typ_tt27"] = typ["meas"]
    res["nf_gamma_sensitivity_tt27"] = {str(g): lna.eval_spec(p, gam=g)[0]["meas"]["nf35"] for g in (2 / 3, 1.0, 1.5)}
    res["nf_method_check"] = nf_method_check()
    res["noise_budget_tt27"] = noise_budget(p)
    res["soa"] = soa(p)
    sw = {}
    for lv in (-40.0, -35.0, -32.0, -30.0, -27.0, -25.0, -22.0, -20.0):
        s_ = res["soa"] if lv == -20.0 else soa(p, lv)
        wq = max(s_["peak_abs_terminal_voltage_worst_V"].items(), key=lambda kv: kv[1]["V"])
        sw[str(lv)] = {"max_V": s_["max_terminal_or_pair_V"], "worst_quantity": wq[0], "worst_corner": wq[1]["corner"],
                       "swsoa_total": s_["swsoa_total"]}
    ok = [float(k) for k, v in sw.items() if v["max_V"] <= 1.5 and v["swsoa_total"] == 0]
    res["soa_sweep"] = {"levels_dbm": sw, "max_safe_input_dbm_for_1p5V_and_zero_warnings": max(ok) if ok else None}
    res["iip3"] = iip3(p)
    res["inductor_sensitivity_tt27"] = sens(p)
    curves(p)
    res["device_info"] = info
    res["final_params"] = {k: v for k, v in p.items() if k != "snap"}
    lab.json_update("lna", res)
    print(json.dumps({k: res[k] for k in ("typ_tt27", "nf_gamma_sensitivity_tt27")}))
    print(json.dumps({k: v for k, v in r.items() if k != "per_corner"}))
    print(json.dumps({"nfchk": res["nf_method_check"], "budget": res["noise_budget_tt27"], "soa": {k: res["soa"][k] for k in ("max_terminal_or_pair_V", "swsoa_total")},
                      "iip3": res["iip3"]["levels"]}))


if __name__ == "__main__":
    main()
