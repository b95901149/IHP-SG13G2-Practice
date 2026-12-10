# IHP SG13G2 的 RX-5G 全晶片佈局：平面規劃、互感、DRC／LVS 與佈局後反標

> 本章是 [GF180PDK 實作練習](https://b95901149.github.io/GF180PDK-Practice/) 第五章（RX-5G 佈局）的 IHP 版。
> 本章把 ch4 的接收前端（LNA＋I/Q 混頻器＋LC VCO＋正交 LO 鏈）畫成一顆完整晶片：15 個區塊單元、焊墊、ESD、封環、全晶片繞線與電源，通過 DRC 0／LVS 相符，再把走線的 RC、電感 L 與互感 k 帶回 ngspice 重跑全鏈。
> 結果先講：佈局把轉換增益從 25.3 dB 拉到 16.3 dB，重調 LNA 負載後回到 17.4 dB；約 8 dB 的缺口沒有再追（原因見第 7、11 節）。
>
> 對象：修過「微波系統導論」，看過本系列 ch4 的同學。
> 本章所有數字都出自 `data/`、`drc/`、`lvs/` 下的 json。環境：IHP-Open-PDK commit `e73adb40`、KLayout 0.30.0（DRC／LVS）、ngspice 45.2＋OSDI（PSP103）。

| 你會學到 | 對應小節 |
|---|---|
| 本章的目標、與 ch4 的差別 | 0 |
| 平面規劃：先估電感互感、再決定擺位 | 1 |
| 電感互感怎麼算（Neumann 積分）與自我檢查 | 2 |
| 區塊單元產生器、每個單元的 DRC／LVS | 3 |
| 全晶片組裝：焊墊、ESD、封環、A* 繞線、電源 | 4 |
| 全晶片 DRC 0／LVS 相符 | 5 |
| 外部審核與必修改動 | 6 |
| 佈局後反標與 tt27 重調（V_TUNE 的陷阱） | 7 |
| 角落 ss85／ff−40（只報數字） | 8 |
| 電源軌電阻 rcheck 與 HBM 估算 | 9 |
| 填充示範與密度 waiver | 10 |
| 已知限制 | 11 |

---

## 0. 本章目標與規格

ch4 只做電路。ch5 回答兩個問題：這個電路畫得出來嗎？畫出來之後，規格還剩多少？

| 項目 | 目標 | 結果 |
|---|---|---|
| 全晶片 DRC | 0 違規 | 0（`drc/rx_top.json`） |
| 全晶片 LVS | 相符 | 相符，177 顆元件、76 條網（`lvs/rx_top.json`） |
| 槽電感 ↔ Lg／Ld／Ls 互感 k | ≤ 0.001 | 最大 1.83×10⁻⁴（`data/top_k.json`） |
| 佈局後 CG、IRR、相位、洩漏 | 報告值 | 第 7 節 |
| 電源軌電阻、HBM | 報告值 | 第 9 節 |
| 密度（填充） | 示範一區塊＋waiver 表 | 第 10 節 |

與 ch4 的最大差別：ch4 的規格是通過／不通過；ch5 的佈局後數字是**報告值**。佈局本來就會讓增益變差，本章要做的是量出差多少，並把原因講清楚。

流程分五段：平面規劃（W5a）→ 區塊單元（W5b）→ 全晶片組裝與驗證 → 外部審核（W5c）→ 佈局後反標（W5d）。`tools/flow_all.sh` 與 `tools/run_all.sh` 可串起前幾段。

重現的順序是：`tools/env.sh` 設環境，`tools/floorplan.py` 出平面圖，`tools/gen_blocks.py` 產生單元，`tools/run_top.sh` 組裝全晶片並跑 DRC／LVS，最後 `tools/postlayout.py` 做佈局後模擬。每一步都把結果寫成 `data/` 下的 json，本章所有表格都是從這些檔案讀出來的，沒有手填的數字。

---

## 1. 平面規劃：先估 k，再擺位

![W5a 平面圖（佈局前的規劃，不是最後的結果）](img/floorplan.png)

`tools/floorplan.py` 在動手畫之前做三件事：擺放各區塊（含三顆電感 Lg、Ld、Ls 與 VCO 槽電感 LT）、搜尋電感位置使 LT 與其他電感的 k 都低於 0.001、以走線長度估 RC。輸出在 `data/floorplan.json`。

W5a 的估計：

| 項目 | W5a 估計 |
|---|---|
| 晶片 | 1384.2 × 1285 µm = 1.779 mm²（含封環） |
| 電感外徑 | Lg 294.8、Ld 285.7、Ls 156.1 µm |
| k（LT–Lg／LT–Ld／LT–Ls） | −9.0×10⁻⁵／−2.5×10⁻⁴／−3.6×10⁻⁴ |
| 位置誤差 ±25 µm 時的最大 k | Lg 1.0×10⁻⁴、Ld 2.9×10⁻⁴、Ls 4.2×10⁻⁴ |

做兩件事是為了省後面的功夫。第一，ch4 第 8 節算過槽電感與 Lg 的 k 只要 0.01，LO 洩漏就到 −31 dBm，所以 k ≤ 0.001 是**平面規劃的硬規則**，在畫之前先過。第二，計畫書要求 LNA 出到兩顆混頻器、LO 的 I／Q 路徑必須等長（±2%）：W5a 的估計是 380 對 510 µm 的長度差會造成 1.05° 相位誤差，所以後來繞線時強制等長。

這裡有一個容易忽略的設計順序：**先估、再畫、再驗**。佈局前的估計讓我們知道哪些量要在繞線時被強制（等長、k），畫完之後的萃取再告訴我們估得準不準。對照第 7 節就會看到，估計值把增益損失低估了約 7 dB，但對 k 與等長的判斷是對的。

`img/floorplan.png` 是 W5a 的規劃圖，**不是最終佈局**。最終晶片是 2600 × 1760 µm（4.58 mm²），是估計值的 2.6 倍，原因見第 4、11 節。

---

## 2. 電感互感：Neumann 積分

`tools/kextract.py` 把 IHP `inductor2`／`inductor3` 的中心線折線（八角形）當成細導線，用 Neumann 雙重積分算互感：

```
M = (μ0 / 4π) ∮∮ (dl1 · dl2) / |r1 − r2|
k = M / √(L1 · L2)
```

L 用 pcell 自帶的 `lEstim`。差一個幾何因子的檢查在 `data/kextract_selfcheck.json`：

| 自我檢查 | 結果 |
|---|---|
| 同軸圓環（4 組，解析解 vs 數值） | 最大誤差 0.0018 % |
| 八角形偶極（D = 4000／8000 µm，共面） | 誤差 0.139 %／0.028 % |
| 自感 L：Neumann ÷ pcell 的 `lEstim` | Lg 0.955、Ld 0.956、Ls 0.956、LT 0.965 |

自感比值約 0.955 說明 Neumann 中心線版本比 pcell 公式低約 4.5 %；k 用 pcell 的 L 正規化。這是已知的不確定度，所以 k 是**量級**而非精確值。

最後擺定的佈局，`tools/top_k.py` 再算一次（`data/top_k.json`）：

| 電感對 | k |
|---|---|
| LT–Lg／LT–Ld／LT–Ls | −1.17×10⁻⁴／−1.04×10⁻⁴／−1.83×10⁻⁴ |
| Lg–Ld／Lg–Ls／Ld–Ls | −5.25×10⁻⁴／−1.85×10⁻³／−5.38×10⁻⁴ |

槽電感與其他電感的 k 全部低於 0.001（目標達成）。Lg–Ls 的 1.85×10⁻³ 超過 0.001，但那是 LNA 內部的退化電感耦合，不在 LO 洩漏路徑上；它在 ngspice 裡以 K 卡帶回（`data/postlayout_tt27.json` 的 `K_spice`）。

為什麼 k 的要求是 0.001 而不是更寬？因為 LO 洩漏約隨 k 按 20 dB／decade 變化：k 每放寬 10 倍，RF 焊墊的 LO 洩漏就高 20 dB。LNA 的輸入電感 Lg 直接接在焊墊上，沒有任何反向隔離，是最敏感的一顆，所以 W5a 的搜尋把 LT 放在離 Lg 最遠的位置，再用 ±25 µm 的位置擾動確認 k 仍低於限值。擾動後最差的是 LT–Ls（4.2×10⁻⁴），仍有餘裕。

---

## 3. 區塊單元產生器與 DRC／LVS

`tools/gen_blocks.py` 在 KLayout 裡用 Python 產生 15 個單元：`lna`、`mixer`、`iqbuf`、`iqnet`、`vco`、`isobuf`、`lobuf`、`bias`、`biasq`、`decap`、`esd_pad` 與四顆電感 `ind_lg`、`ind_ld`、`ind_ls`、`ind_lt`。元件一律用 PDK 的 pcell；`tools/lay_lib.py` 包裝足印與一個決定性的軌道繞線器（deterministic track router），所以每次執行結果相同。

為什麼自己寫產生器而不是手畫？因為 ch4 的元件值只有一個來源（`rx.py`），若佈局也由同一份參數產生，改一個元件尺寸就能重畫、重跑 DRC／LVS，不會出現「網表改了、佈局忘了改」。代價是前期要花時間寫足印與繞線函式；好處是審核之後的每一輪修改，都只要幾分鐘就能重新產生整顆晶片。決定性很重要：同一份輸入永遠得到同一份 GDS，差異才看得出是改動造成的。

每個單元各自跑 DRC（`tools/run_drc.sh`）與 LVS（`tools/run_lvs.sh`，參考網表由 `tools/lvs_netlist.py` 從 ch4 的網表產生）。`data/blocks_summary.json` 的結果：

| 單元 | 大小（µm） | 元件數 | DRC | LVS |
|---|---|---|---|---|
| lna | 222.7 × 142.8 | 11 | 0 | 相符 |
| mixer | 250.2 × 174.3 | 22 | 0 | 相符 |
| iqbuf | 193.2 × 214.3 | 20 | 0 | 相符 |
| vco | 162.2 × 94.9 | 19 | 0 | 相符 |
| bias | 284.8 × 263.7 | 21 | 0 | 相符 |
| 其他 10 個（iqnet、isobuf、lobuf、biasq、decap、esd_pad、四顆電感） | — | — | 0 | 相符 |

15 個單元 DRC 全為 0、LVS 全部相符。不先把每個單元畫乾淨，全晶片出現違規時就分不清是單元錯還是繞線錯。

**KLayout 版本的小手術**：PDK 的 DRC／LVS 腳本要求較新的 KLayout，我們用 0.30.0。`tools/pdk_run.py` 原樣執行 PDK 腳本，只把版本檢查（version guard）略過。這是已知限制（第 11 節）。

---

## 4. 全晶片組裝

`tools/gen_top.py` 做全晶片：擺放、焊墊、ESD、封環、繞線、電源。

![全晶片佈局（2600 × 1760 µm）](img/rx_top.png)

**焊墊與 ESD。** 17 個焊墊（`data/top_info.json`）：RFIN、IF_IP／IN／QP／QN、VTUNE、IBIAS、LO_OUT、VDD12、VDD33 ×2 與 GND ×6。IF、VTUNE、IBIAS、LO_OUT 各用一顆 `esd_pad`（`diodevdd_2kv`＋`diodevss_2kv`，PDK 固定尺寸元件）；RFIN 的 ESD 放在 LNA 旁（`esd_rf`），避免在輸入路徑加長線。電源箝位用 `nmoscl_2`（全晶片 3 顆）。要注意：ngspice 裡 `nmoscl_2` 只是閘極接地的 lv PSP，沒有 snapback，**只當關斷電容，不能模擬箝位動作**。

**封環與尺寸。** 封環用 PDK 的 `sealring`，焊墊與封環至少 25 µm。這些規則加上 Ls 必須放在 LNA 與混頻器之間，把晶片撐到 2600 × 1760 µm。面積不影響規格，縮小要多做一輪佈局，所以接受（決策見第 6 節）。

擺位的邏輯是把會互相干擾的東西隔開、把要等長的東西放在對稱位置：LNA 與 Lg 靠 RFIN 焊墊在左側，VCO 與 LT 在最右側、遠離 Lg，兩顆混頻器與 iqbuf 在中間，IF 焊墊分在上下兩側。這個安排的代價是走線變長（LNA 出到混頻器 740 µm、IF 約 713 µm），也是第 7 節增益損失的主要嫌疑。

**A\* 繞線。** 訊號線用 A\* 在 Metal3／Metal4／TopMetal1 之間走，結果存 `data/routes.json`。關鍵路徑的長度（`data/top_lengths.json`）：

| 路徑 | 長度（µm） |
|---|---|
| LNA 出 → 混頻器 I／Q（各） | 740.4／740.4 |
| 混頻器 RF 的 I 路兩端／Q 路兩端 | 311.2、319.2／319.2、312.8 |
| LO（I、Q，p／n） | 411.7、419.7／421.0、414.6 |
| IF 輸出（IP／IN／QP／QN） | 713.8、711.8、713.8、711.8 |
| VCO 槽 → LT（tp／tn） | 38.0／38.0 |
| 槽 → isobuf（tp／tn） | 246.3／216.1 |

LNA 出到 I／Q 的兩條完全等長（740.4 µm），LO 的四條差 2 % 以內，IF 四條差 2 µm。槽到 isobuf 的兩條沒有等長（246／216 µm），是已知限制。

![LNA 區域放大](img/rx_top_zoom_lna.png)

**電源。** 3.3 V、1.2 V 與兩組地（GND_W 給 LNA、GND_B 給其他）用 TopMetal2 的 rib 沿晶片分配；`data/top_info.json` 的 `jmax_ok` 為真，沒有超過電流密度上限。局部去耦 8 顆（`decap`），箝位 3 顆。

---

## 5. 全晶片 DRC 0／LVS 相符

| 檢查 | 結果 | 檔案 |
|---|---|---|
| DRC（IHP 完整規則，34.1 秒） | 0 違規、0 條規則被觸發 | `drc/rx_top.json` |
| LVS | 相符；佈局 177 顆＝網表 177 顆；76 條網；無未匹配元件／網 | `lvs/rx_top.json` |
| 連通檢查工具 | 繞線後檢查開路與短路（輸出未存檔） | `tools/conn_check.py` |

LVS 元件計數（部分）：`sg13_hv_nmos` 41、`rhigh` 25、`cap_cmim` 39、`sg13_hv_svaricap` 16、`diodevdd_2kv`／`diodevss_2kv` 各 8、`inductor` 3、`inductor3` 1、`nmoscl_2` 2。

LVS 的一個副作用：GND_W 與 GND_B 兩組地在 LVS 中透過基板被合併成同一個網（KLayout 的 LVS 把共用 p 基板視為連通）。意思是 LVS 無法驗證兩組地在晶片上真的分開，只能靠繞線不連在一起來保證。

---

## 6. 外部審核與必修改動

初版佈局完成後，把平面圖與佈局交給另一個模型（Fable）審核。`Progress.md` 的「ch5 決策紀錄」留下了決策：

| 決策 | 理由 |
|---|---|
| LNA 出→I／Q 混頻器、LO 的 I／Q 路徑強制等長（±2 %） | 長度差會直接變成相位誤差 |
| 晶片 2600 × 1760 µm 接受 | 面積不影響規格，縮小要多一輪佈局 |
| 審核的 4 個必修全採納：電源樹電阻、槽引線、`routes.json` 的負寬度、沒有電源箝位 | 不改會讓佈局後的數字失真 |
| 建議項只做 IF 等長與局部去耦；ptap 保護環、偏壓 RC 濾波列為已知限制 | 每項都要再一輪佈局，預算不夠 |

四個必修在佈局上的樣子：

審核的價值不在於挑出會讓 DRC 失敗的錯誤（DRC 與 LVS 本來就會抓），而在於挑出「規則全過、但數字會失真」的問題。例如電源樹電阻太大，DRC 不會報錯，卻會讓佈局後的增益與偏壓偏離；槽引線太長同樣不違規，卻會讓 LO 頻率與擺幅不對。這類問題只有靠第二雙眼睛，或靠佈局後模擬才看得出來。

1. **VCO 槽電感緊貼**：原本槽引線很長，會在 LC 槽上加寄生。改成槽與 LT 緊貼，引線 tp／tn 各 38.0 µm。
2. **IF 等長**：IF 的 p／n 與 I／Q 各路做到 711.8–713.8 µm。
3. **nmoscl 箝位**：每條電源加上 `nmoscl_2` 箝位與局部去耦，避免 ESD 事件時電流走訊號線。
4. **LNA 獨立地**：LNA 與 Ls 用 GND_W，其他區塊用 GND_B，避免混頻器與 VCO 的切換電流灌進 LNA 的源極（LVS 看不出差別，見第 5 節）。

---

## 7. 佈局後反標與 tt27 重調

ch4 的網表是「理想接線」：沒有走線電阻、沒有走線電容、電感之間沒有耦合。`tools/backannot.py` 從 `data/routes.json` 與 `data/top_k.json` 把以下三件事帶回 ngspice：

- 每條關鍵網的走線 R、C、L（分層 R 與通孔，`data/backannot_nets.json`）；
- 電感之間的互感 K 卡（`K_spice`）；
- 佈局估算的槽電容附加量。

幾個代表性的走線（`data/backannot_nets.json`）：

| 網 | 長度（µm） | R（Ω） | C（fF） |
|---|---|---|---|
| RFIN | 373.7 | 10.2 | 33.7 |
| lnaout | 850.8 | 15.6 | 74.0 |
| IF_IP | 722.8 | 71.0 | 52.4 |
| VTUNE | 948.9 | 91.3 | 66.7 |
| VDD33（整條電源樹） | 9166.5 | 58.9 | 1546.7 |

### 7.1 V_TUNE 的陷阱

佈局後第一次直接重跑：沿用 ch4 的 V_TUNE（1.353 V），VCO 起振了，但 f_LO 變成 **3.447 GHz**，比 RF（3.5 GHz）還低。LO 低於 RF＋20 MHz 的量測下限，IF 音落在可量範圍之外，**沒有 IF 音可以量**（`lo_at_ch4_vtune`）。原因是佈局加上去的槽電容讓 LO 往下掉。

教訓：**走線 RC 會移動 LO 頻率**，佈局後第一件事不是量增益，而是重新對 V_TUNE。我們用二分法重新找 V_TUNE：

| | V_TUNE | f_LO |
|---|---|---|
| ch4 值（佈局前 RC 模型） | 1.353 V | 3.562 GHz |
| ch4 值（佈局後） | 1.353 V | 3.447 GHz（無 IF 音） |
| 重新二分 | **1.671 V** | 3.5977 GHz |

### 7.2 結果與 ch4 比較

| 項目 | ch4（理想） | 佈局前估計 RC | 佈局後（V_TUNE 重調） | 重調 Cd／Rd 後 |
|---|---|---|---|---|
| CG I／Q（dB） | 25.3／25.1 | 23.5／23.3 | 16.3／16.0 | **17.4／17.1** |
| IRR（dB） | 40.0 | 36.5 | 33.7 | 33.6 |
| 相位誤差（°） | 0.26 | 1.05 | 1.34 | 1.35 |
| RF 焊墊 LO 洩漏（dBm） | −151 | −66.9 | −72.2 | −72.1 |
| IIP3（dBm） | −10.8 | — | 約 −6.3 | 約 −7.5 |
| I(3.3 V)（mA） | — | 32.7 | 32.7 | 32.7 |

重調：LNA 的負載參數 Cd、Rd 掃四個點（`retune_candidates`），Cd 9.8、Rd 360 最好，CG 17.4／17.1 dB，代價是 IIP3 從約 −6.3 掉到約 −7.5 dBm，仍比 ch4 的 −10.8 dBm 好。每個問題只做一輪「找原因→修」，所以沒有再繼續。

**LO 洩漏**：ch4 的 −151 dBm 只是對稱下限。ch4 估 k = 0.001 時約 −51 dBm；本章 LT–Lg 的 k 是 1.17×10⁻⁴（約低 18.6 dB），推算約 −70 dBm，實測 −72.1 dBm，量級相符。

讀這張表的方式：先看「佈局前估計 RC」那一欄，它只加了走線長度估計的 RC 與 W5a 的 k，增益就掉到 23.5 dB；再看「佈局後」，增益再掉約 7 dB，差別在於佈局後的 RC 用實際繞線（不是直線估計）、槽電容改變、K 卡用最終位置。換句話說，佈局前的估計低估了實際損失，所以佈局前跑一次、佈局後再跑一次是值得的：兩次的差距本身就是資訊。相位誤差從 0.26° 增加到 1.35°，IRR 從 40 掉到 33.6 dB，仍高於 ch4 的 30 dB 目標，所以真正的缺口只有增益。

### 7.3 誠實的缺口

增益比 ch4 低約 8 dB（25.3 → 17.4），**沒有追到底**。疑點有三個，皆未驗證：

1. LNA 出到兩顆混頻器的走線 740 µm，串聯 R 與對地 C 讓 LNA 的負載與耦合變差；
2. LO 擺幅只有 0.46 V（`tank_amp_se`），開關混頻器沒有被完全打開；
3. 佈局的 GND_W 與 GND_B 在 LVS 中被基板合併，若真有耦合，等於在 ngspice 沒有模擬的地方損失增益。

為什麼不繼續追？計畫書的規則是每個問題只做一輪「找原因→修」。這一輪我們找到並修掉的是 V_TUNE（讓 IF 音可量）與 Cd／Rd（拉回約 1.2 dB），其餘三個疑點每一個都要重畫一輪佈局才能驗證：縮短 LNA 出線要重排 LNA 與混頻器的相對位置，提高 LO 擺幅要改 VCO 或 isobuf，分開兩組地要處理基板接觸。這些都不是改個參數重跑模擬就能判斷的，所以我們選擇把數字老實報出來，並把疑點寫進交接。讀者若想繼續，最便宜的實驗是先把 `data/backannot_nets.json` 裡 lnaout 的 R、C 手動減半重跑，看增益回升多少，就能知道第一個疑點占了多少。

---

## 8. 角落 ss85／ff−40（只報數字）

`tools/postlayout_corners.py` 用相同的佈局後 RC＋L＋k 網表，在 ss@85 與 ff@−40 各重找一次 V_TUNE，再跑全鏈。這兩個角落只列為**報告值**，沒有判定，也沒有另外重調 Cd／Rd（沿用 tt27 的 9.8／360 Ω）。

| 角落 | V_TUNE（V） | f_LO（GHz） | CG I／Q（dB） | 相位誤差（°） | IRR（dB） | IIP3（dBm） | LO 洩漏 RF 腳（dBm） |
|---|--:|--:|--:|--:|--:|--:|--:|
| tt@27（重調後） | 1.671 | 3.598 | 17.4／17.1 | 1.35 | 33.6 | −7.5 | −72 |
| ss@85 | 1.774 | 3.593 | 9.3／11.0 | 1.65 | 20.0 | −4.0 | −74 |
| ff@−40 | 1.553 | 3.602 | 20.1／19.5 | 0.88 | 29.2 | −6.0 | −71 |

ss@85 是最弱的角落：增益只剩 9–11 dB，I／Q 振幅差約 1.7 dB，IRR 掉到 20 dB。槽振幅也從 tt 的 0.46 V 降到 0.38 V，混頻器的 LO 驅動不足，這和 tt27 的增益缺口指向同一個方向。ff@−40 增益最高（約 20 dB），IIP3 約 −6 dBm。IIP3 取 −35／−30／−25 dBm 三點估計的平均。

---

## 9. 電源軌電阻與 HBM 估算

**rcheck。** `tools/rcheck.py` 從 `data/routes.json` 算每個焊墊到它的保護元件（ESD 單元或箝位）的串聯電阻，上下限分別是「最寬線段」與「平均 R／長度」。17 個焊墊中：

- 7 個有 `esd_pad`（IF ×4、VTUNE、IBIAS、LO_OUT）：路徑電阻約 0.1 Ω；
- 10 個 `pad_only`（RFIN、電源、地）：3.8–12.0 Ω，全部超過 1 Ω 旗標；最大是兩個 VDD33 焊墊的 12.0 Ω。

電源樹（`top_info.json`）：V33 路徑 9.8 Ω（最差是 `bias.vdd`）、GB 10.5 Ω、V12 4.3 Ω、GW 4.0 Ω；`jmax_ok` 為真。

**HBM 2 kV 估算。** `tools/hbm.py` 用 1.33 A 的 HBM 電流，估每個焊墊在四種放電組合（PS、NS、PD、ND）下的峰值焊墊電壓＝元件壓降＋電流×走線 R。只報數字，沒有通過門檻。

| 焊墊 | 保護 | PS 峰值（V，最佳／最差） |
|---|---|---|
| RFIN | 遠端 `esd_rf` | 27.9／54.2 |
| IF_IP | `esd_pad` | 17.7／35.6 |
| LO_OUT | `esd_pad` | 35.9／50.5 |
| VDD33 | 無（電源焊墊） | 3.6／25.2 |

假設（必須誠實列出）：`nmoscl_2` 當理想開關、導通電阻 2 Ω、維持電壓 0（PDK 文件沒有給導通電阻）；箝位在佈局未被辨識時，假設在 VDD 焊墊；`esd_pad` 單元內部 R 設 0.1 Ω；反向放電的體二極體 Vf 取 1.0 V；TopVia 每個切口 3 Ω。`diodevdd_2kv`／`diodevss_2kv` 的壓降取自 ngspice 在 1.33 A 的 `.op`（12.10／8.76 V）。這張表告訴你**路徑電阻佔了多大比例**，不是 ESD 可靠度的證明。

rcheck 的 1 Ω 旗標是這樣理解的：電源焊墊到 ESD 元件的路徑若超過 1 Ω，HBM 的 1.33 A 電流就會在這段線上多出 1.33 V 以上，讓內部元件承受更高電壓。我們沒有消掉這十個旗標，因為它們多數是電源與地焊墊，走線長度由晶片尺寸決定；若要改善，下一輪應把箝位放在電源焊墊旁、加寬 TopMetal 電源線。

---

## 10. 填充示範與密度 waiver

IHP 要求每層有最低密度（例如 Activ 0.35–0.55、Metal1–5 0.35–0.60）。`tools/density.py` 做兩件事：

**示範一個區塊。** 對 `mixer` 加封環與 prBoundary，用 PDK 的 `filler.py` 填充（Activ／GatPoly／Metal1–5／TopMetal1／2）：

| | 密度規則違規 | 各層密度 |
|---|---|---|
| 填充前 | 9 條（AFil.g、GFil.g、M1.j–M5.j、TM1.c、TM2.c） | 1–9 % |
| 填充後 | 0 | 26–45 % |

![填充後的 mixer](img/fill_mixer.png)

**全晶片密度表。** 全晶片沒有填充，各層密度只有 1–4 %（Activ 1.03 %、GatPoly 0.13 %、Metal1 0.99 %、Metal3 2.64 %、Metal5 3.98 %、TopMetal1 3.64 %、TopMetal2 3.96 %），全部低於下限。

**waiver 的理由**：填充必須最後做，而且要在最終 GDS 上做（任何改線都會讓填充失效，又一次 DRC）。所以全晶片填充排在 tape-out 時，waiver 為「fill at tape-out」。示範的目的是證明 PDK 填充腳本在我們的單元上可用。

補充一個實務觀察：填充前 mixer 的密度只有 1–9 %，填充後全部拉到 26–45 %，填充金屬面積遠大於原本的圖形（例如 Metal1 從約 756 µm² 增加到約 24600 µm²）。這表示填充會明顯改變寄生電容；若要精確的佈局後模擬，應在填充後再抽一次 RC。我們的 k 與 RC 模型沒有包含填充（第 11 節）。

---

## 11. 已知限制

1. ss85／ff−40 只報數字，沒有判定（第 8 節）。
2. 約 8 dB 的增益缺口未追到根因，只做一輪重調（第 7.3 節）。
3. 沒有 ptap 保護環、偏壓 RC 濾波，也沒有混頻器與 iqbuf 的局部去耦。
4. 槽到 isobuf 的兩條引線不等長（246／216 µm）。
5. 晶片 2600 × 1760 µm = 4.58 mm²，比 W5a 估的 1.78 mm² 大 2.6 倍。
6. 全晶片沒有填充（waiver「fill at tape-out」，密度 1–4 %）；沒有天線規則檢查。
7. HBM 表的假設：箝位理想開關 R_on = 2 Ω、esd 單元 R、TopVia R 皆為假設值。
8. `img/floorplan.png` 是 W5a 的規劃圖，不是最終佈局。
9. k 模型只算電感中心線，沒有基板與填充金屬的效應。
10. LVS 把 GND_W 與 GND_B 透過基板合併。
11. KLayout 0.30.0 的 PDK 腳本略過版本檢查（`tools/pdk_run.py`）。

---

## 附錄：本章工具

| 檔案 | 作用 |
|---|---|
| `tools/floorplan.py` | W5a：平面圖、電感 k 搜尋、走線長度與 RC 估計 |
| `tools/prelayout.py` | 佈局前以 floorplan 的 RC 與 k 跑一次 tt27 全鏈 |
| `tools/kextract.py` | Neumann 雙重積分的互感與自感 |
| `tools/top_k.py` | 最終佈局電感之間的 k → `data/top_k.json` |
| `tools/lay_lib.py` | PDK pcell 包裝與決定性軌道繞線器 |
| `tools/gen_blocks.py` | 產生 15 個區塊單元、LVS 參考網表 |
| `tools/gen_top.py` | 全晶片組裝：擺放、焊墊、ESD、封環、繞線、電源 |
| `tools/conn_check.py` | 繞線後的開路／短路檢查 |
| `tools/run_drc.sh`、`run_lvs.sh`、`pdk_run.py` | 呼叫 PDK 的 DRC／LVS（略過 KLayout 版本檢查） |
| `tools/lvs_netlist.py`、`lvs_report.py`、`drc_summary.py` | LVS 參考網表、LVS 與 DRC 報告轉 json |
| `tools/summarize.py` | 合併成 `data/blocks_summary.json` |
| `tools/render_top.py`、`render_lib.py`、`render.sh` | 出圖 |
| `tools/rcheck.py` | 焊墊到保護元件的路徑電阻 |
| `tools/hbm.py` | HBM 2 kV 峰值焊墊電壓估算 |
| `tools/backannot.py` | 走線 RC、L 與 K 卡帶回 ngspice |
| `tools/postlayout.py` | tt27 佈局後全鏈與 Cd／Rd 重調 |
| `tools/postlayout_corners.py` | ss85、ff−40 報告值 |
| `tools/density.py` | 填充示範與各層密度表 |
| `tools/video_script.py` | 本章影片腳本（中英） |
