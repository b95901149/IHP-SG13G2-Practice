"""Device zoo: one instance of every device the RX-5G project needs, each with labelled pins on metal.

    KLAYOUT_PATH=<pdk>/libs.tech/klayout klayout -zz -r tools/gen_zoo.py -rd root=<chapter dir>

Writes layout/zoo.gds and data/zoo_devices.json (the device registry that lvs_netlist.py turns into lvs/zoo.cir).
"""
import json
import os
import sys

import pya

ROOT = globals().get("root") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import zoo_lib as Z  # noqa: E402
from zoo_lib import pcell, place, label, box, region, ptap, add_dev, DBU  # noqa: E402

OX, OY = 50.0, 50.0          # keep clear of the seal ring
ly = Z.new_layout()
top = ly.create_cell("zoo")


def pin(layer, off, x, y, name):
    """label at (x,y) um given in pcell coordinates, off = pcell origin offset"""
    label(top, layer, x + off[0], y + off[1], name)


# ---------------------------------------------------------------- MOS row
Z.mos(top, "nmos", "MN1", OX + 0, OY + 0, w=4, l=0.13, ng=2, nets=dict(D="nl_d", G="nl_g", S="nl_s"), bulk_net="sub!")
Z.mos(top, "pmos", "MP1", OX + 22, OY + 0, w=4, l=0.13, ng=2, nets=dict(D="pl_d", G="pl_g", S="pl_s"), bulk_net="pl_b")
Z.mos(top, "nmosHV", "MN2", OX + 44, OY + 0, w=4, l=0.45, ng=2, nets=dict(D="nh_d", G="nh_g", S="nh_s"), bulk_net="sub!")
Z.mos(top, "pmosHV", "MP2", OX + 68, OY + 0, w=4, l=0.4, ng=2, nets=dict(D="ph_d", G="ph_g", S="ph_s"), bulk_net="ph_b")

# ---------------------------------------------------------------- passives
# cmim 10u x 10u : TM1 = top plate (PLUS), Metal5 = bottom plate
pc = pcell(ly, "cmim", dict(w="10u", l="10u", Calculate="C"))
off, _ = place(top, pc, OX + 0, OY + 14)
pin("TopMetal1T", off, 5, 5, "cm_t")
pin("Metal5T", off, -0.3, 5, "cm_b")
add_dev("C1", "cap_cmim", "cmim", ["cm_t", "cm_b"], dict(w="10u", l="10u", m=1))

# rfcmim 7u x 7u, wfeed 3u : PLUS (TM1 pin, left), MINUS (Metal5 pin, right), TIE (Metal1 ring = bn substrate)
pc = pcell(ly, "rfcmim", dict(w="7u", l="7u", wfeed="3u"))
off, _ = place(top, pc, OX + 20, OY + 14)
pin("TopMetal1T", off, -4.6, 3.5, "rf_p")
pin("Metal5T", off, 11.6, 3.5, "rf_n")
pin("Metal1T", off, 3.5, -4.6, "sub!")
add_dev("C2", "rfcmim", "rfcmim", ["rf_p", "rf_n", "sub!"], dict(w="7u", l="7u", wfeed="3u"))

# poly resistors: two M1 end pads, substrate as third terminal
for nm, w, l, x, extra in (("rsil", 1.0, 5.0, 42, {}), ("rppd", 1.0, 4.0, 50, {"b": 0}), ("rhigh", 1.0, 6.0, 58, {"b": 0})):
    pc = pcell(ly, nm, dict(w="%gu" % w, l="%gu" % l, Calculate="R"))   # Calculate=R: keep w,l as given
    off, _ = place(top, pc, OX + x, OY + 14)
    pads = sorted((p.bbox() for p in region(pc, "Metal1").each()), key=lambda b: b.bottom)
    for i, p in enumerate(pads[:2]):
        pin("Metal1T", off, p.center().x * DBU, p.center().y * DBU, "%s_%s" % (nm, "ab"[i]))
    prm = dict(w="%gu" % w, l="%gu" % l, m=1)
    prm.update(extra)
    add_dev("R" + nm[1:], "res_" + nm if False else nm, "res", ["%s_a" % nm, "%s_b" % nm, "sub!"], prm)

