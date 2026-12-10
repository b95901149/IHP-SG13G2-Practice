#!/usr/bin/env python3
"""rcheck.py - ch5 W5d: pad -> protection (ESD diode cell / power clamp) resistance per pad from the drawn routes (metal + vias).

    python3 rcheck.py          -> data/rcheck.json

LVS cannot see the pad-to-clamp resistance, so it is rebuilt here (GF180 ch8 lesson).  Inputs: data/top_pins.json (pin coordinates),
data/top_info.json (pad list), data/routes.json via backannot.net_rc.  routes.json has no topology, so the path R between two pins of a net is
        R = Manhattan(pin_a, pin_b) * R'(net)  [+ the net's via R scaled by the same length fraction]
with R' bounds:  lo = widest segment of the net (best case), mid = mean wire R / length of the net, hi = narrowest segment.
Cases (per pad):  signal pad with its own esd_pad cell -> protection abuts the pad: in-cell R assumed R_CELL (the cell is bondpad + two PDK diodes);
signal pad with a remote ESD instance (RFIN/esd_rf) -> route R;  supply pad (VDD33/VDD12) -> to every clamp pin on the net (instance name matching
clamp|nmoscl|cl_), or `no_clamp_yet` and the nearest ESD-cell vdd pin;  ground pads -> to the ESD-cell gnd pins and clamp gnd pins.
Flag: R_mid > R_FLAG (1 ohm: 1.33 A HBM current would add > 1.3 V; informational, no pass threshold).
"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
CH = HERE.parent
DATA = CH / "data"
sys.path.insert(0, str(HERE))
import backannot as ba

R_CELL = 0.1      # ohm, assumed: pad metal -> diode stripes inside esd_pad.gds (not extracted)
R_FLAG = 1.0
CLAMP = re.compile(r"clamp|nmoscl|^cl_|^cl\d", re.I)


def per_um(nets):
    out = {}
    for n, d in nets.items():
        L = max(d["length_um"], 1e-9)
        out[n] = dict(lo=d["R_per_um_widest"] or d["R_wire_ohm"] / L, mid=d["R_wire_ohm"] / L, via_per_um=d["R_via_ohm"] / L, length=d["length_um"])
    return out


def manh(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def path_R(rp, net, a, b, which="mid"):
    d = manh(a, b)
    r = rp.get(net)
    if not r:
        return None
    return d * (r["lo"] if which == "lo" else r["mid"]) + d * r["via_per_um"]


def load():
    nets = ba.all_nets()
    pins = json.load(open(DATA / "top_pins.json"))
    info = json.load(open(DATA / "top_info.json"))
    return nets, per_um(nets), pins, info


def main():
    nets, rp, pins, info = load()
    byinst = {}
    for p in pins:
        byinst.setdefault(p["inst"], []).append(p)
    out = {}
    for name, kind, edge, pos, net in info["pads"]:
        padpin = next((p for p in byinst.get(name, []) if p["port"] == "sig"), None)
        if padpin is None:
            continue
        xy = (padpin["x"], padpin["y"])
        row = dict(net=net, kind=kind, pad_xy=xy, targets=[])
        if net == "GND":
            tg = [p for p in pins if p["net"] == "GND" and p["port"] == "gnd"]
        else:
            tg = [p for p in pins if p["net"] == net and p["inst"] != name and p["inst"].lower().startswith(("esd", "cl", "nmoscl", "clamp"))
                  or (p["net"] == net and p["inst"] != name and CLAMP.search(p["inst"]))]
        if kind == "esd_pad":
            row["targets"].append(dict(inst=name, port="in-cell", manhattan_um=0.0, R_lo=R_CELL, R_mid=R_CELL, note="esd_pad cell: diodes abut the bondpad; R_CELL assumed"))
        if net in ("VDD33", "VDD12"):
            cl = [p for p in pins if CLAMP.search(p["inst"]) and p["net"] == net]
            row["clamp_in_layout"] = bool(cl)
            tg = cl if cl else [p for p in pins if p["net"] == net and p["inst"].lower().startswith(("esd", "p")) and p["inst"] != name and p["port"] == "vdd"]
            if not cl:
                row["no_clamp_yet"] = True
        if net not in ("GND",) and net not in ("VDD33", "VDD12") and kind != "esd_pad":
            tg = [p for p in pins if p["net"] == net and p["inst"] != name and p["inst"].lower().startswith(("esd", "cl"))]
        for t in tg:
            if net == "GND":
                continue
            a, b = xy, (t["x"], t["y"])
            rlo, rmid = path_R(rp, net, a, b, "lo"), path_R(rp, net, a, b, "mid")
            row["targets"].append(dict(inst=t["inst"], port=t["port"], manhattan_um=round(manh(a, b), 1), R_lo=rlo, R_mid=rmid))
        if net == "GND":      # ground pads: to the gnd pins of ESD cells / clamps
            for t in [p for p in pins if p["net"] == "GND" and p["port"] == "gnd" and (p["inst"].lower().startswith(("esd", "pif", "pvtune", "pibias", "plo", "pif")) or CLAMP.search(p["inst"]))]:
                a, b = xy, (t["x"], t["y"])
                row["targets"].append(dict(inst=t["inst"], port=t["port"], manhattan_um=round(manh(a, b), 1), R_lo=path_R(rp, "GND", a, b, "lo"), R_mid=path_R(rp, "GND", a, b, "mid")))
            row["targets"].sort(key=lambda t: t["manhattan_um"])
            row["targets"] = row["targets"][:3]
        rm = [t["R_mid"] for t in row["targets"] if t["R_mid"] is not None]
        row["R_max_mid_ohm"] = max(rm) if rm else None
        row["flag_gt_1ohm"] = bool(rm and max(rm) > R_FLAG)
        out[name] = row
    res = dict(pads=out, R_prime_ohm_per_um=rp, R_CELL_ohm=R_CELL, bounds="lo = widest segment, mid = mean R/length; vias included proportionally",
               clamp_pins_in_layout=sorted({p["inst"] for p in pins if CLAMP.search(p["inst"])}))
    json.dump(res, open(DATA / "rcheck.json", "w"), indent=1, default=float)
    flagged = [n for n, r in out.items() if r["flag_gt_1ohm"]]
    print(json.dumps(dict(pads=len(out), flagged=flagged, clamps=res["clamp_pins_in_layout"])))


if __name__ == "__main__":
    main()
