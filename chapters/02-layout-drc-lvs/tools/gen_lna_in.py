"""LNA input stage + pad block (ch3 will size it; here it only has to be DRC/LVS clean):

  bondpad (RFIN) --+-- diodevdd_2kv --> VDD        RFIN --| C1 (cmim, DC block) |-- G --> MN1 gate
                   +-- diodevss_2kv --> VSS        MN1: sg13_lv_nmos W=48u (8 x 6u) L=0.13u, drain = OUT
                                                   MN1 source S --> L1 (inductor2, degeneration) --> VSS

    KLAYOUT_PATH=<pdk>/libs.tech/klayout klayout -zz -r tools/gen_lna_in.py -rd root=<chapter dir>

Writes layout/lna_in.gds and data/lna_in_devices.json. Routing: Metal3 for RFIN and VDD (via_stack pcells down to the
ESD Metal2/Metal1 pins and up to the MIM's TopMetal1), Metal5 + Metal1 for the gate, Metal3/TopMetal2 for the inductor.
Substrate = net VSS (p+ taps + the ESD guard rings); no bypass capacitor in this block.
"""
import json
import os
import sys

import pya

ROOT = globals().get("root") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import zoo_lib as Z  # noqa: E402
from zoo_lib import pcell, place, label, box, via, add_dev  # noqa: E402

ly = Z.new_layout()
top = ly.create_cell("lna_in")

# ---- bondpad: bbox lower-left at (0,0) -> centre (40, 40)
pc = pcell(ly, "bondpad", {})
off, bb = place(top, pc, 0, 0)
pad_x, pad_y = 40.0, 40.0
label(top, "TopMetal2T", pad_x, pad_y, "RFIN")
add_dev("BP1", "bondpad", "bondpad", ["RFIN"], {})

# ---- ESD diodes (PAD pin = Metal2 left plate; diodevdd VDD = Metal2 right plate; diodevss VDD = Metal1 ring top)
ESD_Y = 48.0
pc = pcell(ly, "esd", dict(model="diodevdd_2kv"))
o1, _ = place(top, pc, 95, ESD_Y)
pc = pcell(ly, "esd", dict(model="diodevss_2kv"))
o2, _ = place(top, pc, 115, ESD_Y)
pad1 = (o1[0] - 0.32, o1[1] + 18.535)
vdd1 = (o1[0] + 9.15, o1[1] + 18.99)
pad2 = (o2[0] - 0.20, o2[1] + 18.535)
vdd2 = (o2[0] + 4.86, o2[1] + 36.375)
via(top, "Metal2", "Metal3", pad1[0], pad1[1], vn=(3, 6))
via(top, "Metal2", "Metal3", pad2[0], pad2[1], vn=(3, 6))
via(top, "Metal2", "Metal3", vdd1[0], vdd1[1], vn=(3, 6))
via(top, "Metal1", "Metal3", vdd2[0], vdd2[1], vn=(2, 2))

# RFIN: M3 trunk from the pad to the DC-block cap + stubs up to both PAD pins
box(top, "Metal3", pad_x, 37, 136.5, 43)
for p in (pad1, pad2):
    box(top, "Metal3", p[0] - 1.5, 37, p[0] + 1.5, p[1] + 1)
# VDD: M3 rail above the diodes + stubs down
RAIL_Y1, RAIL_Y2 = 92.0, 98.0
box(top, "Metal3", vdd1[0] - 3, RAIL_Y1, vdd2[0] + 3, RAIL_Y2)
box(top, "Metal3", vdd1[0] - 1.5, vdd1[1] - 1, vdd1[0] + 1.5, RAIL_Y1 + 1)
box(top, "Metal3", vdd2[0] - 1.5, vdd2[1] - 1, vdd2[0] + 1.5, RAIL_Y1 + 1)
label(top, "Metal3T", vdd1[0] + 6, (RAIL_Y1 + RAIL_Y2) / 2, "VDD")

# ---- DC-block MIM  C1 (top plate = RFIN on TopMetal1, bottom plate Metal5 = gate node G)
pc = pcell(ly, "cmim", dict(w="10u", l="10u", Calculate="C"))
oc, cb = place(top, pc, 140, 35)
cx1, cy1, cx2, cy2 = cb.left, cb.bottom, cb.right, cb.top           # Metal5 plate extent (um)
via(top, "Metal3", "TopMetal1", 135.0, 40.0, vn=(2, 2), vt1=(2, 2))
box(top, "TopMetal1", 133.0, 38.0, cx1 + 3.0, 42.0)                   # bridge to the TM1 top plate
label(top, "TopMetal1T", 135.0, 40.0, "RFIN")
# gate node: Metal5 extension to a landing, via stack down to Metal1
box(top, "Metal5", cx2 - 1.0, 38.0, 158.5, 44.0)
via(top, "Metal1", "Metal5", 157.0, 41.0, vn=(3, 3))
add_dev("C1", "cap_cmim", "cmim", ["RFIN", "G"], dict(w="10u", l="10u", m=1))

# ---- MN1
m = Z.mos(top, "nmos", "MN1", 165, 36, w=48, l=0.13, ng=8, nets=dict(D="OUT", G="G", S="S"), bulk_net="VSS")
gx, gy = m["G"]
box(top, "Metal1", 156.5, 40.7, gx + 0.15, 41.4)                       # landing -> up/down to the gate pad
box(top, "Metal1", gx - 0.15, gy, gx + 0.15, 41.4)

# ---- source degeneration inductor L1 (LA = S, LB = VSS)
pc = pcell(ly, "inductor2", {})
oi, ib = place(top, pc, 200, 0)
la = (oi[0] - 2.05, oi[1] + 0.0)
lb = (oi[0] + 2.05, oi[1] + 0.0)
sx = (m["S_x"][0] + m["S_x"][1]) / 2
sy = (m["S_x"][2] + m["S_x"][3]) / 2
via(top, "Metal1", "Metal3", sx, sy, vn=(2, 2))
via(top, "Metal3", "TopMetal2", la[0], la[1], vn=(2, 2), vt1=(1, 1), vt2=(1, 1))
box(top, "Metal3", sx - 1.5, -9.5, sx + 1.5, sy + 0.5)
box(top, "Metal3", sx - 1.5, -9.5, la[0] + 1.5, -6.5)
box(top, "Metal3", la[0] - 1.5, -9.5, la[0] + 1.5, la[1] + 0.5)
via(top, "Metal1", "TopMetal2", lb[0], lb[1], vn=(2, 2), vt1=(1, 1), vt2=(1, 1))
box(top, "Metal1", lb[0] - 0.4, -10.2, lb[0] + 0.4, lb[1])
Z.ptap(top, lb[0] - 0.39, -10.5, "VSS")
add_dev("L1", "inductor", "ind2", ["S", "VSS", "VSS"], dict(w="2u", s="2.1u", d="15.48u", nr_r=1))

# ---- ESD devices (terminal order for the PDK reader: diodevdd B E C = vdd pad sub, diodevss C E B = vdd pad sub)
add_dev("D1", "diodevdd_2kv", "esd", ["VDD", "RFIN", "VSS"], dict(m=1))
add_dev("D2", "diodevss_2kv", "esd", ["VDD", "RFIN", "VSS"], dict(m=1))

out = os.path.join(ROOT, "layout", "lna_in.gds")
ly.write(out)
json.dump(Z.DEVICES, open(os.path.join(ROOT, "data", "lna_in_devices.json"), "w"), indent=1)
print("lna_in: %d devices, bbox %s -> %s" % (len(Z.DEVICES), top.dbbox(), out))
