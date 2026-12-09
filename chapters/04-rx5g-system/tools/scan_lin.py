import sys, json, numpy as np
import rx, lin_tb
variants = json.loads(sys.argv[1])   # list of dicts {path: value}
for var in variants:
    P = rx.params()
    for k, v in var.items():
        d = P
        ks = k.split(".")
        for kk in ks[:-1]: d = d[kk]
        d[ks[-1]] = v
    o = lin_tb.run(P, pins=[-40.0, -35.0, -30.0])
    print(var, "CG %.2f lnaGv %.2f IIP3 %s sl %.2f/%.2f" % (o["cg_db"], o["lna_gv_db_at_pad_chain"], np.round(o["iip3_each"], 1).tolist(), o["slope_fund"], o["slope_im3"]), flush=True)
