#!/usr/bin/env python3
"""快速查 MOSFET 的小訊號參數（ngspice + PDK 模型，不用畫電路圖）。支援兩個 PDK：
  --pdk ihp-sg13g2  IHP SG13G2（PSP103 / OSDI）：sg13_lv_nmos、sg13_hv_nmos、sg13_lv_pmos、sg13_hv_pmos
  --pdk gf180mcuD   GF180MCU D（BSIM4）：nfet_03v3、pfet_03v3、nfet_06v0 …

做兩件事：
  1. 工作點：給定 W、L、ng(nf)、m、VGS、VDS，印出 Id、Vth（定電流法 + 模型 op）、Vdsat、gm、gds、
     gm/Id、gm/gds、Cgg、fT（AC 模擬，短路電流增益 |h21| = 1 的頻率）。gm、Cgg 另有 AC 求得的版本，用來和 op 值交叉驗證。
  2. 掃描（--sweep）：VGS 從 0 掃到上限，畫 Id–VGS、gm/Id、fT 三張圖（--png）。

尺寸約定（兩個 PDK 不同，注意！）
  IHP     : --w 是「總寬」，--ng 是 finger 數（每根 finger 寬 = w/ng），--m 是並聯倍數
  GF180   : --w 也是總寬（W 平均分給 nf 根 finger），--nf 與 --ng 等價

PMOS 一樣輸入正的 VGS、VDS（程式會自動反極性），報表數值都是「大小」。

用法：
  python3 mos_quick.py sg13_lv_nmos --pdk ihp-sg13g2 --w 10u --l 0.13u --ng 2 --vgs 0.6 --vds 0.6
  python3 mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vds 0.6 --sweep --png out.png
  python3 mos_quick.py nfet_03v3 --pdk gf180mcuD --w 10u --l 0.28u --vgs 0.9 --vds 1.65
環境：PDK_ROOT / PDK 可用環境變數指定（找不到時依序嘗試 /root/IHP-Open-PDK、/root/.ciel）。
"""
from __future__ import annotations

import argparse
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, replace
from pathlib import Path

SI = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "meg": 1e6, "g": 1e9}
VMAX_OF = {"sg13_lv": 1.2, "sg13_hv": 3.3, "03v3": 3.3, "05v0": 5.0, "06v0": 6.0}


def val(s: str) -> float:
    m = re.fullmatch(r"([-+0-9.eE]+)(meg|[fpnumkg])?", s.strip().lower())
    if not m:
        raise argparse.ArgumentTypeError(f"看不懂的數值：{s}")
    return float(m.group(1)) * SI.get(m.group(2) or "", 1)


