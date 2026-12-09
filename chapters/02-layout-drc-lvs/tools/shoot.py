"""Layout screenshot with the PDK layer properties.
klayout -zz -r tools/shoot.py -rd gds=... -rd png=... [-rd box=x1,y1,x2,y2] [-rd w=1600 -rd h=1000] [-rd cell=TOP] [-rd rdb=report.lyrdb]
"""
import os
import pya

g = globals()
gds, png = g["gds"], g["png"]
w, h = int(g.get("w", 1600)), int(g.get("h", 1000))
lyp = os.path.join(os.environ["KLAYOUT_PATH"], "tech", "sg13g2.lyp")
lv = pya.LayoutView()
lv.load_layout(gds, True)
lv.load_layer_props(lyp)
if g.get("cell"):
    lv.active_cellview().cell_name = g["cell"]
lv.max_hier()
lv.set_config("background-color", "#ffffff")
lv.set_config("grid-visible", "false")
lv.set_config("text-visible", "true" if g.get("texts", "1") == "1" else "false")
lv.set_config("text-font", "0")
lv.set_config("default-text-size", g.get("tsize", "1.0"))
lv.set_config("inst-visible", "true")
if g.get("rdb"):
    idx = lv.create_rdb("DRC") if False else None
    db = pya.ReportDatabase("DRC")
    db.load(g["rdb"])
    ri = lv.add_rdb(db)
    lv.show_rdb(ri, 0)
lv.resize(w, h)
if g.get("box"):
    x1, y1, x2, y2 = [float(v) for v in g["box"].split(",")]
    lv.zoom_box(pya.DBox(x1, y1, x2, y2))
else:
    lv.zoom_fit()
lv.save_image(png, w, h)
print("wrote", png)
