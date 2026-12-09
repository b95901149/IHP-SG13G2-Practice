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
    print("render", png)


g = lambda n: os.path.join(LAY, n)   # noqa: E731
HIDE_FILL = ((41, 0), (9, 0), (40, 0))        # dfpad, Passiv, Substrate: keep the overview readable
render(g("zoo.gds"), "l01_zoo.png", w=1600, h=1600, labels=False, hide=((46, 21),))
render(g("lna_in.gds"), "l02_lna_in.png", box=(-8, -16, 288, 104), w=1800, h=730, labels=True, tsize="2")
render(g("zoo.gds"), "l03_mos_pcell.png", box=(48.5, 47.5, 62.5, 61.5), w=1600, h=1400, labels=True, tsize="0.35")
render(g("zoo.gds"), "l04_inductor2.png", box=(46, 141, 134, 229), w=1600, h=1600, labels=True, tsize="1.5")
render(g("lna_in_bad.gds"), "l05_drc_bad.png", box=(56.5, -32, 64.5, -25), w=1600, h=1400, labels=False,
       mark=os.path.join(ROOT, "drc", "lna_in_bad", "lna_in_bad_lna_in_bad_full.lyrdb"), grow=0.6)
