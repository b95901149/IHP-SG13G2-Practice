#!/usr/bin/env python3
"""驗收檢查，結果寫到 data/crosscheck.json：

  A. OSDI：PDK 的 .spiceinit 載入六個模組（PSP103、PSP103_NQS、r3_cmc、mosvar、cap_cmomi、cap_cmomf），
     用一個含每種元件各一顆的網表確認「沒有 unknown device / 錯誤」，並列出 ngspice 認得的 OSDI 裝置。
  B. PDK 內建測試電路 sg13g2_tests/dc_lv_nmos.sch、dc_hv_nmos.sch **不修改**，用 xschem 批次出網表、ngspice 跑，
     讀 op 點的 Id，與 mos_quick 在同一偏壓的 Id 比對（< 1 %）。
  C. 本章的 xschem/tb_nmos_char.sch 同樣出網表、跑，與 mos_quick 比對（< 1 %）。
  D. AC 求得的 gm 與 OSDI op 的 gm（來自 transplant.json 各 case，< 1 %）。

用法：python3 tools/crosscheck.py          （需要 xvfb；沒有 DISPLAY 時自動啟動）
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mos_quick as mq  # noqa: E402

CH = Path(__file__).resolve().parents[1]
ROOT = mq.pdk_root("ihp-sg13g2")
PDK = "ihp-sg13g2"
TECH = Path(ROOT) / PDK / "libs.tech"
ENV = dict(os.environ, PDK_ROOT=ROOT, PDK=PDK)


class Xvfb:
    def __enter__(self):
        self.p = None
        if not os.environ.get("DISPLAY"):
            self.p = subprocess.Popen(["Xvfb", ":97", "-screen", "0", "1600x1000x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1.5)
            ENV["DISPLAY"] = ":97"
        else:
            ENV["DISPLAY"] = os.environ["DISPLAY"]
        return self

    def __exit__(self, *a):
        if self.p:
            self.p.terminate()


def xschem_netlist(sch: Path, outdir: Path, save: bool, rcdir: Path | None = None) -> Path:
    """xschem 批次出網表（在 Xvfb 內跑 --script netlist.tcl）。"""
    outdir.mkdir(parents=True, exist_ok=True)
    env = dict(ENV, NL_DIR=str(outdir), NL_SAVE="1" if save else "0")
    rc = (rcdir / "xschemrc") if rcdir else TECH / "xschem" / "xschemrc"
    subprocess.run(["timeout", "90", "xschem", "--rcfile", str(rc), "--script", str(CH / "tools" / "netlist.tcl"), str(sch)],
                   capture_output=True, text=True, cwd=rcdir or outdir, env=env)
    spice = outdir / (sch.stem + ".spice")
    if not spice.exists():
        sys.exit(f"xschem 沒有產生網表 {spice}")
    return spice


def ngspice_run(spice: Path, extra_ctl: str = "") -> str:
    shutil.copy(TECH / "ngspice" / ".spiceinit", spice.parent / ".spiceinit")
    r = subprocess.run(["ngspice", "-b", spice.name], capture_output=True, text=True, cwd=spice.parent, env=ENV)
    return r.stdout + r.stderr


def op_current(spice: Path, srcname: str) -> float:
    """ngspice 跑完 raw 檔後，載入 op1 圖，讀 i(srcname)（網表裡寫 raw 檔的測試電路）。"""
    raws = list(spice.parent.glob("*.raw"))
    if not raws:
        return float("nan")
    rd = spice.parent / "rd.cir"
    rd.write_text(f"* rd\n.control\nload {raws[0].name}\nsetplot op1\nprint {srcname}\n.endc\n.end\n")
    r = subprocess.run(["ngspice", "-b", rd.name], capture_output=True, text=True, cwd=spice.parent, env=ENV)
    m = re.search(rf"^{re.escape(srcname)}\s*=\s*([-+0-9.eE]+)", r.stdout, re.M | re.I)
    return abs(float(m.group(1))) if m else float("nan")


def parse_netlist_fet(spice: Path):
    t = spice.read_text()
    m = re.search(r"^X\w+\s+\S+\s+\S+\s+\S+\s+\S+\s+(sg13_\w+)\s+(.*)$", t, re.M)
    dev, rest = m.group(1), m.group(2)
    p = dict(re.findall(r"(\w+)=([^\s]+)", rest))
    vg = re.search(r"^Vgs\s+\S+\s+\S+\s+([-+0-9.eE]+)", t, re.M | re.I)
    vd = re.search(r"^Vds\s+\S+\s+\S+\s+([-+0-9.eE]+)", t, re.M | re.I)
    return dev, p, float(vg.group(1)), float(vd.group(1))


def osdi_check() -> dict:
    M = f"{TECH}/ngspice/models"
    net = f"""* osdi check: one of every OSDI-backed device
