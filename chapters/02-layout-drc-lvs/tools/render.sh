#!/bin/bash
# layout figures (needs xvfb): bash tools/render.sh
source "$(dirname "$0")/env.sh"
cd "$CH" && xvfb-run -a klayout -z -nc -rx -r tools/render.py -rd root="$CH" 2>&1 | grep -v -E "psutil|Box.destroy|^Tech|GRID|EPSILON|^Success|INFO:|fatal: not a git"
