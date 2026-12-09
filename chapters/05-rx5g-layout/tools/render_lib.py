"""Layout figures for ch2 with KLayout batch + the PDK layer properties (sg13g2.lyp).
   xvfb-run -a klayout -z -nc -rx -r tools/render.py -rd root=<chapter dir>      (see tools/render.sh)
DRC markers of a .lyrdb are drawn on top as thick yellow boxes."""
import os
import xml.etree.ElementTree as ET
import pya

ROOT = globals().get("root") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAY, IMG = os.path.join(ROOT, "layout"), os.path.join(ROOT, "img")
LYP = os.path.join(os.environ["KLAYOUT_PATH"], "tech", "sg13g2.lyp")


def markers(lyrdb):
    boxes = []
    for v in ET.parse(lyrdb).getroot().iter("value"):
        t = v.text or ""
        for kind in ("polygon: ", "edge-pair: ", "box: ", "edge: "):
            if t.startswith(kind):
                nums = [float(x) for x in t[len(kind):].replace("(", "").replace(")", "").replace("|", ";")
                        .replace("/", ";").replace(";", ",").split(",") if x.strip()]
                xs, ys = nums[0::2], nums[1::2]
                boxes.append(pya.DBox(min(xs), min(ys), max(xs), max(ys)))
    return boxes


def render(gds, png, box=None, w=1600, h=1000, hide=(), only=None, mark=None, grow=0.4, labels=True, tsize="0.6"):
    lv = pya.LayoutView()
    lv.set_config("background-color", "#000000")
    lv.set_config("grid-visible", "false")
    lv.set_config("text-visible", "true" if labels else "false")
    lv.set_config("text-font", "0")
    lv.set_config("default-text-size", tsize)
    ci = lv.load_layout(gds, False)
    lv.load_layer_props(LYP)
    lv.max_hier()
    it = lv.begin_layers()
    while not it.at_end():
        p = it.current()
        key = (p.source_layer, p.source_datatype)
        if key in hide or (only and key not in only):
            p.visible = False
            lv.set_layer_properties(it, p)
        it.next()
    if mark:
        ly = lv.cellview(ci).layout()
        top = lv.cellview(ci).cell
        li = ly.layer(250, 0)
        for b in markers(mark):
            top.shapes(li).insert(b.enlarged(grow, grow))
        lp = pya.LayerPropertiesNode()
        lp.source = "250/0"
        lp.frame_color = lp.fill_color = 0xffd000
        lp.width = 4
        lp.dither_pattern = 1
        lv.insert_layer(lv.end_layers(), lp)
    lv.resize(w, h)
    lv.zoom_box(pya.DBox(*box)) if box else lv.zoom_fit()
    lv.save_image(os.path.join(IMG, png), w, h)
