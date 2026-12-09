# 從元件到乾淨的 GDS：IHP SG13G2 佈局、DRC 與 LVS（WSL 版）

> 本章是 [GF180PDK 實作練習](https://b95901149.github.io/GF180PDK-Practice/) 第二章的 IHP 版。GF180 版用 gLayout 產生電晶體、Magic／Netgen 做 LVS；IHP 版全部改用 **KLayout**：PDK 自帶的 pcell（參數化元件）、`run_drc.py` 和 `run_lvs.py`。
> 這一章也是 RX-5G 接收器移植（ch2–ch5）的第一步。我們先把整個接收器會用到的**每一種元件各放一顆**，確認它們都能通過 DRC 和 LVS，再做一個小區塊「LNA 輸入級＋焊墊」。等到 ch5 畫全晶片時，元件與網表的對應問題已經在這裡解決過一次。
>
> 對象：修過「微波系統導論」、量測與 EDA 經驗不多的同學。
> 本章所有數字都出自 `data/ch2_results.json`，在 WSL 裡執行 `bash tools/flow.sh` 約 1 分鐘可全部重產。
> 環境：IHP-Open-PDK commit `e73adb40`、KLayout 0.30.0（PDK 要求 ≥ 0.30.5，差異見 8.3 節）、Python 3。

| 你會學到 | 對應小節 |
|---|---|
| IHP 的佈局流程：pcell → GDS → DRC → LVS | 1 |
| 用 Python 呼叫 PDK pcell 產生佈局 | 3 |
| 接收器會用到的 16 種元件，各自在 LVS 裡叫什麼名字 | 4 |
| 怎麼寫 LVS 用的參考網表（電感參數、焊墊要拿掉） | 5 |
| 第一個小區塊：LNA 輸入級＋焊墊 | 6 |
| 跑 DRC、故意畫錯一次看報告 | 7 |
| 跑 LVS、版本差異造成的坑 | 8 |
| RF 路徑該用 `cmim` 還是 `rfcmim` | 9 |

---

## 1. 從元件到 GDS：整體流程

晶圓廠收的是一個 **GDS** 檔：一層一層的多邊形。送出去之前要過兩道檢查：

- **DRC（Design Rule Check）**：圖形本身合不合製程規則，例如 Metal1 兩條線之間至少要隔 0.18 µm。
- **LVS（Layout Versus Schematic）**：從佈局「認出」電晶體、電阻、電容，接成網表，再和你的電路圖比對，確認畫出來的就是你要的電路。

IHP 版的流程：

```text
 Python 產生器 ──呼叫 PDK pcell──▶ layout/*.gds ──run_drc.py──▶ DRC 報告（.lyrdb）
        │                                    │
        └──同一份元件清單──▶ lvs/*.cir ──run_lvs.py（與 GDS 比對）──▶ LVS 報告（.lvsdb）
```

重點是「**同一份元件清單**」：產生器把每顆元件的名稱、參數、接點寫成 `data/*_devices.json`，佈局和參考網表都從這份清單出來。手寫兩份很容易不一致，LVS 不過時也很難判斷是誰寫錯。

和 GF180 版的差別：

| 項目 | GF180 第二章 | IHP 第二章 |
|---|---|---|
| 產生電晶體 | gLayout | PDK 的 KLayout pcell（`sg13g2_pycell_lib`） |
| DRC | KLayout（GF180 deck） | KLayout `run_drc.py`（PDK 自帶） |
| LVS | Magic 萃取＋Netgen 比對 | KLayout `run_lvs.py`（萃取與比對都在 KLayout） |
| 參考網表 | Xschem 輸出 | Python 產生（`tools/lvs_netlist.py`） |
| 元件 | 電晶體＋MIM | 接收器會用到的全部 16 種（第 4 節） |
| Seal ring、填充 | 本章 | Seal ring 本章；填充放 ch5（小區塊不可能達到全域密度） |

---

## 2. 準備環境

| 軟體／檔案 | 位置 | 用途 |
|---|---|---|
| KLayout 0.30.0 | WSL `/usr/bin/klayout` | 產生佈局（`klayout -zz -r`）、看佈局、DRC、LVS |
| IHP PDK | `/root/IHP-Open-PDK/ihp-sg13g2`（commit `e73adb40`） | DRC／LVS deck、圖層定義 |
| Pcell 程式庫 | `libs.tech/klayout/python/sg13g2_pycell_lib` | 電晶體、電阻、電容、電感等元件 |
| DRC 入口 | `libs.tech/klayout/tech/drc/run_drc.py` | |
| LVS 入口 | `libs.tech/klayout/tech/lvs/run_lvs.py` | |
| 本章路徑設定 | `tools/env.sh` | 其他腳本都先 `source` 它 |

> 小提醒：`/root/IHP-Open-PDK` 裡的 pcell 是 git 子模組，我們這份 clone 的子模組是空的，所以 pcell 改從 ciel 安裝的同一個 commit（`/root/.ciel/ihp-sg13g2`）載入；DRC／LVS deck 仍用 git 版。兩邊是同一個 commit，內容相同。

---

## 3. 用 Python 呼叫 pcell

Pcell 是「給參數就長出佈局」的元件。在 KLayout 裡可以用滑鼠放，但我們要能重產，所以全部用 Python 寫。核心只有一個函式（`tools/zoo_lib.py`）：

```python
pc = pcell(ly, "cmim", dict(w="10u", l="10u", Calculate="C"))
top.insert(pya.CellInstArray(pc.cell_index(), pya.Trans(x, y)))
```

在 WSL 裡這樣跑：

```bash
klayout -zz -r tools/gen_zoo.py      # -zz：不開視窗；-r：執行腳本
```

兩個第一次會踩的坑：

| 坑 | 結果 | 正解 |
|---|---|---|
| `cmim` 沒給 `Calculate="C"` | pcell 依「電容值」重算 w、l，畫出來不是你給的尺寸 | 指定 `Calculate="C"`，固定以 w、l 為準 |
| `rsil`／`rppd`／`rhigh` 沒給 `Calculate="R"` | 同上，長度被改掉 | 指定 `Calculate="R"` |
| MOS 用 `rfnmos` pcell | LVS 會把它當成另一類元件，和網表的 `sg13_lv_nmos` 對不上 | 全案用一般 MOS pcell（`rfmode=0`） |

---

## 4. 全元件 LVS 動物園

接收器（ch3–ch5）會用到的每一種元件，我們各放一顆在 `layout/zoo.gds`，外面圍一圈 seal ring：

![全元件動物園：兩顆電感（右上中心抽頭的是 inductor3）、焊墊、ESD 二極體、箝位、MIM、電阻、四種 MOS，外圈是 seal ring](img/l01_zoo.png)

| 元件 | pcell 參數（本章用的值） | 網表裡的 model 名稱 | 端點數 | 用在接收器哪裡 |
|---|---|---|---|---|
| `sg13_lv_nmos` | w=4u、l=0.13u、ng=2 | `sg13_lv_nmos` | 4 | LNA |
| `sg13_lv_pmos` | w=4u、l=0.13u、ng=2 | `sg13_lv_pmos` | 4 | 偏壓 |
| `sg13_hv_nmos` | w=4u、l=0.45u、ng=2 | `sg13_hv_nmos` | 4 | 混頻器、VCO、緩衝器 |
| `sg13_hv_pmos` | w=4u、l=0.4u、ng=2 | `sg13_hv_pmos` | 4 | 緩衝器、偏壓 |
| `cmim` | 10 × 10 µm | `cap_cmim` | 2 | 旁路電容 |
| `rfcmim` | 7 × 7 µm、wfeed=3u | `rfcmim` | 3（多一個基板端） | RF 路徑串聯電容（第 9 節） |
| `rsil` | w=1u、l=5u | `rsil` | 3 | 低阻值 |
| `rppd` | w=1u、l=4u | `rppd` | 3 | 中阻值 |
| `rhigh` | w=1u、l=6u | `rhigh` | 3 | 偏壓用高阻值 |
| `SVaricap` | l=0.3u、w=3.74u、Nx=1 | `sg13_hv_svaricap` | 4 | VCO 變容 |
| `inductor2` | w=2u、s=2.1u、d=15.48u、1 圈 | `inductor` | 3 | LNA 電感 |
| `inductor3` | w=2u、s=2.1u、d=25.84u、2 圈 | `inductor3` | 4（多中心抽頭） | VCO 槽電感 |
| `diodevdd_2kv` | 固定尺寸 | `diodevdd_2kv` | 3 | 焊墊 ESD（到 VDD） |
| `diodevss_2kv` | 固定尺寸 | `diodevss_2kv` | 3 | 焊墊 ESD（到 VSS） |
| `nmoscl_2` | 固定尺寸 | `nmoscl_2` | 2 | 電源箝位 |
| `bondpad` | 八角形 | （無，LVS 不萃取） | — | 焊墊 |
| `sealring` | 250 × 250 µm | （無） | — | 晶片外框 |

結果：**DRC 0 個違規，LVS 相符（15 顆元件、39 個網路，2.1 秒）**。沒有任何一種元件被剔除。

幾個值得注意的地方：

- **電阻是 3 端元件**，第 3 端是基板（`sub!`）。`rsil`、`rppd`、`rhigh` 都一樣。
- **電感的 LVS 參數**是幾何尺寸，不是電感值：線寬 `w`、間距 `s`、內徑 `d`、圈數 `nr_r`。LVS 比對 `w`、`s`、`d` 時容許 5 % 誤差。`inductor2` 在網表裡的 model 名稱是 `inductor`（不是 `inductor2`）。
- **`bondpad` 在 LVS 裡不存在**：deck 不萃取它，ngspice 模型也是空殼（電容 0）。所以參考網表要把它拿掉，焊墊電容在 ch3 自己算。
- **`nmoscl_2` 沒有金屬接腳標籤**，只有文字層上的字。本章它的第二端接到一個獨立網路 `nc_vss`，ch5 正式接電源時再處理。

![inductor2 近看：外面的大八角形是禁止填充區，中間的小八角形才是線圈，下方兩條是引線](img/l04_inductor2.png)

![一顆 MOS pcell 近看（ng=2）](img/l03_mos_pcell.png)

---

## 5. LVS 參考網表輸出器

`tools/lvs_netlist.py` 讀 `data/*_devices.json`，輸出 KLayout LVS 看得懂的 SPICE 網表。規則只有幾條：

| 元件 | 輸出格式 |
|---|---|
| MOS | `M<n> D G S B sg13_lv_nmos w= l= ng= m=` |
| `cmim` | `C<n> PLUS MINUS cap_cmim w= l= m=` |
| `rfcmim` | `C<n> PLUS MINUS sub! rfcmim w= l= wfeed=` |
| 電阻 | `R<n> A B sub! rsil w= l= m=` |
| `inductor2` | `L<n> A B sub! inductor w= s= d= nr_r=` |
| `inductor3` | `L<n> A C B sub! inductor3 w= s= d= nr_r=`（中心抽頭 C 是第 2 端） |
| `bondpad` | **不輸出** |
| MOS 的 `rfmode` | 只接受 0（一般 pcell） |

第 6 節小區塊的輸出長這樣：

```spice
.subckt lna_in
C1 RFIN G cap_cmim w=10u l=10u m=1
MN1 OUT G S VSS sg13_lv_nmos w=48u l=0.13u ng=8 m=1
L1 S VSS VSS inductor w=2u s=2.1u d=15.48u nr_r=1
D1 VDD RFIN VSS diodevdd_2kv m=1
D2 VDD RFIN VSS diodevss_2kv m=1
.ends
```

注意這是 **LVS 用**的網表。模擬用的網表在 ch3：電感那時會換成 π 模型子電路（IHP 的 ngspice 模型裡沒有電感），所以接收器一共會有兩套網表，從同一份元件清單產生。

---

## 6. 第一個小區塊：LNA 輸入級＋焊墊

`tools/gen_lna_in.py` 畫的是 LNA 最前面那一段：

焊墊 → RF 輸入（兩顆 ESD 二極體分別到 VDD、VSS）→ MIM 隔直流電容 → `sg13_lv_nmos` 共源極電晶體（W=48 µm、L=0.13 µm、ng=8）→ 源極接 `inductor2` 退化電感到 VSS。

![LNA 輸入級＋焊墊：左邊是焊墊，中間上方兩顆 ESD 二極體，中間是 MIM 和電晶體，右邊是源極電感](img/l02_lna_in.png)

尺寸現在不重要，ch3 會重新設計；這裡要驗證的是「焊墊、ESD、電感、MIM、電晶體接在一起時，DRC 和 LVS 都過」。結果：**DRC 0、LVS 相符（5 顆元件、6 個網路）**。

這一版還少一顆旁路電容，輸出端也還沒有焊墊，列在第 10 節。

---

## 7. DRC

### 7.1 跑 DRC

```bash
bash tools/run_drc.sh layout/lna_in.gds
```

它實際呼叫的是：

```bash
python3 run_drc.py --path=lna_in.gds --topcell=lna_in --run_dir=drc/lna_in \
        --run_mode=deep --mp=4 --no_density
```

| 選項 | 意思 |
|---|---|
| `--run_mode=deep` | 階層式檢查，比 flat 快 |
| `--mp=4` | 4 個行程平行 |
| `--no_density` | **跳過密度與填充類規則** |

為什麼要 `--no_density`？密度規則要求每一層金屬在整顆晶片上佔一定比例。一個 100 µm 的小區塊不可能達到，硬跑只會得到一堆「密度不足」的違規。密度要等全晶片加上填充（ch5）再檢查。本章的驗收標準就是：**`sg13g2_maximal` 規則（含額外規則）扣掉密度與填充類，違規 0 個**。天線規則（antenna）在這個模式下也不跑，同樣放到 ch5。

| 佈局 | 違規數 | 時間 |
|---|--:|--:|
| `zoo` | 0 | 15.6 s |
| `lna_in` | 0 | 14.2 s |

![DRC 乾淨](img/t01_drc_clean.png)

### 7.2 故意畫錯一次

`tools/make_bad.py` 把 `lna_in` 複製一份，加兩條間距只有 0.10 µm 的 Metal1 線。DRC 剛好抓到一條：

| 規則 | 數量 | 規則內容 |
|---|--:|---|
| `M1.b` | 1 | Metal1 最小間距 0.18 µm |

![DRC 報告：M1.b 違規](img/t03_drc_bad.png)

在 KLayout 打開 `layout/lna_in_bad.gds`，再用 Tools → Marker Browser 載入 `drc/lna_in_bad/*.lyrdb`，點規則就會跳到違規位置：

![KLayout 裡的 DRC 標記](img/l05_drc_bad.png)

---

## 8. LVS

### 8.1 跑 LVS

```bash
bash tools/run_lvs.sh layout/lna_in.gds lvs/lna_in.cir
```

實際呼叫：

```bash
python3 run_lvs.py --layout=lna_in.gds --netlist=lna_in.cir --topcell=lna_in --run_mode=flat \
        --top_lvl_pins --ignore_top_ports_mismatch
```

| 選項 | 意思 |
|---|---|
| `--run_mode=flat` | 攤平後比對 |
| `--top_lvl_pins` | 頂層的文字標籤當作接腳 |
| `--ignore_top_ports_mismatch` | 頂層接腳名稱和順序不一致時不判失敗（我們的 `.subckt` 沒列接腳） |

![LVS 相符](img/t02_lvs_match.png)

`tools/lvs_report.py` 把 `.lvsdb` 整理成 JSON：每種元件在佈局和網表各幾顆、哪些網路沒對上。

| 佈局 | 結果 | 元件數 | 網路數 | 時間 |
|---|---|--:|--:|--:|
| `zoo` | 相符 | 15／15 | 39 | 2.1 s |
| `lna_in` | 相符 | 5／5 | 6 | 2.0 s |

### 8.2 動物園怎麼接線

動物園裡的元件彼此沒有金屬連線，每個接點只放一個文字標籤（例如 `nl_d`）。LVS 看到標籤就把它當成一個網路，所以 39 個網路幾乎都只連一顆元件。基板（`sub!`）是所有元件共用的那一個網路。這樣做的目的是一次驗證「每種元件都被正確認出、參數正確」，不是驗證繞線。繞線由第 6 節的小區塊驗證。

### 8.3 KLayout 0.30.0 的三個坑

我們 WSL 裡的 KLayout 是 0.30.0，PDK 要求 0.30.5 以上。差這幾版遇到三個問題：

| 問題 | 現象 | 本章的處理 |
|---|---|---|
| 版本檢查 | `run_drc.py`／`run_lvs.py` 一開始就拒絕執行 | `tools/pdk_run.py` 在記憶體裡略過版本檢查（不改 PDK 檔案） |
| SPICE 讀取器把 model 名稱轉大寫（`CAP_CMIM`），萃取器用小寫（`cap_cmim`） | 除了 MOS 以外的元件全部「不符」 | `tools/make_deck.sh` 複製一份 LVS deck 到 `lvs/deck/`，在 `custom_reader.lvs` 加一行轉小寫 |
| 同一個網路上有兩個不同的標籤 | `Netlist::write` 當掉 | 產生器每個網路只放一個標籤 |

如果你的 KLayout 是 0.30.5 以上，前兩項應該都不需要（PDK 是照那個版本寫的），可以直接呼叫 PDK 原本的 `run_lvs.py` 與 deck，不需要 `pdk_run.py` 和 `lvs/deck/`。本章沒有在 0.30.5 上驗證過，列在第 10 節。

---

## 9. RF 路徑用 `cmim` 還是 `rfcmim`？

兩個都是 MIM 電容（TopMetal1 和 Metal5 之間），差在模型和外框：

| 項目 | `cmim` | `rfcmim` |
|---|---|---|
| 端點 | 2（PLUS、MINUS） | 3（多一個基板端 `bn`） |
| 模型（`capacitors_mod.lib`） | 理想電容＋55 mΩ 串聯（第 58–76 行） | 分散式：串聯 L、R，加上 Cox／Csub／Rsub 到基板（第 88–146 行） |
| 模型有效範圍 | — | w、l 7–75 µm |
| 佈局 | 只有電容本體 | 外加 ptap 保護環、PWell.block、`rfcmim` 文字 |
| LVS 怎麼認 | MIM 區域 | 只在有 `rfcmim` 文字的 PWell.block 範圍內才認 |
| 共用規則 | MIM.a–g（單顆面積 ≤ 5625 µm²） | 同左，另加 ptap／PWell 規則 |

外框代價（實際量 pcell 的外框）：

| MIM 邊長 | 電容 | `cmim` 外框 | `rfcmim` 外框 | 面積比 |
|--:|--:|--:|--:|--:|
| 7 µm | 73.5 fF | 8.2 µm | 18.26 µm | 4.96× |
| 10 µm | 150 fF | 11.2 µm | 21.26 µm | 3.6× |
| 15 µm | 337.5 fF | 16.2 µm | 26.26 µm | 2.63× |
| 30 µm | 1350 fF | 31.2 µm | 41.26 µm | 1.75× |

**決定：RF 訊號路徑上的串聯電容用 `rfcmim`，電源旁路與去耦用 `cmim`。**

理由：

- RF 路徑上的電容（LNA 隔直流、混頻器耦合）在 3.5 GHz 時，對基板的寄生電容與損耗會直接影響匹配與增益。只有 `rfcmim` 的模型有這一項；用 `cmim` 等於在模擬時假設它不存在。
- 接收器 RF 路徑上的串聯電容只有幾顆，大小在 1 pF 左右（邊長約 25–30 µm），面積代價不到 2 倍，可以接受。
- 旁路電容要的是單位面積的電容量，基板損耗不重要，用 `cmim` 比較省面積。
- 例外：`rfcmim` 的模型只在 w、l 7–75 µm 內有效。比 7 µm 小的 RF 電容改用 `cmim`，並在教材註明。

本章 `lna_in` 仍用 `cmim` 當隔直流電容（只為了驗 LVS）；ch3 設計 LNA 時改成 `rfcmim`。

---

## 10. 已知限制

| 項目 | 說明 | 何時處理 |
|---|---|---|
| KLayout 0.30.0 | 版本檢查被略過、LVS deck 加一行補丁（8.3 節）；沒在 0.30.5 上驗證 | 升級 KLayout 後重跑 `flow.sh` |
| 密度、填充、天線 | 本章不檢查 | ch5 全晶片 |
| `nmoscl_2` | 沒有接腳標籤，第二端接獨立網路 | ch5 接電源時 |
| `lna_in` | 沒有旁路電容；只有 RFIN 有焊墊 | ch3／ch5 |
| 動物園的網路 | 用同名標籤連，沒有實際繞線 | 由 `lna_in` 與 ch5 驗證 |
| 焊墊電容 | LVS 與模型都沒有，要自己算 | ch3 |

---

## 11. 一鍵重跑

在 WSL 裡：

```bash
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/02-layout-drc-lvs"
bash tools/flow.sh
```

依序：產生 `zoo`、`lna_in` → 輸出兩份參考網表 → 產生壞掉的版本 → 收集 MIM 資料 → DRC（三份，背景）與 LVS（兩份）→ 截圖 → 寫 `data/ch2_results.json`。全部約 1 分鐘。

## 12. 練習

1. 把 `lna_in` 的電晶體改成 W=64 µm、ng=8，只改產生器，不改網表，看 LVS 怎麼報錯；再改網表讓它重新相符。
2. 把 `inductor2` 的線寬從 2 µm 改成 2.05 µm（只改網表），LVS 會過嗎？改成 2.2 µm 呢？（提示：5 % 容差）
3. 把隔直流電容換成 `rfcmim`，更新網表（多一個基板端），重跑 DRC 和 LVS。
4. 在網表裡把 `bondpad` 加回去，看 LVS 會怎樣。

## 附錄：本章的檔案

| 檔案 | 用途 |
|---|---|
| `tools/env.sh` | 路徑設定 |
| `tools/zoo_lib.py` | pcell 呼叫、標籤、元件清單的共用函式 |
| `tools/gen_zoo.py`、`gen_lna_in.py`、`make_bad.py` | 產生三份佈局 |
| `tools/lvs_netlist.py` | 參考網表輸出器 |
| `tools/pdk_run.py` | 呼叫 PDK 的 `run_drc.py`／`run_lvs.py`（略過版本檢查） |
| `tools/make_deck.sh` | 複製並補丁 LVS deck（KLayout 0.30.0 用） |
| `tools/run_drc.sh`、`run_lvs.sh` | DRC／LVS 包裝 |
| `tools/drc_summary.py`、`lvs_report.py` | 報告轉 JSON |
| `tools/mim_facts.py` | 量 `cmim`／`rfcmim` 外框 |
| `tools/render.sh`、`shoot.py`、`term.py` | 截圖 |
| `tools/build_results.py` | 寫 `data/ch2_results.json` |
| `tools/flow.sh` | 一鍵重跑 |
| `layout/*.gds`、`lvs/*.cir` | 佈局與參考網表 |
| `data/ch2_results.json` | 本章所有數字 |
