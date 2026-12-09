#!/usr/bin/env python3
"""Turn the KLayout DRC report(s) of one run_drc.py run into JSON: rule -> violation count.

usage: drc_summary.py <run_dir | file.lyrdb> [--name N] [--out file.json] [--seconds S] [--rc N]
"""
import argparse
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter

try:  # the .lyrdb is UTF-8 ("µm"); never let a locale codepage garble the console output
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def load(path):
    root = ET.parse(path).getroot()
    desc = {}
    for c in root.iter("category"):
        nm = (c.findtext("name") or "").strip("'")
        desc[nm] = " ".join((c.findtext("description") or "").split())
    cnt = Counter((it.findtext("category") or "").strip("'") for it in root.iter("item"))
    return desc, cnt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--name")
    ap.add_argument("--out")
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--rc", type=int, default=0)
    a = ap.parse_args()
    files = [a.path] if a.path.endswith(".lyrdb") else sorted(glob.glob(os.path.join(a.path, "*.lyrdb")))
    merged = [f for f in files if "_full" in f or "merged" in f]
    files = merged or files
    if not files:
        print("DRC %s: NO REPORT (run failed, see log)" % (a.name or a.path)); return 2
    desc, cnt = {}, Counter()
    for f in files:
        d, c = load(f)
        desc.update(d)
        cnt.update(c)
    res = dict(layout=a.name or os.path.basename(a.path), reports=[os.path.basename(f) for f in files],
               total=sum(cnt.values()), rules_with_violations=len(cnt), seconds=a.seconds, run_rc=a.rc,
               violations={k: dict(count=v, description=desc.get(k, "")) for k, v in cnt.most_common()})
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
    print("DRC %s: %d violation(s) in %d rule(s)%s" % (res["layout"], res["total"], res["rules_with_violations"],
                                                      "" if a.seconds is None else "  [%.1f s]" % a.seconds))
    for k, v in res["violations"].items():
        print("  %-14s %5d  %s" % (k, v["count"], v["description"][:90]))
    if not cnt:
        print("  DRC CLEAN")
    return 0 if not cnt else 1


if __name__ == "__main__":
    sys.exit(main())
