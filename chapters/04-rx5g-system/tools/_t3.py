import fullchain as F, rx, rxsim, json
from collections import Counter
P=rx.params()
out,r,_=F.measure_cg(P,1.3658)
print({k: round(v,4) for k,v in out.items()})
lv=Counter(); hv=Counter()
for it in r["soa"]["items"]:
    (lv if "lv_" in it["device"] else hv)[it["type"]]+=it["count"]
print("lv",dict(lv),"hv",dict(hv))
for it in r["soa"]["items"]:
    if "lv_" in it["device"]: print(it)
for it in r["soa"]["items"]:
    if it["type"] in ("vgb","vgs","vgd","vds"): print(it["device"],it["type"],it["count"],round(it["max_value"],3),it["limit"])
dev=Counter()
for it in r["soa"]["items"]:
    if it["type"]=="vdb": dev[it["device"].split(".")[1]]+=it["count"]
print(dict(dev))