.lib {M}/cornerMOSlv.lib mos_tt
.lib {M}/cornerMOShv.lib mos_tt
.lib {M}/cornerRES.lib res_typ
.lib {M}/cornerCAP.lib cap_typ
.lib {M}/cornerMOSCAP.lib moscap_tt
vg g 0 0.6
vd d 0 0.6
Xn1 d g 0 0 sg13_lv_nmos w=1u l=0.13u ng=1 m=1
Xn2 d g 0 0 sg13_lv_nmos w=1u l=0.13u ng=1 m=1 rfmode=1
Xn3 d g 0 0 sg13_hv_nmos w=1u l=0.45u ng=1 m=1
Xr1 d x 0 rsil w=0.5u l=5u
Xr2 x 0 0 rppd w=0.5u l=5u
Xc1 d 0 cap_cmomi w=5u l=5u
Xc2 d 0 cap_cmomf w=5u l=5u
Xv1 g d g 0 sg13_hv_svaricap w=3.74u l=0.6u
.control
op
show all
.endc
.end
"""
    with tempfile.TemporaryDirectory() as td:
        shutil.copy(TECH / "ngspice" / ".spiceinit", td)
        (Path(td) / "o.cir").write_text(net)
        r = subprocess.run(["ngspice", "-b", "o.cir"], capture_output=True, text=True, cwd=td, env=ENV)
    out = r.stdout + r.stderr
    mods = sorted(set(re.findall(r"^\s*(\w+): A simulator independent device loaded with OSDI", out, re.M)))
    bad = [ln.strip() for ln in out.splitlines() if re.search(r"unknown (device|subckt|model)|osdi.*(fail|cannot|error)|Error:|can't find|could not", ln, re.I)]
    expect = {"PSP103VA", "PSPNQS103VA", "r3_cmc", "mosvar", "cap_cmomi", "cap_cmomf"}
    return {"osdi_devices_seen": mods, "expected": sorted(expect), "all_six_loaded": expect <= set(mods),
            "bad_lines": bad, "pass": expect <= set(mods) and not bad}


def pdk_test(name: str, work: Path) -> dict:
    sch = TECH / "xschem" / "sg13g2_tests" / f"{name}.sch"
    spice = xschem_netlist(sch, work / name, save=True)
    log = ngspice_run(spice)
    dev, p, vgs, vds = parse_netlist_fet(spice)
    i_tb = op_current(spice, "i(vd)")
    w, l = mq.val(p["w"]), mq.val(p["l"])
    d = mq.Dev(PDK, dev, w, l, int(p.get("ng", 1)), int(p.get("m", 1)), "tt")
    r = mq.op_point(d, vgs, vds, vth_cc=False)
    err = abs(r["id"] / i_tb - 1) * 100
    bad = [ln for ln in log.splitlines() if re.search(r"unknown|Error|warning", ln, re.I)]
    return {"testbench": f"sg13g2_tests/{name}.sch (unmodified)", "device": dev, "w_um": w * 1e6, "l_um": l * 1e6,
            "ng": d.ng, "m": d.m, "vgs": vgs, "vds": vds, "id_testbench_A": i_tb, "id_mos_quick_A": r["id"],
            "err_pct": err, "ngspice_warn_lines": bad, "pass": err < 1.0}


def my_tb(work: Path) -> dict:
    xs = CH / "xschem"
    spice = xschem_netlist(xs / "tb_nmos_char.sch", work / "tb", save=False, rcdir=xs)
    log = ngspice_run(spice)
    m = re.search(r"\[ids\]\s*=\s*([-+0-9.eE]+)", log)
    i_tb = abs(float(m.group(1))) if m else float("nan")
    d = mq.Dev(PDK, "sg13_lv_nmos", 10e-6, 0.13e-6, 2, 1, "tt")
    r = mq.op_point(d, 0.6, 0.6, vth_cc=False)
    err = abs(r["id"] / i_tb - 1) * 100
    raw_ok = (spice.parent / "tb_nmos_char.raw").exists()
    # 把 raw 檔與網表複製回 xschem/simulations，教材的 Xschem 畫面讀這裡
    (xs / "simulations").mkdir(exist_ok=True)
    for f in ("tb_nmos_char.spice", "tb_nmos_char.raw"):
        if (spice.parent / f).exists():
            shutil.copy(spice.parent / f, xs / "simulations" / f)
    return {"testbench": "xschem/tb_nmos_char.sch", "id_testbench_A": i_tb, "id_mos_quick_A": r["id"], "err_pct": err,
            "raw_written": raw_ok, "pass": err < 1.0}


def main():
    res = {}
    with Xvfb():
        work = Path(tempfile.mkdtemp(prefix="ch1_xc_"))
        res["osdi"] = osdi_check()
        res["pdk_test_dc_lv_nmos"] = pdk_test("dc_lv_nmos", work)
        res["pdk_test_dc_hv_nmos"] = pdk_test("dc_hv_nmos", work)
        res["my_testbench"] = my_tb(work)
    tj = CH / "data" / "transplant.json"
    if tj.exists():
        cases = json.loads(tj.read_text())
        res["ac_vs_op"] = [{"case": c["case"], "gm_op_mS": c["gm_mS"], "gm_ac_mS": c["gm_ac_mS"], "gm_err_pct": c["gm_err_pct"],
                            "cgg_err_pct": c["cgg_err_pct"], "pass": c["gm_err_pct"] < 1.0} for c in cases]
    (CH / "data").mkdir(exist_ok=True)
    (CH / "data" / "crosscheck.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps({k: (v.get("pass") if isinstance(v, dict) else all(x["pass"] for x in v)) for k, v in res.items()}))
    for k in ("pdk_test_dc_lv_nmos", "pdk_test_dc_hv_nmos", "my_testbench"):
        v = res[k]
        print(f"{k}: Id(tb)={v['id_testbench_A']:.6e}  Id(mos_quick)={v['id_mos_quick_A']:.6e}  差 {v['err_pct']:.4f} %")
    print("OSDI:", res["osdi"]["osdi_devices_seen"], "異常行：", res["osdi"]["bad_lines"])
    sys.exit(0 if all((v.get("pass") if isinstance(v, dict) else all(x["pass"] for x in v)) for v in res.values()) else 1)


if __name__ == "__main__":
    main()
