#!/bin/bash
# Regenerate everything of ch2:  bash tools/flow.sh      (run inside WSL; needs KLayout, xvfb, PIL, the ihp venv)
set -u
source "$(dirname "$0")/env.sh"
cd "$CH"
bash tools/gen_zoo.sh
bash tools/gen_lna_in.sh
python3 tools/lvs_netlist.py data/zoo_devices.json lvs/zoo.cir zoo
python3 tools/lvs_netlist.py data/lna_in_devices.json lvs/lna_in.cir lna_in
bash tools/make_bad.sh
klayout -zz -r tools/mim_facts.py -rd root="$CH" > /dev/null 2>&1
{ for n in zoo lna_in lna_in_bad; do bash tools/run_drc.sh layout/$n.gds; done; } > data/drc_all.txt 2>&1 &
DP=$!
{ for n in zoo lna_in; do bash tools/run_lvs.sh layout/$n.gds lvs/$n.cir; done; } > data/lvs_all.txt 2>&1
wait $DP
bash tools/render.sh
{ echo '$ bash tools/run_drc.sh layout/lna_in.gds'; sed -n '/^DRC lna_in:/,/CLEAN/p' data/drc_all.txt; } > data/_t01.txt
{ echo '$ bash tools/run_lvs.sh layout/lna_in.gds lvs/lna_in.cir'; sed -n '/^LVS lna_in:/,$p' data/lvs_all.txt; } > data/_t02.txt
{ echo '$ bash tools/run_drc.sh layout/lna_in_bad.gds'; sed -n '/^DRC lna_in_bad:/,$p' data/drc_all.txt; } > data/_t03.txt
python3 tools/term.py data/_t01.txt img/t01_drc_clean.png "DRC  lna_in  (maximal deck, --no_density)"
python3 tools/term.py data/_t02.txt img/t02_lvs_match.png "LVS  lna_in"
python3 tools/term.py data/_t03.txt img/t03_drc_bad.png "DRC  lna_in_bad"
rm -f data/_t0*.txt
$PYV tools/build_results.py "$CH"
