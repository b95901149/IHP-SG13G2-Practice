#!/bin/bash
# LVS with the PDK's run_lvs.py:  bash tools/run_lvs.sh layout/zoo.gds lvs/zoo.cir [topcell]
#   --run_mode=deep, --top_lvl_pins (labelled top nets become pins on both sides), --ignore_top_ports_mismatch
# Results: lvs/<name>/ (run dir with .lvsdb + extracted netlist + log), lvs/<name>.json (via lvs_report.py)
source "$(dirname "$0")/env.sh"
NAME=$(basename "$1" .gds); TOP=${3:-$NAME}
GDS=$LNK/layout/$NAME.gds; NET=$LNK/lvs/$(basename "$2")
RUN=$LNK/lvs/$NAME; rm -rf "$CH/lvs/$NAME"; [ -f "$CH/lvs/deck/sg13g2.lvs" ] || bash "$CH/tools/make_deck.sh"
T0=$(date +%s.%N)
PDK_RUN_AS=$LNK/lvs/deck/run_lvs.py $PYV "$CH/tools/pdk_run.py" "$LVSPY" --layout="$GDS" --netlist="$NET" --topcell="$TOP" --run_dir="$RUN" \
    --run_mode=${LVS_MODE:-flat} --top_lvl_pins --ignore_top_ports_mismatch ${LVS_EXTRA} > "$CH/lvs/$NAME.log" 2>&1
RC=$?
T1=$(date +%s.%N)
echo "$T0 $T1" | awk '{printf "%.1f\n", $2-$1}' > "$CH/lvs/$NAME.time"
$PYV "$CH/tools/lvs_report.py" "$RUN" --name "$NAME" --out "$CH/lvs/$NAME.json" --seconds "$(cat "$CH/lvs/$NAME.time")" --rc $RC --log "$CH/lvs/$NAME.log"
