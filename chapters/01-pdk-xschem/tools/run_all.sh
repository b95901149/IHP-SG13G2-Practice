#!/bin/bash
# One command regenerates every table, figure, screenshot and data/ch1_results.json of chapter 1.
#   wsl:  cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/01-pdk-xschem" && bash tools/run_all.sh
#   SKIP_SHOTS=1 bash tools/run_all.sh     # skip the (slow, ~2 min) Xvfb screenshots
# Needs: ngspice >= 43, xschem, python3 + numpy + matplotlib, the IHP PDK with compiled OSDI modules
#        (see README: openvaf + libs.tech/verilog-a/openvaf-compile-va.sh), xvfb/xterm/xdotool/imagemagick for shots.
set -eu
CH=$(cd "$(dirname "$0")/.." && pwd)
cd "$CH"
# PDK_ROOT = folder that CONTAINS ihp-sg13g2/ (git clone: /root/IHP-Open-PDK, ciel: /root/.ciel)
if [ -z "${PDK_ROOT:-}" ]; then
  if [ -d /root/IHP-Open-PDK/ihp-sg13g2 ]; then PDK_ROOT=/root/IHP-Open-PDK; else PDK_ROOT=/root/.ciel; fi
fi
export PDK_ROOT PDK=ihp-sg13g2
[ -f "$PDK_ROOT/$PDK/libs.tech/ngspice/osdi/psp103.osdi" ] || { echo "missing OSDI: run openvaf-compile-va.sh (see README)"; exit 1; }
mkdir -p data img xschem/simulations
cp "$PDK_ROOT/$PDK/libs.tech/ngspice/.spiceinit" xschem/simulations/.spiceinit

echo "== 1/6 catalog";        python3 tools/pdk_catalog.py
echo "== 2/6 transplant";     python3 tools/transplant.py
echo "== 3/6 cross-checks";   python3 tools/crosscheck.py
echo "== 4/6 sweep figure";   python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vds 0.6 --sweep --png img/mos_sweep_sg13_lv_nmos.png
echo "== 5/6 results json";   python3 tools/make_results.py
if [ "${SKIP_SHOTS:-0}" != 1 ]; then
  echo "== 6/6 screenshots";  bash tools/shoot.sh
fi
# highlight images used by the site
mkdir -p ../../assets/img
cp img/mos_sweep_sg13_lv_nmos.png ../../assets/img/c1_sweep.png
cp img/transplant_ft.png ../../assets/img/c1_transplant.png
echo "done."
