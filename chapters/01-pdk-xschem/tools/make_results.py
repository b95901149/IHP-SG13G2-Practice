#!/usr/bin/env python3
"""把第一章所有會被教材引用的數字集中到 data/ch1_results.json（執行前先跑 transplant.py、crosscheck.py）。

內容：metadata（PDK commit、ngspice、OpenVAF、corner、日期）、op 點（IHP lv 範例點、GF180 M1、hv）、
      sweep 摘要、transplant 比較表、交叉驗證結果與驗收判定。
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mos_quick as mq  # noqa: E402
import pdk_catalog as cat  # noqa: E402

CH = Path(__file__).resolve().parents[1]


def sh(cmd: str) -> str:
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def op_dict(d: mq.Dev, vgs: float, vds: float) -> dict:
    r = mq.op_point(d, vgs, vds, vth_cc=True)
    return {
        "device": d.dev, "pdk": d.pdk, "corner": mq.corner_name(d), "w_total_um": d.w * 1e6, "w_per_finger_um": d.w / d.ng * 1e6,
        "l_um": d.l * 1e6, "ng": d.ng, "m": d.m, "vgs_V": vgs, "vds_V": vds,
        "id_uA": r["id"] * 1e6, "vth_cc_mV": r["vth_cc"] * 1e3, "vth_op_mV": r["vth"] * 1e3, "vdsat_mV": r["vdsat"] * 1e3,
        "gm_op_mS": r["gm"] * 1e3, "gm_ac_mS": r["gm_ac"] * 1e3, "gm_err_pct": abs(r["gm_ac"] / r["gm"] - 1) * 100,
        "gds_uS": r["gds"] * 1e6, "gm_id_per_V": r["gm"] / r["id"], "gm_gds": r["gm"] / r["gds"],
        "cgg_op_fF": r["ctot"] * 1e15, "cgg_ac_fF": r["cgg_ac"] * 1e15, "ft_formula_GHz": r["gm"] / (2 * 3.141592653589793 * r["ctot"]) / 1e9,
        "ft_ac_GHz": r["ft"] / 1e9, "id_per_w_uA_per_um": r["id"] / (d.w * d.m),
    }


def main():
    ng_v = sh("ngspice -v | grep -m1 -o 'ngspice-[0-9.]*'")
    ova = sh("openvaf --version")
    xs = sh("xschem --version | head -1")
    pv = cat.version()
    rows = cat.build()
    lv = mq.Dev("ihp-sg13g2", "sg13_lv_nmos", 10e-6, 0.13e-6, 2, 1, "tt")
    sw = mq.dc_sweep(lv, 0.6)
    import numpy as np
    k = int(np.argmax(sw["ft"]))
    res = {
        "meta": {
            "date": datetime.date.today().isoformat(),
            "pdk": "ihp-sg13g2", "pdk_commit": pv["commit"], "pdk_describe": pv["describe"], "pdk_root": pv["pdk_root"],
            "pdk_source": "git clone https://github.com/IHP-GmbH/IHP-Open-PDK (HEAD = the commit ciel was asked for: e73adb40...)",
            "ngspice": ng_v, "openvaf": ova, "xschem": xs,
            "corner_ihp": "mos_tt (cornerMOSlv.lib / cornerMOShv.lib)", "corner_gf180": "typical (sm141064.ngspice)",
            "temp_C": 27, "osdi_modules": ["psp103", "psp103_nqs", "r3_cmc", "mosvar", "cap_cmomi", "cap_cmomf"],
            "gf180_pdk": "gf180mcuD (ciel, /root/.ciel)",
        },
        "catalog": dict(pv, n_symbols=len(rows), by_class={c: sum(1 for r in rows if r["cls"] == c) for c in sorted({r["cls"] for r in rows})}),
        "op_points": {
            "ihp_lv_nmos_example": op_dict(lv, 0.6, 0.6),
            "gf180_M1_vgs0.9_vds0.85": op_dict(mq.Dev("gf180mcuD", "nfet_03v3", 100e-6, 0.28e-6, 10, 2, "typical"), 0.9, 0.85),
            "ihp_hv_nmos_100u_ng10_m2_vgs1.0_vds0.85": op_dict(mq.Dev("ihp-sg13g2", "sg13_hv_nmos", 100e-6, 0.45e-6, 10, 2, "tt"), 1.0, 0.85),
        },
        "sweep_ihp_lv_nmos_w10u_ng2_vds0.6": {
            "peak_ft_GHz": float(sw["ft"][k] / 1e9), "vgs_at_peak_V": float(sw["vgs"][k]), "id_at_peak_mA": float(sw["id"][k] * 1e3),
            "gm_id_max_per_V": float(np.max(sw["gm"][sw["id"] > 1e-9] / sw["id"][sw["id"] > 1e-9])),
        },
        "transplant": json.loads((CH / "data" / "transplant.json").read_text()),
        "transplant_table_md": "data/transplant_table.md",
        "crosscheck": json.loads((CH / "data" / "crosscheck.json").read_text()),
    }
    cc = res["crosscheck"]
    res["acceptance"] = {
        "osdi_six_modules_no_warning": cc["osdi"]["pass"],
        "pdk_test_runs_unmodified_and_id_within_1pct": cc["pdk_test_dc_lv_nmos"]["pass"] and cc["pdk_test_dc_hv_nmos"]["pass"],
        "xschem_tb_id_within_1pct": cc["my_testbench"]["pass"],
        "ac_gm_vs_op_gm_within_1pct": all(x["pass"] for x in cc["ac_vs_op"]),
    }
    (CH / "data" / "ch1_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res["acceptance"], indent=1))
    print("寫出 data/ch1_results.json")


if __name__ == "__main__":
    main()
