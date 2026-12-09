#!/bin/bash
# Regenerates everything of ch3 (WSL).  usage: bash chapters/03-lna-design/tools/run_all.sh
set -e
cd "$(dirname "$0")"
python3 input_load.py          # input load (ESD + pad) -> json["input_load"]
python3 spiral.py --verify     # pcell estimator vs Tcl callback
python3 opt.py 6               # hand calc + Nelder-Mead -> json["design_opt"]
python3 final.py               # corners, noise, SOA, IIP3, L +-10 %, curves -> json["lna"], data/ch3_curves.npz
python3 headroom.py            # json["headroom"]
python3 report.py              # netlists, inductor plots, figures, json["design"], json["inductors"]
python3 summarize.py           # spec_check, known_limits, decisions
