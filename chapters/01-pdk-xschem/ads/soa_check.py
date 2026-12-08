r"""SOA check demo: is the IHP SOA warning (swsoa/v*_max) kept in ADS?

Biases sg13_lv_nmos (w=10u l=0.13u ng=2) at VGS=0.6 V, VDS=1.8 V (> vds_max=1.6 V) with swsoa=0/1
on route A (PDK Verilog-A) and route B (built-in psp103).  Prints Id and any SOA warning lines.
Run with ADS Python:  "C:\Program Files\Keysight\ADS2025_Update1\tools\python\python.exe" soa_check.py
"""
import json
import re
from pathlib import Path

import adsrun as A

ADS = Path(__file__).resolve().parent
OPT = "Options Temp=27 Tnom=27 Gmin=1e-12"
A.prepare_veriloga(A.WORK / "pdk" / "psp103")
out = {}
for route in ("A", "B"):
    base = (ADS / "netlists" / f"sg13_lv_nmos_{route}.net").read_text(encoding="ascii")
    for sw in (0, 1):
        sub = re.sub(r"swsoa=[0-9.]+", f"swsoa={sw}.0", base)
        net = f"""{OPT}
{sub}
sg13_lv_nmos:X1 d g 0 0 w=10e-6 l=0.13e-6 ng=2 m=1
V_Source:VG g 0 Type="V_DC" Vdc=0.6 V
V_Source:VD d 0 Type="V_DC" Vdc=1.8 V
DC:DC1
"""
        r = A.run(net, f"soa_{route}_sw{sw}", verilog=(route == "A"))
        ids = None
        if r["ds"] is not None:
            cols = A.scalar_cols(A.frame(r["ds"], "DC1.DC"))
            ids = -cols.get("VD.i", float("nan"))
        soa = sorted({ln.strip() for ln in r["log"].splitlines() if re.search(r"exceed|swsoa|_max", ln, re.I)})
        out[f"{route}_swsoa{sw}"] = {"id_uA": ids * 1e6 if ids is not None else None, "soa_lines": soa[:8],
                                     "errors": r["errors"][:3]}
        print(route, sw, out[f"{route}_swsoa{sw}"])
(ADS / "data" / "soa_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
