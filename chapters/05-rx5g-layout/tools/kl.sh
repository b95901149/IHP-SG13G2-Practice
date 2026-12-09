#!/bin/bash
# run a klayout script in batch mode: bash tools/kl.sh tools/x.py [args]
source "$(dirname "$0")/env.sh"
S=$1; shift
cd "$CH" && klayout -zz -r "$S" -rd root="$CH" "$@" 2>&1 | grep -v -E "psutil|Box.destroy|^Tech|GRID|EPSILON|^Success|INFO:|fatal: not a git"
