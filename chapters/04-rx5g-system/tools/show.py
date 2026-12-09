import json
d=json.load(open("../data/ch4_typ.json"))
def r(x):
    return round(x,3) if isinstance(x,float) else x
def flat(o,keep):
    return {k:r(o[k]) for k in keep if k in o}
print("vt",d["vt"]["vtune_3p6_tt27"]); l=d["lna"]
print("lna",flat(l,["gv_3p5","gv_min","gv_max","s11_max","s11_3p5","idm1","zout_3p5_ohm","rs_eq_ohm"]),l["nf"])
m=d["mixer_lintb"]; print("lin",flat(m,["cg_db","iip3_dbm","iip3_each","slope_fund","slope_im3"]))
c=d["full_chain"]; print("chain",{k:r(v) for k,v in c.items() if not isinstance(v,(dict,list))}); print(c["soa"],c["lv_peaks"])
i=d["iip3_chain"]; print("iip3",flat(i,["iip3_dbm","iip3_each","slope_fund","slope_im3"]))
n=d["nf"]; print("nf",{k:r(v) for k,v in n.items() if not isinstance(v,(dict,str))}, n["mixer"])
print(d["vco_tt27"]["f_min_ghz"],d["vco_tt27"]["f_max_ghz"],d["vco_tt27"]["tuning_pm_pct"],d["vco_tt27"]["amp_se_pk"]); print(d["vco_corners"]["covered"],d["vco_corners"]["worst_fmax_ghz"],d["vco_corners"]["worst_fmin_ghz"],d["vco_corners"]["amp_se_max"])
print(d["bias"]["rails"],d["bias"]["issues"])
