#!/usr/bin/env python3
"""ngspice reference side of the ADS comparison (runs in WSL, python3 + numpy only).

Re-runs ngspice-45 (OSDI psp103, cornerMOS{lv,hv}.lib mos_tt, PDK commit e73adb40) FRESH with the same
definitions as tools/mos_quick.py, but with full 15-digit output (`set numdgt=15`), and exports
  * every PSP operating-point variable (242 `@n.xm1.n<dev>[var]`, i.e. the ADS DCOP list)
  * Y-parameters (two AC runs: gate-AC, drain-AC; ideal sources = ideal bias tee) 1 MHz..1 THz, 40 pts/dec
    -> gm@1MHz = Re(Y21), Cgg@100MHz = Im(Y11)/w, fT = |h21|=|Y21/Y11| = 1 (log-log interpolation)
  * DC sweeps (Id-VGS, Id-VDS family): ids, gm, gds, ide, cgg, ... as op variables
Input : JSON spec written by compare.py (cases/sweeps).   Output: JSON.
Usage (WSL, from repo root):  python3 chapters/01-pdk-xschem/ads/ng_ref.py spec.json out.json
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = os.environ.get("PDK_ROOT", "/root/IHP-Open-PDK")
PDK = "ihp-sg13g2"
TECH = f"{ROOT}/{PDK}/libs.tech/ngspice"
HERE = Path(__file__).resolve().parent


def op_names() -> list[str]:
    """all operating-point variables the VA exports (same list ADS reports)"""
    txt = (HERE / "work/pdk/psp103/PSP103_module.include").read_text()
    return sorted(set(re.findall(r"`OP[PMD]\(\s*([A-Za-z0-9_]+)", txt)))


def run(body: str, files=()) -> tuple[str, dict]:
    env = dict(os.environ, PDK_ROOT=ROOT, PDK=PDK)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["cp", f"{TECH}/.spiceinit", td], check=True)
        p = Path(td) / "q.cir"
        p.write_text("* ng_ref\n"
                     f".lib {TECH}/models/cornerMOSlv.lib mos_tt\n.lib {TECH}/models/cornerMOShv.lib mos_tt\n" + body)
        r = subprocess.run(["ngspice", "-b", str(p)], capture_output=True, text=True, cwd=td, env=env)
        out = r.stdout + r.stderr
        if re.search(r"unknown (subckt|device|model)|Simulation interrupted|Could not find|Unable to find", out, re.I):
            sys.exit("ngspice failed:\n" + out[-3000:])
        got = {f: (Path(td) / f).read_text() for f in files if (Path(td) / f).exists()}
    return out, got


def inst(c: dict) -> str:
    return f"Xm1 d g 0 0 {c['dev']} w={c['w']!r} l={c['l']!r} ng={c['ng']} m={c['m']}"


def base(c) -> str:
    return f"@n.xm1.n{c['dev']}"


def parse_val(out: str, name: str) -> float:
    m = re.search(rf"^{re.escape(name)}\s*=\s*([-+0-9.eE]+)", out, re.M | re.I)
    return float(m.group(1)) if m else float("nan")


def op_and_y(c: dict) -> dict:
    """op variables + terminal currents + Y matrix over frequency"""
    names = op_names()
    b = base(c)
    pr = "\n".join(f"print {b}[{n}]" for n in names)
    ctl_op = f"""
.control
set numdgt=15
op
{pr}
print i(vd) i(vg)
.endc
.end
"""
    body = f"{inst(c)}\nvg g 0 dc {c['vgs']} ac 0\nvd d 0 dc {c['vds']} ac 0\n"
    out, _ = run(body + ctl_op)
    ops = {n: parse_val(out, f"{b}[{n}]") for n in names}
    ops = {k: v for k, v in ops.items() if np.isfinite(v)}
    term = {"i_vd": parse_val(out, "i(vd)"), "i_vg": parse_val(out, "i(vg)")}
    res = {"op": ops, "terminal": term}
    if c.get("ac", True):
        Y = np.zeros((241, 2, 2), complex)
        f = None
        for col, (agv, adv) in enumerate([(1, 0), (0, 1)]):
            body = f"{inst(c)}\nvg g 0 dc {c['vgs']} ac {agv}\nvd d 0 dc {c['vds']} ac {adv}\n"
            ctl = """
.control
set numdgt=15
ac dec 40 1e6 1e12
wrdata y.txt i(vg) i(vd)
.endc
.end
"""
            _, got = run(body + ctl, ("y.txt",))
            a = np.loadtxt(io.StringIO(got["y.txt"]))
            f = a[:, 0]
            # SPICE: i(v) flows + -> - through the source = -(current into the device terminal)
            Y[:, 0, col] = -(a[:, 1] + 1j * a[:, 2])
            Y[:, 1, col] = -(a[:, 4] + 1j * a[:, 5])
        res["freq"] = f.tolist()
        res["Y"] = {"re": Y.real.tolist(), "im": Y.imag.tolist()}
    return res


def sweep(sw: dict) -> dict:
    """DC sweep of one source; others fixed. sw: dev,w,l,ng,m, var('vg'|'vd'), start, stop, step, fixed value"""
    names = ["ids", "gm", "gds", "gmb", "cgg", "ide", "ige", "vth", "vdss", "cgsol", "cgdol"]
    b = base(sw)
    vg = sw["vgs"] if sw["var"] == "vd" else 0
    vd = sw["vds"] if sw["var"] == "vg" else 0
    ctl = f"""
.control
set numdgt=15
save {" ".join(f"{b}[{n}]" for n in names)} vd#branch
dc {sw['var']} {sw['start']} {sw['stop']} {sw['step']}
wrdata s.txt {" ".join(f"{b}[{n}]" for n in names)} i(vd)
.endc
.end
"""
    body = f"{inst(sw)}\nvg g 0 dc {vg}\nvd d 0 dc {vd}\n"
    _, got = run(body + ctl, ("s.txt",))
    a = np.loadtxt(io.StringIO(got["s.txt"]))
    r = {"x": a[:, 0].tolist()}
    for j, n in enumerate(names + ["i_vd"]):
        r[n] = a[:, 1 + 2 * j].tolist()
    return r


def ngspice_version() -> str:
    return subprocess.run(["ngspice", "--version"], capture_output=True, text=True).stdout.split("\n")[1:3].__str__()


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    res = {"ngspice": ngspice_version(), "pdk_root": ROOT,
           "pdk_commit": subprocess.run(["git", "-C", f"{ROOT}", "rev-parse", "--short", "HEAD"], capture_output=True,
                                        text=True).stdout.strip(), "cases": {}, "sweeps": {}}
    for k, c in spec["cases"].items():
        res["cases"][k] = op_and_y(c)
        print("case", k, flush=True)
    for k, s in spec["sweeps"].items():
        res["sweeps"][k] = sweep(s)
        print("sweep", k, flush=True)
    Path(sys.argv[2]).write_text(json.dumps(res))


if __name__ == "__main__":
    main()
