#!/usr/bin/env python3
"""IHP SG13G2 PDK 元件目錄：列出 Xschem 符號庫 sg13g2_pr 裡的所有元件，並可用關鍵字快速搜尋。

資料來源（全部從本機 PDK 讀）：
  * libs.tech/xschem/sg13g2_pr/*.sym       元件名稱、接腳、預設 W/L/ng/m
  * libs.tech/ngspice/models/*.lib          .subckt 參數（w/l/ng/m/rfmode…）與對應的 corner 檔
  * libs.tech/xschem/sg13g2_tests/*.sch     哪些測試電路用到這個元件
分類與中文說明由本檔的 INFO 表（依元件命名）提供。

用法：
  python3 pdk_catalog.py                    # 印版本與摘要，並寫出 pdk_catalog.md
  python3 pdk_catalog.py find nmos 1.2      # 關鍵字搜尋（全部關鍵字都要符合，不分大小寫）
  python3 pdk_catalog.py find hbt
  python3 pdk_catalog.py show sg13_lv_nmos  # 單一元件的詳細資料
  python3 pdk_catalog.py --json             # 版本與元件數（給 make_results 用）
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path


def find_root() -> Path:
    for c in (os.environ.get("PDK_ROOT", ""), "/root/IHP-Open-PDK", "/root/.ciel"):
        if c and (Path(c) / "ihp-sg13g2" / "libs.tech").is_dir():
            return Path(c)
    sys.exit("找不到 ihp-sg13g2；請 export PDK_ROOT=/root/IHP-Open-PDK（或 ciel 的 /root/.ciel）")


PDK_ROOT = find_root()
PDK = "ihp-sg13g2"
TECH = PDK_ROOT / PDK / "libs.tech"
SYM_DIR = TECH / "xschem" / "sg13g2_pr"
MODELS = TECH / "ngspice" / "models"
TESTS = TECH / "xschem" / "sg13g2_tests"
OUT_DIR = Path(__file__).resolve().parents[1]

# 名稱 → (大類, 電壓, 說明, 模擬要載入的 .lib)
LV, HV = "1.2 V", "3.3 V"
INFO = {
    "sg13_lv_nmos": ("MOS", LV, "低壓 NMOS（Lmin 0.13 µm），類比/RF 首選；PSP103", "cornerMOSlv.lib mos_tt"),
    "sg13_lv_pmos": ("MOS", LV, "低壓 PMOS（Lmin 0.13 µm）", "cornerMOSlv.lib mos_tt"),
    "sg13_hv_nmos": ("MOS", HV, "高壓 NMOS（Lmin 0.45 µm），I/O、開關；不適合 RF", "cornerMOShv.lib mos_tt"),
    "sg13_hv_pmos": ("MOS", HV, "高壓 PMOS（Lmin 0.4 µm）", "cornerMOShv.lib mos_tt"),
    "sg13_lv_rf_nmos": ("MOS", LV, "低壓 NMOS 的 RF 版（含閘極電阻/寄生，Lmin 0.72 µm 預設），或 lv_nmos 加 rfmode=1", "cornerMOSlv.lib mos_tt"),
    "sg13_lv_rf_pmos": ("MOS", LV, "低壓 PMOS 的 RF 版", "cornerMOSlv.lib mos_tt"),
    "sg13_hv_rf_nmos": ("MOS", HV, "高壓 NMOS 的 RF 版", "cornerMOShv.lib mos_tt"),
    "sg13_hv_rf_pmos": ("MOS", HV, "高壓 PMOS 的 RF 版", "cornerMOShv.lib mos_tt"),
    "npn13G2": ("HBT", "", "SiGe HBT（fT/fmax ≈ 350/450 GHz），4 腳（C B E 與基板），VBIC", "cornerHBT.lib hbt_typ"),
    "npn13G2_5t": ("HBT", "", "npn13G2 的 5 腳版（多一個溫度節點 dt）", "cornerHBT.lib hbt_typ"),
    "npn13G2l": ("HBT", "", "低壓/低 BVceo 版 HBT（較高 fT）", "cornerHBT.lib hbt_typ"),
    "npn13G2l_5t": ("HBT", "", "npn13G2l 的 5 腳版", "cornerHBT.lib hbt_typ"),
    "npn13G2v": ("HBT", "", "高壓版 HBT（較高 BVceo）", "cornerHBT.lib hbt_typ"),
    "npn13G2v_5t": ("HBT", "", "npn13G2v 的 5 腳版", "cornerHBT.lib hbt_typ"),
    "pnpMPA": ("BJT", "", "寄生垂直 PNP（能隙參考、溫度感測）", "cornerHBT.lib hbt_typ"),
    "cap_cmim": ("被動", "", "MIM 電容（≈1.5 fF/µm²），線性好，RF 匹配首選", "cornerCAP.lib cap_typ"),
    "cap_rfcmim": ("被動", "", "RF 用 MIM 電容（含寄生子電路）", "cornerCAP.lib cap_typ"),
    "cap_cpara": ("被動", "", "寄生電容（子電路 cparasitic）", "cornerCAP.lib cap_typ"),
    "cap_cmomi": ("被動", "", "金屬指叉式 MOM 電容（OSDI 模型 cap_cmomi）", "cornerCAP.lib cap_typ"),
    "cap_cmomf": ("被動", "", "金屬指叉式 MOM 電容（OSDI 模型 cap_cmomf）", "cornerCAP.lib cap_typ"),
    "rsil": ("被動", "", "矽化 poly 電阻（≈7 Ω/□，低阻）", "cornerRES.lib res_typ"),
    "rppd": ("被動", "", "P+ poly 電阻（≈250 Ω/□）", "cornerRES.lib res_typ"),
    "rhigh": ("被動", "", "高阻 poly 電阻（≈1.3 kΩ/□）", "cornerRES.lib res_typ"),
    "ntap1": ("被動", "", "N 井接點（基板/井接觸電阻模型）", "cornerRES.lib res_typ"),
    "ptap1": ("被動", "", "P 基板接點", "cornerRES.lib res_typ"),
    "ntap1_ring": ("被動", "", "環形 N 井接點", "cornerRES.lib res_typ"),
    "ptap1_ring": ("被動", "", "環形 P 基板接點", "cornerRES.lib res_typ"),
    "inductor": ("被動", "", "螺旋電感（單層，只有 EM/s2p 模型，無 ngspice 模型）", ""),
    "inductor3": ("被動", "", "三繞組螺旋電感（只有 EM 模型）", ""),
    "moscap_n": ("MOS 電容", LV, "NMOS 閘極電容（可當變容器）", "cornerMOSCAP.lib moscap_tt"),
    "moscap_p": ("MOS 電容", LV, "PMOS 閘極電容", "cornerMOSCAP.lib moscap_tt"),
    "sg13_svaricap": ("MOS 電容", HV, "MOS 變容器（hv varactor）", "cornerMOSCAP.lib moscap_tt"),
    "dantenna": ("二極體", "", "天線效應保護二極體（N）", "cornerDIO.lib dio_tt"),
    "dpantenna": ("二極體", "", "天線效應保護二極體（P）", "cornerDIO.lib dio_tt"),
    "schottky_nbl1": ("二極體", "", "蕭特基二極體", "cornerDIO.lib dio_tt"),
    "isolbox": ("二極體", "", "深 N 井隔離盒（寄生二極體模型）", "cornerDIO.lib dio_tt"),
    "diodevdd_2kv": ("ESD", "", "ESD 二極體（接 VDD，2 kV HBM）", "cornerDIO.lib dio_tt"),
    "diodevdd_4kv": ("ESD", "", "ESD 二極體（接 VDD，4 kV）", "cornerDIO.lib dio_tt"),
    "diodevss_2kv": ("ESD", "", "ESD 二極體（接 VSS，2 kV）", "cornerDIO.lib dio_tt"),
    "diodevss_4kv": ("ESD", "", "ESD 二極體（接 VSS，4 kV）", "cornerDIO.lib dio_tt"),
    "nmoscl_2": ("ESD", "", "ESD 箝位 NMOS（2 kV 版）", "cornerMOShv.lib mos_tt"),
    "nmoscl_4": ("ESD", "", "ESD 箝位 NMOS（4 kV 版）", "cornerMOShv.lib mos_tt"),
    "bondpad": ("Pad", "", "接合墊（含寄生 RC 子電路）", "sg13g2_bondpad.lib"),
    "annotate_fet_params": ("輔助", "", "Xschem 用：在圖上標註 FET op 值（非元件）", ""),
    "annotate_bip_params": ("輔助", "", "Xschem 用：在圖上標註 BJT op 值（非元件）", ""),
    "gallery": ("輔助", "", "元件總覽頁（子電路符號）", ""),
    "sub": ("輔助", "", "基板標籤（非元件）", ""),
}


def parse_sym(p: Path) -> dict:
    t = p.read_text(errors="ignore")
    k = re.search(r"^K \{(.*?)^\}", t, re.S | re.M)
    kb = k.group(1) if k else ""
    typ = re.search(r"type=(\S+)", kb)
    tm = re.search(r'template="(.*?)"', kb, re.S)
    params = {}
    if tm:
        for m in re.finditer(r'(\w+)=("[^"]*"|\S+)', tm.group(1)):
            params[m.group(1)] = m.group(2).strip('"')
    pins = re.findall(r"^B 5 [^{]*\{name=(\w+)", t, re.M)
    return {"type": typ.group(1) if typ else "", "params": params, "pins": pins}


def subckt_info(name: str):
    """從 ngspice 模型檔找 `.subckt name`，回傳 (檔名, 接腳, 參數字串)。"""
    for f in sorted(MODELS.glob("*.lib")):
        lines = f.read_text(errors="ignore").splitlines()
        for i, ln in enumerate(lines):
            m = re.match(rf"^\.subckt\s+{re.escape(name)}\s+(.*)$", ln, re.I)
            if m:
                body = m.group(1)
                j = i + 1
                while j < len(lines) and lines[j].startswith("+"):
                    body += " " + lines[j][1:].strip()
                    j += 1
                toks = body.split()
                pins = [t for t in toks if "=" not in t]
                params = [t for t in toks if "=" in t]
                return f.name, pins, params
    return None


def tests_using(name: str) -> list[str]:
    out = []
    for f in sorted(TESTS.glob("*.sch")):
        if re.search(rf"\b{re.escape(name)}(\.sym)?\b", f.read_text(errors="ignore")):
            out.append(f.name)
    return out


def version() -> dict:
    root = PDK_ROOT
    git = ""
    if (root / ".git").exists():
        r = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%H"], capture_output=True, text=True)
        git = r.stdout.strip()
        d = subprocess.run(["git", "-C", str(root), "describe", "--tags", "--always"], capture_output=True, text=True)
        desc = d.stdout.strip()
    else:
        desc = ""
    return {"pdk_root": str(root), "commit": git, "describe": desc}


def build() -> list[dict]:
    if not SYM_DIR.is_dir():
        sys.exit(f"找不到符號庫 {SYM_DIR}")
    rows = []
    for p in sorted(SYM_DIR.glob("*.sym")):
        n = p.stem
        s = parse_sym(p)
        cls, volt, note, lib = INFO.get(n, ("其他", "", "", ""))
        sc = subckt_info(n)
        rows.append({"name": n, "cls": cls, "volt": volt, "note": note, "lib": lib, "sym": s,
                     "has_model": bool(sc) or n.startswith("sg13_"), "pins": s["pins"]})
    return rows


def md_table(rows) -> str:
    v = version()
    s = (f"# IHP SG13G2 元件目錄（精簡版）\n\nPDK commit `{v['commit'][:12]}`（{v['describe']}），來源：`libs.tech/xschem/sg13g2_pr`，共 {len(rows)} 個符號。\n"
         "大類：MOS／HBT／被動／ESD／其他；電壓為標稱值（lv 最大 1.5 V）。\n\n"
         "| 元件 | 大類 | 電壓 | 說明 |\n|---|---|---|---|\n")
    for r in rows:
        s += f"| `{r['name']}` | {r['cls']} | {r['volt']} | {r['note']} |\n"
    return s


def kw_match(r, kws) -> bool:
    hay = " ".join([r["name"], r["cls"], r["volt"], r["note"], r["lib"]]).lower()
    # 同義詞：讓 "1.2v"、"nmos"、"電阻" 這類查法都找得到
    syn = {"電阻": "電阻 res poly", "電容": "電容 cap", "電晶體": "mos hbt npn", "電感": "電感 inductor"}
    hay += " " + " ".join(syn[k] for k in syn if k in hay)
    hay2 = hay.replace(" v", "v")
    return all(k.lower() in hay or k.lower() in hay2 for k in kws)


def main():
    a = sys.argv[1:]
    rows = build()
    if a and a[0] == "--json":
        v = version()
        v["n_symbols"] = len(rows)
        v["by_class"] = {c: sum(1 for r in rows if r["cls"] == c) for c in sorted({r["cls"] for r in rows})}
        print(json.dumps(v, ensure_ascii=False))
        return
    if a and a[0] == "find":
        hits = [r for r in rows if kw_match(r, a[1:])]
        print(f"找到 {len(hits)} 個符合 {' '.join(a[1:])} 的元件：")
        for r in hits:
            print(f"  {r['name']:<18} {r['cls']:<8} {r['volt']:<7} {r['note']}")
        return
    if a and a[0] == "show":
        n = a[1] if len(a) > 1 else sys.exit("用法：pdk_catalog.py show <元件名>")
        r = next((x for x in rows if x["name"] == n), None)
        if not r:
            sys.exit(f"沒有 {n}；用 find 查（例如 find nmos）")
        print(f"元件  {n}   [{r['cls']}] {r['volt']}\n說明  {r['note']}")
        print(f"符號  {SYM_DIR / (n + '.sym')}")
        print(f"接腳  {' '.join(r['pins'])}   （Xschem type={r['sym']['type']}）")
        print("預設參數（符號 template）：  " + "  ".join(f"{k}={v}" for k, v in r['sym']['params'].items()))
        sc = subckt_info(n)
        if sc:
            print(f"SPICE 子電路  {n} {' '.join(sc[1])}   定義在 models/{sc[0]}")
            print("  參數：" + "  ".join(sc[2]))
        if r["lib"]:
            print(f"載入模型  .lib {r['lib']}   （路徑 {MODELS}）")
        t = tests_using(n)
        if t:
            print("PDK 測試電路  sg13g2_tests/" + ", ".join(t))
        if n.startswith("sg13_"):
            print("提醒  w 是『總寬』，finger 數是 ng（不是 nf），m 是並聯倍數；模型為 PSP103（需 OSDI）")
        return
    v = version()
    print(f"IHP SG13G2  PDK_ROOT={v['pdk_root']}  commit={v['commit'][:12]} ({v['describe']})")
    by: dict[str, int] = {}
    for r in rows:
        by[r["cls"]] = by.get(r["cls"], 0) + 1
    print(f"符號庫 sg13g2_pr：{len(rows)} 個符號 → " + "、".join(f"{k} {n}" for k, n in by.items()))
    (OUT_DIR / "pdk_catalog.md").write_text(md_table(rows), encoding="utf-8")
    print(f"已寫出 {OUT_DIR / 'pdk_catalog.md'}")


if __name__ == "__main__":
    main()
