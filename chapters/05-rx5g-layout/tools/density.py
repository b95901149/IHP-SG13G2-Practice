#!/usr/bin/env python3
"""density.py - ch5 W5e: PDK filler.py demo on ONE block + per-layer density table of the whole chip.

    python3 tools/density.py            (system python3 in WSL; calls the ihp venv for klayout.db and the PDK tools)
steps: (1) filler.py on layout/<BLOCK>.gds -> layout/<BLOCK>_filled.gds   (2) PDK density deck (run_drc.py without feol/beol/extra) on the
original and on the filled block   (3) layer areas of layout/rx_top.gds / die area vs the density rules   (4) img/fill_mixer.png.
Rules (rule_decks/density.drc, values sg13g2_tech_default.json): Activ global 35-55 %, local(800 um) 25-65 %; GatPoly >= 15 %;
Metal1..5 global 35-60 % (+ local MFil 25-75 %); TopMetal1/2 25-70 %; LBE <= 20 %.  Density is evaluated on the prBoundary (189/0) or the die box.
"""
import json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CH = HERE.parent
CHS = Path("/root/.ihp_ch5") if Path("/root/.ihp_ch5").exists() else CH   # space-free alias for shell commands
PDK = next(Path("/root/.ciel/ciel/ihp-sg13/versions").glob("*/ihp-sg13g2"))
PYV = "/root/.venvs/ihp/bin/python"
BLOCK = os.environ.get("FILL_BLOCK", "mixer")
LAYERS = {"Activ": (1, "AFil.g/g1", 0.35, 0.55), "GatPoly": (5, "GFil.g", 0.15, None), "Metal1": (8, "M1.j/k", 0.35, 0.60), "Metal2": (10, "Mn.j/k", 0.35, 0.60),
          "Metal3": (30, "Mn.j/k", 0.35, 0.60), "Metal4": (50, "Mn.j/k", 0.35, 0.60), "Metal5": (67, "Mn.j/k", 0.35, 0.60),
          "TopMetal1": (126, "TM1.c/d", 0.25, 0.70), "TopMetal2": (134, "TM2.c/d", 0.25, 0.70), "LBE": (157, "LBE.i", None, 0.20)}


def areas(gds, top=None, boundary=True, dump_fill=None):
    """ihp-venv mode: merged layer areas (um2) incl. filler datatype 22, and the chip area."""
    import klayout.db as db
    ly = db.Layout(); ly.read(gds)
    c = ly.cell(top) if top else ly.top_cell()
    out = {"top": c.name}
    bb = None
    pr = db.Region(c.begin_shapes_rec(ly.layer(189, 0))) if ly.find_layer(189, 0) is not None else db.Region()
    if pr.is_empty():
        box = c.dbbox()
        chip = box.area()
        out["chip_source"] = "bbox"
    else:
        chip = pr.area() * ly.dbu ** 2
        out["chip_source"] = "prBoundary"
    out["chip_um2"] = chip
    out["layers"] = {}
    for name, (ln, *_r) in LAYERS.items():
        tot = {}
        for dt, key in ((0, "drawn"), (22, "fill")):
            li = ly.find_layer(ln, dt)
            r = db.Region(c.begin_shapes_rec(li)) if li is not None else db.Region()
            r.merge()
            tot[key] = r.area() * ly.dbu ** 2
        r_all = db.Region()
        for dt in (0, 22):
            li = ly.find_layer(ln, dt)
            if li is not None:
                r_all += db.Region(c.begin_shapes_rec(li))
        r_all.merge()
        tot["total"] = r_all.area() * ly.dbu ** 2
        out["layers"][name] = tot
    if dump_fill:   # polygons of the picture
        d = {}
        for name, (ln, *_r) in LAYERS.items():
            if name in ("LBE", "GatPoly", "Metal2", "Metal3"):
                pass
            for dt, key in ((0, "drawn"), (22, "fill")):
                li = ly.find_layer(ln, dt)
                if li is None:
                    continue
                r = db.Region(c.begin_shapes_rec(li)); r.merge()
                d[f"{name}:{key}"] = [[(p.x * ly.dbu, p.y * ly.dbu) for p in poly.each_point_hull()] for poly in r.each()]
        d["bbox"] = [c.dbbox().left, c.dbbox().bottom, c.dbbox().right, c.dbbox().top]
        json.dump(d, open(dump_fill, "w"))
    return out


