# sourced by the other scripts. The pcell library needs the pycell4klayout-api submodule, which is empty in
# /root/IHP-Open-PDK (git submodule not checked out); the ciel copy is the same PDK commit and complete.
CH=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export PDK_COMMIT=e73adb4045731ddec21634146d536380057f6a26
export PDK=${PDK:-/root/.ciel/ciel/ihp-sg13/versions/$PDK_COMMIT/ihp-sg13g2}
export KLAYOUT_PATH=$PDK/libs.tech/klayout
export PYV=${PYV:-/root/.venvs/ihp/bin/python}   # venv with the klayout wheel (run_drc.py/run_lvs.py import klayout)
export PDKROOT=${PDKROOT:-/root/IHP-Open-PDK}   # repo checkout (versions.txt, DRC/LVS decks)
export DRCPY=$PDKROOT/ihp-sg13g2/libs.tech/klayout/tech/drc/run_drc.py
export LVSPY=$PDKROOT/ihp-sg13g2/libs.tech/klayout/tech/lvs/run_lvs.py
mkdir -p "$CH"/{layout,lvs,drc,img,data}
# run_lvs.py splits its own paths on spaces; this repo path has one, so LVS goes through a space-free symlink
LNK=/root/.ihp_ch2; ln -sfn "$CH" "$LNK"
