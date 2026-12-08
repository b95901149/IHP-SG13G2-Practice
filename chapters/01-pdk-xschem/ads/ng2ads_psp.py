#!/usr/bin/env python3
"""IHP SG13G2 PSP103 ngspice subckt + model card  ->  ADS netlist (rfmode=0, pre_layout=1).

What is converted (spec: docs/PLAN.md section 9 + review table 9.1):
  * corner scalars: `.lib mos_tt` of cornerMOS{lv,hv}.lib is evaluated and substituted into the card
    (e.g. vfbo='-0.94312*sg13g2_lv_nmos_vfbo' -> a number);
  * everything that depends on subckt parameters (w, l, ng, pre_layout) stays an ADS expression
    *inside* the ADS subcircuit (dlq, lov, iginvlw, cfrw, rbulko, rwello, rjunso, rjundo);
  * the wrapper: as/ad/ps/pd from ng odd/even (z1, z2, wmin), nf=ng, mult=m, ngcon=2, dta=trise,
    delvto=0, factuo=1;  rfmode=1 (PSPNQS103VA) and pre_layout=0 are NOT converted (pre_layout is
    kept as a live parameter, default 1).
Routes:  A = PDK Verilog-A module PSP103VA compiled by ADS (model code identical to ngspice/OSDI),
         B = ADS built-in psp103 (SiMKit, "103.11").

Usage:  python ng2ads_psp.py [--out netlists]      (any Python 3; no ADS needed)
Writes  netlists/<dev>_<A|B>.net  and  data/psp_param_table.json (card parameter inventory).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDK_MODELS = HERE / "work" / "pdk" / "models"     # snapshot copied from the PDK by run_ads_compare.ps1

DEVS = {
    # name: (corner file, parm file, card name, type)
    "sg13_lv_nmos": ("cornerMOSlv.lib", "sg13g2_moslv_parm.lib", "sg13g2_lv_nmos_psp", +1),
    "sg13_hv_nmos": ("cornerMOShv.lib", "sg13g2_moshv_parm.lib", "sg13g2_hv_nmos_psp", +1),
    "sg13_lv_pmos": ("cornerMOSlv.lib", "sg13g2_moslv_parm.lib", "sg13g2_lv_pmos_psp", -1),
    "sg13_hv_pmos": ("cornerMOShv.lib", "sg13g2_moshv_parm.lib", "sg13g2_hv_pmos_psp", -1),
}
SUBCKT_PARAMS = {"w": "0.35e-6", "l": "0.34e-6", "ng": "1", "m": "1", "trise": "0", "z1": "0.34e-6",
                 "z2": "0.38e-6", "wmin": "0.15e-6", "pre_layout": "1", "as_": "0", "ad_": "0",
                 "ps_": "0", "pd_": "0"}   # as/ad/ps/pd renamed: `as_` etc (avoid ADS keywords)
# NOTE: swsoa / vgs_max .. vsb_max (safe-operating-area) ARE parameters of the PDK VA (accepted silently by ADS
# route A) but are NOT known to the ADS built-in psp103 (route B warns and ignores them; no effect on results).

# ---------------------------------------------------------------- ngspice -> ADS expression table
# (documented in docs/MODEL_EXTRACTION_ngspice_to_ADS.md)
def ng2ads_expr(e: str) -> str:
    e = e.strip().strip("'").strip()
    e = e.replace("**", "^")
    e = re.sub(r"\+\s*-", "-", e)           # 1+-2.1e-8/w -> 1-2.1e-8/w  (valid in both, avoids '+-')
    e = re.sub(r"--", "+", e)
    e = re.sub(r"\s+", "", e)               # ADS netlist tokens must not contain blanks
    return e


NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def fnum(x: float) -> str:
    return repr(float(x))


def parse_corner(text: str, corner: str) -> dict[str, float]:
    m = re.search(rf"(?is)^\s*\.lib\s+{re.escape(corner)}\s*$(.*?)^\s*\.endl\s+{re.escape(corner)}\s*$", text, re.M)
    if not m:
        raise SystemExit(f"corner {corner} not found")
    out = {}
    for pm in re.finditer(r"(?im)^\s*\.param\s+(\w+)\s*=\s*(\S+)", m.group(1)):
        out[pm.group(1).lower()] = float(pm.group(2))
    return out


def parse_card(text: str, name: str) -> list[tuple[str, str]]:
    """Ordered (param, raw value) pairs of `.model <name> psp103va ...` incl. continuation lines."""
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if re.match(rf"(?i)\.model\s+{re.escape(name)}\s", l))
    body = []
    for l in lines[start:]:
        if l.startswith(".model") and body:
            break
        if l.startswith("*") or (not l.strip() and body):
            break
        if l.startswith("+") or not body:
            body.append(l.lstrip("+"))
        else:
            break
    s = " ".join(body)
    s = re.sub(rf"(?i)^\.model\s+{re.escape(name)}\s+\w+", "", s)
    pairs = []
    for m in re.finditer(r"([A-Za-z_]\w*)\s*=\s*('[^']*'|[^\s']+)", s):
        pairs.append((m.group(1).lower(), m.group(2)))
    return pairs


def subst(expr: str, scal: dict[str, float]) -> str:
    """replace corner-scalar identifiers by their numbers"""
    def rep(mm):
        k = mm.group(0).lower()
        return f"({fnum(scal[k])})" if k in scal else mm.group(0)
    return re.sub(r"(?<![\w.])[A-Za-z_]\w*", rep, expr)


def try_const(expr: str):
    """evaluate if no identifier is left (python == ngspice double arithmetic)"""
    if re.search(r"(?<![\w.])[A-Za-z_]\w*", expr):
        return None
    return float(eval(expr.replace("^", "**"), {"__builtins__": {}}, {}))


def flatten_card(dev: str, models_dir: Path = PDK_MODELS, corner: str = "mos_tt") -> dict:
    cf, pf, card, typ = DEVS[dev]
    scal = parse_corner((models_dir / cf).read_text(errors="replace"), corner)
    scal["swsoa"] = 0.0                         # `.param SWSOA = 0` at top of sg13g2_mos*_mod.lib
    pairs = parse_card((models_dir / pf).read_text(errors="replace"), card)
    params, exprs = [], 0
    for k, raw in pairs:
        raw_s = raw.strip().strip("'").strip()
        e = ng2ads_expr(subst(raw_s, scal))
        c = try_const(e)
        if c is None:
            exprs += 1
            params.append({"name": k, "raw": raw, "kind": "expr", "ads": "(" + e + ")", "value": None})
        else:
            params.append({"name": k, "raw": raw, "kind": "num", "ads": fnum(c), "value": c})
    return {"dev": dev, "card": card, "type": typ, "corner": corner, "n_params": len(params),
            "n_expr": exprs, "params": params, "corner_scalars": {k: v for k, v in scal.items()
                                                                   if k.startswith("sg13g2_" + dev.split("_")[1] + "_" + dev.split("_")[2][:4])}}


# ---------------------------------------------------------------- geometry wrapper
ODD = "(floor(floor(ng/2+0.501)*2+0.001) != ng)"
GEO = {  # ngspice instance expressions of the rfmode=0, as<=1e-50 branch
    "odd": {"as": "max(w/ng,wmin)*(z1+((ng-1)/2)*z2)", "ad": "max(w/ng,wmin)*(z1+((ng-1)/2)*z2)",
            "ps": "2*(max(w/ng,wmin)*((ng-1)/2+1)+z1+(ng-1)/2*z2)", "pd": "2*(max(w/ng,wmin)*((ng-1)/2+1)+z1+(ng-1)/2*z2)"},
    "even": {"as": "max(w/ng,wmin)*(2*z1+max(0,(ng-2)/2)*z2)", "ad": "max(w/ng,wmin)*z2/2*ng",
             "ps": "2*(max(w/ng,wmin)*(2+max(ng-2,0)/2)+2*z1+max(ng-2,0)/2*z2)", "pd": "(max(w/ng,wmin)+z2)*ng"},
}


def geo_expr(k: str) -> str:
    """ADS: as = (as_>1e-50) ? as_ : (odd ? A : B)  (ternary; same structure as the ngspice .if cascade)"""
    return f"((({k}_)>1e-50) ? {k}_ : ({ODD} ? ({GEO['odd'][k]}) : ({GEO['even'][k]})))"


def build_netlist(dev: str, route: str, flat: dict) -> str:
    modname = {"A": "PSP103VA", "B": "psp103"}[route]
    mdl = "mdl_" + dev
    cardp = []
    for p in flat["params"]:
        k = p["name"]
        if k == "type":
            continue
        val = p["ads"]
        if route == "B" and k == "dta":
            val = "trise"   # built-in psp103 has no instance DTA: the model (inside the subckt) takes trise
        cardp.append(f"{k}={val}")
    # wrap card to <=~110 char lines with ADS continuation (backslash)
    lines, cur = [], ""
    for t in cardp:
        if len(cur) + len(t) > 110:
            lines.append(cur)
            cur = ""
        cur += (" " if cur else "") + t
    lines.append(cur)
    tkey = "type" if route == "A" else "Gender"     # ADS built-in SiMKit models take the polarity as Gender=+1/-1 (type= is silently ignored!)
    card_txt = f"model {mdl} {modname} {tkey}={flat['type']} \\\n  " + " \\\n  ".join(lines)
    sp = " ".join(f"{k}={v}" for k, v in SUBCKT_PARAMS.items())
    inst = (f"{mdl}:N{dev} d g s b W=w L=l NF=ng MULT=m \\\n  AS={geo_expr('as')} \\\n  AD={geo_expr('ad')} \\\n"
            f"  PS={geo_expr('ps')} \\\n  PD={geo_expr('pd')} \\\n  {'DTA=trise ' if route == 'A' else ''}NGCON=2 DELVTO=0 FACTUO=1")
    return (f"; {dev} PSP103 card {flat['card']} corner {flat['corner']}, rfmode=0, pre_layout=1 (live param)\n"
            f"; generated by ng2ads_psp.py -- route {route} ({'PDK PSP103VA Verilog-A' if route == 'A' else 'ADS built-in psp103'})\n"
            f"define {dev} (d g s b)\nparameters {sp}\n{card_txt}\n{inst}\nend {dev}\n")


def inventory(flats: dict[str, dict]) -> dict:
    return {d: {"card": f["card"], "n_params": f["n_params"], "n_expr": f["n_expr"],
                "expr_params": {p["name"]: p["ads"] for p in f["params"] if p["kind"] == "expr"}}
            for d, f in flats.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "netlists"))
    ap.add_argument("--models", default=str(PDK_MODELS))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    flats = {}
    for dev in DEVS:
        f = flatten_card(dev, Path(a.models))
        flats[dev] = f
        for route in "AB":
            (out / f"{dev}_{route}.net").write_text(build_netlist(dev, route, f), encoding="ascii")
        print(f"{dev}: {f['n_params']} card params, {f['n_expr']} stay expressions")
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data" / "psp_flat_cards.json").write_text(json.dumps(
        {d: {"card": f["card"], "type": f["type"], "params": f["params"]} for d, f in flats.items()}, indent=1))
    print(json.dumps(inventory(flats), indent=1))


if __name__ == "__main__":
    main()
