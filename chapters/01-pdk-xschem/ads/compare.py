#!/usr/bin/env python3
"""ngspice (OSDI psp103, WSL) vs ADS 2025 (Route A: PDK PSP103VA Verilog-A; Route B: built-in psp103).

Run with ADS Python (see run_ads_compare.ps1):   python compare.py [--reuse-ng] [--quick]
Outputs: data/ads_compare.json, data/psp_param_diff.json, img/*.png

Test matrix (docs/PLAN.md 9 step 4 + review table 9.1):
  T0  op-variable / local-parameter equivalence (242 PSP op variables incl. lp_* at T1)
  T1  single point lv w=10u l=0.13u ng=2 VGS=VDS=0.6 (+ m=2)
  T2  Id-VGS (VDS 0.6; lv and hv) and Id-VDS family: Id, gm (only Id > 1 nA)
  T3  S/Y 1 MHz..1 THz (ideal 1 H / 1 F bias tee, 50 ohm ports): gm@1MHz, Cgg@100MHz, fT(|h21|=1), S error 0.1-100 GHz
  T4  transplant cases 1 (hv), 2a, 2b (lv): all op variables
  T5  pmos sign convention check (report only)
Acceptance (Route A, 9.1 row 9): Id, gm < 0.01 %, S <= 0.05 dB / 0.5 deg, fT < 0.5 %.  Route B: report only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("PYTHONUTF8", "1")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import adsrun as A  # noqa: E402
import ng2ads_psp as N  # noqa: E402

REPO_CH = HERE.parent
DATA = HERE / "data"
IMG = HERE / "img"
NETS = HERE / "netlists"
WORK = HERE / "work"

OPTIONS = "Options Temp=27 Tnom=27 Gmin=1e-12"
HEADLINE = ["ids", "gm", "gds", "gmb", "vth", "vdss", "cgg", "cgs", "cgd", "cgb", "cgsol", "cgdol", "cdd",
            "ide", "ige", "ise", "ibe"]
TH = {"id_gm_rel": 1e-4, "s_db": 0.05, "s_deg": 0.5, "ft_rel": 5e-3}
ACC_REL_FLOOR = 1e-9      # Id threshold for sweep points (A): 1 nA


# ---------------------------------------------------------------- spec
def case(dev, w, l, ng, m, vgs, vds, ac=True, note=""):
    return {"dev": dev, "w": w, "l": l, "ng": ng, "m": m, "vgs": vgs, "vds": vds, "ac": ac, "note": note}


def build_spec(quick=False):
    tp = {c["case"]: c for c in json.loads((REPO_CH / "data" / "transplant.json").read_text(encoding="utf-8"))}
    cases = {
        "T1": case("sg13_lv_nmos", 10e-6, 0.13e-6, 2, 1, 0.6, 0.6, note="ch1 example"),
        "T1_m2": case("sg13_lv_nmos", 10e-6, 0.13e-6, 2, 2, 0.6, 0.6, note="m=2"),
    }
    for k in ("1", "2a", "2b"):
        c = tp[k]
        cases[f"T4_{k}"] = case(c["dev"], c["w_inst_um"] * 1e-6, c["l_um"] * 1e-6, c["ng"], c["m"], c["vgs"], c["vds"],
                                note=c["note"])
    for vg in (0.4, 0.5, 0.8, 1.0):
        cases[f"T3_vg{vg}"] = case("sg13_lv_nmos", 10e-6, 0.13e-6, 2, 1, vg, 0.6, note="fT vs bias")
    cases["T5_pmos"] = case("sg13_lv_pmos", 10e-6, 0.13e-6, 2, 1, -0.6, -0.6, note="pmos sign convention")
    sweeps = {
        "idvg_lv": {"dev": "sg13_lv_nmos", "w": 10e-6, "l": 0.13e-6, "ng": 2, "m": 1, "var": "vg", "start": 0, "stop": 1.2,
                    "step": 0.01, "vds": 0.6, "vgs": 0},
        "idvg_hv": {"dev": "sg13_hv_nmos", "w": 100e-6, "l": 0.45e-6, "ng": 10, "m": 2, "var": "vg", "start": 0,
                    "stop": 1.8, "step": 0.01, "vds": 0.85, "vgs": 0},
    }
    for vg in (0.4, 0.6, 0.8, 1.0):
        sweeps[f"idvd_lv_vg{vg}"] = {"dev": "sg13_lv_nmos", "w": 10e-6, "l": 0.13e-6, "ng": 2, "m": 1, "var": "vd",
                                     "start": 0, "stop": 1.2, "step": 0.01, "vgs": vg, "vds": 0}
    if quick:
        for k in list(cases):
            if k.startswith("T3_vg") and k != "T3_vg0.8":
                del cases[k]
        for k in list(sweeps):
            if k.startswith("idvd") and k != "idvd_lv_vg0.6":
                del sweeps[k]
    return {"cases": cases, "sweeps": sweeps}


# ---------------------------------------------------------------- ngspice (WSL)
def wsl_path(p: Path) -> str:
    s = str(p).replace("\\", "/")
    return "/mnt/" + s[0].lower() + s[2:]


def run_ngspice_ref(spec: dict, out: Path):
    sp = WORK / "ng_spec.json"
    sp.write_text(json.dumps(spec), encoding="utf-8")
    cmd = ["wsl", "--cd", wsl_path(REPO_CH.parent), "-e", "bash", "-lc",
           f"python3 '{wsl_path(HERE)}/ng_ref.py' '{wsl_path(sp)}' '{wsl_path(out)}'"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not out.exists():
        raise SystemExit("ng_ref failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])


# ---------------------------------------------------------------- ADS side
def sub_text(dev: str, route: str, variant: str = "") -> str:
    s = (NETS / f"{dev}_{route}.net").read_text(encoding="ascii")
    if variant.startswith("version="):
        s = re.sub(r"(model mdl_\w+ psp103 Gender=[-+]?1)", r"\1 " + variant, s)
    return s


def inst_line(c: dict) -> str:
    return f"{c['dev']}:X1 d g 0 0 w={c['w']!r} l={c['l']!r} ng={c['ng']} m={c['m']}"


def netlist_op_sp(c: dict, sub: str, lval: float = 1.0) -> str:
    return f"""{OPTIONS}
{sub}
{inst_line(c)}
vgv={c['vgs']!r}
vdv={c['vds']!r}
V_Source:VG vg 0 Type="V_DC" Vdc=vgv V
V_Source:VD vd 0 Type="V_DC" Vdc=vdv V
L:LG vg g L={lval!r} H R=0 Ohm
L:LD vd d L={lval!r} H R=0 Ohm
C:CG pg g C=1 F
C:CD pd d C=1 F
Port:P1 pg 0 Num=1 Z=50 Ohm Noise=no
Port:P2 pd 0 Num=2 Z=50 Ohm Noise=no
DC:DC1 DevOpPtLevel=2
SweepPlan: spp Start=1e6 Stop=1e12 Dec=40
S_Param:SP1 CalcS=yes CalcNoise=no SweepVar="freq" SweepPlan="spp" DevOpPtLevel=0
"""


def netlist_op_only(c: dict, sub: str) -> str:
    return f"""{OPTIONS}
{sub}
{inst_line(c)}
V_Source:VG g 0 Type="V_DC" Vdc={c['vgs']!r} V
V_Source:VD d 0 Type="V_DC" Vdc={c['vds']!r} V
DC:DC1 DevOpPtLevel=2
"""


def netlist_sweep(sw: dict, sub: str) -> str:
    var = "vgv" if sw["var"] == "vg" else "vdv"
    return f"""{OPTIONS}
{sub}
{inst_line(sw)}
vgv={sw['vgs']!r}
vdv={sw['vds']!r}
V_Source:VG g 0 Type="V_DC" Vdc=vgv V
V_Source:VD d 0 Type="V_DC" Vdc=vdv V
SweepPlan: pl1 Start={sw['start']!r} Stop={sw['stop']!r} Step={sw['step']!r}
DC:DC1 DevOpPtLevel=2 SweepVar="{var}" SweepPlan="pl1"
"""


def op_frame(ds, tag="DC1"):
    for k in ds.keys():
        if k.startswith(tag + ".") and k.endswith("DC_DCOP") and ("PSP" in k.upper() or "psp" in k):
            return ds[k].to_dataframe()
    raise KeyError("no PSP DCOP in " + str(list(ds.keys())))


def ads_case(c: dict, route: str, tag: str, variant: str = "", with_sp=True, lval: float = 1.0) -> dict:
    sub = sub_text(c["dev"], route, variant)
    net = netlist_op_sp(c, sub, lval) if (with_sp and c.get("ac", True)) else netlist_op_only(c, sub)
    r = A.run(net, tag)
    if r["ds"] is None:
        return {"error": r["errors"] or r["exception"], "warnings": r["warnings"]}
    fr = op_frame(r["ds"])
    row = fr.iloc[0]
    op = {str(k): float(np.real(v)) for k, v in row.items() if isinstance(v, (int, float, np.floating, np.integer, complex))}
    out = {"op": op, "warnings": r["warnings"], "dir": r["dir"], "errors": r["errors"]}
    if with_sp and c.get("ac", True):
        sp = A.frame(r["ds"], "SP1.SP")
        f = sp.index.to_numpy(dtype=float)
        S = np.zeros((len(f), 2, 2), complex)
        for i in range(2):
            for j in range(2):
                S[:, i, j] = sp[f"S[{i + 1},{j + 1}]"].to_numpy()
        out["freq"] = f
        out["S"] = S
    return out


def ads_sweep(sw: dict, route: str, tag: str) -> dict:
    r = A.run(netlist_sweep(sw, sub_text(sw["dev"], route)), tag)
    if r["ds"] is None:
        return {"error": r["errors"] or r["exception"]}
    fr = op_frame(r["ds"])
    x = fr.index.get_level_values(0).to_numpy(dtype=float)
    res = {"x": x, "warnings": r["warnings"]}
    for k in fr.columns:
        try:
            res[str(k)] = np.real(fr[k].to_numpy())
        except Exception:  # noqa: BLE001
            pass
    return res


# ---------------------------------------------------------------- math helpers
def y_to_s(Y: np.ndarray, z0=50.0) -> np.ndarray:
    n = Y.shape[1]
    I = np.eye(n)
    return np.array([(I - z0 * y) @ np.linalg.inv(I + z0 * y) for y in Y])


def s_to_y(S: np.ndarray, z0=50.0) -> np.ndarray:
    n = S.shape[1]
    I = np.eye(n)
    return np.array([(1 / z0) * (I - s) @ np.linalg.inv(I + s) for s in S])


def ft_cross(f: np.ndarray, h: np.ndarray) -> float:
    """first |h21|=1 crossing from above, log-log linear interpolation"""
    h = np.abs(h)
    for k in range(1, len(f)):
        if h[k - 1] >= 1 > h[k]:
            lf0, lf1 = math.log(f[k - 1]), math.log(f[k])
            l0, l1 = math.log(h[k - 1]), math.log(h[k])
            return math.exp(lf0 + (0 - l0) * (lf1 - lf0) / (l1 - l0))
    return float("nan")


def ft_cross_lin(f: np.ndarray, h: np.ndarray) -> float:
    """same crossing, linear interpolation in (f, |h21|) like ngspice `meas ac ft when h21=1` (mos_quick)"""
    h = np.abs(h)
    for k in range(1, len(f)):
        if h[k - 1] >= 1 > h[k]:
            return float(f[k - 1] + (1 - h[k - 1]) * (f[k] - f[k - 1]) / (h[k] - h[k - 1]))
    return float("nan")


def small_signal(f: np.ndarray, Y: np.ndarray) -> dict:
    """mos_quick definitions: gm @1 MHz, Cgg @100 MHz, fT by |h21|=1 (h21 = Y21/Y11)"""
    k1 = int(np.argmin(abs(np.log(f / 1e6))))
    k2 = int(np.argmin(abs(np.log(f / 1e8))))
    gm = abs(Y[k1, 1, 0].real)
    cgg = abs(Y[k2, 0, 0].imag) / (2 * math.pi * f[k2])
    ft = ft_cross(f, Y[:, 1, 0] / Y[:, 0, 0])
    return {"gm_ac": gm, "cgg_ac": cgg, "ft": ft, "ft_lin": ft_cross_lin(f, Y[:, 1, 0] / Y[:, 0, 0]), "ft_formula": gm / (2 * math.pi * cgg), "f_gm": f[k1], "f_cgg": f[k2]}


def rel(a, b, floor=0.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return np.abs(a - b) / np.maximum(np.abs(b), floor if floor > 0 else 1e-300)


def errpair(a: float, b: float) -> dict:
    return {"ads": a, "ng": b, "abs": abs(a - b), "rel": abs(a - b) / abs(b) if b != 0 else (0.0 if a == 0 else float("inf"))}


def vth_cc(x, i, icc):
    x, i = np.abs(np.asarray(x)), np.abs(np.asarray(i))
    k = int(np.argmax(i >= icc))
    if i[k] < icc or k == 0:
        return float("nan")
    f = (math.log(icc) - math.log(i[k - 1])) / (math.log(i[k]) - math.log(i[k - 1]))
    return float(x[k - 1] + f * (x[k] - x[k - 1]))


def s_error(f, S_ads, S_ng, fmin=1e8, fmax=1e11):
    """max |dB| and |deg| difference over entries with |S|>1e-3 in [fmin,fmax]"""
    sel = (f >= fmin * 0.999) & (f <= fmax * 1.001)
    worst = {"db": 0.0, "deg": 0.0, "db_where": None, "deg_where": None}
    for i in range(2):
        for j in range(2):
            a, b = S_ads[sel, i, j], S_ng[sel, i, j]
            ok = (np.abs(a) > 1e-3) & (np.abs(b) > 1e-3)
            if not ok.any():
                continue
            db = np.abs(20 * np.log10(np.abs(a[ok]) / np.abs(b[ok])))
            dg = np.abs(np.degrees(np.angle(a[ok] / b[ok])))
            if db.max() > worst["db"]:
                worst["db"], worst["db_where"] = float(db.max()), f"S{i + 1}{j + 1}"
            if dg.max() > worst["deg"]:
                worst["deg"], worst["deg_where"] = float(dg.max()), f"S{i + 1}{j + 1}"
    return worst


# ---------------------------------------------------------------- environment probe
def env_probe() -> dict:
    A.prepare_veriloga(WORK / "pdk" / "psp103", {"SIMPROBE.va": '''`include "disciplines.vams"
module SIMPROBE(o1,o2,o3);
  inout o1,o2,o3; electrical o1,o2,o3;
  analog begin
    V(o1) <+ $simparam("gmin", -1.0);
    V(o2) <+ $temperature;
    V(o3) <+ $simparam("tnom", -1.0);
  end
endmodule
'''})
    res = {}
    for tag, opt in (("pinned_gmin1e-12", OPTIONS), ("default_options_temp27", "Options Temp=27 Tnom=27"),
                     ("gmin1e-9_(control)", "Options Temp=27 Tnom=27 Gmin=1e-9")):
        net = f"""{opt}
