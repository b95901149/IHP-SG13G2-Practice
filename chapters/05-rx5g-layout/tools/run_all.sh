#!/bin/bash
# generate all cells, then DRC+LVS of each (3 in parallel). results: drc/<n>.json lvs/<n>.json
cd "$(dirname "$0")/.."
source tools/env.sh
bash tools/kl.sh tools/gen_blocks.py ${ONLY:+-rd only=$ONLY} | grep -v "^1e-15\|out of range"
LIST=${ONLY:-lna mixer vco lobuf isobuf iqnet bias biasq iqbuf ind_lg ind_ld ind_ls ind_lt decap esd_pad}
echo $LIST | tr ' ' '\n' | xargs -P ${PAR:-3} -I{} bash -c 'bash tools/flow.sh {} > /tmp/flow_{}.txt 2>&1'
