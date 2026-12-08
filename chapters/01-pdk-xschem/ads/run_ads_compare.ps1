# One-command runner: ngspice (WSL) vs ADS 2025 comparison of the IHP SG13G2 PSP103 nmos models.
#   powershell -ExecutionPolicy Bypass -File run_ads_compare.ps1 [-ReuseNg] [-Quick]
# Steps: (1) snapshot the PDK model/VA files from WSL into work/pdk, (2) convert cards -> ADS netlists
#        (ng2ads_psp.py), (3) ngspice reference via WSL (ng_ref.py), (4) ADS runs + comparison + figures (compare.py).
# Needs: ADS 2025 (license), WSL Ubuntu with ngspice-45 and the PDK at /root/IHP-Open-PDK (commit e73adb40).
param(
    [switch]$ReuseNg,
    [switch]$Quick,
    [string]$AdsDir = "C:\Program Files\Keysight\ADS2025_Update1",
    [string]$Pdk = "\\wsl.localhost\Ubuntu\root\IHP-Open-PDK\ihp-sg13g2\libs.tech"
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:HPEESOF_DIR = $AdsDir
$env:PYTHONUTF8 = "1"
$py = Join-Path $AdsDir "tools\python\python.exe"

$m = Join-Path $here "work\pdk\models"; $v = Join-Path $here "work\pdk\psp103"
New-Item -ItemType Directory -Force $m, $v, (Join-Path $here "data"), (Join-Path $here "img") | Out-Null
Copy-Item "$Pdk\ngspice\models\cornerMOS*.lib", "$Pdk\ngspice\models\sg13g2_mos*_mod.lib", "$Pdk\ngspice\models\sg13g2_mos*_parm.lib" $m -Force
Copy-Item "$Pdk\verilog-a\psp103\*" $v -Force
"PDK commit: " + (wsl -e bash -lc "git -C /root/IHP-Open-PDK rev-parse --short HEAD")

& $py (Join-Path $here "ng2ads_psp.py") | Select-Object -First 4
$a = @((Join-Path $here "compare.py"))
if ($ReuseNg) { $a += "--reuse-ng" }
if ($Quick) { $a += "--quick" }
& $py @a
