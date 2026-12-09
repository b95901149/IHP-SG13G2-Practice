#!/usr/bin/env python3
"""sim.py - ngspice + OSDI runner for the IHP SG13G2 PDK: corners, parallel runs, SOA summary, JSON.

Runs INSIDE WSL (ngspice lives there).  From Windows:
    wsl -e bash -lc 'python3 "/mnt/d/clin/IHP-SG13G2 PDK-practice/tools/sim.py" --selftest'

Library use:
    import sim
    res = sim.run_corners(body, corners=["mos_tt@27", "mos_ss@85"], swsoa=True)
`body` = netlist + a .control block with analyses/.meas/print, WITHOUT .lib/.osdi/.temp lines
(sim.py adds them).  Every `name = number` line that ngspice prints (.meas results, `print`,
`let` + `print`) is returned in "meas".

CLI:
    sim.py --netlist file.cir [--corners all|mos_tt@27,...] [--swsoa] [--jobs N] --out r.json
    sim.py --check-direction     # verify wcs/bcs direction on rsil + cmim
    sim.py --selftest            # ch1 reference point + 15 corners + direction check
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

PDK = "ihp-sg13g2"
ROOT = next((p for p in (os.environ.get("PDK_ROOT", ""), "/root/IHP-Open-PDK", "/root/.ciel")
             if p and (Path(p) / PDK / "libs.tech").is_dir()), "/root/IHP-Open-PDK")
TECH = f"{ROOT}/{PDK}/libs.tech/ngspice"
OSDI = ["psp103", "psp103_nqs", "r3_cmc", "mosvar", "cap_cmomi", "cap_cmomf"]  # same list as the PDK .spiceinit

# ---------------------------------------------------------------- corner table
# mos_ss pairs with res_wcs/cap_wcs/hbt_wcs, mos_ff with *_bcs, tt/sf/fs with *_typ.
# (Section names verified against cornerRES/CAP/HBT.lib; direction verified by --check-direction.)
SECTIONS = {"mos_ss": "wcs", "mos_ff": "bcs", "mos_tt": "typ", "mos_sf": "typ", "mos_fs": "typ"}
TEMPS = (-40, 27, 85)


def corner(mos: str, temp: float) -> dict:
    s = SECTIONS[mos]
    return {"name": f"{mos}@{temp:g}", "mos": mos, "res": f"res_{s}", "cap": f"cap_{s}", "hbt": f"hbt_{s}", "temp": temp}


ALL_CORNERS = [corner(m, t) for m in SECTIONS for t in TEMPS]  # 15


def parse_corner(s: str) -> dict:
    """'mos_ss@85' -> corner dict."""
    m, _, t = s.partition("@")
    return corner(m if m.startswith("mos_") else "mos_" + m, float(t or 27))


# ---------------------------------------------------------------- deck assembly
def header(c: dict, swsoa: bool) -> str:
    lines = ["* sim.py deck"]
    lines += [f".lib {TECH}/models/cornerMOS{v}.lib {c['mos']}" for v in ("lv", "hv")]  # lv and hv define separate subckts
    lines += [f".lib {TECH}/models/cornerRES.lib {c['res']}", f".lib {TECH}/models/cornerCAP.lib {c['cap']}"]
    if (Path(TECH) / "models/cornerHBT.lib").exists():
        lines.append(f".lib {TECH}/models/cornerHBT.lib {c['hbt']}")
    lines.append(f".param SWSOA={int(swsoa)}")  # after the .lib lines: overrides the models' default of 0
    lines.append(f".temp {c['temp']:g}")
    # num_threads is a control command: its own .control block runs before the body's one
    lines.append(".control\nset num_threads=1\n.endc")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- log parsing
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
MEAS_RE = re.compile(rf"^\s*([A-Za-z_@][^\s=]*)\s*=\s*({NUM})(?=\s|$)", re.M)
SOA_RE = re.compile(rf"^OSDI\(debug\)\s+(\S+?):\s*:\s*(\w+)=({NUM}) has exceeded \w+=({NUM})", re.M)
FAIL_RE = re.compile(r"unknown (subckt|device|model)|Simulation interrupted|incomplete or empty netlist|"
                     r"Could not find|fatal|no such vector|measure.*failed", re.I)


def parse_meas(out: str) -> dict:
    return {k.lower(): float(v) for k, v in MEAS_RE.findall(out)}


def soa_summary(out: str) -> dict:
    """Count OSDI SOA warnings keyed by (device instance, quantity); keep the max value seen and the limit.
    ngspice prints one line per evaluation (only when SWSOA=1), e.g.
        OSDI(debug) n.xm1.nsg13_lv_nmos: : Vds=2 has exceeded Vds_max=1.6
    Many identical lines per bias point, hence the counting."""
    acc: dict = defaultdict(lambda: {"count": 0, "max_value": float("-inf"), "limit": None})
    for dev, q, v, lim in SOA_RE.findall(out):
        a = acc[(dev, q.lower())]
        a["count"] += 1
        a["max_value"] = max(a["max_value"], abs(float(v)))
        a["limit"] = float(lim)
    return {"total": sum(a["count"] for a in acc.values()),
            "items": [{"device": k[0], "type": k[1], **a} for k, a in sorted(acc.items())]}


# ---------------------------------------------------------------- one run
def run_one(args: tuple) -> dict:
    body, c, swsoa = args
    env = dict(os.environ, PDK_ROOT=ROOT, PDK=PDK, OMP_NUM_THREADS="1")
    with tempfile.TemporaryDirectory() as td:  # own dir per run: wrdata files etc. never collide
        init = "\n".join(f"osdi '{TECH}/osdi/{m}.osdi'" for m in OSDI)  # same as pre_osdi of the PDK
        Path(td, ".spiceinit").write_text(init + "\n")
        deck = header(c, swsoa) + body + ("" if re.search(r"^\s*\.end\s*$", body, re.I | re.M) else "\n.end\n")
        Path(td, "d.cir").write_text(deck)
        try:
            r = subprocess.run(["ngspice", "-b", "d.cir"], capture_output=True, text=True, cwd=td, env=env, timeout=1800)
            out = r.stdout + r.stderr
        except subprocess.TimeoutExpired as e:
            out = f"timeout {e}"
    meas = parse_meas(out)
    err = FAIL_RE.search(out)
    return {"corner": c["name"], "ok": bool(meas) and not err, "meas": meas, "soa": soa_summary(out),
            "error": (err.group(0) if err else None if meas else "no values parsed")}


def run_corners(body: str, corners=None, swsoa: bool = False, jobs: int | None = None) -> dict:
    """Run `body` at every corner (default: all 15) in parallel; returns {corner_name: result}."""
    cs = [parse_corner(c) if isinstance(c, str) else c for c in (corners or ALL_CORNERS)]
    jobs = jobs or min(len(cs), os.cpu_count() or 1)
    with mp.Pool(jobs) as p:
        res = p.map(run_one, [(body, c, swsoa) for c in cs])
    return {r["corner"]: r for r in res}


# ---------------------------------------------------------------- direction check
DIR_BODY = """
Vr a 0 1
Xr a 0 0 rsil w=1u l=10u
Vc b 0 0 ac 1
Xc b 0 cap_cmim w=10u l=10u
.control
op
let r_ohm = abs(v(a)/i(vr))
print r_ohm
ac lin 1 1e6 1e6
let c_f = abs(imag(i(vc)))/(2*pi*1e6)
print c_f
.endc
"""


def check_direction() -> dict:
    """Does wcs really give the higher R and C (= 'slow')?  Measured, not assumed."""
    out = {}
    for tag in ("wcs", "bcs", "typ"):
        c = {"name": tag, "mos": "mos_tt", "res": f"res_{tag}", "cap": f"cap_{tag}", "hbt": f"hbt_{tag}", "temp": 27}
        out[tag] = run_one((DIR_BODY, c, False))
    g = lambda t, k: out[t]["meas"].get(k, float("nan"))
    res = {t: {"rsil_ohm": g(t, "r_ohm"), "cmim_fF": g(t, "c_f") * 1e15} for t in out}
    r_hi = "wcs" if g("wcs", "r_ohm") > g("bcs", "r_ohm") else "bcs"
    c_hi = "wcs" if g("wcs", "c_f") > g("bcs", "c_f") else "bcs"
    return {"values": res, "higher_R": r_hi, "higher_C": c_hi, "wcs_is_slow": r_hi == "wcs" and c_hi == "wcs",
            "ok": all(out[t]["ok"] for t in out)}


# ---------------------------------------------------------------- selftest (ch1 reference point)
SELF_BODY = """
Xm1 d g 0 0 sg13_lv_nmos w=10u l=0.13u ng=2 m=1
vg g 0 0.6
vd d 0 0.6
.control
op
let id_a = -i(vd)
print id_a
.endc
"""


def selftest(out_path: str | None = None) -> dict:
    ref_json = Path(__file__).resolve().parents[1] / "chapters/01-pdk-xschem/data/ch1_results.json"
    ref = json.loads(ref_json.read_text())["op_points"]["ihp_lv_nmos_example"]["id_uA"]
    r = run_corners(SELF_BODY, ["mos_tt@27"])["mos_tt@27"]
    id_uA = r["meas"].get("id_a", float("nan")) * 1e6
    err = abs(id_uA - ref) / ref * 100
    allc = run_corners(SELF_BODY, swsoa=True)
    summary = {
        "selftest": {"id_uA": id_uA, "ref_uA": ref, "err_pct": err, "pass": err < 0.01},
        "corners_ok": f"{sum(v['ok'] for v in allc.values())}/{len(allc)}",
        "id_by_corner_uA": {k: v["meas"].get("id_a", float("nan")) * 1e6 for k, v in allc.items()},
        "direction": check_direction(),
        "section_names": {"mos": sorted(SECTIONS), "res": ["res_typ", "res_wcs", "res_bcs"],
                          "cap": ["cap_typ", "cap_wcs", "cap_bcs"], "hbt": ["hbt_typ", "hbt_wcs", "hbt_bcs"]},
    }
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--netlist", help="netlist body file (no .lib/.osdi/.temp)")
    ap.add_argument("--corners", default="all", help="'all' or comma list like mos_tt@27,mos_ss@85")
    ap.add_argument("--swsoa", action="store_true", help="set SWSOA=1 and summarise SOA warnings")
    ap.add_argument("--jobs", type=int)
    ap.add_argument("--out", help="JSON result file")
    ap.add_argument("--check-direction", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        res = selftest()
    elif a.check_direction:
        res = check_direction()
    elif a.netlist:
        cs = None if a.corners == "all" else a.corners.split(",")
        res = run_corners(Path(a.netlist).read_text(), cs, a.swsoa, a.jobs)
    else:
        ap.error("give --netlist, --check-direction or --selftest")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))
    if a.netlist:  # short stdout summary, never raw logs
        res = {"corners_ok": f"{sum(v['ok'] for v in res.values())}/{len(res)}",
               "soa_total": {k: v["soa"]["total"] for k, v in res.items()}}
    print(json.dumps(res))


if __name__ == "__main__":
    main()
