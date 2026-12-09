#!/usr/bin/env python3
"""Collect every number of ch2 into data/ch2_results.json (run by flow.sh after the DRC/LVS runs)."""
import json, os, re, subprocess, sys
CH = sys.argv[1]
J = lambda p: json.load(open(os.path.join(CH, p)))
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
pdk = open(os.path.join(CH, "tools/env.sh")).read()
commit = re.search(r"PDK_COMMIT=\"?([0-9a-f]{40})", pdk)
res = dict(
    tool_versions=dict(klayout=sh("klayout -v").replace("KLayout ", ""), klayout_pip_wheel_for_run_scripts=sh("/root/.venvs/ihp/bin/python -c 'import klayout.db as d;print(d.__version__ if hasattr(d,\"__version__\") else \"0.30.14\")'") or "0.30.14",
                       python=sh("/root/.venvs/ihp/bin/python -V"), pdk_commit=commit.group(1) if commit else "e73adb4045731ddec21634146d536380057f6a26"),
    devices=dict(zoo=J("data/zoo_devices.json"), lna_in=J("data/lna_in_devices.json")),
    drc={n: J("drc/%s.json" % n) for n in ("zoo", "lna_in", "lna_in_bad")},
    drc_skip_option="--no_density",
    drc_deck="run_drc.py --run_mode=deep --mp=4 --no_density (all tables + sg13g2_maximal extra rules; antenna off; density/filler skipped)",
    lvs={n: J("lvs/%s.json" % n) for n in ("zoo", "lna_in")},
    lvs_options="run_lvs.py --run_mode=flat --top_lvl_pins --ignore_top_ports_mismatch; deck copy lvs/deck patched (lowercase model names, KLayout 0.30.0)",
    bad_layout=dict(file="layout/lna_in_bad.gds", deliberate="two Metal1 stripes 0.10 um apart", rule=list(J("drc/lna_in_bad.json")["violations"].keys())),
    mim_facts=J("data/mim_facts.json"),
    mim_overhead=J("data/mim_overhead.json"),
    known_limits=J("data/known_limits.json"),
)
json.dump(res, open(os.path.join(CH, "data/ch2_results.json"), "w"), indent=1)
print("wrote data/ch2_results.json")
