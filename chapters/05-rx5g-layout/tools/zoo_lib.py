"""Shared helpers for the ch2 generators (run inside KLayout: klayout -zz -r tools/gen_zoo.py).

* device registry: every placed device is also recorded in DEVICES (model, nets, params) so that
  lvs_netlist.py writes the reference netlist from the very same data that drew the layout.
* pcell helpers for the IHP SG13_dev library (pcells need KLAYOUT_PATH to point at the PDK's libs.tech/klayout).
All geometry helpers work in micrometres and convert to dbu = 0.001 um.
"""
import pya

SG13 = ("SG13_dev", "sg13g2")
DBU = 0.001

# layer/datatype
L = dict(
    Activ=(1, 0), GatPoly=(5, 0), Cont=(6, 0), Metal1=(8, 0), Metal1T=(8, 25), Metal2=(10, 0), Metal2T=(10, 25),
    Via1=(19, 0), Metal3=(30, 0), Metal3T=(30, 25), Metal4=(50, 0), Metal4T=(50, 25), Metal5=(67, 0), Metal5T=(67, 25),
    Via2=(29, 0), Via3=(49, 0), Via4=(66, 0),
    TopMetal1=(126, 0), TopMetal1T=(126, 25), TopMetal2=(134, 0), TopMetal2T=(134, 25),
    TopVia1=(125, 0), TopVia2=(133, 0),
    NWell=(31, 0), pSD=(14, 0), nSD=(7, 0), Substrate=(40, 0), Text=(63, 0),
)

DEVICES = []          # list of dict(name, model, kind, nets, params)


def u(x):
    return int(round(x * 1000.0))


def new_layout():
    ly = pya.Layout()
    ly.dbu = DBU
    ly.technology_name = "sg13g2"
    return ly


def lidx(ly, key):
    return ly.layer(*L[key])


def pcell(ly, name, params=None):
    c = ly.create_cell(name, SG13[0], params or {})
    if c is None:
        raise RuntimeError("pcell %s not created (KLAYOUT_PATH set?)" % name)
    return c


def region(cell, key):
    ly = cell.layout()
    return pya.Region(cell.begin_shapes_rec(ly.layer(*L[key]))).merged()


def box(cell, key, x1, y1, x2, y2):
    """add a box (um coordinates) to a layer of `cell`"""
    cell.shapes(cell.layout().layer(*L[key])).insert(pya.Box(u(x1), u(y1), u(x2), u(y2)))


def boxd(cell, key, b):
    """add a pya.Box (dbu)"""
    cell.shapes(cell.layout().layer(*L[key])).insert(b)


def label(cell, key, x, y, text):
    cell.shapes(cell.layout().layer(*L[key])).insert(pya.Text(text, u(x), u(y)))


def place(top, pc, x, y, rot=0):
    """place pcell instance so that its bounding box lower-left corner is at (x,y) um. Returns offset (um)
    of the pcell origin and the placed bbox (um) in top coordinates."""
    b = pc.dbbox()
    tr = pya.DTrans(rot, False, 0, 0)
    bb = tr * b
    dx, dy = x - bb.left, y - bb.bottom
    top.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(rot, False, dx, dy)))
    return (dx, dy), pya.DBox(x, y, x + bb.width(), y + bb.height())


def bbox_um(b):
    return (b.left * DBU, b.bottom * DBU, b.right * DBU, b.top * DBU)


def ptap(top, x, y, text=None, text_layer="Metal1T"):
    """p+ substrate tie (same recipe as the PDK ptap1 pcell, without its sub! label) lower-left at x,y"""
    box(top, "Activ", x, y, x + .78, y + .78)
    box(top, "pSD", x - .03, y - .03, x + .81, y + .81)
    for cx in (.14, .48):
        for cy in (.14, .48):
            box(top, "Cont", x + cx, y + cy, x + cx + .16, y + cy + .16)
    box(top, "Metal1", x + .14, y + .09, x + .64, y + .69)
    if text:
        label(top, text_layer, x + .39, y + .39, text)


def ntap(top, x, y, text=None):
    """n+ well tie (Activ without pSD, inside NWell the caller must draw)"""
    box(top, "Activ", x, y, x + .78, y + .78)
    for cx in (.14, .48):
        for cy in (.14, .48):
            box(top, "Cont", x + cx, y + cy, x + cx + .16, y + cy + .16)
    box(top, "Metal1", x + .14, y + .09, x + .64, y + .69)
    if text:
        label(top, "Metal1T", x + .39, y + .39, text)


def add_dev(name, model, kind, nets, params, **extra):
    d = dict(name=name, model=model, kind=kind, nets=list(nets), params=dict(params))
    d.update(extra)
    DEVICES.append(d)
    return d


