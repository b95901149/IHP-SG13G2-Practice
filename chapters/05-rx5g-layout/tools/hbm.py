#!/usr/bin/env python3
"""hbm.py - ch5 W5d: HBM 2 kV (1.33 A) peak-pad-voltage estimate per pad and zap pair (report only, no pass threshold).

    python3 hbm.py          -> data/hbm.json

Method = GF180 ch8 esd_matrix.py: peak V = (element drops at I_HBM) + I_HBM * (sum of series route R), no dynamic effects, no Cs.
  * diode drops: ngspice op of the PDK subckts diodevdd_2kv / diodevss_2kv (series R included: rs/area = 289.6/35 = 8.3 ohm, 200/35 = 5.7 ohm,
    high-injection ikf) forced with 1.33 A; the in-cell R (pad -> diode) is R_CELL (rcheck.py).
  * power clamp nmoscl_2: ideal switch with on-resistance R_ON_CLAMP.  The PDK docs give NO on-resistance or holding voltage for nmoscl_2
    (only: grounded-gate NMOS, 12 fingers; the ngspice model is a gate-grounded lv PSP without snapback) -> ASSUMPTION R_ON_CLAMP = 2 ohm, V_hold = 0.
    If the layout has no clamp yet (rcheck no_clamp_yet) the clamp is assumed AT the VDD pad (rail leg = 0 on the pad side).
  * reverse rail zaps (supply negative vs GND): clamp body diode, ASSUMED Vf 1.0 V + I * R_ON_CLAMP / 2.
  * rail / ground return R from routes.json (rcheck.path_R): `lo` = widest segment + GND pad nearest to the ESD cell; `hi` = mean R/length + farthest GND pad.
Zap pairs per signal pad: PS (pad+, GND ref) pad->diodevdd->VDD rail->clamp->GND;  NS (pad-, GND ref) GND->diodevss->pad;
 PD (pad+, VDD pad grounded) pad->diodevdd->VDD rail->VDD pad;  ND (pad-, VDD pad grounded) VDD pad->rail->clamp->GND rail->diodevss->pad.
Supply pads: PS (VDD+ vs GND) rail->clamp->GND;  NS (VDD- vs GND) body-diode path.   RF pads other than RFIN/LO_OUT have no special handling.
"""
import json, subprocess, sys, re
from pathlib import Path
HERE = Path(__file__).resolve().parent
CH = HERE.parent
DATA = CH / "data"
sys.path.insert(0, str(HERE))
import rcheck as rc

I_HBM = 1.33
R_ON_CLAMP = 2.0
VF_BODY = 1.0
LIB = next(Path("/root/.ciel/ciel/ihp-sg13/versions").glob("*/ihp-sg13g2/libs.tech/ngspice/models/sg13g2_esd.lib"))


def diode_drop(kind):
    """forward drop (V) of one PDK ESD diode at I_HBM, incl. its series R (ngspice op)."""
    if kind == "dd":      # PAD -> VDD(0) diode: current INTO the pad node (spice: I n+ n- flows n+ -> n-, so source from 0 to pad)
        body, src = "Xd 0 pad 0 diodevdd_2kv", f"I1 0 pad {I_HBM}"
    else:                 # VSS(0) -> PAD diode: pad goes negative, current drawn out of the pad node
        body, src = "Xd 0 pad 0 diodevss_2kv", f"I1 pad 0 {I_HBM}"
    deck = f".include {LIB}\n{body}\n{src}\n.control\nop\nprint v(pad)\n.endc\n.end\n"
    f = Path("/tmp/hbm_d.cir")
    f.write_text(deck)
    r = subprocess.run(["ngspice", "-b", str(f)], capture_output=True, text=True)
    m = re.search(r"v\(pad\)\s*=\s*([-+0-9.eE]+)", r.stdout)
    if not m:
        raise RuntimeError("ngspice: " + r.stdout[-400:] + r.stderr[-300:])
    return abs(float(m.group(1)))