def wrap(src, out, top):
    """ihp-venv mode: demo top cell = block + EdgeSeal ring (39/0, the filler fills EdgeSeal.holes) + prBoundary (189/0) on the hole."""
    import klayout.db as db
    ly = db.Layout(); ly.read(src)
    blk = ly.top_cell()
    t = ly.create_cell(top)
    t.insert(db.CellInstArray(blk.cell_index(), db.Trans()))
    bb = blk.dbbox()
    hole = db.DBox(bb.left - 15, bb.bottom - 15, bb.right + 15, bb.top + 15)
    outer = db.DBox(hole.left - 10, hole.bottom - 10, hole.right + 10, hole.top + 10)
    ring = db.Region(outer.to_itype(ly.dbu)) - db.Region(hole.to_itype(ly.dbu))
    t.shapes(ly.layer(39, 0)).insert(ring)
    t.shapes(ly.layer(189, 0)).insert(db.Region(hole.to_itype(ly.dbu)))
    ly.write(out)


def sh(cmd, log=None):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, executable="/bin/bash")
    if log:
        Path(log).write_text(r.stdout + r.stderr)
    return r


def density_run(gds, name, top):
    run = CHS / "drc" / name
    r = sh(f"rm -rf {run}; export KLAYOUT_PATH={PDK}/libs.tech/klayout; export PDK={PDK}; "
           f"{PYV} {CHS}/tools/pdk_run.py /root/IHP-Open-PDK/ihp-sg13g2/libs.tech/klayout/tech/drc/run_drc.py --path={gds} --topcell={top} "
           f"--run_dir={run} --run_mode=deep --mp=4 --no_feol --no_beol --disable_extra_rules", log=CH / "drc" / f"{name}.log")
    cats = {}
    for f in run.glob("*.lyrdb"):
        txt = f.read_text()
        for m in re.finditer(r"<item>.*?<category>'?([^<']*)'?</category>", txt, re.S):
            cats[m.group(1)] = cats.get(m.group(1), 0) + 1
    return {"rc": r.returncode, "violations": cats, "total": sum(cats.values())}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--wrap":
        wrap(sys.argv[2], sys.argv[3], sys.argv[4])
        return
    if len(sys.argv) > 1 and sys.argv[1] == "--areas":
        print(json.dumps(areas(sys.argv[2], dump_fill=(sys.argv[3] if len(sys.argv) > 3 else None))))
        return
    src = CHS / "layout" / f"{BLOCK}_demo.gds"
    dst = CHS / "layout" / f"{BLOCK}_demo_filled.gds"
    sh(f"{PYV} {CHS}/tools/density.py --wrap {CHS}/layout/{BLOCK}.gds {src} {BLOCK}_demo")
    r = sh(f"export KLAYOUT_PATH={PDK}/libs.tech/klayout PDK_ROOT=/root/.ciel/ciel/ihp-sg13/versions/{PDK.parent.name}/ PDK=ihp-sg13g2; klayout -n sg13g2 -zz -r {PDK}/libs.tech/klayout/tech/scripts/filler.py -rd output_file={dst} {src}",
           log=CH / "drc" / f"fill_{BLOCK}.log")
    res = {"block": BLOCK, "demo": "block + EdgeSeal ring + prBoundary (filler.py fills EdgeSeal.holes); density window = the prBoundary box (block bbox + 15 um)", "filler_rc": r.returncode, "filler": "PDK libs.tech/klayout/tech/scripts/filler.py (Activ/GatPoly, Metal1-5, TopMetal1/2 all on)"}
    ar = {}
    for tag, g in (("before", src), ("after", dst)):
        o = json.loads(sh(f"{PYV} {CHS}/tools/density.py --areas {g} {'/tmp/fill_polys.json' if tag == 'after' else ''}").stdout.strip().splitlines()[-1])
        ar[tag] = {k: dict(v, density=v["total"] / o["chip_um2"]) for k, v in o["layers"].items()}
        ar[tag + "_chip_um2"] = o["chip_um2"]
        res[f"density_deck_{tag}"] = density_run(g, f"dens_{BLOCK}_{tag}", BLOCK + "_demo")
    res["block_density"] = ar
    # ---- full chip
    top = CHS / "layout" / "rx_top.gds"
    o = json.loads(sh(f"{PYV} {CHS}/tools/density.py --areas {top}").stdout.strip().splitlines()[-1])
    waiver = {
        "Activ": "chip has no filler; Activ/GatPoly are only inside the blocks and the ESD cells. Run PDK filler.py on the final GDS (fill step, done last).",
        "GatPoly": "same: GatPoly filler by filler.py at tape-out",
        "Metal1": "metal filler by filler.py at tape-out", "Metal2": "metal filler by filler.py at tape-out", "Metal3": "metal filler by filler.py at tape-out",
        "Metal4": "metal filler by filler.py at tape-out", "Metal5": "metal filler by filler.py at tape-out",
        "TopMetal1": "TopMetal filler by filler.py; inductor keep-out regions carry the PDK nofill layers",
        "TopMetal2": "TopMetal filler by filler.py; inductor keep-out regions carry the PDK nofill layers",
        "LBE": "not used (max rule only)"}
    tab = []
    for name, (ln, rule, mn, mx) in LAYERS.items():
        d = o["layers"][name]["total"] / o["chip_um2"]
        ok = (mn is None or d >= mn) and (mx is None or d <= mx)
        tab.append(dict(layer=name, gds=f"{ln}/0", rule=rule, min=mn, max=mx, area_um2=round(o["layers"][name]["total"], 1), density=round(d, 4),
                        status="pass" if ok else ("below min" if mn is not None and d < mn else "above max"),
                        waiver=None if ok else waiver[name]))
    res["chip"] = dict(gds="layout/rx_top.gds", chip_um2=o["chip_um2"], chip_source=o["chip_source"], table=tab,
                       note="unfilled chip, raw drawn density; filler is applied last (it raises Activ/GatPoly/metal densities towards the minimum; filler.py fills every empty area outside the nofill layers)")
    json.dump(res, open(CH / "data" / "density.json", "w"), indent=1)
    plot(res)
    print(json.dumps({k: res[k] for k in ("filler_rc", "density_deck_before", "density_deck_after")}, indent=0)[:900])


