#!/usr/bin/env python3
"""Summarise a KLayout LVS run (run_lvs.py run dir) as JSON: match / mismatch + device counts per class.

usage: lvs_report.py <run_dir | file.lvsdb> [--name N] [--out file.json] [--seconds S] [--rc N] [--log run.log] [--verbose]
Needs the klayout python wheel (tools/env.sh: $PYV).
"""
import argparse
import glob
import json
import os
import re
import sys
from collections import Counter

import klayout.db as db

X = db.NetlistCrossReference
STATUS = {X.Match: "match", X.MatchWithWarning: "match_with_warning", X.Mismatch: "mismatch",
          X.NoMatch: "no_match", X.Skipped: "skipped"}


def count_devices(netlist):
    n = netlist.dup()
    n.flatten()
    top = n.top_circuit()
    c = Counter()
    for d in top.each_device():
        c[d.device_class().name] += 1
    return dict(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--name")
    ap.add_argument("--out")
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--rc", type=int, default=0)
    ap.add_argument("--log")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    files = [a.path] if a.path.endswith(".lvsdb") else sorted(glob.glob(os.path.join(a.path, "*.lvsdb")))
    if not files:
        print("LVS %s: NO REPORT (run failed, see log)" % (a.name or a.path))
        return 2
    lvs = db.LayoutVsSchematic()
    lvs.read(files[0])
    xref = lvs.xref()
    pairs = list(xref.each_circuit_pair())
    top = pairs[-1] if False else None
    for cp in pairs:
        if cp.first() is not None and cp.first().name == (a.name or ""):
            top = cp
    top = top or pairs[0]
    status = STATUS.get(top.status(), str(top.status()))
    bad_dev, bad_net = [], []
    for dp in xref.each_device_pair(top):
        if dp.status() not in (X.Match, X.MatchWithWarning):
            bad_dev.append((dp.first().expanded_name() if dp.first() else None,
                            dp.second().expanded_name() if dp.second() else None, STATUS.get(dp.status())))
    for npair in xref.each_net_pair(top):
        if npair.status() not in (X.Match, X.MatchWithWarning):
            bad_net.append((npair.first().expanded_name() if npair.first() else None,
                            npair.second().expanded_name() if npair.second() else None, STATUS.get(npair.status())))
    lay_dev = count_devices(lvs.netlist())
    sch_dev = count_devices(lvs.reference)
    log_ok = None
    if a.log and os.path.exists(a.log):
        txt = open(a.log, errors="ignore").read()
        log_ok = ("Congratulations! Netlists match" in txt) or ("Netlists match" in txt and "don't" not in txt)
    match = status in ("match", "match_with_warning") and not bad_dev and not bad_net
    res = dict(layout=a.name or os.path.basename(a.path), match=bool(match), top_status=status,
               layout_devices=lay_dev, schematic_devices=sch_dev, total_layout=sum(lay_dev.values()),
               total_schematic=sum(sch_dev.values()), unmatched_devices=bad_dev[:50], unmatched_nets=bad_net[:50],
               n_nets=len(list(xref.each_net_pair(top))), seconds=a.seconds, run_rc=a.rc, log_says_match=log_ok,
               lvsdb=os.path.basename(files[0]))
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)
    print("LVS %s: %s%s" % (res["layout"], "NETLISTS MATCH" if match else "MISMATCH (%s)" % status,
                           "" if a.seconds is None else "  [%.1f s]" % a.seconds))
    print("  nets compared: %d" % res["n_nets"])
    print("  %-26s %8s %10s" % ("device class", "layout", "schematic"))
    for k in sorted(set(lay_dev) | set(sch_dev)):
        print("  %-26s %8d %10d" % (k, lay_dev.get(k, 0), sch_dev.get(k, 0)))
    for t in (bad_dev + bad_net)[:12]:
        print("  unmatched:", t)
    return 0 if match else 1


if __name__ == "__main__":
    sys.exit(main())