def main():
    nets, rp, pins, info = rc.load()
    rj = json.load(open(DATA / "rcheck.json"))["pads"]
    vf_dd, vf_ss = diode_drop("dd"), diode_drop("ss")
    gnd_pads = [(n, (next(p for p in pins if p["inst"] == n and p["port"] == "sig"))) for n, k, e, pos, net in info["pads"] if net == "GND"]
    vdd_pads = {net: [(n, next(p for p in pins if p["inst"] == n and p["port"] == "sig")) for n, k, e, pos, nn in info["pads"] if nn == net] for net in ("VDD33", "VDD12")}
    clamps = {net: [p for p in pins if rc.CLAMP.search(p["inst"]) and p["net"] == net] for net in ("VDD33", "VDD12", "GND")}

    def xy(p):
        return (p["x"], p["y"])

    def gnd_ref(at, which):
        d = sorted(((rc.manh(at, xy(p)), n) for n, p in gnd_pads))
        return d[0] if which == "lo" else d[-1]

    def clamp_xy(net, at):
        """clamp location on rail `net` for a zap at `at`: nearest clamp pin, else the nearest VDD pad (assumed)."""
        cl = clamps[net]
        if cl:
            return min((xy(p) for p in cl), key=lambda q: rc.manh(at, q)), True
        return min((xy(p) for n, p in vdd_pads[net]), key=lambda q: rc.manh(at, q)), False

    rows = {}
    for name, kind, edge, pos, net in info["pads"]:
        if net == "GND":
            continue
        padpin = next(p for p in pins if p["inst"] == name and p["port"] == "sig")
        at = xy(padpin)
        res = {}
        for which in ("lo", "hi"):
            m = "lo" if which == "lo" else "mid"
            rr = lambda n, a, b: rc.path_R(rp, n, a, b, m) or 0.0
            if net in ("VDD33", "VDD12"):
                c, real = clamp_xy(net, at)
                dg, gname = gnd_ref(c, which)
                r_to_cl = rr(net, at, c)
                r_gnd = rr("GND", c, xy(next(p for n, p in gnd_pads if n == gname)))
                v_ps = I_HBM * (r_to_cl + R_ON_CLAMP + r_gnd)
                v_ns = -(VF_BODY + I_HBM * (R_ON_CLAMP / 2 + r_gnd + r_to_cl))
                res[which] = dict(PS=v_ps, NS=v_ns, R_rail_to_clamp=r_to_cl, R_gnd_return=r_gnd, clamp_in_layout=real, gnd_ref=gname)
            else:
                # protection element position: in-cell (esd_pad) -> pad; RFIN -> remote esd_rf pin
                if kind == "esd_pad":
                    inst = name
                else:
                    inst = next(p["inst"] for p in pins if p["net"] == net and p["inst"].startswith("esd"))
                esd_vdd = next((p for p in pins if p["inst"] == inst and p["port"] == "vdd"), None)
                esd_gnd = next((p for p in pins if p["inst"] == inst and p["port"] == "gnd"), None)
                rail = esd_vdd["net"]
                r_cell = rc.R_CELL
                r_sig = rr(net, at, xy(next(p for p in pins if p["inst"] == inst and p["port"] == "sig"))) if kind != "esd_pad" else 0.0
                c, real = clamp_xy(rail, xy(esd_vdd))
                r_vdd_cl = rr(rail, xy(esd_vdd), c)
                dg, gname = gnd_ref(xy(esd_gnd), which)
                gp = xy(next(p for n, p in gnd_pads if n == gname))
                r_gnd_esd = rr("GND", xy(esd_gnd), gp)
                r_gnd_cl = rr("GND", c, gp)
                vddpad = min((xy(p) for n, p in vdd_pads[rail]), key=lambda q: rc.manh(xy(esd_vdd), q))
                r_vdd_pad = rr(rail, xy(esd_vdd), vddpad)
                PS = vf_dd + I_HBM * (r_sig + r_cell + r_vdd_cl + R_ON_CLAMP + r_gnd_cl)
                NS = -(vf_ss + I_HBM * (r_sig + r_cell + r_gnd_esd))
                PD = vf_dd + I_HBM * (r_sig + r_cell + r_vdd_pad)
                ND = -(vf_ss + I_HBM * (r_sig + r_cell + r_gnd_esd + R_ON_CLAMP + r_vdd_pad))
                res[which] = dict(PS=PS, NS=NS, PD=PD, ND=ND, R_sig_route=r_sig, R_vdd_to_clamp=r_vdd_cl, R_gnd_esd=r_gnd_esd, R_vdd_pad=r_vdd_pad,
                                  clamp_in_layout=real, rail=rail, gnd_ref=gname)
        rows[name] = dict(net=net, protection=("esd_pad cell" if kind == "esd_pad" else "remote esd_rf" if net == "RFIN" else "none"), zaps=res)
    out = dict(I_HBM_A=I_HBM, vf_diodevdd_2kv_V=vf_dd, vf_diodevss_2kv_V=vf_ss, R_ON_CLAMP_ohm=R_ON_CLAMP, VF_BODY_V=VF_BODY, R_CELL_ohm=rc.R_CELL,
               assumptions=__doc__, pads=rows, note="values in volts at the pad (negative = negative zap); lo/hi = best/worst route R and GND reference; no pass threshold")
    json.dump(out, open(DATA / "hbm.json", "w"), indent=1, default=float)
    print(json.dumps(dict(vf_dd=vf_dd, vf_ss=vf_ss, worst={n: max(abs(v) for z in r["zaps"]["hi"].values() if isinstance(z, float) for v in [z]) for n, r in rows.items()}), default=float))


if __name__ == "__main__":
    main()
