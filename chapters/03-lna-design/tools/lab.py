#!/usr/bin/env python3
"""lab.py - shared helpers for ch3 (runs INSIDE WSL; python3 + numpy + matplotlib).

* run_local(): one ngspice run in a private temp dir with the sim.py deck header (all PDK libs + OSDI),
  returns stdout and the text of requested output files (wrdata dumps).  Used where full vectors are needed
  (plots); corner sweeps use sim.run_corners() with scalar `print` results.
* json_update(): merge a block into data/ch3_results.json.
* nelder_mead(): tiny bounded Nelder-Mead (no scipy in WSL).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CH = Path(__file__).resolve().parents[1]
REPO = CH.parents[1]
sys.path.insert(0, str(REPO / "tools"))
import sim  # noqa: E402

RESULTS = CH / "data" / "ch3_results.json"
ESD_LIB = f"{sim.TECH}/models/sg13g2_esd.lib"


def run_local(body: str, corner: str = "mos_tt@27", swsoa: bool = True, files=()):
    c = sim.parse_corner(corner)
    env = dict(os.environ, PDK_ROOT=sim.ROOT, PDK=sim.PDK, OMP_NUM_THREADS="1")
    with tempfile.TemporaryDirectory() as td:
        Path(td, ".spiceinit").write_text("\n".join(f"osdi '{sim.TECH}/osdi/{m}.osdi'" for m in sim.OSDI) + "\n")
        deck = sim.header(c, swsoa) + body + ("" if re.search(r"^\s*\.end\s*$", body, re.I | re.M) else "\n.end\n")
        Path(td, "d.cir").write_text(deck)
        r = subprocess.run(["ngspice", "-b", "d.cir"], capture_output=True, text=True, cwd=td, env=env, timeout=1800)
        out = r.stdout + r.stderr
        data = {f: Path(td, f).read_text() for f in files if Path(td, f).exists()}
    return out, data


def meas(out: str) -> dict:
    return sim.parse_meas(out)


def json_update(key: str, value) -> None:
    d = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    d[key] = value
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(d, indent=1))


def json_get(key: str, default=None):
    return json.loads(RESULTS.read_text()).get(key, default) if RESULTS.exists() else default


def nelder_mead(f, x0, lo, hi, step=0.15, iters=120, log=None):
    """Bounded Nelder-Mead on the unit cube scaled by [lo,hi] (log-uniform not needed).  Returns (x, fx, path)."""
    import numpy as np
    lo, hi, x0 = map(np.asarray, (lo, hi, x0))
    to_u = lambda x: (x - lo) / (hi - lo)
    from_u = lambda u: lo + np.clip(u, 0, 1) * (hi - lo)
    n = len(x0)
    u0 = to_u(x0)
    sim_ = [u0] + [np.clip(u0 + step * np.eye(n)[i] * (1 if u0[i] < 0.8 else -1), 0, 1) for i in range(n)]
    fv = [f(from_u(u)) for u in sim_]
    path = []
    for it in range(iters):
        o = np.argsort(fv)
        sim_ = [sim_[i] for i in o]
        fv = [fv[i] for i in o]
        path.append(fv[0])
        if log:
            log(it, fv[0], from_u(sim_[0]))
        if it > 25 and abs(fv[-1] - fv[0]) < 1e-4:
            break
        c = np.mean(sim_[:-1], axis=0)
        xr = np.clip(c + (c - sim_[-1]), 0, 1)
        fr = f(from_u(xr))
        if fr < fv[0]:
            xe = np.clip(c + 2 * (c - sim_[-1]), 0, 1)
            fe = f(from_u(xe))
            sim_[-1], fv[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < fv[-2]:
            sim_[-1], fv[-1] = xr, fr
        else:
            xc = np.clip(c + 0.5 * (sim_[-1] - c), 0, 1)
            fc = f(from_u(xc))
            if fc < fv[-1]:
                sim_[-1], fv[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    sim_[i] = sim_[0] + 0.5 * (sim_[i] - sim_[0])
                    fv[i] = f(from_u(sim_[i]))
    o = int(np.argmin(fv))
    return from_u(sim_[o]), fv[o], path
