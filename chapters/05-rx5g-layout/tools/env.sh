# ch5 env (adapted from ch2). LVS needs a space-free path -> /root/.ihp_ch5 symlink.
CH=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export PDK_COMMIT=e73adb4045731ddec21634146d536380057f6a26
export PDK=${PDK:-/root/.ciel/ciel/ihp-sg13/versions/$PDK_COMMIT/ihp-sg13g2}
export KLAYOUT_PATH=$PDK/libs.tech/klayout
export PYV=${PYV:-/root/.venvs/ihp/bin/python}
export PDKROOT=${PDKROOT:-/root/IHP-Open-PDK}
export DRCPY=$PDKROOT/ihp-sg13g2/libs.tech/klayout/tech/drc/run_drc.py
export LVSPY=$PDKROOT/ihp-sg13g2/libs.tech/klayout/tech/lvs/run_lvs.py
mkdir -p "$CH"/{layout,lvs,drc,img,data/blocks}
LNK=/root/.ihp_ch5; ln -sfn "$CH" "$LNK"