def plot(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    d = json.load(open("/tmp/fill_polys.json"))
    fig, axs = plt.subplots(1, 2, figsize=(14, 6.5))
    cols = {"Metal1": "#4c78a8", "Metal2": "#f58518", "Metal3": "#54a24b", "Metal4": "#e45756", "Metal5": "#72b7b2", "TopMetal1": "#b279a2", "TopMetal2": "#9d755d", "Activ": "#2ca02c", "GatPoly": "#d62728"}
    for ax, show_fill in zip(axs, (False, True)):
        for key, polys in d.items():
            if key == "bbox":
                continue
            lay, kind = key.split(":")
            if lay not in cols or (kind == "fill" and not show_fill):
                continue
            for p in polys:
                ax.add_patch(Polygon(p, closed=True, fc=cols[lay], ec="none", alpha=0.18 if kind == "drawn" else 0.55))
        bb = d["bbox"]
        ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_aspect("equal")
        ax.set_title(f"{res['block']}: " + ("after PDK filler.py (fill = darker)" if show_fill else "drawn layers only"))
    b, a = res["block_density"]["before"], res["block_density"]["after"]
    txt = "  ".join(f"{k[:6]} {b[k]['density']*100:.0f}->{a[k]['density']*100:.0f}%" for k in ("Activ", "GatPoly", "Metal1", "Metal2", "Metal3", "Metal4", "Metal5", "TopMetal1", "TopMetal2"))
    fig.suptitle(txt, fontsize=8)
    fig.savefig(CH / "img" / "fill_mixer.png", dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
