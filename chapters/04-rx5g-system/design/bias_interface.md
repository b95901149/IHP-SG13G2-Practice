# ch4 偏壓介面表 / Bias-interface table（W4a 第一步，Opus 2026-12-10）

目標值由 Opus 先訂，Sonnet 用 tt27 `.op` 驗證後把實測值寫進 `data/bias_table.json`。
Targets set by Opus first; Sonnet verifies with a tt27 `.op` and writes the simulated values to `data/bias_table.json`.

## 電源 / Rails

| 電源 | 電壓 | 用者 |
|---|---|---|
| VDD12 | 1.2 V | LNA（lv，ch3 原樣） |
| VDD33 | 3.3 V | 混頻器 ×2、VCO（頂端 PMOS 電流源）、isobuf、iqbuf ×2、LO 測試緩衝、偏壓 |
| GND | 0 | 全部 |

不新增第三個電源（GF180 v4 用了 1.8 V 給 LNA／VCO；IHP 版 LNA 用 1.2 V、VCO 用 3.3 V 頂端偏壓）。

## 介面 / Interfaces

| # | 介面 | 上游直流 | 下游直流 | 耦合 | 設計理由 |
|---|---|---|---|---|---|
| I1 | LNA OUT → 混頻器 RF 閘（I、Q 兩顆並聯） | M2 汲極 1.2 V（Ld 到 VDD12） | VCM_RF ≈ 1.5 V（10 kΩ 由偏壓分壓） | `rfcmim` Cout（重調） | lv 元件只看到交流；混頻器 RF 對 Vgs ≈ 1.0 V＋尾端 Vds ≈ 0.5 V。Cm 拿掉（不再匹配 50 Ω），Cd 重調吸收兩顆混頻器的閘極電容 |
| I2 | 混頻器 RF−（假差動） | — | VCM_RF | `cmim` CRFN 4 pF 交流接地 | 同 GF180 |
| I3 | 混頻器 RF 汲極 n1/n2 → LO 四顆源極 | n1 ≈ VCM_LO − Vgs,LO ≈ 1.4 V | — | 直接 | RF 對 Vds ≈ 0.9 V，飽和 |
| I4 | iqbuf 輸出 → 混頻器 LO 閘 | 3.3 − I·RDQ ≈ 1.2–2.0 V | VCM_LO ≈ 2.4 V | `cmim` CLO 1 pF＋10 kΩ | 交流耦合，LO 閘直流與 iqbuf 解耦 |
| I5 | 混頻器 IF 輸出 | 3.3 − I_side·RL ≥ 2.0 V | 外部 10 kΩ‖1 pF（探棒） | 直接 | IF 直流要高於 VCM_LO − Vth,hv(0.70) 留裕度，LO 對才會飽和 |
| I6 | VCO 槽 → isobuf 閘 | 槽直流 ≈ Vgs,MX ≈ 1.0 V，擺幅 ±0.8 V | vcmiq ≈ 1.6 V（10 kΩ） | `cmim` CBI2 | 頂端偏壓：PMOS 電流源接 `inductor3` 中心抽頭，交錯對源極接地 → 無基體效應；Vgd = 2A ≤ 1.6 V |
| I7 | VCO 槽 → LO 測試緩衝 → 焊墊 | 同上 | 緩衝閘 vcm（10 kΩ） | `cmim` CBI | 取代 GF180 的 π 低通＋Wilkinson；50 Ω 回終端、單端輸出到 50 Ω 負載 |
| I8 | isobuf 輸出 → RC-CR → iqbuf 前級 | 3.3 − I·RDI | vcmiq | I 路直流穿過 R、Q 路串聯 C；iqbuf 前用 CDC 交流耦合 | 同 GF180 v4 |
| I9 | SVaricap | 槽直流 ≈ 1.0 V | V_TUNE 0–3.3 V | 直接 | 變容偏壓 −1.0…+2.3 V，hv 元件 |
| I10 | 偏壓 → LNA IREF | hv PMOS 鏡從 VDD33 供 Iref ≈ 0.40 mA | lv 二極體 MR（Vgs ≈ 0.5 V） | 直接 | lv MR 的 Vds = Vgs，安全；取代 ch3 的理想 Iref |
| I11 | 偏壓 → 各尾端 | Ibias 100 µA（外部，VDD33） | hv NMOS 二極體 vbt／vbq | 直接 | 同 GF180 biasq 的思路：尾端 L 0.5–1 µm |

## 決策紀錄 / Decisions

- D1 VCO 用 3.3 V 頂端偏壓（hv PMOS 電流源→中心抽頭；hv NMOS 交錯對源極接地）。理由：hv Vth 0.70 V（製程規格 VTNHV10x045），1.2 V 尾端偏壓只剩約 0.3 V 給尾端；3.3 V 尾端偏壓會讓交錯對 VSB ≈ 2.5 V（基體效應、VSB 門檻 1.6 V）。頂端偏壓兩者都避開，也不用新電源。
- D2 LNA 輸出不再匹配 50 Ω：混頻器閘極是電容性高阻抗，Cm 拿掉，Cout／Cd 重調讓 3.5 GHz 汲極槽在兩顆混頻器負載下共振（電壓增益最大）。
- D3 系統 NF：PSP103 在 OSDI 0.3 下沒有雜訊；先試「理想 LO 混頻器＋每顆 MOS 外加 4kTγgm、每顆電阻 4kT/R 的 trnoise」量混頻器 SSB NF，再用 Friis 加 LNA（typical）。全鏈帶雜訊暫態不做（成本）。

## 模擬後修正 / As simulated（2026-12-10，最終設計，tt27）

上表是設計目標。模擬後改動：VCM_RF 1.5 → 1.55 V；VCM_LO 2.4 → 2.3 V（LO 閘 Vgb）；vcmiq 1.6 → 1.90 V（iqbuf 輸出尾端 headroom）；I3 的 n1 實際 1.03 V（RF 對 Vds 0.62 V，仍飽和）；LO 測試緩衝改用 vcmiq／vbq（不共用 vcmrf／vbt）。實測值見 `data/bias_table.json`，尾端 15 角落 headroom 見 `data/tail_headroom.json`（最差 0.107 V）。
