"""Teaching demo: copy lna_in and draw ONE deliberate DRC error - two Metal1 stripes 0.10 um apart (rule M1.b = 0.18 um).

    klayout -zz -r tools/make_bad.py -rd root=<chapter dir>      ->  layout/lna_in_bad.gds (top cell lna_in_bad)
"""
import os
import pya

ROOT = globals().get("root") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ly = pya.Layout()
ly.read(os.path.join(ROOT, "layout", "lna_in.gds"))
top = ly.top_cell()
top.name = "lna_in_bad"
m1 = ly.layer(8, 0)
u = lambda x: int(round(x * 1000))
# empty area below the block: left stripe 0.3 um wide, right stripe starts only 0.10 um further right
top.shapes(m1).insert(pya.Box(u(60.0), u(-30.0), u(60.3), u(-27.0)))
top.shapes(m1).insert(pya.Box(u(60.4), u(-30.0), u(60.7), u(-27.0)))
out = os.path.join(ROOT, "layout", "lna_in_bad.gds")
ly.write(out)
print("wrote", out, "- violation: Metal1 space 0.10 um at (60.3..60.4, -30..-27)")
