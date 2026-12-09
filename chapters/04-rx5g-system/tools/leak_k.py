"""M3: tt27 LO leakage at the RF pad with magnetic coupling k=0.01 tank<->Lg and tank<->Ls (both halves of the tank coupled)."""
import json, rx, fullchain as fc, vt_cal
P = rx.params(); vt = json.load(open("../logs/stage_vt.json"))["vtune_3p6_tt27"]
out = {}
for tag, tgts in (("k0", []), ("lg", ["xlna.xlg"]), ("ls", ["xlna.xls"]), ("both", ["xlna.xlg", "xlna.xls"])):
    ex = ""
    for i, t in enumerate(tgts):
        for h in ("l0a", "l0b"):
            ex += f"Kc{i}{h} l.xvco.xtank.{h} l.{t}.l0 0.01\n" if tgts else ""
    m = fc.measure_cg(P, vt, extra=ex, swsoa=False)[0]
    out[tag] = {k: m.get(k) for k in ("lo_leak_rfpad_dbm", "cg_i_db", "flo_ghz")}
    print(tag, out[tag], flush=True)
json.dump(out, open("../data/lo_leak_k.json", "w"), indent=1)
