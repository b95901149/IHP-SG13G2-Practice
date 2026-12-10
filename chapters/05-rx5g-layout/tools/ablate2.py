#!/usr/bin/env python3
"""ablate2.py - ch5: split group f (LNA-internal nets) and test one fix loop for the LNA bias shift.  -> data/ablate2_tt27.json
s1 route R (~5.7 ohm) degenerates M1's source but not the mirror reference MR -> I(VDD12) 4.29 -> 3.39 mA.
Fix candidates (full back-annotation, V_TUNE re-bisected): smaller MR (higher mirror ratio) to restore the current; s1 route R / 4 (wider TopMetal1
+ TopMetal2 strap and a full via array at the M1 source = layout change)."""
import json, copy, sys
import ablate as A
FULL = list(A.GROUPS)
def P_mr(w, ng):
    P = copy.deepcopy(A.P0); P["lna"]["mr"] = dict(w=w, l=0.13, ng=ng); return P
cfg = {"+s1": ["s1"], "+g0g": ["g0", "g"], "+d2": ["d2"],
       "full_mr21": (FULL, P_mr(21.0, 7), None), "full_mr18": (FULL, P_mr(18.0, 6), None),
       "full_s1R/4": (FULL, A.P0, {"s1": 0.25}), "full_s1R/4_mr21": (FULL, P_mr(21.0, 7), {"s1": 0.25})}
vt0 = {k: 1.671 for k in cfg if k.startswith("full")}
res = A.run(cfg, vt0=vt0)
json.dump(dict(note=__doc__, configs=res), open(A.DATA / "ablate2_tt27.json", "w"), indent=1, default=str)
for n, c in res.items():
    r = c["result"]; print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
