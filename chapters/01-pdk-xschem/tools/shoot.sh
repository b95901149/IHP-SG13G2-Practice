#!/bin/bash
# Re-shoot every screenshot of chapter 1 inside a virtual X display (Xvfb): nothing private shows on screen.
#   cd <chapter>/ && bash tools/shoot.sh
# needs: xvfb openbox xterm xdotool imagemagick fonts-dejavu fonts-noto-cjk
set -u
TUT=$(cd "$(dirname "$0")/.." && pwd)
IMG=$TUT/img
mkdir -p "$IMG"
export PDK_ROOT=${PDK_ROOT:-/root/IHP-Open-PDK} PDK=${PDK:-ihp-sg13g2}
[ -d "$PDK_ROOT/$PDK" ] || PDK_ROOT=/root/.ciel
export DISPLAY=:99
pkill -f "Xvfb :99" 2>/dev/null; sleep 0.3
Xvfb :99 -screen 0 1600x1000x24 >/dev/null 2>&1 &
sleep 1
command -v xrdb >/dev/null && xrdb -nocpp -merge <<'XEOF'
XTerm*renderFont: true
XTerm*faceName: DejaVu Sans Mono
XTerm*faceNameDoublesize: Noto Sans Mono CJK TC
XTerm*faceSize: 11
XTerm*utf8: 1
XTerm*locale: true
XEOF
openbox >/dev/null 2>&1 &
sleep 1

# term_shot NAME COLSxROWS "cmd1" "cmd2" ... ; a command starting with '#type ' is only shown, not run
term_shot() {
  local name=$1 geo=$2; shift 2
  rm -f /tmp/ts.done
  {
    echo "cd '$TUT'; export PDK_ROOT=$PDK_ROOT PDK=$PDK LANG=C.UTF-8"
    echo "P=\$'\e[1;32mroot@wsl\e[0m:\e[1;34m'\"\$(basename \"\$PWD\")\"\$'\e[0m# '"
    for c in "$@"; do
      if [[ $c == "#type "* ]]; then
        printf 'printf "%%s%%s" "$P" %q\n' "${c#\#type }"
      else
        printf 'printf "%%s%%s\n" "$P" %q\n' "$c"
        printf 'eval %q\n' "$c"
      fi
    done
    echo 'touch /tmp/ts.done; sleep 120'
  } > /tmp/ts.sh
  xterm -fa "DejaVu Sans Mono" -fd "Noto Sans Mono CJK TC" -fs 11 -bg "#1e1f22" -fg "#e8e8e8" -cr "#e8e8e8" \
        -geometry "$geo+0+0" -title "Terminal - WSL Ubuntu" -e bash /tmp/ts.sh &
  local pid=$!
  for _ in $(seq 1 240); do [ -f /tmp/ts.done ] && break; sleep 0.5; done
  sleep 0.8
  local wid
  wid=$(xdotool search --name "^Terminal - WSL Ubuntu$" | head -1)
  import -window "$wid" "$IMG/$name.png"
  convert "$IMG/$name.png" -bordercolor "#1e1f22" -border 1 -fuzz 3% -trim +repage -bordercolor "#1e1f22" -border 14 "$IMG/$name.png"
  kill $pid 2>/dev/null
  echo "shot $name"
}

term_shot t01_env_check 120x16 \
  'echo $PDK_ROOT $PDK' \
  'ngspice -v | grep -m1 ngspice-' \
  'openvaf --version' \
  'xschem --version | head -1' \
  'ls $PDK_ROOT/$PDK/libs.tech/ngspice/osdi'

term_shot t02_catalog_find 150x24 \
  'python3 tools/pdk_catalog.py | head -2' \
  'python3 tools/pdk_catalog.py find nmos 1.2v' \
  'python3 tools/pdk_catalog.py show sg13_lv_nmos'

term_shot t03_mos_quick_op 130x22 \
  'python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vgs 0.6 --vds 0.6'

term_shot t04_mos_quick_sweep 120x8 \
  'python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vds 0.6 --sweep --png img/mos_sweep_sg13_lv_nmos.png'

term_shot t05_osdi_check 130x16 \
  'python3 -c "import json;d=json.load(open(\"data/crosscheck.json\"))[\"osdi\"];print(\"OSDI devices:\",\" \".join(d[\"osdi_devices_seen\"]));print(\"unknown/error lines:\",d[\"bad_lines\"] or \"none\");print(\"pass:\",d[\"pass\"])"'

term_shot t06_transplant 150x36 'cat data/transplant_table.md | cut -c1-148'

# ---------- Xschem screenshots ----------
cd "$TUT/xschem"
rm -f simulations/tb_nmos_char.raw
SHOT_OUT=$IMG timeout 180 xschem --script ../tools/shots.tcl 2>&1 | grep "^shot"

cd "$TUT"
term_shot t07_netlist 120x30 'cat xschem/simulations/tb_nmos_char.spice'

pkill -f "Xvfb :99"
echo "done: $(ls "$IMG" | wc -l) files in $IMG"
