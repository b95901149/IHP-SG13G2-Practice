#!/usr/bin/env python3
"""opt.py - hand calculation + bounded Nelder-Mead optimisation of the LNA (tt27, gamma = 1).  Writes ch3_results.json["design"]."""
import json
import math
import sys

import numpy as np

import lab
import lna

F0 = 3.5e9
W0 = 2 * math.pi * F0
HC_BODY = """* hand calc op
Iref 0 d {i}
Xm d d 0 0 sg13_lv_nmos w={w}u l=0.13u ng={ng} m=1
.control
op
let gm = @n.xm.nsg13_lv_nmos[gm]
let cgg = @n.xm.nsg13_lv_nmos[cgg]
let cgs = -@n.xm.nsg13_lv_nmos[cgs]
let vgs = v(d)
print gm cgg cgs vgs
.endc
"""


def hand_calc(id_ma=5.0):
    rows = []
    for ng in (40, 60, 80, 100, 140, 180):
        out, _ = lab.run_local(HC_BODY.format(i=id_ma * 1e-3, w=ng * lna.WF, ng=ng))
        m = lab.meas(out)
        wt = m["gm"] / m["cgg"]
        ls = 50 / wt
        ltot = 1 / (W0 ** 2 * m["cgg"])
        rows.append({"ng": ng, "W_um": ng * lna.WF, "id_mA": id_ma, "gm_mS": m["gm"] * 1e3, "cgg_fF": m["cgg"] * 1e15,
                     "vgs_V": m["vgs"], "fT_GHz": wt / 2 / math.pi / 1e9, "ls_hand_nH": ls * 1e9,
                     "lg_plus_ls_hand_nH": ltot * 1e9, "lg_hand_nH": (ltot - ls) * 1e9})
    return rows


def main():
    hc = hand_calc()
    pick = next((r for r in hc if r["lg_plus_ls_hand_nH"] <= 5.0), hc[-1])
    x0 = [pick["ng"], 5.0, max(pick["lg_hand_nH"], 1.5), max(pick["ls_hand_nH"], 0.1), 2.0, 300, 500, 200, 50]
    print("start", x0, flush=True)
    best_x, best_f, paths, n_eval = np.array(x0, float), 1e9, [], 0
    x = np.array(x0, float)
    for rnd in range(int(sys.argv[1]) if len(sys.argv) > 1 else 4):
        p, fx, path, n = lna.main_opt(x, iters=150)
        n_eval += n
        paths.append({"round": rnd, "start_cost": path[0], "end_cost": fx, "iterations": len(path), "evals": n})
        x = np.array([p[k] for k in lna.KEYS], float)
        print("round", rnd, fx, p, flush=True)
        if fx < best_f - 1e-3:
            best_f, best_x = fx, x.copy()
        else:
            break
    p = lna.to_p(best_x)
    r, info = lna.eval_spec(p)
    lab.json_update("design_opt", {"hand_calc_table": hc, "hand_calc_pick": pick, "start_vector": dict(zip(lna.KEYS, x0)),
                                   "rounds": paths, "total_evals": n_eval, "cost_final": best_f,
                                   "final_params_raw": p, "final_meas_tt27_gamma1": r["meas"],
                                   "optimiser": "bounded Nelder-Mead (own implementation, tools/lab.py), scipy not available; cost = squared "
                                                "violations of S11<=-13.5 dB, S21>=17.5, NF<=2.0, Id<=5.8 mA, mu>=1.1 + 0.05 NF + 0.02 Id"})
    print(json.dumps(p), r["meas"])


if __name__ == "__main__":
    main()
