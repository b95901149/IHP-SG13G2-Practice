#!/bin/bash
# full-chip figures: bash tools/render.sh [gds tag]
source "$(dirname "$0")/env.sh"
cd "$CH" && xvfb-run -a klayout -z -nc -rx -r tools/render_top.py -rd root="$CH" -rd gds=${1:-rx_top.gds} -rd tag=${2:-rx_top} 2>&1 | grep -v -E "psutil|Box.destroy|^Tech|GRID|EPSILON|^Success|INFO:|fatal: not a git"
