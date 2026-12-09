#!/bin/bash
# DRC with the PDK's run_drc.py: maximal deck (feol+beol+offgrid+angle+recommended+extra rules, antenna off)
# minus the density rules (--no_density; a small block can never reach global density, and filler is not drawn).
#   bash tools/run_drc.sh layout/zoo.gds [topcell]       -> drc/<name>/ (merged .lyrdb) + drc/<name>.json
source "$(dirname "$0")/env.sh"
GDS=$(realpath "$1"); NAME=$(basename "$GDS" .gds); TOP=${2:-$NAME}
RUN=$CH/drc/$NAME; rm -rf "$RUN"
T0=$(date +%s.%N)
$PYV "$CH/tools/pdk_run.py" "$DRCPY" --path="$GDS" --topcell="$TOP" --run_dir="$RUN" --run_mode=deep --mp=4 --no_density > "$CH/drc/$NAME.log" 2>&1
RC=$?
T1=$(date +%s.%N)
echo "$T0 $T1" | awk '{printf "%.1f\n", $2-$1}' > "$CH/drc/$NAME.time"
$PYV "$CH/tools/drc_summary.py" "$RUN" --name "$NAME" --out "$CH/drc/$NAME.json" --seconds "$(cat "$CH/drc/$NAME.time")" --rc $RC
