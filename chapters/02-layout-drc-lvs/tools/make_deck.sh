#!/bin/bash
# Build lvs/deck/: a copy of the PDK LVS deck with ONE change in rule_decks/custom_reader.lvs, needed for KLayout 0.30.0
# (pinned minimum is 0.30.5): the old SPICE reader upper-cases model names (CAP_CMIM) but the layout extractor names
# its device classes in lower case (cap_cmim), so every non-MOS device would "mismatch". The patch lower-cases the model
# name in process_device. With KLayout >= 0.30.5 this step is unnecessary (use the PDK deck directly: LVS_DECK=pdk).
source "$(dirname "$0")/env.sh"
SRC=$PDKROOT/ihp-sg13g2/libs.tech/klayout/tech/lvs
D=$CH/lvs/deck
rm -rf "$D"; mkdir -p "$D"
cp -r "$SRC/sg13g2.lvs" "$SRC/rule_decks" "$D/"
python3 - "$D/rule_decks/custom_reader.lvs" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = "    cls = device_class_cache(circuit.netlist, model)\n"
new = '    model = model.to_s.downcase unless ele == "M"   # ch2 patch for KLayout 0.30.0\n' + old
assert s.count(old) == 1
open(p, "w").write(s.replace(old, new))
print("patched custom_reader.lvs: 1 line added")
PY
