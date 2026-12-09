"""varicap_cv.py - C-V of sg13_hv_svaricap between G1 and G2 (differential), at 3.6 GHz; G1/G2 DC = 1.0 V, well = V_TUNE (data/varicap_cv.json)"""
import json, numpy as np
import rx, rxsim
res = {}
for (w, l) in [(3.74, 0.3), (9.74, 0.3), (3.74, 0.8), (9.74, 0.8), (3.74, 0.6)]:
    body = ""
    vts = [0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.3]
    for i, vt in enumerate(vts):
        body += f"Vw{i} w{i} 0 {vt}\nVg{i} g{i} 0 dc 1.0 ac 1\nXv{i} g{i} w{i} gb{i} 0 sg13_hv_svaricap w={w}u l={l}u Nx=1\nVgb{i} gb{i} 0 dc 1.0\n"
    body += ".control\nop\nac lin 1 3.6G 3.6G\n"
    for i in range(len(vts)):
        body += f"let c{i} = abs(imag(i(vg{i})))/(2*pi*3.6e9)*1e15\nprint c{i}\nlet q{i} = abs(imag(i(vg{i}))/real(i(vg{i})))\nprint q{i}\n"
    body += ".endc\n"
    r = rxsim.run(body, swsoa=False)
    m = r["meas"]
    res[f"w{w}_l{l}"] = {f"{vt}": (round(m.get(f"c{i}", 0), 2), round(m.get(f"q{i}", 0), 1)) for i, vt in enumerate(vts)}
    print(f"w={w} l={l}", res[f"w{w}_l{l}"])
    if not r["ok"]: print(rxsim.errs(r))
json.dump(res, open("../data/varicap_cv.json", "w"), indent=1)
