"""Run an ADS netlist with hpeesofsim (via ADS Python) and read its dataset.

Run with ADS' own Python:  C:\\Program Files\\Keysight\\ADS2025_Update1\\tools\\python\\python.exe
Reused idea: sister GF180 project (run_ads.py / ads_engine.py).  Differences: we capture the
simulator log (all warnings are part of the result), and the Verilog-A search dir is a work dir,
never $HPEESOF_DIR/veriloga.
"""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

HPEESOF = os.environ.setdefault("HPEESOF_DIR", r"C:\Program Files\Keysight\ADS2025_Update1")
os.environ.setdefault("HOME", os.path.expanduser("~"))

import numpy as np  # noqa: E402
import keysight.ads.dataset as dataset  # noqa: E402
from keysight.edatoolbox import ads as eda_ads  # noqa: E402

ADS_DIR = Path(__file__).resolve().parent
WORK = ADS_DIR / "work"
VA_DIR = WORK / "veriloga"


def ads_version() -> str:
    m = re.search(r"ADS(\d+\w*)", HPEESOF)
    return m.group(0) if m else HPEESOF


def prepare_veriloga(pdk_psp: Path, extra: dict[str, str] | None = None) -> Path:
    """Copy the PDK PSP103 .va + includes into work/veriloga (the USER_VERILOGA_PATH dir)."""
    VA_DIR.mkdir(parents=True, exist_ok=True)
    for f in pdk_psp.iterdir():
        if f.suffix in (".va", ".include") and f.name in (
                "psp103.va", "Common103_macrodefs.include", "JUNCAP200_macrodefs.include",
                "PSP103_macrodefs.include", "PSP103_module.include", "PSP103_parlist.include",
                "PSP103_scaling.include", "JUNCAP200_parlist.include", "JUNCAP200_varlist.include",
                "JUNCAP200_InitModel.include"):
            shutil.copy2(f, VA_DIR / f.name)
    for name, text in (extra or {}).items():
        (VA_DIR / name).write_text(text, encoding="ascii")
    return VA_DIR


def run(netlist: str, tag: str, verilog: bool = True) -> dict:
    """Simulate; returns {'log', 'warnings', 'errors', 'ds' (open dataset), 'dir'}."""
    out = WORK / "runs" / tag
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "netlist.net").write_text(netlist, encoding="ascii")
    log = out / "sim.log"
    err = None
    try:
        eda_ads.CircuitSimulator().run_netlist(
            netlist, output_dir=str(out), netlist_file=str(out / "netlist.net"), output_file=str(log),
            verilog_dir=str(VA_DIR) if verilog else None)
    except Exception as e:  # noqa: BLE001
        err = repr(e)[:3000]
    text = log.read_text(errors="replace") if log.exists() else ""
    res = {"dir": str(out), "log": text, "exception": err, "ds": None,
           "warnings": parse_warnings(text), "errors": parse_errors(text)}
    dss = sorted(out.glob("*.ds"))
    if dss:
        res["ds"] = dataset.open(str(dss[0]))
    return res


def parse_warnings(text: str) -> list[str]:
    """Collapse 'Warning detected by hpeesofsim ...' blocks into one string each."""
    out, cur = [], None
    for ln in text.splitlines():
        if re.match(r"\s*(Warning|WARNING)", ln):
            cur = [ln.strip()]
            out.append(cur)
        elif cur is not None and ln.startswith("    ") and ln.strip():
            cur.append(ln.strip())
        else:
            cur = None
    return [" | ".join(c) for c in out]


def parse_errors(text: str) -> list[str]:
    out, cur = [], None
    for ln in text.splitlines():
        if re.match(r"\s*(Error|ERROR)", ln):
            cur = [ln.strip()]
            out.append(cur)
        elif cur is not None and ln.startswith("    ") and ln.strip():
            cur.append(ln.strip())
        else:
            cur = None
    return [" | ".join(c) for c in out]


def frame(ds, suffix: str):
    for k in ds.keys():
        if k.endswith(suffix):
            return ds[k].to_dataframe()
    raise KeyError(f"{suffix} not in {list(ds.keys())}")


def keys(ds):
    return list(ds.keys())


def scalar_cols(fr) -> dict:
    return {str(c): float(np.real(fr[c].iloc[0])) for c in fr.columns if np.isreal(fr[c].iloc[0])
            or isinstance(fr[c].iloc[0], (int, float, complex))}
