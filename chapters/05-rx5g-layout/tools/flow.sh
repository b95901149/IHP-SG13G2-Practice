#!/bin/bash
# DRC + LVS of one block:  bash tools/flow.sh <name>   (layout/<name>.gds, lvs/<name>.cir must exist; see gen_blocks.py)
cd "$(dirname "$0")/.."
bash tools/run_drc.sh layout/$1.gds $1
bash tools/run_lvs.sh layout/$1.gds lvs/$1.cir $1
