import json, rx, spiral as sp
P=rx.params(); a=P["lna"]
d={}
for k in("lg","ls","ld"):
    s=sp.Spiral(k,a[k]["w"],a[k]["s"],a[k]["d"],a[k]["nr"]); d["lna_"+k]=dict(L_nH=round(s.L*1e9,2),outer_um=round(s.d_out,1),Q3p5=round(float(s.q(3.5e9)),1))
t=P["vco"]["tank"]; s=rx.ind3_spiral(t); d["vco_tank_inductor3"]=dict(w=t["w"],s=t["s"],d=t["d"],nr_r=t["nr"],k=t["k"],L_nH=round(s.L*1e9,2),outer_um=round(s.d_out,1),Q3p6=round(float(s.q(3.6e9)),1))
d["lna"]={k:a[k] for k in("m1","m2","mr","cd","cout","rd","cex","cin_wl")}
for k in("mixer","vco","lobuf","isobuf","iqnet","iqbuf","bias","biasq"): d[k]=P[k]
json.dump(d,open("../data/design_values.json","w"),indent=1); print(json.dumps(d["vco_tank_inductor3"]),d["lna_lg"],d["lna_ld"],d["lna_ls"])
