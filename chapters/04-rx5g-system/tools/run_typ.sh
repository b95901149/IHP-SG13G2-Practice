#!/bin/bash
# regenerate every ch4 typical number, the 15-corner VCO sweep, figures and data/ch4_typ.json (WSL; about 10 minutes on 32 cores)
cd "$(dirname "$(readlink -f "$0")")"
mkdir -p ../logs ../data ../img ../netlist
python3 run_typ.py "$@" 2>&1 | grep -v pyenv | tee ../logs/run_typ.log
