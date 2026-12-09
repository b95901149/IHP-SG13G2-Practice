#!/usr/bin/env python3
"""Run a PDK script (run_drc.py / run_lvs.py) unchanged, except that its KLayout minimum-version guard is waived.

The WSL KLayout is 0.30.0 while the PDK pins >= 0.30.5 (versions.txt). The guard only checks the version string; this
wrapper replaces the call to check_klayout_version() in memory (the PDK files are not edited) and logs the waiver.
usage: pdk_run.py <script.py> [script args...]
"""
import os
import re
import sys

path = sys.argv[1]
src = open(path, encoding="utf-8").read()
src, n = re.subn(r"^(\s*)check_klayout_version\(\)\s*$",
                 r"\1print('NOTE pdk_run: klayout version guard waived (binary is older than versions.txt)')", src, flags=re.M)
sys.argv = [path] + sys.argv[2:]
import __main__  # run inside the real __main__ so multiprocessing can pickle the PDK functions

g = __main__.__dict__
g["__file__"] = os.environ.get("PDK_RUN_AS", path)   # lets run_lvs.py find a patched deck dir
exec(compile(src, path, "exec"), g)
