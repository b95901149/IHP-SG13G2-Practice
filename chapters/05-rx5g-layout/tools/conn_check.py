"""connectivity check of the routed top: opens (pins of a net in different components) and shorts (pins of different nets in one component)
   bash tools/kl.sh tools/conn_check.py"""
import json
import os
import pya
ly = pya.Layout()
ly.read(os.path.join(root, "layout", "rx_top.gds"))
top = ly.top_cells()[0]
for c_ in ly.each_cell():       # the inductor coils conduct in the metal view only (LVS treats them as devices): drop them
    if c_.name.lower().startswith("inductor"):
        for k_ in ((126, 0), (134, 0), (125, 0), (133, 0)):
            c_.shapes(ly.layer(*k_)).clear()
top.flatten(True)
pins = json.load(open(os.path.join(root, "data", "top_pins.json")))
LY = dict(M1=(8, 0), V1=(19, 0), M2=(10, 0), V2=(29, 0), M3=(30, 0), V3=(49, 0), M4=(50, 0), V4=(66, 0), M5=(67, 0), TV1=(125, 0), T1=(126, 0),
          TV2=(133, 0), T2=(134, 0))
l2n = pya.LayoutToNetlist(pya.RecursiveShapeIterator(ly, top, []))
R = {k: l2n.make_layer(ly.layer(*v), k) for k, v in LY.items()}
for a, b, c in (("M1", "V1", "M2"), ("M2", "V2", "M3"), ("M3", "V3", "M4"), ("M4", "V4", "M5"), ("M5", "TV1", "T1"), ("T1", "TV2", "T2")):
    l2n.connect(R[a]); l2n.connect(R[a], R[b]); l2n.connect(R[b], R[c])
l2n.connect(R["T2"])
l2n.extract_netlist()
comp = {}
for p in pins:
    n = l2n.probe_net(R["M3"], pya.DPoint(p["x"], p["y"]))
    p["cid"] = n.cluster_id if n else None
bynet = {}
for p in pins:
    bynet.setdefault(p["net"], []).append(p)
nopen = nshort = 0
byc = {}
for p in pins:
    byc.setdefault(p["cid"], set()).add(p["net"])
for n, ps in bynet.items():
    ids = {p["cid"] for p in ps}
    if len(ids) > 1 or None in ids:
        nopen += 1
        print("OPEN ", n, [(p["inst"], p["port"], p["cid"]) for p in ps])
for c, ns in byc.items():
    if len(ns) > 1:
        nshort += 1
        print("SHORT", c, sorted(ns))
print("opens %d shorts %d" % (nopen, nshort))
dbg = globals().get("dbg")
if dbg:
    items = json.load(open(os.path.join(root, "data", "top_items.json")))[dbg]
    LK = dict(Metal3="M3", Metal4="M4", Metal5="M5", TopMetal1="T1")
    for it in items:
        if it[0] == "w":
            c = pya.DPoint((it[2] + it[4]) / 2, (it[3] + it[5]) / 2)
            n = l2n.probe_net(R[LK[it[1]]], c)
            print("w", it[1], round(c.x, 1), round(c.y, 1), n.cluster_id if n else None)
        else:
            for lk in (it[1], it[2]):
                n = l2n.probe_net(R[LK[lk]], pya.DPoint(it[3], it[4]))
                print("v", lk, it[3], it[4], n.cluster_id if n else None)
