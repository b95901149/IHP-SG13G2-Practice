# IHP SG13G2 PDK 元件導覽、電晶體移植與 Xschem 繪圖（WSL 版）

> 本章是 [GF180PDK 實作練習](https://b95901149.github.io/GF180PDK-Practice/) 第一章的 IHP 版。架構相同：先認識 PDK，再一行指令查電晶體參數，最後用 Xschem 畫電路圖、跑 ngspice。
> 多了一節「電晶體移植」：把 GF180 版 RX-5G LNA 的輸入電晶體搬到 IHP 製程，重新調尺寸與偏壓。
>
> 對象：修過「微波系統導論」、量測與 EDA 經驗不多的同學。
> 本章所有數字都出自 `data/ch1_results.json`，用 `bash tools/run_all.sh` 可以一行重產。
> 環境：IHP-Open-PDK commit `e73adb40`（v0.3.0-1152）、ngspice 45.2、OpenVAF 23.5.0、Xschem 3.4.4，模擬溫度 27 °C、製程角 typical（`mos_tt`）。

| 你會學到 | 對應小節 |
|---|---|
| 裝好 IHP PDK，讓 ngspice 認得 PSP103 電晶體模型（OSDI） | 1 |
| PDK 裡有哪些元件、名字怎麼讀 | 2、3 |
| 一行指令查 Id、gm、Cgg、fT，並畫出掃描圖 | 4 |
| 同一顆 LNA 電晶體，在 GF180 和 IHP 上差在哪裡 | 5 |
| 用 Xschem 畫測試電路並交叉驗證 | 6 |
| 同一個模型搬到 ADS，兩個模擬器差多少 | 7 |

---

## 1. 準備環境

### 1.1 需要的軟體

| 軟體 | 版本 | 用途 |
|---|---|---|
| WSL Ubuntu | 24.04 以上 | 所有開源工具都跑在 Linux |
| ngspice | ≥ 42（本章用 45.2） | 電路模擬；要支援 **OSDI**（載入編譯好的 Verilog-A 模型） |
| OpenVAF | 23.5.0 | 把 PDK 的 Verilog-A 模型編譯成 `.osdi` |
| Xschem | 3.4.4 以上 | 畫電路圖 |
| Python 3 | 含 numpy、matplotlib | 本章的小工具 |
| IHP-Open-PDK | commit `e73adb40` | 製程資料：模型、符號、規則 |

安裝細節見 [docs/INSTALL.md](../../docs/INSTALL.md)。

### 1.2 為什麼 IHP 多一步「編譯模型」

GF180 的電晶體用 BSIM4 模型，ngspice 內建，裝好 PDK 就能跑。IHP SG13G2 的 MOSFET 用的是 **PSP 103** 模型。它以 Verilog-A 原始碼發佈，要先用 OpenVAF 編譯成 `.osdi` 檔，ngspice 啟動時再載入。git 版的 PDK **不附編譯好的檔案**，所以要自己做一次：

```bash
git clone https://github.com/IHP-GmbH/IHP-Open-PDK /root/IHP-Open-PDK     # 或用 ciel 安裝
# 下載 OpenVAF 23.5.0，把 openvaf 放到 /usr/local/bin
cd /root/IHP-Open-PDK/ihp-sg13g2/libs.tech/verilog-a
bash openvaf-compile-va.sh                  # 產生 ../ngspice/osdi/ 底下 6 個 .osdi
export PDK_ROOT=/root/IHP-Open-PDK PDK=ihp-sg13g2
cp $PDK_ROOT/$PDK/libs.tech/ngspice/.spiceinit ~/.spiceinit
```

`.spiceinit` 是 ngspice 每次啟動都會讀的設定檔，PDK 附的這份會載入 6 個模組：

| 模組 | 用在哪裡 |
|---|---|
| `psp103`、`psp103_nqs` | MOSFET（lv／hv，nmos／pmos） |
| `r3_cmc` | 三端電阻 |
| `mosvar` | MOS 可變電容 |
| `cap_cmomi`、`cap_cmomf` | 金屬指叉式電容 |

![環境檢查](img/t01_env_check.png)

### 1.3 確認模型載入成功

`tools/crosscheck.py` 會開 ngspice、列出載入的裝置，並抓 `unknown device` 之類的錯誤訊息。本章的結果：6 個模組全部載入，錯誤訊息 0 行。

![OSDI 檢查](img/t05_osdi_check.png)

> 如果看到 `unknown device`，九成是 ngspice 沒讀到 `.spiceinit`：它只會讀**目前資料夾**和**家目錄**裡的那份。

---

## 2. PDK 裡有什麼

### 2.1 SG13G2 是什麼製程

IHP SG13G2 是 130 nm 的 **SiGe BiCMOS** 製程：除了一般 CMOS，還有高速的 SiGe 異質接面電晶體（HBT），主要用在毫米波與高速通訊。它和 GF180 的差別：

| 項目 | GF180MCU D | IHP SG13G2 |
|---|---|---|
| 節點 | 180 nm CMOS | 130 nm SiGe BiCMOS |
| 核心 NMOS | `nfet_03v3`（3.3 V，Lmin 0.28 µm） | `sg13_lv_nmos`（1.2 V，最大 1.5 V，Lmin 0.13 µm） |
| 高壓 NMOS | `nfet_06v0` 等 | `sg13_hv_nmos`（3.3 V，Lmin 0.45 µm） |
| MOS 模型 | BSIM4（ngspice 內建） | PSP 103（OSDI，需編譯） |
| 特色元件 | MIM 電容、poly 電阻 | SiGe HBT `npn13G2`、MIM `cap_cmim`、`rsil`／`rppd`／`rhigh` 電阻 |
| 製程角寫法 | `.lib sm141064.ngspice typical` | `.lib cornerMOSlv.lib mos_tt` |

### 2.2 元件名稱怎麼讀

`sg13_lv_nmos`：**sg13**（製程）＋ **lv**（low voltage，1.2 V 核心元件；hv 是 3.3 V I/O 元件）＋ **nmos**。

**尺寸參數最容易搞錯**：

| 參數 | GF180 `nfet_03v3` | IHP `sg13_lv_nmos` |
|---|---|---|
| 寬度 | `w`（總寬） | `w`（**總寬**） |
| finger 數 | `nf` | **`ng`**（寫成 `nf` 會被忽略） |
| 並聯倍數 | `m` | `m` |

所以 GF180 的 `w=100u l=0.28u nf=10 m=2`，在 IHP 要寫成 `w=100u l=… ng=10 m=2`。

### 2.3 47 個符號分成幾類

`python3 tools/pdk_catalog.py` 會掃描 PDK 的 Xschem 符號庫 `sg13g2_pr`，產生 [pdk_catalog.md](pdk_catalog.md)：

| 大類 | 數量 | 例子 |
|---|--:|---|
| MOS | 8 | `sg13_lv_nmos`、`sg13_hv_pmos`、RF 版 `sg13_lv_rf_nmos` |
| HBT | 6 | `npn13G2`、`npn13G2l`、`npn13G2v` |
| 被動 | 14 | `cap_cmim`、`rsil`、`rhigh`、`inductor` |
| ESD | 6 | `diodevdd_2kv`、`diodevss_4kv` |
| 二極體 | 4 | `dantenna`、`isolbox` |
| MOS 電容 | 3 | `moscap_n`、`sg13_svaricap` |
| BJT | 1 | `pnpMPA` |
| Pad | 1 | `bondpad` |
| 輔助 | 4 | 給 Xschem 標註用，不是元件 |

注意 `inductor` 只有電磁模擬（EM）模型，沒有 ngspice 模型。之後的 LNA 章節要自己建電感的等效電路，這點和 GF180 版一樣。

---

## 3. 快速找到你要的元件

### 3.1 用 `pdk_catalog.py` 搜尋

```bash
python3 tools/pdk_catalog.py find nmos 1.2v     # 關鍵字搜尋
python3 tools/pdk_catalog.py show sg13_lv_nmos  # 看接腳、參數、模型
```

![找元件](img/t02_catalog_find.png)

### 3.2 PDK 內建的測試電路

PDK 在 `libs.tech/xschem/sg13g2_tests/` 附了一整組測試電路，每種元件都有。學一個元件最快的方法，是先打開它的測試電路看別人怎麼接。

![PDK 測試電路總表](img/x01_pdk_tests_index.png)

![lv nmos 的 DC 測試電路](img/x02_pdk_test_lv_nmos.png)

本章把 `dc_lv_nmos.sch` 和 `dc_hv_nmos.sch` **原封不動**拿來跑，當作後面工具的對照組（第 6.3 節）。

---

## 4. 快速查電晶體參數

### 4.1 單一工作點

```bash
python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vgs 0.6 --vds 0.6
```

![mos_quick 工作點](img/t03_mos_quick_op.png)

| 參數 | 值 | 怎麼求 |
|---|---|---|
| Id | 257.3 µA | op |
| Vth（定電流法） | 374 mV | Id 達到 100 nA × W/L 時的 VGS |
| Vth（PSP 模型輸出） | 434 mV | op 變數 `vth` |
| Vdsat | 194 mV | op 變數 `vdss` |
| gm | 2.486 mS | AC 小訊號，與 op 值相同（誤差 0.000%） |
| gm/Id | 9.66 V⁻¹ | |
| Cgg | 14.16 fF | AC |
| fT | 31.3 GHz | AC，|h21| = 1 的頻率 |

**兩種 Vth 為什麼不一樣？** Vth 本來就沒有唯一定義。模型輸出的是模型內部的參數；定電流法是量測常用的定義（看 Id 達到某個電流時的 VGS）。兩種都列出來，是要提醒你：**比較 Vth 時一定要說是用哪一種定義**。

**PSP 的 op 變數名稱和 BSIM4 不同。** OSDI 元件在 ngspice 裡的名字長這樣：`@n.xm1.nsg13_lv_nmos[gm]`。開頭是 `n.`，不是 GF180 的 `@m.xm1.m0[gm]`；就連 PMOS 也是 `n.` 開頭。Cgg 要用 `cgg + cgsol + cgdol`，因為 PSP 把閘極重疊電容分開列，只看 `cgg` 會少算。`mos_quick.py` 已經處理好這些。

### 4.2 掃描偏壓：Id、gm/Id、fT 一次看

```bash
python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vds 0.6 --sweep --png img/mos_sweep_sg13_lv_nmos.png
```

![掃描指令](img/t04_mos_quick_sweep.png)

![sg13_lv_nmos 掃描](img/mos_sweep_sg13_lv_nmos.png)

這顆 10 µm／0.13 µm 的電晶體在 VDS = 0.6 V 時：

- gm/Id 最高約 27.9 V⁻¹（弱反轉區）。
- fT 最高約 **77 GHz**，出現在 VGS = 1.13 V、Id = 3.48 mA。第 5 節的曲線裡，GF180 `nfet_03v3` 的 fT 最高約 21 GHz。

### 4.3 試試看

1. 把 `--w` 加倍成 20u（`--ng 4`），Id、gm、Cgg 是不是剛好加倍？gm/Id 和 fT 呢？
2. 把 `--l` 改成 0.26u，fT 降多少？
3. 換成 `sg13_hv_nmos`（預設 L = 0.45 µm），在 VGS = 1.0 V 下比較 fT。

---

## 5. 電晶體移植：把 GF180 的 LNA 電晶體搬到 IHP

GF180 版 RX-5G LNA 的輸入電晶體 M1 是 `nfet_03v3 w=100u l=0.28u nf=10 m=2`，偏壓 VGS = 0.90 V，疊接（cascode）結構，VDD = 1.8 V。我們想知道：**同一個電路架構，搬到 IHP 時電晶體該怎麼選、怎麼調？**

> 這不是在比哪家製程比較好：兩者節點不同（180 vs 130 nm），本來就不該直接比。目的是讓同一個電路架構在新製程上跑起來，並看清楚哪些參數會變。

### 5.1 四個比較案例

| 案例 | 元件 | 做法 | VDS／VDD |
|---|---|---|---|
| 0 | GF180 `nfet_03v3` | 基準。用同一支腳本、同一種萃取方法**現場重算**，不抄舊數字 | 0.85 V／1.8 V（M1 在疊接下的實際 VDS） |
| 1 | IHP `sg13_hv_nmos` | 同 W（100 µm × ng 10 × m 2），L 取 hv 最小值 0.45 µm；調 VGS 讓 Id 與案例 0 相同 | 0.85 V／1.8 V |
| 2a | IHP `sg13_lv_nmos` | L = 0.13 µm；求 W 與 VGS，讓 gm **和** Id 都與案例 0 相同 | 0.55 V／1.2 V |
| 2b | IHP `sg13_lv_nmos` | 同 gm，但把 gm/Id 提高到 13 V⁻¹（較省電的偏壓），求 W、VGS | 0.55 V／1.2 V |

lv 元件每根 finger 寬控制在 5 µm 以內（RF 常用，閘極電阻較小），所以 `ng` 由總寬推算，不硬套 10。

```bash
python3 tools/transplant.py
```

![transplant 輸出](img/t06_transplant.png)

### 5.2 對照表

（Id、gm 等都已含 m = 2；資料：[data/transplant_table.md](data/transplant_table.md)）

| 項目 | 0 GF180 | 1 IHP hv | 2a IHP lv（同 gm、同 Id） | 2b IHP lv（gm/Id≈13） |
|---|---|---|---|---|
| W 每顆 × ng × m | 100 × 10 × 2 | 100 × 10 × 2 | 21.7 × 5 × 2 | 87.8 × 18 × 2 |
| L (µm) | 0.28 | 0.45 | 0.13 | 0.13 |
| VGS (V) | 0.900 | 0.993 | 0.775 | 0.518 |
| Id (mA) | 3.961 | 3.961 | 3.961 | **1.743** |
| Vth 定電流法／模型 (V) | 0.564／0.640 | 0.599／0.623 | 0.379／0.438 | 0.377／0.435 |
| Vdsat (V) | 0.244 | 0.300 | 0.289 | 0.156 |
| gm (mS) | 22.67 | 20.96 | 22.67 | 22.66 |
| gm/Id (V⁻¹) | 5.72 | 5.29 | 5.72 | 13.0 |
| gm/gds（本質增益） | 24.9 | 34.6 | 15.8 | 16.4 |
| Cgg (fF) | 262 | 354 | **61** | 204 |
| fT (GHz) | 15.1 | 10.9 | **66.1** | 19.7 |
| Id/W (µA/µm) | 19.8 | 19.8 | 91.1 | 9.9 |
| VDD − 2·Vdsat (V) | 1.313 | 1.201 | 0.621 | 0.887 |

註：案例 0 的 Id 是 3.96 mA，不是 GF180 LNA 檔裡的 3.56 mA，因為這裡把 VDS 固定在 0.85 V 重算。最後一列的 headroom 假設疊接的 M2 和 M1 同尺寸（Vdsat2 ≈ Vdsat1），剩下的電壓才是輸出擺幅可用的空間。

![gm/Id 對 Id/W](img/transplant_gmid.png)

![fT 對 Id/W](img/transplant_ft.png)

> 圖中曲線用 gm/(2π·Cgg)，標記點用 AC 模擬的 |h21| = 1。Cgg 含閘極對基板的電容，而 |h21| 主要只看 Cgs + Cgd，所以標記點通常落在曲線上方一點。兩種 fT 定義不同，比較時要用同一種。

### 5.3 怎麼讀這張表

1. **hv 元件（案例 1）不是 RF 的選擇。** 寬度相同但 L 從 0.28 變成 0.45 µm，Cgg 變大（354 fF），fT 只有 10.9 GHz，比 GF180 還低。它是給 3.3 V I/O 用的。
2. **lv 元件可以用小很多的電晶體做出一樣的 gm（案例 2a）。** 總寬從 200 µm 降到 43.5 µm，Cgg 只有 61 fF，fT 到 66 GHz。代價是本質增益只剩 15.8（短通道，gds 較大），而且 headroom 只剩 0.62 V。
3. **gm/Id 是調電流和面積的旋鈕（案例 2b）。** 同樣 22.7 mS，偏在 gm/Id = 13 V⁻¹ 只要 1.74 mA，**省 56% 電流**。代價是電晶體變大（Cgg 204 fF），fT 降到 19.7 GHz，但仍高於 GF180 基準。對 3.5 GHz 左右的 LNA，這通常是較好的起點。
4. **輸入匹配要重算。** LNA 的輸入阻抗主要由 Cgs 決定。GF180 的 Cgg 約 262 fF，IHP 的 2a／2b 分別是 61 fF 與 204 fF，所以閘極電感和源極退化電感都要重新設計，這留到之後的 LNA 章節。
5. **電壓上限。** lv 元件標稱 1.2 V、最大 1.5 V。電感負載的汲極會擺到 VDD 以上，疊接上面那顆電晶體的 VDS 要小心，這是之後 LNA 章節的主要風險。另外 PDK 有 RF 版元件 `sg13_lv_rf_nmos`（以及子電路的 `rfmode=1` 選項），會把閘極電阻等寄生算進模型，做 RF 電路時再換用。

---

## 6. 用 Xschem 畫電路圖

### 6.1 啟動

```bash
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/01-pdk-xschem/xschem"
export PDK_ROOT=/root/IHP-Open-PDK PDK=ihp-sg13g2
xschem tb_nmos_char.sch
```

本資料夾的 `xschemrc` 會先載入 PDK 的 xschemrc，讓 `sg13g2_pr` 符號庫出現在插入元件（Insert）的對話框裡。Xschem 3.4.4 會警告少一個 cheatsheet 符號（PDK 是照 3.4.8 版寫的），可以忽略。

### 6.2 測試電路

![完成的測試電路](img/x03_tb_complete.png)

接法和 GF180 版第一章的 nfet 測試電路相同：

| 元件 | 設定 |
|---|---|
| M1 | `sg13_lv_nmos`，`w=10u l=0.13u ng=2 m=1` |
| VG | 閘極電壓，0.6 V |
| VD | 汲極電壓，0.6 V |
| MODELS 方塊 | `.lib $::SG13G2_MODELS/cornerMOSlv.lib mos_tt` |
| NGSPICE 方塊 | `op` 印出 Id、Vth、Vdsat、gm、gds；再用 `dc VD 0 1.2 0.01 VG 0.3 0.9 0.1` 掃 Id–VDS 曲線族 |

畫圖的快捷鍵和步驟與 GF180 版相同，可以參考 [GF180 版第一章 5.2–5.3 節](https://b95901149.github.io/GF180PDK-Practice/#ch01)。

### 6.3 網表、模擬與交叉驗證

按 **Netlist** 產生網表，再按 **Simulate** 執行。網表裡的 M1 長這樣：

![網表](img/t07_netlist.png)

![Id–VDS 曲線](img/x04_waves.png)

> 注意：波形視窗裡的節點名稱要打 `i(id)`，不是 `id`。ngspice 存進 raw 檔時會把這個向量改名。

**用不同的方法算同一個數字**，是模擬和量測最好的習慣：

| 比對 | A | B | 差異 |
|---|---|---|---|
| 本章測試電路 vs `mos_quick.py` | 257.328 µA | 257.328 µA | 0.0000% |
| PDK `dc_lv_nmos.sch`（原封不動） vs `mos_quick.py` | 259.054 µA | 259.054 µA | 0.0001% |
| PDK `dc_hv_nmos.sch`（原封不動） vs `mos_quick.py` | — | — | 0.0002% |
| AC 求得的 gm vs 模型 op 的 gm | 四個移植案例 | | 0.000% |
| AC 求得的 Cgg vs 模型 op 的 Cgg | 案例 0、2a、2b | 案例 1 | 0.000%／0.75% |

---

## 7. 用 ADS 交叉驗證：同一個模型，兩個模擬器

前面的數字全部來自 ngspice。它們可不可信？最直接的方法是把**同一套 IHP 模型**搬進商用模擬器 Keysight ADS 2025，用一樣的偏壓再算一次，看兩邊差多少。這和 GF180 版第 0 章（ngspice × ADS）的精神相同。

### 7.1 為什麼要分兩條路線

IHP 的模型原始碼是 PSP **103.8.2**（Verilog-A），ADS 內建的 `psp103` 文件上寫的是 103.11。如果直接比，看到差異時分不清是「模擬器不同」還是「模型版本不同」。所以兩條路線都做：

| 路線 | ADS 用的模型 | 能看出什麼 |
|---|---|---|
| A | ADS 自己編譯 PDK 的 `psp103.va`（和 ngspice 的 OSDI 是**同一份原始碼**） | 只剩模擬器本身的差異 |
| B | ADS 內建的 `psp103`，把 PDK 的模型卡參數搬過去 | 商用 PDK 的常見做法；模擬器 + 模型版本的差異 |

**兩條路線為什麼本來就該一樣？** IHP 並沒有自己發明一個電晶體模型。SG13G2 的 MOS 用的是業界標準模型 **PSP 103**（CMC 標準模型，原始碼由 NXP／CEA-Leti 維護）。IHP 做的是三件事：

1. 量測自家晶圓，萃取出一張參數卡（模型卡）；
2. 用子電路把卡片和 w、l、ng 的幾何公式包起來（這就是 `sg13_lv_nmos`）；
3. 在原始碼上做幾個小修改（PDK 裡 `psp103/Changelog` 有列：源汲極面積 AD/AS/PD/PS 的算法、DTA／TRISE 可當實例參數、閃爍雜訊的命名，以及**新增的安全工作區檢查**）。

所以 ngspice 的 OSDI、ADS 編譯的 Verilog-A（路線 A）、ADS 內建的 psp103（路線 B，程式碼來自 NXP 的 SiMKit），其實都是**同一組 PSP 方程式**的不同實作。只要餵進同一張卡、同樣的環境，算出來就應該一樣——這一節的工作，就是用數字證明這件事。差別只在：路線 A 用的是 IHP 修改過的那份程式碼，卡片上的每個參數都認得；路線 B 用的是標準版本，IHP 自己加的東西它沒有。實測下來，只少了安全工作區的 7 個參數（見 7.4）。

搬模型時最容易出錯的地方（完整做法見 [docs/MODEL_EXTRACTION_ngspice_to_ADS.md](../../docs/MODEL_EXTRACTION_ngspice_to_ADS.md)）：

1. **模型卡不是一串固定數字。** IHP 把模型卡放在子電路裡面，部分參數是 w、l、ng 的運算式（例如 `cfrw='2e-16/ng'`），源汲極面積還要看 ng 是奇數或偶數。這些都要翻成 ADS 的語法，不能先算成數字。
2. **兩邊的環境要一樣**：溫度 27 °C、Tnom 27 °C、gmin 1e-12。
3. **比較要用同一種定義**：PSP 的 `cgg` 不含重疊電容、`ids` 不含接面電流；fT 用和 `mos_quick.py` 一樣的頻點與內插方法。

```powershell
cd chapters\01-pdk-xschem\ads
.\run_ads_compare.ps1        # 約 4–5 分鐘；產生 data\ads_compare.json 與 img\ads_vs_ngspice_*.png
```

### 7.2 結果

（相對誤差 = |ADS − ngspice| ÷ ngspice；左右兩個數字分別是路線 A／B）

| 案例 | Id (mA) | gm (mS) | fT (GHz) | Id 誤差 | gm 誤差 | fT 誤差 |
|---|---|---|---|---|---|---|
| 第 4 節的例子：lv w=10u l=0.13u ng=2，VGS=VDS=0.6 V | 0.257328 | 2.485762 | 31.2773 | 1.5e-15／1.3e-15 | 2.4e-15／2.6e-15 | 2.3e-9／2.3e-9 |
| 同上，m=2 | 0.514656 | 4.971523 | 31.2773 | 1.5e-15／1.3e-15 | 2.6e-15／2.8e-15 | 1.1e-9／1.1e-9 |
| 移植案例 1（hv） | 3.960816 | 20.96270 | 10.9237 | 4.4e-16／4.4e-16 | 0／5e-16 | 7.5e-10／7.5e-10 |
| 移植案例 2a（lv，ng=5） | 3.960905 | 22.66559 | 66.0259 | 1.1e-15／4.4e-16 | 1.5e-16／6.1e-16 | 9e-11／9e-11 |
| 移植案例 2b（lv，ng=18） | 1.743490 | 22.66486 | 19.7160 | 2.4e-15／2.5e-15 | 2.4e-15／2.3e-15 | 3.7e-10／3.7e-10 |

其他項目：Id–VGS、Id–VDS 掃描的最大誤差 1.1e-10（Id）；0.1–100 GHz 的 S 參數最大差 1.3e-8 dB、9.2e-6°；兩邊 129 個 PSP 內部參數全部一致到 1e-15。允收標準（路線 A：Id、gm < 0.01 %，S ≤ 0.05 dB／0.5°，fT < 0.5 %）全部通過，路線 B 也一樣。另外用一個不在測試清單裡的點（VGS = 0.61 V）手動再算一次：ADS 282.98507 µA，ngspice 282.9851 µA。

![ADS 與 ngspice 的 Id–VGS](ads/img/ads_vs_ngspice_idvg.png)

![ADS 與 ngspice 的誤差](ads/img/ads_vs_ngspice_err.png)

> 小數點後第 15 位才不同，代表兩個模擬器解的是**同一組方程式**，差異只是浮點數的捨入。這說明 ngspice + OSDI 的結果和商用工具一樣可信——前提是模型和環境真的一樣。

### 7.3 過程中踩到的坑（都寫進了抽取指南）

| 坑 | 後果 | 正解 |
|---|---|---|
| ADS 內建 psp103 寫 `version=103.11` | 會切到舊版程式碼，Id 差 **12.9 %** | 不要寫 version（或寫 103.82），結果才和 103.8.2 一致 |
| pmos 用 `type=-1` | ADS 默默忽略，pmos 變成 nmos | ADS 要用 `Gender=-1` |
| 偏壓用 1 H 電感當 bias tee | 100 MHz 時 Cgg 多出 1.8e-4 的誤差（電感分流） | 量測假象，不是模型差；電感加大就消失 |
| ngspice DC 掃描沒有 `save` op 變數 | 掃描時 gm 等全是 0，看起來差 100 % | 先 `save @n.xm1...[gm]` 再掃描 |
| 路線 B 有 7 個參數被忽略（`swsoa` 與六個 `v*_max`） | 只影響安全工作區警告，不影響 I–V | 見 7.4；記錄在參數差異表 |

### 7.4 安全工作區（SOA）參數：路線 B 唯一少掉的東西

安全工作區檢查是 IHP 加在 PSP 103 上的功能（Changelog：「Introduce SOAcheck extension」）。打開後，模擬時只要某兩端的電壓超過上限，就印出一行警告，提醒你元件可能被過壓。它**只會警告，不改變任何電流或電容**。

| 參數 | 意思 | lv（1.2 V 元件） | hv（3.3 V 元件） |
|---|---|---|---|
| `swsoa` | 開關（0 = 關，1 = 開） | 0 | 0 |
| `vgs_max` | Vgs 絕對值的上限 | 1.6 V | 3.0 V |
| `vgd_max` | Vgd 絕對值的上限 | 1.6 V | 3.0 V |
| `vgb_max` | Vgb 絕對值的上限 | 1.6 V | 3.0 V |
| `vds_max` | Vds 絕對值的上限 | 1.6 V | 3.0 V |
| `vdb_max` | Vdb 絕對值的上限 | 1.6 V | 1.6 V |
| `vsb_max` | Vsb 絕對值的上限 | 1.6 V | 1.6 V |

（數值取自 PDK 模型卡，nmos 與 pmos 相同。lv 的警告門檻 1.6 V 比第 2 節表上的最大額定 1.5 V 略高——它是「已經過頭了」的警報線，設計時仍以 1.5 V 為準。）注意 `swsoa` 預設是 **0**：PDK 在 `sg13g2_moslv_mod.lib`／`sg13g2_moshv_mod.lib` 第一行寫了 `.param SWSOA = 0`，所以**就算在 ngspice 裡，這個檢查預設也是關的**。

實測：lv nmos（w=10u l=0.13u ng=2），VGS = 0.6 V、VDS = 1.8 V（超過 1.6 V）。

| 模擬器／路線 | swsoa = 0 | swsoa = 1 | 汲極端電流 |
|---|---|---|---|
| ngspice（OSDI） | 沒有訊息 | `Vds=1.8 has exceeded Vds_max=1.6`、`Vdb=1.8 has exceeded Vdb_max=1.6` | 380.6264 µA |
| ADS 路線 A | 沒有訊息 | 同上兩行 | 380.6264 µA |
| ADS 路線 B | 7 行「not a valid parameter … Ignoring it」 | 同左，**不會**警告 | 380.6264 µA |

三邊的電流到第 10 位都一樣，開不開檢查也一樣。（這裡比的是汲極**端點**電流 `i(vd)`；PSP 內部的 `ids` 是 380.2975 µA，少的 0.33 µA 是 1.8 V 下的 GIDL 與接面電流——正好示範了 7.1 說的「比較要用同一種定義」。）

怎麼打開：

- **ngspice**：在 `.lib cornerMOSlv.lib mos_tt` 後面加一行 `.param SWSOA=1`。
- **ADS 路線 A**：把 `ng2ads_psp.py` 產生的模型列裡 `swsoa=0.0` 改成 `swsoa=1.0`。
- **ADS 路線 B**：沒有這個功能。需要的話改用路線 A，或模擬後自己拿節點電壓對照上表檢查。

```powershell
cd chapters\01-pdk-xschem\ads
& "C:\Program Files\Keysight\ADS2025_Update1\tools\python\python.exe" soa_check.py   # 結果寫到 data\soa_check.json
```

> 結論：只做小訊號驗證（I–V、S 參數、fT），路線 B 完全夠用。但做大訊號設計（PA、振盪器、LNA 遇到強干擾）時，最好讓模擬器自動告訴你哪裡過壓——這時要用路線 A，或 ngspice 加 `SWSOA=1`。

本節只驗證了一般版本的 MOS 模型（`rfmode=0`、佈局前）；RF 版（`rfmode=1`）、雜訊、HBT 與被動元件留到之後的章節。

## 8. 給初學者的提醒

1. **先跑 PDK 自己的測試電路。** 它跑得動，代表環境沒問題；再跑自己的電路時出錯，問題才會在自己身上。
2. **每個數字都要寫清楚條件**：VGS、VDS、W/L/ng/m、製程角、溫度。上面的對照表若少了 VDS 這一欄，就沒辦法比。
3. **同一個量可能有好幾種定義**（Vth、fT），比較時要用同一種。
4. **模擬不等於量測。** 這裡全部是 typical 製程角、27 °C、沒有佈局寄生。

## 9. 常用指令速查

| 想做什麼 | 指令 |
|---|---|
| 搜元件 | `python3 tools/pdk_catalog.py find <關鍵字>` |
| 看元件 | `python3 tools/pdk_catalog.py show sg13_lv_nmos` |
| 查工作點 | `python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vgs 0.6 --vds 0.6` |
| 畫掃描圖 | 上一行加 `--sweep --png out.png` |
| 查 GF180 對照 | `python3 tools/mos_quick.py nfet_03v3 --pdk gf180mcuD --w 100u --l 0.28u --nf 10 --m 2 --vgs 0.9 --vds 0.85` |
| 電晶體移植表 | `python3 tools/transplant.py` |
| 重產本章全部 | `bash tools/run_all.sh`（或 `make ch1`；`SKIP_SHOTS=1` 不拍截圖，約 40 秒） |

## 10. 常見錯誤

| 症狀 | 原因 | 解法 |
|---|---|---|
| `unknown device` 或找不到 `sg13_lv_nmos` 模型 | ngspice 沒讀到 `.spiceinit`，或 `.osdi` 還沒編譯 | 跑 `openvaf-compile-va.sh`；把 `.spiceinit` 放到家目錄或模擬資料夾 |
| 改了 `nf` 但結果沒變 | IHP 的 finger 參數叫 `ng` | 改用 `ng` |
| `@m.xm1.m0[gm]` 印不出來 | OSDI 元件的名稱不同 | 改用 `@n.xm1.nsg13_lv_nmos[gm]`（可用 ngspice 的 `show` 查） |
| Cgg 比預期小 | 只取了 `cgg` | 加上 `cgsol + cgdol` |
| 波形視窗找不到 `id` | raw 檔裡的名字是 `i(id)` | 改打 `i(id)` |
| VDD 設成 1.8 V 後 lv 元件結果怪怪的 | 超過 lv 的最大電壓 1.5 V | lv 用 1.2 V；需要 1.8 V 以上請改用 hv |

---

*本教材在 Claude Code 協助下完成：Opus 5.5 撰寫計畫與本文，Fable 5.2 審核計畫，Sonnet 5.5 撰寫並執行模擬腳本。數字皆可用 `tools/run_all.sh` 重現。*
