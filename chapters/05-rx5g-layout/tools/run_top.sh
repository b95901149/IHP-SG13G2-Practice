#!/bin/bash
# regenerate the top level and run DRC + LVS in parallel:  bash tools/run_top.sh
source "$(dirname "$0")/env.sh"
cd "$CH" && bash tools/kl.sh tools/gen_top.py | tail -4 || exit 1
(bash tools/run_lvs.sh layout/rx_top.gds lvs/rx_top.cir rx_top > /tmp/top_lvs.out 2>&1) &
(bash tools/run_drc.sh layout/rx_top.gds rx_top > /tmp/top_drc.out 2>&1) &
wait
