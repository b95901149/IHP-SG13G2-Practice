#!/usr/bin/env python3
"""電晶體移植：把 GF180 LNA 的 M1（nfet_03v3 w=100u l=0.28u nf=10 m=2, VGS=0.90 V, VDS=0.85 V）搬到 IHP SG13G2。

  case 0   GF180 基準（現場重算，同一支 mos_quick 的萃取方式）
  case 1   sg13_hv_nmos  w=100u l=0.45u ng=10 m=2，VDS=0.85 V，解 VGS 使 Id = case 0（同電流預算）
  case 2a  sg13_lv_nmos  l=0.13u m=2，VDS=0.55 V，解 W、VGS 使 gm 與 Id 都等於 case 0（gm/Id ≈ 6 /V，強反轉）
  case 2b  sg13_lv_nmos  l=0.13u m=2，VDS=0.55 V，解 W、VGS 使 gm = case 0、gm/Id = 13 /V（省電流）
每根 finger 寬 ≤ 5 µm，ng 由總寬推出。

輸出（相對於章節資料夾）：
  data/transplant.json   所有數字
  data/transplant_table.md  比較表（含 headroom 列）
  img/transplant_gmid.png、img/transplant_ft.png  三種元件的 gm/Id–Id/W、fT–Id/W 疊圖

用法：python3 tools/transplant.py [--no-plot]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mos_quick as mq  # noqa: E402

CH = Path(__file__).resolve().parents[1]
FINGER_MAX = 5e-6
GMID_2B = 13.0

GF = mq.Dev("gf180mcuD", "nfet_03v3", 100e-6, 0.28e-6, 10, 2, "typical")
HV = mq.Dev("ihp-sg13g2", "sg13_hv_nmos", 100e-6, 0.45e-6, 10, 2, "tt")
LV = mq.Dev("ihp-sg13g2", "sg13_lv_nmos", 50e-6, 0.13e-6, 10, 2, "tt")
VGS0, VDS0, VDS_LV = 0.90, 0.85, 0.55


def quick(d, vgs, vds):
    return mq.op_point(d, vgs, vds, vth_cc=False)


def solve_vgs(d, vds, f, target, lo=0.15, hi=1.2):
    """二分法找 |VGS| 使 f(op)=target（f 對 VGS 單調）。"""
    flo = f(quick(d, lo, vds)) - target
    for _ in range(26):
        mid = (lo + hi) / 2
        fm = f(quick(d, mid, vds)) - target
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < 2e-5:
            break
    return (lo + hi) / 2


def fingers(w_inst):
    return max(1, math.ceil(w_inst / FINGER_MAX - 1e-9))


def size_lv(gm0, id0, gmid_target, vds, m=2):
    """解 lv_nmos 的 W、VGS：先由 gm/Id 定 VGS，再由 gm 定 W；迭代到每 finger 寬離散化後也收斂。"""
    w_inst = 50e-6
    vgs = 0.5
    for _ in range(4):
        d = replace(LV, w=w_inst, ng=fingers(w_inst), m=m)
        vgs = solve_vgs(d, vds, lambda r: r["gm"] / r["id"], gmid_target)
        r = quick(d, vgs, vds)
        w_inst = w_inst * gm0 / r["gm"]
    d = replace(LV, w=w_inst, ng=fingers(w_inst), m=m)
    vgs = solve_vgs(d, vds, lambda r: r["gm"] / r["id"], gmid_target)
    return d, vgs


def full(d, vgs, vds, vdd, label, note):
    r = mq.op_point(d, vgs, vds, vth_cc=True)
    wtot = d.w * d.m
    return {
        "case": label, "note": note, "pdk": d.pdk, "dev": d.dev, "corner": mq.corner_name(d),
        "w_inst_um": d.w * 1e6, "w_total_um": wtot * 1e6, "l_um": d.l * 1e6, "ng": d.ng, "m": d.m,
        "finger_um": d.w / d.ng * 1e6, "vgs": vgs, "vds": vds, "vdd": vdd,
        "id_mA": r["id"] * 1e3, "vth_cc": r["vth_cc"], "vth_op": r["vth"], "vdsat": r["vdsat"],
        "gm_mS": r["gm"] * 1e3, "gm_ac_mS": r["gm_ac"] * 1e3, "gm_id": r["gm"] / r["id"],
        "gds_uS": r["gds"] * 1e6, "gm_gds": r["gm"] / r["gds"], "cgg_fF": r["ctot"] * 1e15,
        "cgg_ac_fF": r["cgg_ac"] * 1e15, "ft_GHz": r["ft"] / 1e9, "id_per_w_uA_um": r["id"] / wtot,
        "headroom_V": vdd - 2 * r["vdsat"], "two_vdsat_V": 2 * r["vdsat"],
        "gm_err_pct": abs(r["gm_ac"] / r["gm"] - 1) * 100, "cgg_err_pct": abs(r["cgg_ac"] / r["ctot"] - 1) * 100,
    }


def compute():
    c0 = full(GF, VGS0, VDS0, 1.8, "0", "GF180 基準 nfet_03v3（現場重算）")
    gm0, id0 = c0["gm_mS"] * 1e-3, c0["id_mA"] * 1e-3
    vg1 = solve_vgs(HV, VDS0, lambda r: r["id"], id0, hi=1.8)
    c1 = full(HV, vg1, VDS0, 1.8, "1", "hv_nmos，同 W、同 Id（L 取 hv 的 Lmin 0.45 µm）")
    d2a, vg2a = size_lv(gm0, id0, gm0 / id0, VDS_LV)
    # 2a：W 再微調使 Id 也吻合（gm/Id 已吻合，故 gm 與 Id 同時吻合）
    c2a = full(d2a, vg2a, VDS_LV, 1.2, "2a", "lv_nmos，同 gm、同 Id（gm/Id 同為強反轉）")
    d2b, vg2b = size_lv(gm0, id0, GMID_2B, VDS_LV)
    c2b = full(d2b, vg2b, VDS_LV, 1.2, "2b", f"lv_nmos，同 gm、gm/Id = {GMID_2B:g} /V（省電流）")
    c2b["id_saving_pct"] = (1 - c2b["id_mA"] / c0["id_mA"]) * 100
    return [c0, c1, c2a, c2b]


ROWS = [
    ("元件", lambda c: f"`{c['dev']}`"),
    ("W 總寬 (µm)", lambda c: f"{c['w_total_um']:.1f}"),
    ("W 每顆 × ng × m", lambda c: f"{c['w_inst_um']:.1f} × {c['ng']} × {c['m']}"),
    ("L (µm)", lambda c: f"{c['l_um']:.2f}"),
    ("VGS (V)", lambda c: f"{c['vgs']:.3f}"),
    ("VDS (V)", lambda c: f"{c['vds']:.2f}"),
    ("Id (mA)", lambda c: f"{c['id_mA']:.3f}"),
    ("Vth 定電流法 (V)", lambda c: f"{c['vth_cc']:.3f}"),
    ("Vth 模型 op (V)", lambda c: f"{c['vth_op']:.3f}"),
    ("Vdsat (V)", lambda c: f"{c['vdsat']:.3f}"),
    ("gm (mS)", lambda c: f"{c['gm_mS']:.2f}"),
    ("gm/Id (1/V)", lambda c: f"{c['gm_id']:.2f}"),
    ("gds (mS)", lambda c: f"{c['gds_uS'] / 1e3:.3f}"),
    ("gm/gds", lambda c: f"{c['gm_gds']:.1f}"),
    ("Cgg (fF)", lambda c: f"{c['cgg_fF']:.0f}"),
    ("fT (GHz)", lambda c: f"{c['ft_GHz']:.1f}"),
    ("Id/W (µA/µm)", lambda c: f"{c['id_per_w_uA_um']:.1f}"),
    ("VDD (V)", lambda c: f"{c['vdd']:.1f}"),
    ("headroom：2·Vdsat (V)", lambda c: f"{c['two_vdsat_V']:.3f}"),
    ("headroom：VDD − 2·Vdsat (V)", lambda c: f"{c['headroom_V']:.3f}"),
]


def table_md(cases):
    names = ["0 GF180", "1 IHP hv", "2a IHP lv（同 gm/Id）", "2b IHP lv（gm/Id≈13）"]
    s = "| 項目 | " + " | ".join(names) + " |\n|---|" + "---|" * len(cases) + "\n"
    for k, f in ROWS:
        s += f"| {k} | " + " | ".join(f(c) for c in cases) + " |\n"
    s += ("\n註：corner 為 typical（GF180）／mos_tt（IHP）；Id、gm 等皆含 m。Vth 定電流法 = Id 達 100 nA·(W·m)/L 時的 VGS（各自 VDS 下）。"
          "headroom 以疊接（M2 與 M1 同尺寸，Vdsat2≈Vdsat1）估計 Vdsat1+Vdsat2；"
          "lv 元件標稱 1.2 V、最大 1.5 V，電感負載的汲極擺幅會超過 VDD（ch3 的風險）。\n")
    return s


def plots(cases):
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    spec = [(GF, "GF180 nfet_03v3 (L=0.28 µm, VDS=0.85 V)", "C3", VDS0, 1.8),
            (HV, "IHP sg13_hv_nmos (L=0.45 µm, VDS=0.85 V)", "C0", VDS0, 1.8),
            (replace(LV, w=20e-6, ng=4, m=1), "IHP sg13_lv_nmos (L=0.13 µm, VDS=0.55 V)", "C2", VDS_LV, 1.2)]
    pts = {"0": ("o", "C3"), "1": ("s", "C0"), "2a": ("^", "C2"), "2b": ("D", "C2")}
    curves = []
    for d, lab, col, vds, vmax in spec:
        r = mq.dc_sweep(replace(d, m=1), vds, vmax=vmax, step=0.01)
        curves.append((r, lab, col, d.w))
    fig = {}
    for key, ylab, fn in (("gmid", "gm/Id (1/V)", lambda r: r["gm"] / r["id"]), ("ft", "fT = gm/(2π Cgg) (GHz)", lambda r: r["ft"] / 1e9)):
        f, ax = plt.subplots(figsize=(7.6, 5))
        for r, lab, col, w in curves:
            ok = r["id"] / w > 1e-3  # Id/W 單位 µA/µm（= A/m），只畫 > 1 nA/µm 的部分
            ax.plot(r["id"][ok] / w, fn(r)[ok], lw=2, color=col, label=lab)
        for c in cases:
            m, col = pts[c["case"]]
            y = c["gm_id"] if key == "gmid" else c["ft_GHz"]
            ax.plot(c["id_per_w_uA_um"], y, m, ms=9, color=col, mec="k", label=f"case {c['case']}")
        ax.set(xscale="log", xlabel="Id / W  (µA/µm)", ylabel=ylab, xlim=(1e-3, 3e2), ylim=(0, None))
        ax.grid(True, which="both", alpha=.35)
        ax.legend(fontsize=8, loc="best")
        ax.text(0.99, 0.02, "curves: gm/Id and gm/(2π Cgg) from op values;  markers: case points (fT by AC |h21|=1)" if key == "ft"
                else "curves: DC sweep of VGS;  markers: case points", transform=ax.transAxes, ha="right", fontsize=7, color="0.35")
        ax.set_title("gm/Id vs Id/W" if key == "gmid" else "fT vs Id/W")
        f.tight_layout()
        p = CH / "img" / f"transplant_{key}.png"
        f.savefig(p, dpi=130)
        plt.close(f)
        fig[key] = str(p)
    return fig


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-plot", action="store_true")
    a = ap.parse_args()
    (CH / "data").mkdir(exist_ok=True)
    (CH / "img").mkdir(exist_ok=True)
    cases = compute()
    md = table_md(cases)
    (CH / "data" / "transplant_table.md").write_text(md, encoding="utf-8")
    (CH / "data" / "transplant.json").write_text(json.dumps(cases, indent=1, ensure_ascii=False), encoding="utf-8")
    print(md)
    for c in cases:
        extra = f"  省電流 {c['id_saving_pct']:.0f} %" if "id_saving_pct" in c else ""
        print(f"case {c['case']}: AC/op gm 差 {c['gm_err_pct']:.4f} %，Cgg 差 {c['cgg_err_pct']:.3f} %{extra}")
    if not a.no_plot:
        print(plots(cases))


if __name__ == "__main__":
    main()
