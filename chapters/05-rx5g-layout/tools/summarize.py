#!/usr/bin/env python3
"""merge data/blocks/*.json + drc/*.json + lvs/*.json -> data/blocks_summary.json (and a compact console table)"""
import glob, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = {"blocks": {}, "issues": []}
for f in sorted(glob.glob(R + "/data/blocks/*.json")):
    b = json.load(open(f)); n = b["name"]
    d = json.load(open(R + "/drc/%s.json" % n)) if os.path.exists(R + "/drc/%s.json" % n) else None
    l = json.load(open(R + "/lvs/%s.json" % n)) if os.path.exists(R + "/lvs/%s.json" % n) else None
    out["blocks"][n] = dict(
        bbox_um=b["bbox_um"], size_um=b["size_um"], devices=b.get("n_ref_devices"), layout_devices=l["total_layout"] if l else None,
        drc_violations=d["total"] if d else None, drc_rules=list(d["violations"])[:8] if d else None,
        lvs=("match" if l["match"] else "mismatch") if l else None, ports=b["ports"], ref_netlist=b.get("ref_netlist"),
        seconds=dict(drc=d["seconds"] if d else None, lvs=l["seconds"] if l else None))
    print("%-8s %6.1f x %6.1f  drc=%s lvs=%s" % (n, b["size_um"][0], b["size_um"][1], out["blocks"][n]["drc_violations"], out["blocks"][n]["lvs"]))
out["q_iqbuf"] = "same cell as iqbuf: ch4 netlists iqbuf/q_iqbuf differ only in the subckt name"
json.dump(out, open(R + "/data/blocks_summary.json", "w"), indent=1)
