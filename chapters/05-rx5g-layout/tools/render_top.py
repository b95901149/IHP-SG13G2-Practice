"""full-chip figures:  xvfb-run -a klayout -z -nc -rx -r tools/render_top.py -rd root=<ch5> [-rd gds=rx_top.gds -rd tag=rx_top]"""
import os
exec(open(os.path.join(root, "tools", "render_lib.py")).read())
GDS = globals().get("gds") or "rx_top.gds"
TAG = globals().get("tag") or "rx_top"
g = os.path.join(LAY, GDS)
HIDE = ((41, 0), (9, 0), (40, 0))
render(g, TAG + ".png", w=2000, h=1500, labels=False, hide=HIDE)
render(g, TAG + "_zoom_lna.png", box=(240, 780, 1000, 1480), w=1800, h=1660, labels=False, hide=HIDE)