SIMPROBE:P1 o1 o2 o3
R:R1 o1 0 R=1 MOhm
R:R2 o2 0 R=1 MOhm
R:R3 o3 0 R=1 MOhm
DC:DC1
"""
        r = A.run(net, "probe_" + tag)
        if r["ds"] is None:
            res[tag] = {"error": r["errors"] or str(r["exception"])[:300]}
            continue
        fr = A.frame(r["ds"], "DC1.DC")
        res[tag] = {"simparam_gmin": float(fr["o1"].iloc[0]), "temperature_K": float(fr["o2"].iloc[0]),
                    "simparam_tnom": float(fr["o3"].iloc[0]), "options": opt}
    (VA := A.VA_DIR / "SIMPROBE.va").unlink(missing_ok=True)
    return res


# ---------------------------------------------------------------- main compare
def compare_case(name, c, ng, ads, route):
    """returns dict with op / terminal / small-signal comparison for one case"""
    out = {"route": route, "case": name, "geom": {k: c[k] for k in ("dev", "w", "l", "ng", "m", "vgs", "vds")}}
    if "op" not in ads:
        out["error"] = str(ads.get("error"))
        return out
    nop, aop = ng["op"], ads["op"]
    head = {}
    for k in HEADLINE:
        if k in nop and k in aop:
            head[k] = errpair(aop[k], nop[k])
    out["headline"] = head
    common = [k for k in nop if k in aop]
    # relative error with an absolute floor of 1e-18 (SI units): leakage-type currents of ~1e-21 A are numerical noise
    rels = {k: abs(aop[k] - nop[k]) / max(abs(nop[k]), 1e-18) for k in common}
    lp = {k: v for k, v in rels.items() if k.startswith("lp_")}
    out["opvars"] = {"n_ng": len(nop), "n_ads": len(aop), "n_common": len(common),
                     "max_rel_all": max(rels.values()) if rels else 0.0,
                     "worst5": sorted(rels.items(), key=lambda kv: -kv[1])[:5],
                     "n_lp": len(lp), "max_rel_lp": max(lp.values()) if lp else None,
                     "n_rel_gt_1e-6": sum(1 for v in rels.values() if v > 1e-6),
                     "only_in_ng": sorted(set(nop) - set(aop))[:40], "only_in_ads": sorted(set(aop) - set(nop))[:40]}
    if "freq" in ng and "S" in ads:
        f = np.array(ng["freq"])
        Yn = np.array(ng["Y"]["re"]) + 1j * np.array(ng["Y"]["im"])
        Sn = y_to_s(Yn)
        Sa = ads["S"]
        fa = ads["freq"]
        assert len(fa) == len(f) and np.allclose(np.log(fa), np.log(f), atol=1e-6), "frequency grid mismatch"
        Ya = s_to_y(Sa)
        ssn, ssa = small_signal(f, Yn), small_signal(f, Ya)
        out["small_signal"] = {k: errpair(ssa[k], ssn[k]) for k in ("gm_ac", "cgg_ac", "ft", "ft_lin", "ft_formula")}
        out["S_err_0p1_100GHz"] = s_error(f, Sa, Sn)
        out["S_err_full_band"] = s_error(f, Sa, Sn, 1e6, 1e12)
        out["_arrays"] = {"f": f, "h21_ng": np.abs(Yn[:, 1, 0] / Yn[:, 0, 0]), "h21_ads": np.abs(Ya[:, 1, 0] / Ya[:, 0, 0]),
                          "Sn": Sn, "Sa": Sa}
    return out


def compare_sweep(name, sw, ng, ads, route):
    out = {"route": route, "sweep": name}
    if "ids" not in ads:
        out["error"] = str(ads.get("error"))
        return out
    x_ng, x_ads = np.array(ng["x"]), ads["x"]
    n = min(len(x_ng), len(x_ads))
    assert len(x_ng) == len(x_ads) and np.allclose(x_ng, x_ads, atol=1e-9), f"sweep grid mismatch {len(x_ng)} {len(x_ads)}"
    ids_n, ids_a = np.array(ng["ids"]), ads["ids"]
    sel = np.abs(ids_n) > ACC_REL_FLOOR
    out["n_points"], out["n_points_gt_1nA"] = int(len(x_ng)), int(sel.sum())
    for k in ("ids", "gm", "gds"):
        a, b = ads[k], np.array(ng[k])
        r = rel(a, b)
        out[k] = {"max_rel_gt_1nA": float(r[sel].max()) if sel.any() else None,
                  "max_abs": float(np.abs(a - b).max()), "max_abs_gt_1nA": float(np.abs(a - b)[sel].max()) if sel.any() else None,
                  "at_x": float(x_ng[sel][int(np.argmax(r[sel]))]) if sel.any() else None}
    # terminal drain current ide vs ngspice i(vd) (sign: i(vd) is minus the current into the drain)
    idn = -np.array(ng["i_vd"])
    out["ide_vs_i(vd)"] = {"max_rel_gt_1nA": float(rel(ads["ide"], idn)[sel].max())}
    if sw["var"] == "vg":
        icc = 100e-9 * sw["w"] * sw["m"] / sw["l"]
        out["vth_cc"] = errpair(vth_cc(x_ads, ids_a, icc), vth_cc(x_ng, ids_n, icc))
    out["_arrays"] = {"x": x_ng, "ids_ng": ids_n, "ids_ads": ids_a, "gm_ng": np.array(ng["gm"]), "gm_ads": ads["gm"]}
    return out


def strip_arrays(o):
    if isinstance(o, dict):
        return {k: strip_arrays(v) for k, v in o.items() if k != "_arrays"}
    if isinstance(o, list):
        return [strip_arrays(v) for v in o]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


def param_diff(route_warn: dict) -> dict:
    """card parameters vs ADS built-in psp103 (from netlist warnings)"""
    flat = json.loads((DATA / "psp_flat_cards.json").read_text(encoding="utf-8"))
    res = {}
    for dev, warns in route_warn.items():
        card = [p["name"] for p in flat[dev]["params"]]
        ign = sorted({m.group(1) for w in warns for m in [re.search(r"`(\w+)' is not a valid parameter for psp103 models", w)] if m})
        inst_ign = sorted({m.group(1) for w in warns for m in [re.search(r"`(\w+)' is not a valid parameter for an instance", w)] if m})
        res[dev] = {"n_card_params": len(card), "n_ignored_model_params": len(ign), "ignored_model_params": ign,
                    "ignored_instance_params": inst_ign, "n_accepted": len(card) - len(ign),
                    "other_warnings": [w for w in warns if "is not a valid parameter" not in w]}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse-ng", action="store_true", help="reuse work/ng_ref.json if present")
    ap.add_argument("--quick", action="store_true", help="fewer cases (debug)")
    a = ap.parse_args()
    for d in (DATA, IMG, WORK):
        d.mkdir(parents=True, exist_ok=True)

    # 0. converter + VA staging
    subprocess.run([sys.executable, str(HERE / "ng2ads_psp.py")], check=True, capture_output=True)
    A.prepare_veriloga(WORK / "pdk" / "psp103")
    spec = build_spec(a.quick)
    ngf = WORK / "ng_ref.json"
    if not (a.reuse_ng and ngf.exists()):
        print("ngspice reference ...", flush=True)
        run_ngspice_ref(spec, ngf)
    ng = json.loads(ngf.read_text(encoding="utf-8"))

    # cross-check of the fresh ngspice numbers against the existing chapter-1 results
    ch1 = json.loads((REPO_CH / "data" / "ch1_results.json").read_text(encoding="utf-8"))["op_points"]["ihp_lv_nmos_example"]
    t1 = ng["cases"]["T1"]
    Yn = np.array(t1["Y"]["re"]) + 1j * np.array(t1["Y"]["im"])
    ssn = small_signal(np.array(t1["freq"]), Yn)
    cross = {"ch1_results.json": {"id_uA": ch1["id_uA"], "fresh_id_uA": t1["op"]["ids"] * 1e6,
                                  "vth_op_mV": ch1["vth_op_mV"], "fresh_vth_op_mV": t1["op"]["vth"] * 1e3,
                                  "gm_op_mS": ch1["gm_op_mS"], "fresh_gm_mS": t1["op"]["gm"] * 1e3,
                                  "gds_uS": ch1["gds_uS"], "fresh_gds_uS": t1["op"]["gds"] * 1e6,
                                  "ft_ac_GHz": ch1["ft_ac_GHz"], "fresh_ft_GHz_loglog": ssn["ft"] / 1e9, "fresh_ft_GHz_linear_interp(meas-like)": ssn["ft_lin"] / 1e9,
                                  "cgg_ac_fF": ch1["cgg_ac_fF"], "fresh_cgg_ac_fF": ssn["cgg_ac"] * 1e15,
                                  "cgg_op_fF_(incl overlap)": ch1["cgg_op_fF"],
                                  "fresh_cgg+cgsol+cgdol_fF": (t1["op"]["cgg"] + t1["op"]["cgsol"] + t1["op"]["cgdol"]) * 1e15}}
    tp = {c["case"]: c for c in json.loads((REPO_CH / "data" / "transplant.json").read_text(encoding="utf-8"))}
    for k in ("1", "2a", "2b"):
        n = ng["cases"][f"T4_{k}"]
        Y = np.array(n["Y"]["re"]) + 1j * np.array(n["Y"]["im"])
        s = small_signal(np.array(n["freq"]), Y)
        cross[f"transplant_case_{k}"] = {"id_mA": [tp[k]["id_mA"], n["op"]["ids"] * 1e3], "gm_mS": [tp[k]["gm_mS"], n["op"]["gm"] * 1e3],
                                         "ft_GHz": [tp[k]["ft_GHz"], s["ft"] / 1e9], "pair": "[transplant.json, fresh]"}

    results = {"routes": {}}
    allwarn = {}
    for route in "AB":
        R = {"cases": {}, "sweeps": {}}
        for name, c in spec["cases"].items():
            tag = f"{route}_{name}"
            ads = ads_case(c, route, tag)
            allwarn.setdefault(route, []).extend(ads.get("warnings", []))
            R["cases"][name] = compare_case(name, c, ng["cases"][name], ads, route)
            R["cases"][name]["ads_warnings"] = sorted(set(ads.get("warnings", [])))
            print(route, name, "done", flush=True)
        for name, sw in spec["sweeps"].items():
            ads = ads_sweep(sw, route, f"{route}_{name}")
            R["sweeps"][name] = compare_sweep(name, sw, ng["sweeps"][name], ads, route)
            print(route, name, "done", flush=True)
        results["routes"][route] = R

    # Route B version gate + per-device parameter diff
    gate = {}
    c = spec["cases"]["T1"]
    for var in ("", "version=103.82", "version=103.6", "version=103.11"):
        ads = ads_case(c, "B", "Bver_" + (var or "default").replace("=", "_"), var, with_sp=False)
        if "op" in ads:
            ign = sorted({m.group(1) for w in ads["warnings"] for m in [re.search(r"`(\w+)' is not a valid parameter", w)] if m})
            gate[var or "(default)"] = {"ids": ads["op"]["ids"], "gm": ads["op"]["gm"], "cgg": ads["op"]["cgg"],
                                        "dids_vs_default": None, "rel_ids_vs_default": None, "n_ignored_params": len(ign),
                                        "ignored_beyond_SOA": [x for x in ign if x not in ("swsoa",) and not x.endswith("_max")],
                                        "model_name_in_warning": next((re.search(r"for (\w+) models", w).group(1) for w in ads["warnings"] if "for psp103" in w), None),
                                        "other_warnings": [w for w in sorted(set(ads["warnings"])) if "not a valid parameter" not in w]}
        else:
            gate[var or "(default)"] = {"error": str(ads.get("error"))}
    base = gate["(default)"].get("ids")
    for v in gate.values():
        if "ids" in v and base:
            v["dids_vs_default"] = abs(v["ids"] - base)
            v["rel_ids_vs_default"] = abs(v["ids"] - base) / base
    dw = {}
    for dev in N.DEVS:
        cc = case(dev, 10e-6, 0.13e-6 if "lv" in dev else 0.45e-6, 2, 1, 0.6 if "nmos" in dev else -0.6, 0.6 if "nmos" in dev else -0.6,
                  ac=False)
        ads = ads_case(cc, "B", "Bdiff_" + dev, with_sp=False)
        dw[dev] = ads.get("warnings", []) + ([str(ads.get("error"))] if "error" in ads else [])
    pdiff = param_diff(dw)
    # Route A model warnings per device (compile/instance)
    wa = {}
    for dev in N.DEVS:
        cc = case(dev, 10e-6, 0.13e-6 if "lv" in dev else 0.45e-6, 2, 1, 0.6 if "nmos" in dev else -0.6, 0.6 if "nmos" in dev else -0.6,
                  ac=False)
        ads = ads_case(cc, "A", "Adiff_" + dev, with_sp=False)
        wa[dev] = sorted(set(ads.get("warnings", []))) + ([str(ads.get("error"))] if "error" in ads else [])
    (DATA / "psp_param_diff.json").write_text(json.dumps({"route_B_builtin_psp103": pdiff, "route_A_VA_warnings": wa}, indent=1),
                                              encoding="utf-8")

    probe = env_probe()

    # bias-tee artifact: a 1 H choke shunts the gate with 1/(w L) -> relative Cgg error ~ 1/(w^2 L Cgg) at 100 MHz
    bt = {}
    c1 = spec["cases"]["T1"]
    f_ng = np.array(ng["cases"]["T1"]["freq"])
    Yn = np.array(ng["cases"]["T1"]["Y"]["re"]) + 1j * np.array(ng["cases"]["T1"]["Y"]["im"])
    ssn = small_signal(f_ng, Yn)
    for lv in (1.0, 1e4):
        ads = ads_case(c1, "A", f"A_T1_L{lv:g}", lval=lv)
        ssa = small_signal(f_ng, s_to_y(ads["S"]))
        w = 2 * math.pi * 1e8
        bt[f"L={lv:g}H"] = {"cgg_ac_rel": abs(ssa["cgg_ac"] - ssn["cgg_ac"]) / ssn["cgg_ac"],
                            "predicted_1/(w^2 L Cgg)": 1 / (w * w * lv * ssn["cgg_ac"]),
                            "gm_ac_rel": abs(ssa["gm_ac"] - ssn["gm_ac"]) / ssn["gm_ac"],
                            "ft_rel": abs(ssa["ft"] - ssn["ft"]) / ssn["ft"]}

    # --- acceptance
    acc = {}
    for route in "AB":
        R = results["routes"][route]
        id_gm_pts = []
        for nm, cs in R["cases"].items():
            h = cs.get("headline", {})
            for k in ("ids", "gm"):
                if k in h and abs(h[k]["ng"]) > ACC_REL_FLOOR:
                    id_gm_pts.append(h[k]["rel"])
        sw_rel = [s[k]["max_rel_gt_1nA"] for s in R["sweeps"].values() for k in ("ids", "gm") if s.get(k) and s[k]["max_rel_gt_1nA"] is not None]
        sdb = [cs["S_err_0p1_100GHz"]["db"] for cs in R["cases"].values() if "S_err_0p1_100GHz" in cs]
        sdg = [cs["S_err_0p1_100GHz"]["deg"] for cs in R["cases"].values() if "S_err_0p1_100GHz" in cs]
        ftr = [cs["small_signal"]["ft"]["rel"] for cs in R["cases"].values() if "small_signal" in cs]
        m = {"id_gm_rel_points_max": max(id_gm_pts) if id_gm_pts else None, "id_gm_rel_sweeps_max": max(sw_rel) if sw_rel else None,
             "S_dB_max": max(sdb) if sdb else None, "S_deg_max": max(sdg) if sdg else None, "ft_rel_max": max(ftr) if ftr else None}
        idgm = max(x for x in (m["id_gm_rel_points_max"], m["id_gm_rel_sweeps_max"]) if x is not None)
        m["pass"] = {"id_gm<0.01%": bool(idgm < TH["id_gm_rel"]), "S<=0.05dB": bool(m["S_dB_max"] <= TH["s_db"]),
                     "S<=0.5deg": bool(m["S_deg_max"] <= TH["s_deg"]), "ft<0.5%": bool(m["ft_rel_max"] < TH["ft_rel"])}
        m["id_gm_rel_max_all"] = idgm
        m["all_pass"] = all(m["pass"].values())
        m["acceptance_applies"] = route == "A"
        acc[route] = m

    m2 = {}
    for route in "AB":
        h1 = results["routes"][route]["cases"]["T1"]["headline"]
        h2 = results["routes"][route]["cases"]["T1_m2"]["headline"]
        m2[route] = {k: h2[k]["ads"] / h1[k]["ads"] for k in ("ids", "gm", "cgg", "ide")}
    m2["ngspice"] = {k: ng["cases"]["T1_m2"]["op"][k] / ng["cases"]["T1"]["op"][k] for k in ("ids", "gm", "cgg", "ide")}

    # --- summary versions
    ver = {"ads_install": os.environ["HPEESOF_DIR"], "ads": A.ads_version(),
           "ads_log_head": next((ln.strip() for ln in (WORK / "runs" / "A_T1" / "sim.log").read_text(errors="replace").splitlines()
                                 if "hpeesofsim" in ln), ""),
           "simkit": next((ln.strip() for ln in (WORK / "runs" / "B_T1" / "sim.log").read_text(errors="replace").splitlines()
                           if "SiMKit" in ln and "release" in ln), ""),
           "ngspice": ng["ngspice"], "pdk_commit": ng["pdk_commit"], "va_version": "PSP 103.8.2 (releasenotesPSP103.8.2.txt)",
           "card_level": "103.6", "ads_builtin_psp103_simulates": "103.11 (PSP.html)"}
    def uniq(ws):
        u = sorted(set(ws))
        return [x for x in u if not any(y != x and y.startswith(x) for y in u)]
    all_warn = {r: uniq(w) for r, w in allwarn.items()}
    final = {"versions": ver, "environment": {"ads_options": OPTIONS, "ads_probe": probe,
                                             "ngspice": "TEMP=27 TNOM=27 (log), gmin = ngspice default 1e-12 (not probed: openvaf crashes compiling the probe module)",
                                             "card_tr": 27.0, "card_trj": 21.0},
             "thresholds": TH, "acceptance": acc, "route_B_version_gate": gate, "param_diff": pdiff,
             "crosscheck_vs_existing_json": cross, "m2_over_m1_ratio": m2, "bias_tee_artifact_T1_routeA": bt, "warnings_unique": all_warn,
             "results": strip_arrays(results)}
    (DATA / "ads_compare.json").write_text(json.dumps(final, indent=1, default=float), encoding="utf-8")
    print(json.dumps(acc, indent=1))
    try:
        import make_figs
        make_figs.make(results, spec, ng)
    except Exception as e:  # noqa: BLE001
        print("figures failed:", repr(e))


if __name__ == "__main__":
    main()