def eng(x: float, unit: str) -> str:
    if x == 0 or not math.isfinite(x):
        return f"{x:g} {unit}"
    for p, s in ((1e9, "G"), (1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"), (1e-12, "p"), (1e-15, "f"), (1e-18, "a")):
        if abs(x) >= p:
            return f"{x / p:.4g} {s}{unit}"
    return f"{x:.3g} {unit}"


def dispw(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


# ---------------------------------------------------------------- PDK 設定
def pdk_root(pdk: str) -> str:
    cands = [os.environ.get("PDK_ROOT", ""), "/root/IHP-Open-PDK", "/root/.ciel"]
    for c in cands:
        if c and (Path(c) / pdk / "libs.tech").is_dir():
            return c
    sys.exit(f"找不到 PDK {pdk}（試過 {[c for c in cands if c]}）；請設定 PDK_ROOT")


@dataclass(frozen=True)
class Dev:
    pdk: str
    dev: str
    w: float          # 總寬（m）
    l: float
    ng: int = 1       # finger 數（GF180 叫 nf）
    m: int = 1
    corner: str = "tt"
    rfmode: int = 0   # 只有 IHP 用到

    @property
    def is_p(self) -> bool:
        return self.dev.startswith("p") or "_pmos" in self.dev

    @property
    def ihp(self) -> bool:
        return self.pdk.startswith("ihp")

    @property
    def vmax(self) -> float:
        return next((v for k, v in VMAX_OF.items() if k in self.dev), 3.3)


def corner_name(d: Dev) -> str:
    c = d.corner.lower()
    if d.ihp:
        return c if c.startswith("mos_") else "mos_" + {"typical": "tt"}.get(c, c)
    return {"tt": "typical"}.get(c, c)


def lib_lines(d: Dev) -> str:
    root = pdk_root(d.pdk)
    tech = f"{root}/{d.pdk}/libs.tech/ngspice"
    if d.ihp:
        c = corner_name(d)
        # lv 與 hv 的 corner 檔各自定義自己的 subckt，兩個都載入（互不衝突）
        return (f".lib {tech}/models/cornerMOSlv.lib {c}\n"
                f".lib {tech}/models/cornerMOShv.lib {c}\n")
    return f".include {tech}/design.ngspice\n.lib {tech}/sm141064.ngspice {corner_name(d)}\n"


def inst_line(d: Dev, nodes: str = "d g 0 0") -> str:
    if d.ihp:
        extra = f" rfmode={d.rfmode}" if d.rfmode else ""
        return f"Xm1 {nodes} {d.dev} w={d.w:.6g} l={d.l:.6g} ng={d.ng} m={d.m}{extra}"
    return f"Xm1 {nodes} {d.dev} w={d.w:.6g} l={d.l:.6g} nf={d.ng} m={d.m}"


def op_base(d: Dev) -> str:
    return f"@n.xm1.n{d.dev}" if d.ihp else "@m.xm1.m0"


# 統一名稱 → 各 PDK 的 op 變數
OPVARS = {
    "ihp": {"id": "ids", "vth": "vth", "vdsat": "vdss", "gm": "gm", "gds": "gds", "gmb": "gmb", "cgg": "cgg",
            "cgs": "cgs", "cgd": "cgd", "cov_s": "cgsol", "cov_d": "cgdol", "vto": "vto"},
    "gf": {"id": "id", "vth": "vth", "vdsat": "vdsat", "gm": "gm", "gds": "gds", "gmb": "gmbs", "cgg": "cgg",
           "cgs": "cgs", "cgd": "cgd", "cov_s": "cgso", "cov_d": "cgdo"},
}


def opvars(d: Dev) -> dict[str, str]:
    t = OPVARS["ihp" if d.ihp else "gf"]
    return {k: f"{op_base(d)}[{v}]" for k, v in t.items()}


def ctotal(d: Dev, cgg: float, cs: float, cd: float) -> float:
    """閘極總電容（op 值）= 本質 cgg + 源/汲兩側重疊電容（GF180 的 cgso/cgdo、IHP PSP 的 cgsol/cgdol）。
    和 AC 求得的 Cgg 對照，兩個 PDK 都在 0.1 % 內（見 ch1_results.json）。"""
    return cgg + cs + cd


# ---------------------------------------------------------------- ngspice 執行
def run_ngspice(d: Dev, body: str, files: tuple[str, ...] = ()) -> tuple[str, dict[str, str]]:
    root = pdk_root(d.pdk)
    env = dict(os.environ, PDK_ROOT=root, PDK=d.pdk)
    with tempfile.TemporaryDirectory() as td:
        if d.ihp:  # PDK 的 .spiceinit 負責載入六個 OSDI 模組
            shutil.copy(f"{root}/{d.pdk}/libs.tech/ngspice/.spiceinit", td)
        p = Path(td) / "q.cir"
        p.write_text(f"* mos_quick {d.dev}\n" + lib_lines(d) + body)
        r = subprocess.run(["ngspice", "-b", str(p)], capture_output=True, text=True, cwd=td, env=env)
        out = r.stdout + r.stderr
        if re.search(r"unknown (subckt|device|model)|Simulation interrupted|incomplete or empty netlist|Could not find", out, re.I):
            sys.exit("ngspice 執行失敗：\n" + out[-2500:])
        got = {f: (Path(td) / f).read_text() for f in files if (Path(td) / f).exists()}
    return out, got


def parse(out: str, name: str) -> float:
    m = re.search(rf"^{re.escape(name)}\s*=\s*([-+0-9.eE]+)", out, re.M | re.I)
    return float(m.group(1)) if m else float("nan")


def sources(d: Dev, vgs: float, vds: float) -> str:
    s = -1 if d.is_p else 1
    return f"{inst_line(d)}\nvg g 0 dc {s * vgs} ac 1\nvd d 0 dc {s * vds}\n"


def op_point(d: Dev, vgs: float, vds: float, vth_cc: bool = True, ic_per_wl: float = 100e-9) -> dict:
    """一次 ngspice：op + AC（gm、Cgg、fT）+（可選）DC 掃描求定電流 Vth。回傳 SI 單位、取大小值。"""
    ov = opvars(d)
    s = -1 if d.is_p else 1
    pr = " ".join(ov.values())
    ctl = f"""
.control
op
print {pr}
ac dec 40 1e6 1e12
let h21 = mag(i(vd)/i(vg))
meas ac ft when h21=1
let gmac = -real(i(vd))
let cggac = -imag(i(vg))/(2*pi*frequency)
meas ac gm_ac find gmac at=1e6
meas ac cgg_ac find cggac at=1e8
"""
    files = ()
    if vth_cc:
        ctl += f"""dc vg 0 {s * d.vmax:g} {s * 0.002:g}
let idv = -i(vd)
wrdata vth.txt idv
"""
        files = ("vth.txt",)
    ctl += ".endc\n.end\n"
    out, got = run_ngspice(d, sources(d, vgs, vds) + ctl, files)
    res = {}
    for k, name in ov.items():
        v = parse(out, name)
        res[k] = abs(v) if k not in ("vth", "vto") else v
    res["vth"] = abs(res["vth"])
    res["ft"] = parse(out, "ft")
    res["gm_ac"] = abs(parse(out, "gm_ac"))
    res["cgg_ac"] = abs(parse(out, "cgg_ac"))
    res["ctot"] = ctotal(d, res["cgg"], res.get("cov_s", 0), res.get("cov_d", 0))
    if vth_cc and "vth.txt" in got:
        res["vth_cc"] = vth_constant_current(got["vth.txt"], ic_per_wl * d.w * d.m / d.l)
        res["ic_cc"] = ic_per_wl * d.w * d.m / d.l
    res["vgs"], res["vds"] = vgs, vds
    return res


def vth_constant_current(txt: str, icc: float) -> float:
    import numpy as np
    a = np.array([[float(x) for x in ln.split()[:2]] for ln in txt.splitlines() if ln.strip()])
    vg, i = np.abs(a[:, 0]), np.abs(a[:, 1])
    k = int(np.argmax(i >= icc))
    if i[k] < icc or k == 0:
        return float("nan")
    f = (math.log(icc) - math.log(i[k - 1])) / (math.log(i[k]) - math.log(i[k - 1]))
    return float(vg[k - 1] + f * (vg[k] - vg[k - 1]))


def dc_sweep(d: Dev, vds: float, vmax: float | None = None, step: float = 0.01) -> dict:
    """VGS 掃描，回傳 numpy 陣列 vgs、id、gm、gds、ctot、vth、vdsat（皆為大小值）。"""
    import numpy as np
    ov = opvars(d)
    s = -1 if d.is_p else 1
    vmax = vmax or d.vmax
    keys = ["id", "gm", "gds", "cgg", "cov_s", "cov_d", "vdsat", "vth"]
    ctl = f"""
.control
save {" ".join(ov[k] for k in keys)}
dc vg 0 {s * vmax:g} {s * step:g}
wrdata sweep.txt {" ".join(ov[k] for k in keys)}
.endc
.end
"""
    body = f"{inst_line(d)}\nvg g 0 0\nvd d 0 {s * vds}\n" + ctl
    _, got = run_ngspice(d, body, ("sweep.txt",))
    a = np.loadtxt(__import__("io").StringIO(got["sweep.txt"]))
    r = {"vgs": np.abs(a[:, 0])}
    for j, k in enumerate(keys):
        r[k] = np.abs(a[:, 1 + 2 * j])
    r["ctot"] = r["cgg"] + r["cov_s"] + r["cov_d"]
    r["ft"] = r["gm"] / (2 * np.pi * r["ctot"])
    return r


# ---------------------------------------------------------------- 報表
def report(d: Dev, r: dict) -> None:
    unit_note = f"ng={d.ng}（每 finger {eng(d.w / d.ng, 'm')}）" if d.ihp else f"nf={d.ng}"
    print(f"\n元件 {d.dev}   PDK={d.pdk}   W(總寬)={eng(d.w, 'm')}  L={eng(d.l, 'm')}  {unit_note}  m={d.m}   corner={corner_name(d)}")
    print(f"偏壓 |VGS|={r['vgs']:g} V  |VDS|={r['vds']:g} V  （源極、基極接地）\n")
    vth = r.get("vth_cc", r["vth"])
    vov = r["vgs"] - vth
    region = "飽和區（VDS > Vdsat）" if r["vds"] > r["vdsat"] else "線性區（VDS < Vdsat），當放大器用要再加大 VDS"
    if r["vgs"] < r["vth"]:
        region = "次臨界區（VGS < Vth），電流很小"
    rows = [
        ("汲極電流 Id", eng(r["id"], "A"), f"Id/W = {r['id'] / (d.w * d.m):.4g} µA/µm（W 含 m）"),
        ("Vth（定電流法）", eng(r.get("vth_cc", float("nan")), "V"), f"Id = 100 nA·W/L = {eng(r.get('ic_cc', float('nan')), 'A')} 時的 VGS（在此 VDS）"),
        ("Vth（模型 op）", eng(r["vth"], "V"), "PSP/BSIM 內部的 Vth（含此偏壓下的短通道/基體效應）"),
        ("過驅電壓 VGS−Vth", eng(vov, "V"), "以定電流法 Vth 計算"),
        ("飽和電壓 Vdsat", eng(r["vdsat"], "V"), region),
        ("轉導 gm（op）", eng(r["gm"], "S"), "模型直接給的小訊號值"),
        ("轉導 gm（AC）", eng(r["gm_ac"], "S"), f"AC 模擬 1 MHz；與 op 差 {abs(r['gm_ac'] / r['gm'] - 1) * 100:.3f} %"),
        ("輸出電導 gds", eng(r["gds"], "S"), f"ro = 1/gds = {eng(1 / r['gds'], 'Ω')}"),
        ("gm/Id", f"{r['gm'] / r['id']:.2f} 1/V", "越大越省電；強反轉約 5–10、弱反轉可到 20+"),
        ("本質增益 gm/gds", f"{r['gm'] / r['gds']:.1f}（{20 * math.log10(r['gm'] / r['gds']):.1f} dB）", "單顆電晶體最多能放大幾倍"),
        ("Cgg（op，本質+重疊）", eng(r["ctot"], "F"), f"AC 求得 {eng(r['cgg_ac'], 'F')}（差 {abs(r['cgg_ac'] / r['ctot'] - 1) * 100:.2f} %）"),
        ("fT（估算 gm/2πCgg）", eng(r["gm"] / (2 * math.pi * r["ctot"]), "Hz"), "手算公式"),
        ("fT（AC 模擬 |h21|=1）", eng(r["ft"], "Hz"), "與量測定義相同；不含佈局寄生，實際會更低"),
    ]
    w = max(dispw(x[0]) for x in rows)
    for k, v, note in rows:
        print(f"  {k}{' ' * (w - dispw(k))}  {' ' * (14 - dispw(v))}{v}   {note}")


def plot_sweep(d: Dev, vds: float, png: str) -> None:
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    r = dc_sweep(d, vds)
    vg, idd, gm, ft = r["vgs"], r["id"], r["gm"], r["ft"]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
    nfs = "ng" if d.ihp else "nf"
    ax[0].semilogy(vg, idd * 1e3, lw=2)
    ax[0].set(xlabel="|VGS| (V)", ylabel="|Id| (mA)", title="Id - VGS (log)")
    ax[1].plot(vg[idd > 1e-12], (gm / idd)[idd > 1e-12], lw=2, color="C1")
    ax[1].set(xlabel="|VGS| (V)", ylabel="gm/Id (1/V)", title="gm/Id", ylim=(0, None))
    ok = idd * 1e3 > 1e-3
    ax[2].plot(idd[ok] * 1e3, ft[ok] / 1e9, lw=2, color="C2")
    ax[2].set(xlabel="|Id| (mA)", ylabel="fT (GHz)", title="fT = gm / (2 pi Cgg) vs Id", xscale="log")
    for x in ax:
        x.grid(True, which="both", alpha=.35)
    fig.suptitle(f"{d.dev}  W={eng(d.w, 'm')} L={eng(d.l, 'm')} {nfs}={d.ng} m={d.m}  |VDS|={vds:g} V  ({d.pdk}, {corner_name(d)})")
    fig.tight_layout()
    fig.savefig(png, dpi=110)
    k = int(np.argmax(ft))
    print(f"已存圖：{png}")
    print(f"峰值 fT ≈ {ft[k] / 1e9:.1f} GHz（|VGS|={vg[k]:.2f} V, Id={idd[k] * 1e3:.3f} mA）")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dev", help="元件名稱，例如 sg13_lv_nmos、sg13_hv_nmos、nfet_03v3（用 pdk_catalog.py find 查）")
    ap.add_argument("--pdk", default=os.environ.get("PDK", "ihp-sg13g2"), choices=["ihp-sg13g2", "gf180mcuD"])
    ap.add_argument("--w", type=val, default=val("10u"), help="總閘極寬度（預設 10u）")
    ap.add_argument("--l", type=val, default=None, help="閘極長度（預設：lv 0.13u、hv 0.45u、GF180 0.28u）")
    ap.add_argument("--ng", "--nf", dest="ng", type=int, default=1, help="finger 數（IHP 叫 ng，GF180 叫 nf）")
    ap.add_argument("--m", type=int, default=1, help="並聯顆數")
    ap.add_argument("--vgs", type=float, default=0.6, help="|VGS|（V）")
    ap.add_argument("--vds", type=float, default=0.6, help="|VDS|（V）")
    ap.add_argument("--corner", default="tt", help="tt/ss/ff/sf/fs（GF180 的 tt = typical）")
    ap.add_argument("--rfmode", type=int, default=0, help="IHP 的 rfmode（0 或 1，含閘極電阻）")
    ap.add_argument("--sweep", action="store_true", help="掃 VGS 並畫 Id、gm/Id、fT 圖")
    ap.add_argument("--png", default="mos_sweep.png")
    a = ap.parse_args()
    ihp = a.pdk.startswith("ihp")
    pat = r"^sg13_(lv|hv)_[np]mos$" if ihp else r"^[np]fet_"
    if not re.match(pat, a.dev):
        sys.exit(f"{a.pdk} 目前只支援 {pat}；其他元件請用 Xschem 測試電路")
    l = a.l or (0.45e-6 if "_hv_" in a.dev else 0.13e-6 if ihp else 0.28e-6)
    d = Dev(a.pdk, a.dev, a.w, l, a.ng, a.m, a.corner, a.rfmode)
    if ihp and d.w / d.ng > 10e-6:
        print(f"[提醒] 每 finger 寬 {eng(d.w / d.ng, 'm')} 偏大；通常 ≤ 5 µm，請加大 --ng", file=sys.stderr)
    if a.sweep:
        plot_sweep(d, a.vds, a.png)
    else:
        report(d, op_point(d, a.vgs, a.vds))


if __name__ == "__main__":
    main()
