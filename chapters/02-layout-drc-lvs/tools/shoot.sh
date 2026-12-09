#!/bin/bash
# usage: shoot.sh <gds> <png> [x1,y1,x2,y2] [extra -rd args...]
source "$(dirname "$0")/env.sh"
G=$(realpath "$1"); P=$(realpath -m "$2"); B=$3; shift 3 2>/dev/null
ARGS=(-rd gds="$G" -rd png="$P"); [ -n "$B" ] && ARGS+=(-rd box="$B")
xvfb-run -a klayout -z -nc -rx -r "$CH/tools/shoot.py" "${ARGS[@]}" "$@" 2>&1 | grep -v -E "psutil|Box.destroy|^Tech|GRID|EPSILON|^Success|INFO:|fatal: not a git"
