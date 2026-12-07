# Installation

> English translation of the Chinese original (INSTALL.md), made with Claude. If anything differs, the Chinese version is authoritative.

Work inside **WSL Ubuntu** on Windows. This repo contains no PDK or tool files.

## Tools

| Tool | Notes |
|---|---|
| ngspice **≥ 42** | OSDI support is required (IHP's MOS model is PSP 103, loaded as `psp103.osdi`) |
| xschem | Draw schematics and generate netlists |
| klayout | Layout, DRC/LVS (from chapter 2) |
| Python 3 | The chapter scripts; `ciel` lives in `/opt/ciel-venv` |

```bash
sudo apt update && sudo apt install -y ngspice xschem klayout python3 python3-venv git
ngspice --version        # must be >= 42; otherwise build from source or use a newer Ubuntu
```

## Install the IHP SG13G2 PDK

Preferred: enable a pinned version with `ciel`.

```bash
/opt/ciel-venv/bin/ciel ls-remote --pdk-family ihp-sg13g2      # list available versions (hashes)
/opt/ciel-venv/bin/ciel enable --pdk-family ihp-sg13g2 <hash>
export PDK_ROOT=/root/.ciel PDK=ihp-sg13g2                      # put this in ~/.bashrc
```

Fallback (when ciel cannot find a version): clone directly and point `PDK_ROOT` at it.

```bash
git clone --depth 1 https://github.com/IHP-GmbH/IHP-Open-PDK
export PDK_ROOT=$PWD PDK=IHP-Open-PDK    # the directory layout depends on what you actually cloned
```

## OSDI and `.spiceinit`

ngspice must load `psp103.osdi` before `sg13_lv_nmos` / `sg13_hv_nmos` can be used: **see ch1** (including `.spiceinit` and common errors).
