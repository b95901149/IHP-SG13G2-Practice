"""cmim vs rfcmim layout overhead: pcell bounding boxes for the same MIM size  (-> data/mim_overhead.json)
klayout -zz -r tools/mim_facts.py -rd root=<chapter dir>"""
import json
import os
import sys
import pya

ROOT = globals().get("root") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import zoo_lib as Z

ly = Z.new_layout()
rows = []
for s in (7.0, 10.0, 15.0, 30.0):
    c1 = Z.pcell(ly, "cmim", dict(w="%gu" % s, l="%gu" % s, Calculate="C"))
    c2 = Z.pcell(ly, "rfcmim", dict(w="%gu" % s, l="%gu" % s, wfeed="3u"))
    b1, b2 = c1.dbbox(), c2.dbbox()
    mim1 = Z.region(c1, "Metal5")      # plate
    rows.append(dict(
        mim_wl_um=s, c_fF=round(s * s * 1.5, 1),
        cmim_bbox_um=[round(b1.width(), 2), round(b1.height(), 2)], cmim_area_um2=round(b1.width() * b1.height(), 1),
        rfcmim_bbox_um=[round(b2.width(), 2), round(b2.height(), 2)], rfcmim_area_um2=round(b2.width() * b2.height(), 1),
        area_ratio=round(b2.width() * b2.height() / (b1.width() * b1.height()), 2)))
    # layers present in the rfcmim but not in cmim
    l1 = {str(ly.get_info(i)) for i in ly.layer_indexes() if not pya.Region(c1.begin_shapes_rec(i)).is_empty()}
    l2 = {str(ly.get_info(i)) for i in ly.layer_indexes() if not pya.Region(c2.begin_shapes_rec(i)).is_empty()}
out = dict(rows=rows, layers_only_in_rfcmim=sorted(l2 - l1), layers_only_in_cmim=sorted(l1 - l2))
json.dump(out, open(os.path.join(ROOT, "data", "mim_overhead.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