# ----------------------------------------------------------------------------------------------
# MOS pcell + metal wiring (the pcell only provides S/D M1 strips and gate poly; we add buses)
# ----------------------------------------------------------------------------------------------
def mos(top, kind, name, x, y, w, l, ng, nets, bulk_net, tap=True):
    """kind in nmos, pmos, nmosHV, pmosHV. nets = dict(D=,G=,S=) names. Labels: D/G/S buses.
    Returns placed bbox (um) including wiring."""
    model = dict(nmos="sg13_lv_nmos", pmos="sg13_lv_pmos", nmosHV="sg13_hv_nmos", pmosHV="sg13_hv_pmos")[kind]
    pc = pcell(top.layout(), kind, dict(w="%gu" % w, l="%gu" % l, ng=str(ng)))
    ly = top.layout()
    dx, dy = x + 1.0, y + 1.8          # pcell origin; margins left/below hold gate pad and S bus
    top.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, dx, dy)))
    off = pya.Vector(u(dx), u(dy))
    m1 = [p.bbox() for p in region(pc, "Metal1").each()]
    m1.sort(key=lambda bb: bb.left)
    strips_S = m1[0::2]
    strips_D = m1[1::2]
    poly = [p.bbox() for p in region(pc, "GatPoly").each()]
    poly.sort(key=lambda bb: bb.left)
    act = region(pc, "Activ").bbox()
    ay1, ay2 = act.bottom, act.top
    sh = lambda bb: bb.moved(off)
    # --- S bus below ---
    sbus_y2 = ay1 - u(0.95)
    sbus_y1 = sbus_y2 - u(0.30)
    for s in strips_S:
        boxd(top, "Metal1", sh(pya.Box(s.left, sbus_y2, s.right, ay1 + u(0.0))))
    boxd(top, "Metal1", sh(pya.Box(strips_S[0].left, sbus_y1, strips_S[-1].right, sbus_y2)))
    # --- D bus above ---
    dbus_y1 = ay2 + u(0.25)
    dbus_y2 = dbus_y1 + u(0.30)
    for s in strips_D:
        boxd(top, "Metal1", sh(pya.Box(s.left, ay2, s.right, dbus_y1)))
    boxd(top, "Metal1", sh(pya.Box(strips_D[0].left, dbus_y1, strips_D[-1].right, dbus_y2)))
    # --- gate poly bar below + contact + pad left of the device ---
    gpad_cx = act.left - u(0.45)
    bar_y1, bar_y2 = ay1 - u(0.62), ay1 - u(0.10)
    boxd(top, "GatPoly", sh(pya.Box(gpad_cx - u(0.18), bar_y1, poly[-1].right, bar_y2)))
    cy = (bar_y1 + bar_y2) // 2
    boxd(top, "Cont", sh(pya.Box(gpad_cx - u(0.08), cy - u(0.08), gpad_cx + u(0.08), cy + u(0.08))))
    boxd(top, "Metal1", sh(pya.Box(gpad_cx - u(0.15), cy - u(0.15), gpad_cx + u(0.15), cy + u(0.15))))
    tx = lambda xx, yy: ((xx + off.x) * DBU, (yy + off.y) * DBU)
    label(top, "Metal1T", *tx(gpad_cx, cy), nets["G"])
    label(top, "Metal1T", *tx((strips_S[0].left + strips_S[-1].right) // 2, (sbus_y1 + sbus_y2) // 2), nets["S"])
    label(top, "Metal1T", *tx((strips_D[0].left + strips_D[-1].right) // 2, (dbus_y1 + dbus_y2) // 2), nets["D"])
    right = act.right + off.x
    top_y = dbus_y2 + off.y
    if tap:
        # tap to the right of the device, label = bulk net
        tapx = (right) * DBU + 0.55
        tapy = (ay1 + off.y) * DBU
        if kind in ("pmos", "pmosHV"):
            # n+ tie inside an extra n-well that merges with the device well
            nb = region(pc, "NWell").bbox()
            box(top, "NWell", nb.left * DBU + dx, nb.bottom * DBU + dy, tapx + .78 + .45, nb.top * DBU + dy)
            ntap(top, tapx, tapy, bulk_net)
        else:
            ptap(top, tapx, tapy, bulk_net)
    add_dev(name, model, "mos", [nets["D"], nets["G"], nets["S"], bulk_net],
            dict(w="%gu" % w, l="%gu" % l, ng=ng, m=1))
    # pin positions (um, top coordinates) for the caller's routing
    cx = lambda bb: ((bb.left + bb.right) // 2 + off.x) * DBU
    return dict(G=(tx(gpad_cx, cy)), S=tx((strips_S[0].left + strips_S[-1].right) // 2, (sbus_y1 + sbus_y2) // 2),
                D=tx((strips_D[0].left + strips_D[-1].right) // 2, (dbus_y1 + dbus_y2) // 2),
                S_x=((strips_S[0].left + off.x) * DBU, (strips_S[-1].right + off.x) * DBU, (sbus_y1 + off.y) * DBU, (sbus_y2 + off.y) * DBU),
                D_x=((strips_D[0].left + off.x) * DBU, (strips_D[-1].right + off.x) * DBU, (dbus_y1 + off.y) * DBU, (dbus_y2 + off.y) * DBU),
                right=right * DBU, top=top_y * DBU)


def via(top, b, t, x, y, vn=(2, 2), vt1=(1, 1), vt2=(1, 1)):
    """PDK via_stack pcell from metal b to metal t, centred at (x,y) um. Returns the placed bbox (um)."""
    pc = pcell(top.layout(), "via_stack", dict(b_layer=b, t_layer=t, vn_columns=vn[0], vn_rows=vn[1],
                                                vt1_columns=vt1[0], vt1_rows=vt1[1], vt2_columns=vt2[0], vt2_rows=vt2[1]))
    bb = pc.dbbox()
    dx, dy = x - (bb.left + bb.right) / 2.0, y - (bb.bottom + bb.top) / 2.0
    top.insert(pya.DCellInstArray(pc.cell_index(), pya.DTrans(0, False, dx, dy)))
    return pya.DBox(bb.left + dx, bb.bottom + dy, bb.right + dx, bb.top + dy)
