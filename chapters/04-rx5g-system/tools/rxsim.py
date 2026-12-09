#!/usr/bin/env python3
"""rxsim.py - thin wrapper over tools/sim.py (header, corners, SOA parser) that keeps the run directory (wrdata
files) and runs jobs in threads (ngspice is a subprocess), so scripts need no __main__ guard.
    r = rxsim.run(body, "mos_tt@27", swsoa=True, name="x")  -> dict(meas, soa, out, dir, ok, error, time)
Waveforms: put `wrdata w.txt v(a) v(b)` in the .control block, then rxsim.load(r, "w.txt") -> numpy array."""
import os, re, subprocess, sys, tempfile, time, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, "/mnt/d/clin/IHP-SG13G2 PDK-practice/tools")
import sim

HERE = Path(__file__).resolve().parent
CH = HERE.parent
WORK = Path(os.environ.get("RX_WORK", "/tmp/rxwork"))
WORK.mkdir(parents=True, exist_ok=True)


def run(body, corner="mos_tt@27", swsoa=True, name="run", keep=True, timeout=7200):
    c = sim.parse_corner(corner) if isinstance(corner, str) else corner
    d = Path(tempfile.mkdtemp(prefix=name + "_", dir=WORK))
    init = "\n".join(f"osdi '{sim.TECH}/osdi/{m}.osdi'" for m in sim.OSDI)
    (d / ".spiceinit").write_text(init + "\n")
    deck = sim.header(c, swsoa) + body + ("" if re.search(r"^\s*\.end\s*$", body, re.I | re.M) else "\n.end\n")
    (d / "d.cir").write_text(deck)
    env = dict(os.environ, PDK_ROOT=sim.ROOT, PDK=sim.PDK, OMP_NUM_THREADS="1")
    t0 = time.time()
    try:
        r = subprocess.run(["ngspice", "-b", "d.cir"], capture_output=True, text=True, cwd=d, env=env, timeout=timeout)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "timeout"
    meas = sim.parse_meas(out)
    err = sim.FAIL_RE.search(out)
    (d / "out.log").write_text(out)
    return {"corner": c["name"], "ok": bool(meas) and not err, "meas": meas, "soa": sim.soa_summary(out) if swsoa else None,
            "error": (err.group(0) if err else None if meas else "no values parsed"), "out": out, "dir": str(d),
            "time": time.time() - t0}


def run_many(jobs, workers=30):
    """jobs: list of dict(body=, corner=, swsoa=, name=) -> list of results in order."""
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(lambda j: run(**j), jobs))


def load(r, fname):
    return np.loadtxt(Path(r["dir"]) / fname)


def cleanup(r):
    shutil.rmtree(r["dir"], ignore_errors=True)


def errs(r, n=8):
    return "\n".join([l for l in r["out"].splitlines() if re.search(r"error|warning|unknown|fail|no such", l, re.I)][:n])


def nodesets(netlist, corner="mos_tt@27"):
    """.nodeset lines from a plain (SWSOA=0) .op: avoids false DC SOA warnings from Newton iterations (ch3 trap)."""
    r = run(netlist + "\n.control\nop\nprint all\n.endc\n", corner, swsoa=False, name="ns")
    lines = []
    for k, v in r["meas"].items():
        if "#" in k or k.startswith("@") or "branch" in k or k in ("0",):
            continue
        lines.append(f".nodeset v({k})={v:.6g}")
    cleanup(r)
    return "\n".join(lines)
