# 安裝

在 Windows 的 **WSL Ubuntu** 裡操作。本 repo 不含任何 PDK 或工具檔。

## 工具

| 工具 | 說明 |
|---|---|
| ngspice **≥ 42** | 需要 OSDI 支援（IHP 的 MOS 模型是 PSP 103，以 `psp103.osdi` 載入） |
| xschem | 畫電路圖、產生網表 |
| klayout | 佈局、DRC／LVS（第 2 章起） |
| Python 3 | 各章腳本；`ciel` 放在 `/opt/ciel-venv` |

```bash
sudo apt update && sudo apt install -y ngspice xschem klayout python3 python3-venv git
ngspice --version        # 要 >= 42；太舊就從原始碼編譯或用較新的 Ubuntu
```

## 安裝 IHP SG13G2 PDK

首選：用 `ciel` 啟用指定版本。

```bash
/opt/ciel-venv/bin/ciel ls-remote --pdk-family ihp-sg13g2      # 列出可用版本（hash）
/opt/ciel-venv/bin/ciel enable --pdk-family ihp-sg13g2 <hash>
export PDK_ROOT=/root/.ciel PDK=ihp-sg13g2                      # 建議寫進 ~/.bashrc
```

備案（ciel 找不到版本時）：直接 clone，並把 `PDK_ROOT` 指過去。

```bash
git clone --depth 1 https://github.com/IHP-GmbH/IHP-Open-PDK
export PDK_ROOT=$PWD PDK=IHP-Open-PDK    # 目錄結構以實際 clone 的內容為準
```

## OSDI 與 `.spiceinit`

ngspice 要先載入 `psp103.osdi` 才能用 `sg13_lv_nmos`／`sg13_hv_nmos`：**見 ch1**（含 `.spiceinit` 與常見錯誤）。
