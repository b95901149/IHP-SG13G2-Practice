#!/bin/bash
source "$(dirname "$0")/env.sh"
cd "$CH" && klayout -zz -r tools/make_bad.py -rd root="$CH" 2>&1 | grep -v -E "psutil|Box.destroy|^Tech|GRID|EPSILON|^Success|INFO:|fatal: not a git"