# varicap (G1, W, G2) + substrate
pc = pcell(ly, "SVaricap", {})
off, _ = place(top, pc, OX + 62, OY + 14)
pin("Metal1T", off, 1.155, 0.14, "vc_g1")
pin("Metal1T", off, 1.155, 4.63, "vc_g2")
pin("Metal1T", off, 0.39, 2.385, "vc_w")
add_dev("C3", "sg13_hv_svaricap", "varicap", ["vc_g1", "vc_w", "vc_g2", "sub!"], dict(l="0.3u", w="3.74u", Nx=1))

# ---------------------------------------------------------------- ESD
# The pcell has no pin labels on metal, only text on layer 63/0 at the pin positions. Label the right metal:
# (anchor, layer(s), net).  Terminal order that the LVS extractor produces (checked on the extracted netlist):
#   Spice order the PDK reader maps to terminals (custom_reader.lvs terminal_list_for_element):
#   diodevdd_2kv  D <vdd> <pad> <sub!> (B E C)   diodevss_2kv  D <vdd> <pad> <sub!> (C E B)   nmoscl_2  D <pad> <sub!> (C A)
ESD = {
    "diodevdd_2kv": (0, [("PAD", ("Metal2T",), "dvdd_pad"), ("VDD", ("Metal2T",), "dvdd_vdd"),
                         ("sub!", ("Metal1T",), "sub!")], ["dvdd_vdd", "dvdd_pad", "sub!"]),
    "diodevss_2kv": (18, [("PAD", ("Metal2T",), "dvss_pad"), ("VSS", ("Metal2T",), "sub!"),
                          ("VDD", ("Metal1T",), "dvss_vdd")], ["dvss_vdd", "dvss_pad", "sub!"]),
    "nmoscl_2": (36, [],   # unlabeled: its top/bottom M2 plates are too intertwined for a safe label point
                 ["nc_pad", "nc_vss"]),
}
for mdl, (x, pins, order) in ESD.items():
    pc = pcell(ly, "esd", dict(model=mdl))
    off, bb = place(top, pc, OX + x, OY + 38)
    li = pc.layout().find_layer(*Z.L["Text"])
    anchors = {}
    it = pc.begin_shapes_rec(li)
    while not it.at_end():
        s = it.shape()
        if s.is_text():
            p = (it.trans() * s.text.trans).disp
            anchors[s.text_string] = (p.x * DBU, p.y * DBU)
        it.next()
    for anc, layers, net in pins:
        for layer in layers:
            pin(layer, off, anchors[anc][0], anchors[anc][1], net)
    add_dev("D_" + mdl.replace("_", ""), mdl, "esd", order, dict(m=1))

# ---------------------------------------------------------------- inductors, bondpad
pc = pcell(ly, "inductor2", {})
off, _ = place(top, pc, OX + 0, OY + 95)
pin("TopMetal2T", off, -2.05, 0, "l2_a")
pin("TopMetal2T", off, 2.05, 0, "l2_b")
add_dev("L1", "inductor", "ind2", ["l2_a", "l2_b", "sub!"], dict(w="2u", s="2.1u", d="15.48u", nr_r=1))

pc = pcell(ly, "inductor3", {})
off, _ = place(top, pc, OX + 90, OY + 95)
pin("TopMetal1T", off, -4.1, 0, "l3_a")
pin("TopMetal1T", off, 4.1, 0, "l3_b")
pin("TopMetal2T", off, 0, 0, "l3_c")
add_dev("L2", "inductor3", "ind3", ["l3_a", "l3_c", "l3_b", "sub!"], dict(w="2u", s="2.1u", d="25.84u", nr_r=2))

pc = pcell(ly, "bondpad", {})
off, _ = place(top, pc, OX + 105, OY + 10)
pin("TopMetal2T", off, 0, 0, "PAD_zoo")
add_dev("BP1", "bondpad", "bondpad", ["PAD_zoo"], {})

# one substrate tie that carries the global label
ptap(top, OX + 76, OY + 14, "sub!")

# ---------------------------------------------------------------- seal ring
sr = pcell(ly, "sealring", dict(l="250u", w="250u"))
top.insert(pya.DCellInstArray(sr.cell_index(), pya.DTrans(0, False, 0, 0)))

out = os.path.join(ROOT, "layout", "zoo.gds")
ly.write(out)
with open(os.path.join(ROOT, "data", "zoo_devices.json"), "w") as f:
    json.dump(Z.DEVICES, f, indent=1)
print("zoo: %d devices, bbox %s -> %s" % (len(Z.DEVICES), top.dbbox(), out))
