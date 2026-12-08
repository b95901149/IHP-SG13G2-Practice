# 模型抽取指南：ngspice 模型 → Keysight ADS　/　Model extraction guide: ngspice → Keysight ADS

版本 / Version：2026-12-08　範例 / Worked example：IHP SG13G2 PSP103（`sg13_lv_nmos`、`sg13_hv_nmos`，corner `mos_tt`）
ADS 2025 Update 1（`hpeesofsim` 615.shp，SiMKit 5.7）、ngspice-45.2（OSDI）、PDK commit `e73adb40`。
腳本與資料 / scripts and data：`chapters/01-pdk-xschem/ads/`（`ng2ads_psp.py`、`ng_ref.py`、`compare.py`、`run_ads_compare.ps1`、`data/ads_compare.json`、`img/ads_vs_ngspice_*.png`）。
第 15 節另有 BSIM4 分段模型卡（GF180 `nfet_03v3`）的做法。 / Section 15 covers binned BSIM4 cards (GF180 `nfet_03v3`).

> 結論先講 / Bottom line：同一份 PSP103 模型，ADS（路線 A：編譯 PDK 的 Verilog-A；路線 B：ADS 內建 `psp103`）與 ngspice 在 T1、T2、T3、T4 全部測項上只差 1e-15 ~ 1e-7（相對誤差，浮點精度等級），遠小於允收門檻（Id/gm 0.01 %、S 0.05 dB／0.5°、fT 0.5 %）。差異幾乎都出在「怎麼接線、怎麼量」而不是模型本身 —— 下面的陷阱表是這份文件最值錢的部分。
> The same PSP103 model gives 1e-15 to 1e-7 relative differences between ADS (route A: compiled PDK Verilog-A; route B: ADS built-in `psp103`) and ngspice on every test, far inside the acceptance limits. Almost every real discrepancy we met came from wiring and measurement definitions, not from the model — see the pitfalls table.

---

# 中文

## 1. 一般流程（任何元件都適用）

1. **釘住來源**：記錄 PDK commit、模型卡版本、模擬器版本（ngspice、ADS、SiMKit release）。把要用的檔案複製成快照（`work/pdk/`），之後的腳本只讀快照。
2. **讀懂包裝（wrapper）**：模型卡（`.model`）通常被一個子電路包起來。逐行列出子電路做了什麼：幾何運算（as/ad/ps/pd）、`nf`/`mult` 對應、固定參數（`ngcon`、`delvto`…）、`.if` 分支、外加的 R/C。**ngspice 的 `.model` 可以引用子電路參數**（IHP：`dlq`、`lov`、`iginvlw`、`cfrw`、`rbulko`…），所以不能把 `.model` 當成靜態卡片。
3. **只把 corner 純量攤平**：`.lib mos_tt` 裡的 `.param` 用 Python 求值並代入卡片；凡是還依賴子電路參數（`w l ng pre_layout`）的運算式，翻成 ADS 運算式，放在 **ADS 子電路裡面的 model**。
4. **產生 ADS 網表**（`define … end`）：路線 A 用 `PSP103VA`（編譯 PDK 的 .va），路線 B 用內建 `psp103`。
5. **正確性檢查（先做，不要直接看曲線）**：同一顆、同一偏壓，比對 ngspice 與 ADS 的**全部 op 變數**（PSP 共 242 個，含 `lp_*` 區域參數，等於逐項比對攤平後的模型參數）。`lp_*` 全部一致 → 參數、幾何運算式、溫度都對。
6. **測試矩陣**：T1 單點、T2 DC 掃描、T3 小訊號（S/Y）、T4 實際案例單點（見 §10）。
7. **歸因**：不合格時先查「定義 → 環境 → 運算式 → 參數 → 版本」，一次只改一個因素（見 §11）。**不准調參數湊數字。**
8. **記錄所有警告**（ADS 的 parse/flatten/compile 警告）與環境探測值，一起放進 json。

## 2. IHP 實例：確切指令

```powershell
# 一鍵（約 4 分鐘；第一次要編譯 Verilog-A，另加約 20 秒）
powershell -ExecutionPolicy Bypass -File chapters\01-pdk-xschem\ads\run_ads_compare.ps1        # 加 -ReuseNg 可沿用 ngspice 結果

# 分步（在 chapters\01-pdk-xschem\ads 內）
$env:HPEESOF_DIR = "C:\Program Files\Keysight\ADS2025_Update1"; $env:PYTHONUTF8 = "1"
$py = "$env:HPEESOF_DIR\tools\python\python.exe"           # ADS 內建 Python（有 numpy/scipy/matplotlib/keysight.ads.dataset）
& $py ng2ads_psp.py                                         # 模型卡 + 子電路 → netlists\<dev>_A.net / _B.net
& $py compare.py [--reuse-ng] [--quick]                     # 跑 ngspice(WSL) 與 ADS，比較，出 json/圖
# ngspice 端（compare.py 會自動呼叫；單獨跑法）
wsl --cd "/mnt/d/clin/IHP-SG13G2 PDK-practice" -e bash -lc "python3 chapters/01-pdk-xschem/ads/ng_ref.py spec.json out.json"
```

ADS 端的呼叫方式（`adsrun.py`）：`keysight.edatoolbox.ads.CircuitSimulator().run_netlist(netlist, output_dir, verilog_dir=<work>/veriloga)` → `hpeesofsim`；資料用 `keysight.ads.dataset` 讀。直接在命令列跑 `hpeesofsim.exe` 會因為找不到 DLL 立刻結束（exit −1073741515），要用 Python 包裝（它會設好環境）。

## 3. 運算式翻譯表（ngspice → ADS）

| ngspice | ADS 網表 | 備註 |
|---|---|---|
| `'a*b'`（單引號運算式） | `(a*b)` | 去掉引號、**不可有空白**（ADS 以空白切 token）；整個包括號 |
| `.param x = 1.2` 純量 | Python 求值後寫成數字 | 用 `repr(float)`，與 ngspice 的雙精度乘法一致 |
| `sg13g2_lv_nmos_vfbo` 之類 corner 因子 | 代入成數字再相乘 | `vfbo='-0.94312*sg13g2_lv_nmos_vfbo'` → `-0.94312` |
| `.if (c) … .else … .endif`／`a ? b : c` | `(c) ? b : c`（已實測可用，可巢狀） | 例：`AS=((as_>1e-50) ? as_ : (odd ? A : B))` |
| `floor(floor(ng/2+0.501)*2+0.001) != ng`（ng 奇偶判斷） | 原樣 | `floor`、`max`、`!=` 在 ADS 都可用 |
| `max(a,b)`、`min`、`abs`、`sqrt`、`exp` | 同名 | |
| `ln(x)` / `log(x)` | `ln(x)` / `log(x)` | ADS 的 `log` 是 10 為底，`ln` 是自然對數；ngspice 的 `log` 也要確認（本例沒用到） |
| `**` | `^` | |
| `1+-2.1e-8/w` | `1-2.1e-8/w` | 避免 `+-` |
| `10u`、`0.13u`、`1meg` | `10e-6`、`0.13e-6`、`1e6` | **一律輸出指數式**，不要依賴 SPICE 後綴（ADS 後綴規則不同） |
| `.subckt name d g s b  w=… l=…` | `define name (d g s b)` ＋ `parameters w=… l=…` ＋ `end name` | 子電路參數的預設值寫在 `parameters` |
| 子電路參數 `as`、`ad`、`ps`、`pd` | 改名 `as_`… | 避開保留字；實例上的 `AS=`… 才是模型參數 |
| `.model n psp103va type=+1 …` | A：`model n PSP103VA type=1 …`；B：`model n psp103 Gender=1 …` | **內建 psp103 的極性參數叫 `Gender`**；寫 `type=-1` 只會被默默忽略，pmos 變成 nmos |
| `Nname d g s b model w=… nf=… mult=…` | `model:Nname d g s b W=… NF=… MULT=…` | ADS 實例語法「model:名稱」 |
| `dta=trise` | A：實例 `DTA=trise`；B：model 的 `dta=trise` | 內建 psp103 沒有實例 `DTA`（警告後忽略），所以改放 model（model 在子電路內，可引用 `trise`） |
| `.option temp=27 tnom=27 gmin=1e-12` | `Options Temp=27 Tnom=27 Gmin=1e-12` | 見 §8 |
| `.op` ＋ `print @n.x[ids]` | `DC:DC1 DevOpPtLevel=2` → dataset `DC1.<module>.DC_DCOP` | 路線 A 模組名 `PSP103VA`，B `psp103`；欄位名與 VA 的 op 變數同名 |
| `.dc vg 0 1.2 0.01` | `vgv=0.6`、`V_Source … Vdc=vgv`、`SweepPlan: pl1 Start=0 Stop=1.2 Step=0.01`、`DC:DC1 SweepVar="vgv" SweepPlan="pl1"` | 掃的是 VAR，不是元件參數；DCOP 表每個掃描點一列 |
| `.ac dec 40 1e6 1e12` | `SweepPlan: spp Start=1e6 Stop=1e12 Dec=40`、`S_Param:SP1 SweepVar="freq" SweepPlan="spp"` | 頻點 10^(k/40)，與 ngspice 完全相同（241 點） |

## 4. 單位與大小寫規則

- 全部用 SI（m、F、A、V）。ADS 的 `scale` 選項保持 1。尺寸不要寫 `10 um` 與 `10e-6` 混用。
- **IHP 的 `w` 是總寬**，`ng` 是 finger 數（每指 w/ng），`m` 是並聯倍數；PSP 實例吃 `W=w NF=ng MULT=m`，ADS 與 ngspice 的語意相同，不要自己再除以 ng。
- ADS 的模組／model 類型名稱區分大小寫（`PSP103VA` 是 Verilog-A 的 module 名，內建的是 `psp103`）；參數名稱在本例中大小寫混用都被接受（卡片小寫、VA 宣告大寫）。
- ngspice 會把 `w=10u` 算成 `9.999999999999999e-06`；ADS 用 `1e-05`。差 1e-16 相對誤差，無妨，但寫腳本時對 ngspice 傳 `repr(float)`，不要 `:.12g`（我們曾因此多出 1e-12 的假誤差）。
- Windows 預設 cp950：讀含中文的 json 要 `encoding="utf-8"`，並設 `PYTHONUTF8=1`。

## 5. 包裝重現檢查表（wrapper checklist）

- [ ] 幾何：as/ad/ps/pd 的奇偶 ng 兩個分支都寫（T4 case 2a 是 ng=5 奇數；T1/case 1/2b 是偶數），用 `lp_*`／`ids` 驗證兩個分支。
- [ ] `nf=ng`、`mult=m`（m=2 時 ids、gm、cgg 都是 m=1 的 2 倍，ADS 與 ngspice 都要成立：本例比值 2.0 對 2.0）。
- [ ] 固定參數：`ngcon=2`、`dta=trise`、`delvto=0`、`factuo=1`。
- [ ] 預設值：子電路預設 `trise=0 z1=0.34e-6 z2=0.38e-6 wmin=0.15e-6 pre_layout=1`。
- [ ] 卡片裡引用子電路參數的運算式（`dlq`、`lov`、`iginvlw`、`cfrw`、`rbulko`、`rwello`、`rjunso`、`rjundo`）要留在 ADS 子電路內。
- [ ] 外加的 R/C、二極體、ESD：IHP MOS 子電路沒有（`rfmode=1` 才換成 `PSPNQS103VA`），別的元件要逐一檢查。
- [ ] `as` 由外部給定（>1e-50）的分支：轉換器有寫（`as_` 參數），但**本輪沒有數值驗證**。

## 6. 路線 A：Verilog-A（同一份模型碼）

1. 把 PDK 的 `psp103.va` 與它 include 的 `*.include` 複製到 **工作目錄的 `veriloga/`**（`work/veriloga/`），並用 `verilog_dir=` 參數（= 環境變數 `USER_VERILOGA_PATH`）指定。**不要**放 `$HPEESOF_DIR/veriloga`：那裡有 2005 年的舊 `PSP.va`，而且該目錄的檔案不會被編譯。
2. 模組名 `PSP103VA`（不會撞內建 `psp103`）。網表用 `model <name> PSP103VA …`＋`<name>:inst …`；ADS 在遇到未知元件時自動搜尋並編譯。
3. 編譯用 ADS 內附的 MinGW gcc（`tiburonda\tools\mingw64`），快取在 `%USERPROFILE%\hpeesof\tiburonda-vams-model-cache`；第一次約 20 秒，之後直接用快取。`discipline.h` 由 ADS 的 `tiburonda\verilogams\include` 提供，不用另外放。
4. 編譯／載入警告（本例全部）：
   - `On parameter 'LEVEL': Attempt to assign real value to integer parameter. Rounded to the nearest integer.`（卡片 `level=103.60` → 104；VA 沒用到 LEVEL，ngspice OSDI 也是 104，無影響）
   - `Aliasparam override detected: 'dta' is being overridden by 'DTA'.`（模型與實例都有 `dta`，值同為 0，無影響）
   - 另有 `Capacitor/Inductor … is unusually large`（理想 bias tee 的 1 F／1 H，預期中）。
5. 未知的卡片參數 ADS 會警告「not a valid parameter … Ignoring it」，所以乾淨的路線 A（只有上面兩個警告）代表 371 個卡片參數全部被 VA 接受（SOA 的 `swsoa`、`vgs_max`… 在 PDK 的 VA 裡確實存在）。

## 7. 路線 B：ADS 內建模型與版本閘（version gate）

- 內建 `psp103` 由 SiMKit（NXP）提供，本機 `SiMKit release 5.7`。語法：`model <name> psp103 Gender=±1 level=… <參數>`。
- **先過關卡**：hpeesofsim 是否接受整張卡、哪些參數被丟掉。IHP 卡 371（hv 377）個參數，**只有 7 個被忽略**：`swsoa`、`vgs_max`、`vgd_max`、`vgb_max`、`vds_max`、`vdb_max`、`vsb_max`（安全工作區檢查，不影響電氣結果）；實例上的 `DTA` 另外被忽略（改放 model）。詳見 `data/psp_param_diff.json`。
- **版本**：ADS 文件說內建 psp103「模擬 103.11」，只要 `version` 不是 103.11 就警告。**實測不是這樣**：不指定 `version`、`version=103.82`、`version=103.6` 三者結果完全相同（Δids = 0），而且與 103.8.2 的 Verilog-A 在全部 op 變數上相符（129 個 `lp_*` ≤ 1.2e-15，其餘 ≤ 1.1e-10；唯一例外是 5e-21 A 的雜訊量級閘極穿隧電流 igb，相對差 5e-9）；明確指定 `version=103.11` 時 ADS 改用舊參數表（警告訊息的模型名變成 `psp103_simkit_release_4_0`），多忽略 `cfdo ctbo ctgo pscel pscelexp pscew st2vfbo stcto swedge swign` 共 10 個參數，Id 偏離預設 +12.9 %。結論：**預設（不寫 version）就是新版（等同 103.8.x）；千萬不要寫 `version=103.11`**。（這是對此卡片、此 ADS 版本的實測結論，換 ADS 版本要重測。）
- 內建模型沒有的行為（NQS 版 `pspnqs103`、`psp103t` 自熱）本輪未測。
- **安全工作區（SOA）參數為什麼會被丟掉**：SOA 檢查不是 CMC 標準 PSP 的一部分，而是 IHP 加進 103.8.2 原始碼的擴充（`psp103/Changelog`：「Introduce SOAcheck extension」，`PSP103_module.include` 裡的 `` `ifdef SOAcheck ``）。內建 psp103 是標準版，所以不認得這 7 個參數。它們只會印警告（`$strobe`），不影響任何電氣量；PDK 預設 `.param SWSOA = 0`，連 ngspice 都預設關閉。實測 VDS = 1.8 V > `vds_max` = 1.6 V：ngspice 與路線 A 在 `swsoa=1` 時都印出 `Vds=1.8 has exceeded Vds_max=1.6`，路線 B 不會；三邊端點電流都是 380.6264 µA（`soa_check.py` → `data/soa_check.json`）。**換到其他 PDK 時的通則**：路線 B 被忽略的參數要逐一歸類，「只發警告／只是旗標」的可以接受，會改變電氣行為的不行。若需要過壓警告，就用路線 A，或在 ADS 裡自己用節點電壓做檢查。

## 8. 環境釘住（temp / tnom / gmin / tr）

| 項目 | ngspice | ADS | 備註 |
|---|---|---|---|
| 溫度 | `TEMP=27`（log 顯示 27／TNOM 27） | `Options Temp=27 Tnom=27` | 探針：VA 內 `$temperature` = 300.15 K |
| tnom | 27 | 27（`$simparam("tnom")` = 300.15 K） | |
| gmin | 1e-12（預設） | `Gmin=1e-12`；`$simparam("gmin")` 回傳 **1e-12**（不寫 Gmin 也是 1e-12；設 1e-9 對照組回傳 1e-9，證明選項有效） | PSP 的 VA 用 `$simparam("gmin",0.0)`；ngspice 端因為 openvaf 編譯探針模組當掉，**未能直接探測**，採預設值 |
| 模型參考溫度 | 卡片 `tr=27`、`trj=21` | 照搬同一組 | `trj=21` 是接面參考溫度，兩邊一致即可 |
| 暫態 | 本輪無暫態，`tr`（上升時間）不適用 | — | 做暫態時 ngspice/ADS 的積分法與步長要另行釘住 |

探針方法（可重用）：寫一個 3 行的 Verilog-A 模組 `V(o1) <+ $simparam("gmin",-1); V(o2) <+ $temperature;`，用電阻接地，讀 DC 節點電壓。

## 9. 量測定義（比較要「同定義」）

- PSP 的 `cgg` 是本質電容（不含重疊）；總閘極電容 = `cgg + cgsol + cgdol`，與 AC 求得的 Cgg 對照（本例 14.1630 fF 對 14.1630 fF）。
- PSP 的 `ids` 不含接面、閘極、GIDL 電流；端點電流用 `ide`、`ige`、`ise`、`ibe` 另外比。ngspice 的 `i(vd)` 是「流出 + 端經電壓源」的電流＝ −（流進汲極的電流）。
- 小訊號與 `mos_quick.py` 同法：兩顆理想電壓源（ADS 用 1 H／1 F bias tee ＋ 50 Ω port）；gm = Re(Y21)@1 MHz；Cgg = Im(Y11)/ω @100 MHz；fT = |h21| = |Y21/Y11| = 1，頻率 1 MHz–1 THz 每十倍頻 40 點；內插法要一致（對數內插與 ngspice `meas … when` 的線性內插差 0.045 %：31.277 對 31.291 GHz）。
- **ngspice 的 DC 掃描要 `save` 想看的 op 變數**，否則 `@dev[var]` 在每個掃描點都是最後一點的值（我們吃過這個虧：誤差 100 %）。`set numdgt=15` 才有全精度輸出（預設 7 位）。
- 1 H 偏壓電感在閘極節點並聯 1/(ωL)：100 MHz 時造成 Cgg 約 1.8e-4 的相對誤差（純量測電路的假象；預測值 1/(ω²·L·Cgg) = 1.788e-4，實測 1.788e-4；改用 L = 1e4 H 後降為 1.8e-8）。gm、fT、S 參數不受影響。

## 10. 驗證配方與門檻

| 測項 | 內容 | 路線 A 允收 | 路線 B |
|---|---|---|---|
| T0 | op 變數／`lp_*` 逐項比對（每個案例 236 項共同變數，其中 129 個 `lp_*`；最大相對差 5e-9，為 igb 雜訊量級電流，`lp_*` 最大 1.3e-15） | 參考 | 參考 |
| T1 | `sg13_lv_nmos w=10u l=0.13u ng=2`，VGS=VDS=0.6 V；另 m=2 | Id、gm < 0.01 % | 只報告 |
| T2 | Id–VGS（lv：VDS 0.6；hv：VDS 0.85）、Id–VDS 族（VGS 0.4/0.6/0.8/1.0 V）；只計 Id > 1 nA 的點 | Id、gm < 0.01 % | 只報告 |
| T3 | S/Y 1 MHz–1 THz；0.1–100 GHz 的 S 誤差（只計 \|S\|>1e-3 的元素）；gm、Cgg、fT | S ≤ 0.05 dB／0.5°；fT < 0.5 % | 只報告 |
| T4 | 移植案例 1（hv）、2a、2b（lv）單點，全部 op 變數 | 同 T1 | 只報告 |
| T5 | pmos 符號檢查 | 參考 | 只報告 |

同時報告絕對與相對誤差（`data/ads_compare.json`）。結果摘要（`data/ads_compare.json` 為準）：

| 案例 | Id (mA) | gm (mS) | fT (GHz，\|h21\|=1) | Id 相對誤差 A／B | gm 相對誤差 A／B | fT 相對誤差 A／B |
|---|---|---|---|---|---|---|
| T1 lv w=10u l=0.13u ng=2 | 0.257328 | 2.485762 | 31.2773 | 1.5e-15 ／ 1.3e-15 | 2.4e-15 ／ 2.6e-15 | 2.3e-9 ／ 2.3e-9 |
| T1 m=2 | 0.514656 | 4.971523 | 31.2773 | 1.5e-15 ／ 1.3e-15 | 2.6e-15 ／ 2.8e-15 | 1.1e-9 ／ 1.1e-9 |
| T4 case 1 hv | 3.960816 | 20.96270 | 10.9237 | 4.4e-16 ／ 4.4e-16 | 0 ／ 5.0e-16 | 7.5e-10 ／ 7.5e-10 |
| T4 case 2a lv ng=5 | 3.960905 | 22.66559 | 66.0259 | 1.1e-15 ／ 4.4e-16 | 1.5e-16 ／ 6.1e-16 | 9.0e-11 ／ 9.0e-11 |
| T4 case 2b lv ng=18 | 1.743490 | 22.66486 | 19.7160 | 2.4e-15 ／ 2.5e-15 | 2.4e-15 ／ 2.3e-15 | 3.7e-10 ／ 3.7e-10 |

- T2 最大相對誤差（Id > 1 nA）：A：Id 1.1e-10、gm 5.2e-7、gds 5.9e-7；B：Id 1.1e-10、gm 5.2e-7、gds 6.3e-5（都出在次臨界低電流區，是「絕對誤差 ~1e-17 A 除以很小的值」）；Id–VDS 族 ≤ 1.5e-12。
- T3：S 參數最大差 1.3e-8 dB／9.2e-6°（0.1–100 GHz），gm(AC) 4e-13、fT 1.2e-7 以內。
- 全部路線 A 項目 **PASS**（遠低於門檻）；路線 B 同樣數量級。
- 與既有 `ch1_results.json`、`transplant.json` 對照：新跑的 ngspice 值一致（Id 257.328 µA、gm 2.485762 mS、Vth 434.4268 mV）；舊 fT 31.29148 GHz 是線性內插，用同法重算得 31.29148 GHz（對數內插 31.2773 GHz，差 0.045 %，純內插法差異）。

## 11. 版本歸因配方（A 對 B）

1. 比 ngspice 與 A：模型碼相同 → 差異＝模擬器（收斂、數值、op 定義、環境）。本例 ≤ 1e-7（次臨界）／1e-12（一般）。
2. 比 A 與 B：差異＝ADS 內建版本與參數處理。先看「被忽略的參數表」，再看 `lp_*` 是否一致，最後才看電氣量。本例 A、B 與 ngspice 的 129 個 `lp_*` 都 ≤ 1.3e-15，電氣量（ids、gm、cgg、vth）≤ 3e-15。
3. 用 `version=` 逐一試（§7）；只要有警告「not a valid parameter」就把它列入表，並量化它造成的 Id 差。
4. 一次只改一個因素（定義、temp/tnom/gmin、運算式、版本），每次重跑 T1；不要同時改。

## 12. pmos 符號慣例

- ngspice 與 ADS 都用「實際端點電壓」：pmos 偏壓 VGS、VDS 為負（本例 −0.6 V）；`ids` 為負號的電流慣例由模型決定（A、B 與 ngspice 一致，T5 誤差 4e-16）。
- 比較腳本對 mos_quick 式的「取大小」只用在圖，不用在驗證。
- 陷阱：內建 `psp103` 用 `Gender=-1`；寫 `type=-1` 不會警告，但 `ctype` op 仍為 +1，pmos 會變成 nmos（Id 差 100 %、S 差 41 dB）。VA 路線用 `type=-1`。

## 13. 限制與擴充

- **未涵蓋**：`rfmode=1`（換成 `PSPNQS103VA`，含閘極電阻與 NQS）、`pre_layout=0`（運算式已保留 `pre_layout` 參數，但未驗證）、外部給定 `as/ad/ps/pd`、corner 以外的 mismatch／stat 模型、雜訊（`tnoimod`、`.noise`）、暫態、自熱、HBT（VBIC／HICUM）、被動元件。
- **擴充到其他 MOS**：在 `ng2ads_psp.py` 的 `DEVS` 表加一行（corner 檔、parm 檔、卡片名、極性）；pmos 已在表內並通過 T5。
- **HBT**：PDK 有 HICUM L2 的 Verilog-A；ADS 的 `$HPEESOF_DIR/veriloga/hicum_l2p2l1.va` 版本舊，請用路線 A 流程（複製 PDK 的 .va 到工作目錄），比對 op 變數（`ic`、`gm`、`cbe`…）與 fT 曲線；先確認 ADS 能否編譯該 .va（編譯器對 `ddx`、`$simparam` 的支援）。
- **被動元件**：多半是 `.subckt` 內的運算式（`rsil`、`cap_cmim` 的 w、l、周長公式）：用同一套「運算式翻譯表＋子電路 `define`」即可，驗證用 Y 參數（R、C 隨頻率）。
- **其他 PDK**：流程（§1）不變；第 5 步的「全 op 變數比對」是最強的參數等價檢查，只要兩邊模型碼相同就能用。

## 14. 陷阱總表

| 陷阱 | 症狀 | 解法 |
|---|---|---|
| 直接執行 `hpeesofsim.exe` | 立刻結束，exit −1073741515 | 用 ADS Python 的 `CircuitSimulator` |
| ADS 網表 token 中有空白 | 解析錯誤 | 運算式去空白並加括號 |
| 內建 psp103 寫 `type=-1` | pmos 當 nmos，無警告 | `Gender=-1` |
| `version=103.11` | Id +12.9 %，多個參數被忽略 | 不要寫 version |
| ngspice DC 掃描沒 `save` op 變數 | 整條曲線是常數，誤差 100 % | `save @dev[var] …` |
| ngspice 預設 7 位輸出 | 誤差下限 ~1e-7 | `set numdgt=15` |
| ngspice `w` 格式 `:.12g` | 多出 1e-12 假誤差 | `repr(float)` |
| 1 H bias tee | Cgg@100 MHz 差 1.8e-4 | 知道它是量測假象；或加大 L |
| 子電路參數名 `as`、`ad` | 保留字風險 | 改名 `as_`… |
| 把 `.model` 當靜態卡片 | 幾何相依參數（dlq、lov、iginvlw、cfrw…）錯 | 保留運算式在 ADS 子電路內 |
| Windows cp950 | 讀 json 出現 UnicodeDecodeError | `encoding="utf-8"`、`PYTHONUTF8=1` |
| ngspice 端 openvaf 編譯探針模組當掉 | 無法直接探 ngspice 的 `$simparam("gmin")` | 以預設 1e-12 記錄；可改用較新的 openvaf 再試 |

## 15. 另一種情況：BSIM4 分段模型卡（GF180 實例）

GF180MCU 的 MOS（例如 `nfet_03v3`）不是 PSP，而是 **BSIM4**（`level=54`、`version=4.5`），ngspice 內建，不用編譯。PDK 沒有附 BSIM4 的 Verilog-A，所以**只有一條路：ADS 內建 BSIM4**（相當於本文的路線 B）。這個做法已在 GF180 課程第 0 章完成並驗證（姊妹專案 `chapters/00-ngspice-ads-report/ads_consistency/report.pdf` 第 7、8 節）。

**卡片長什麼樣**（`sm141064.ngspice` 的 `.lib nfet_03v3_t`）

- 不是一張卡，而是 **16 張分段卡**（`nfet_03v3.0` … `nfet_03v3.15`），各有自己的 `lmin/lmax/wmin/wmax`：L 分成 0.28–0.5–1.2–10–50 µm 四段，W 分成 0.22–0.5–1.2–10–100 µm 四段。ngspice 依實際的 L、W 自動挑卡。
- 每個參數除了本體值，還有長、寬、面積修正項（例如 `vth0`、`lvth0`、`wvth0`、`pvth0`），修正項的長度單位由 `binunit` 決定（這份卡是 2）。
- 外面有子電路包裝：真正的電晶體叫 `m0`，子電路帶入 `as/ad/ps/pd/nf/sa/sb/sd` 和統計參數（`par_vth`、`par_k`…）。
- 雜訊參數 `noia/noib/noic` 是運算式（引用 `fnoicor` 等參數），不是數字。

**搬進 ADS 的步驟**

1. 每張分段卡轉成一個 `model nfetN BSIM4`，參數名照 ADS 的 BSIM4 參數表（`itemdef.ael`）逐一對照。名稱不完全相同，例如 vth0 的修正項在 ADS 拼成 `Lvtho/Wvtho/Pvtho`（字母 o）。**對不到的參數一律中止轉換**，不能默默略過（GF180 這次 0 個）。`binunit` 原樣帶過去。
2. 用 `BinModel nfet_03v3` 依 Length／Width 選卡，範圍和 ngspice 的 `lmin..wmax` 完全相同。
3. 運算式先求值：`noia/noib/noic` 代入 `fnoicor=0` 時的數值；統計變異關掉（`sw_stat_mismatch=0`），只比 typical。
4. 子電路包裝照 §5 的檢查表重現：AD/AS/PD/PS 要帶進去；`nf` 是 BSIM4 原生的實例參數（GF180 用 `nf`，不像 IHP 用 `ng`）。
5. 驗證照 §10：先單顆（Id、gm、S 參數），再整個電路。

**GF180 的結果**（單顆在 LNA 偏壓、理想 bias tee）：Id 差 0.00009–0.00012 %、gm 差 0.00005–0.00006 %、3-port S 最大 0.015 dB（這部分來自 ngspice 匯出 S3P 的頻率格點，不是模型）。整顆 LNA 的 S 參數最多差 0.00014 dB；雜訊指數與 ngspice `.noise` 差 ≤ 0.063 dB。

**和 PSP 的差別，以及要多做的檢查**

| | PSP（IHP） | BSIM4 分段卡（GF180） |
|---|---|---|
| 尺寸效應 | PSP 方程式自己算，一張卡涵蓋所有尺寸 | 依 L、W 換卡，卡內再用長寬修正項 |
| 主要風險 | 子電路裡的運算式、`version` 閘、SOA 參數 | 參數名稱對照、分段邊界、`binunit` |
| 一致程度 | 約 1e-15（路線 A 是同一份原始碼） | 約 1e-6（兩邊各自的 BSIM4 實作） |
| 要多測的尺寸 | — | **每個分段至少一個尺寸**，加上**剛好落在邊界上的尺寸**（例如 L = 0.5 µm、W = 1.2 µm），確認兩邊挑到同一張卡（建議項目；GF180 第 0 章只測了 LNA 用到的尺寸） |

> BSIM4 兩邊的差距（約 1e-6）比 PSP 大，但仍遠小於允收門檻。可能來自兩個模擬器各自的 BSIM4 實作或版本細節；GF180 第 0 章判定通過，沒有再追原因。

---

# English

## 1. General flow (any device)

1. **Pin the sources.** Record PDK commit, model-card version, simulator versions (ngspice, ADS, SiMKit release). Copy the needed files into a snapshot (`work/pdk/`); scripts read only the snapshot.
2. **Read the wrapper.** The `.model` card is usually wrapped in a subcircuit. List what the wrapper does line by line: geometry (as/ad/ps/pd), `nf`/`mult` mapping, hard-wired parameters (`ngcon`, `delvto`, …), `.if` branches, extra R/C. **An ngspice `.model` may reference subcircuit parameters** (IHP: `dlq`, `lov`, `iginvlw`, `cfrw`, `rbulko`, …) — it is not a static card.
3. **Flatten only the corner scalars.** Evaluate the `.param`s of `.lib mos_tt` in Python and substitute them into the card; anything still depending on subcircuit parameters (`w l ng pre_layout`) becomes an ADS expression inside the **model inside the ADS subcircuit**.
4. **Generate the ADS netlist** (`define … end`): route A uses `PSP103VA` (the PDK .va compiled by ADS), route B the built-in `psp103`.
5. **Correctness check first (before looking at curves).** Same device, same bias: compare **all op variables** between ngspice and ADS (PSP exports 242, including the `lp_*` local parameters — equivalent to a parameter-by-parameter comparison of the flattened model). All `lp_*` equal ⇒ parameters, geometry expressions and temperature are right.
6. **Test matrix:** T1 single point, T2 DC sweeps, T3 small signal (S/Y), T4 real cases (see §10).
7. **Attribution.** On failure check *definition → environment → expression → parameter → version*, one factor at a time (§11). **Never tune parameters to match.**
8. **Record every warning** (ADS parse/flatten/compile) and the environment probe values in the json.

## 2. IHP worked example: exact commands

```powershell
# one command (~4 min; first run also compiles the Verilog-A, +~20 s)
powershell -ExecutionPolicy Bypass -File chapters\01-pdk-xschem\ads\run_ads_compare.ps1        # -ReuseNg reuses the ngspice results

# step by step (inside chapters\01-pdk-xschem\ads)
$env:HPEESOF_DIR = "C:\Program Files\Keysight\ADS2025_Update1"; $env:PYTHONUTF8 = "1"
$py = "$env:HPEESOF_DIR\tools\python\python.exe"           # ADS Python (numpy/scipy/matplotlib/keysight.ads.dataset)
& $py ng2ads_psp.py                                         # card + subckt -> netlists\<dev>_A.net / _B.net
& $py compare.py [--reuse-ng] [--quick]                     # runs ngspice (WSL) and ADS, compares, writes json/figures
# ngspice side (called by compare.py; standalone form)
wsl --cd "/mnt/d/clin/IHP-SG13G2 PDK-practice" -e bash -lc "python3 chapters/01-pdk-xschem/ads/ng_ref.py spec.json out.json"
```

ADS is driven through `keysight.edatoolbox.ads.CircuitSimulator().run_netlist(netlist, output_dir, verilog_dir=<work>/veriloga)` (`adsrun.py`) and results are read with `keysight.ads.dataset`. Running `hpeesofsim.exe` straight from a shell exits immediately with a missing-DLL code (−1073741515); use the Python wrapper, which sets up the environment.

## 3. Expression translation table (ngspice → ADS)

| ngspice | ADS netlist | Note |
|---|---|---|
| `'a*b'` (quoted expression) | `(a*b)` | drop quotes, **no blanks** (ADS splits tokens on blanks), wrap in parentheses |
| scalar `.param x = 1.2` | number, evaluated in Python | use `repr(float)`; same double arithmetic as ngspice |
| corner factors such as `sg13g2_lv_nmos_vfbo` | substituted, then multiplied | `vfbo='-0.94312*sg13g2_lv_nmos_vfbo'` → `-0.94312` |
| `.if (c) … .else … .endif` / `a ? b : c` | `(c) ? b : c` (verified, nestable) | e.g. `AS=((as_>1e-50) ? as_ : (odd ? A : B))` |
| `floor(floor(ng/2+0.501)*2+0.001) != ng` (odd/even ng) | unchanged | `floor`, `max`, `!=` exist in ADS |
| `max min abs sqrt exp` | same names | |
| `ln(x)` / `log(x)` | `ln(x)` / `log(x)` | ADS `log` is base 10, `ln` natural; check ngspice's `log` too (not used here) |
| `**` | `^` | |
| `1+-2.1e-8/w` | `1-2.1e-8/w` | avoid `+-` |
| `10u`, `0.13u`, `1meg` | `10e-6`, `0.13e-6`, `1e6` | **always emit exponent form**; do not rely on SPICE suffixes |
| `.subckt name d g s b w=… l=…` | `define name (d g s b)` + `parameters w=… l=…` + `end name` | defaults go in `parameters` |
| subckt params `as ad ps pd` | renamed `as_`… | reserved-word risk; the instance `AS=` … are model parameters |
| `.model n psp103va type=+1 …` | A: `model n PSP103VA type=1 …`; B: `model n psp103 Gender=1 …` | **built-in psp103 polarity is `Gender`**; `type=-1` is silently ignored (pmos becomes nmos) |
| `Nname d g s b model w=… nf=… mult=…` | `model:Nname d g s b W=… NF=… MULT=…` | ADS instance syntax `model:name` |
| `dta=trise` | A: instance `DTA=trise`; B: model `dta=trise` | built-in psp103 has no instance `DTA` (warns and ignores), so it goes into the model (inside the subckt, so it can see `trise`) |
| `.option temp=27 tnom=27 gmin=1e-12` | `Options Temp=27 Tnom=27 Gmin=1e-12` | see §8 |
| `.op` + `print @n.x[ids]` | `DC:DC1 DevOpPtLevel=2` → dataset `DC1.<module>.DC_DCOP` | module `PSP103VA` (A) / `psp103` (B); column names equal the VA op variables |
| `.dc vg 0 1.2 0.01` | `vgv=0.6`, `V_Source … Vdc=vgv`, `SweepPlan: pl1 Start=0 Stop=1.2 Step=0.01`, `DC:DC1 SweepVar="vgv" SweepPlan="pl1"` | sweep a VAR, not an instance parameter; the DCOP table has one row per sweep point |
| `.ac dec 40 1e6 1e12` | `SweepPlan: spp Start=1e6 Stop=1e12 Dec=40`, `S_Param:SP1 SweepVar="freq" SweepPlan="spp"` | frequencies 10^(k/40), identical to ngspice (241 points) |

## 4. Unit and case rules

- Everything in SI (m, F, A, V); keep the ADS `scale` option at 1. Do not mix `10 um` and `10e-6` styles.
- **IHP `w` is the total width**, `ng` is the finger count (w/ng per finger), `m` the parallel multiplier. The PSP instance takes `W=w NF=ng MULT=m` with the same meaning in ADS and ngspice — do not divide by ng yourself.
- ADS module/model type names are case sensitive (`PSP103VA` is the Verilog-A module, the built-in is `psp103`); parameter names were accepted in either case in this example (lower-case card, upper-case VA declarations).
- ngspice evaluates `w=10u` as `9.999999999999999e-06`, ADS as `1e-05` (1e-16 relative, harmless). When scripting, pass ngspice `repr(float)`, not `:.12g` (that gave a spurious 1e-12 error).
- Windows defaults to cp950: read json with `encoding="utf-8"` and set `PYTHONUTF8=1`.

## 5. Wrapper-reproduction checklist

- [ ] Geometry: write both ng-odd and ng-even branches of as/ad/ps/pd (T4 case 2a is ng=5, odd; T1, case 1, 2b are even) and verify both through `lp_*`/`ids`.
- [ ] `nf=ng`, `mult=m` (with m=2, ids, gm, cgg must double in both tools: ratio 2.0 vs 2.0 here).
- [ ] Hard-wired parameters: `ngcon=2`, `dta=trise`, `delvto=0`, `factuo=1`.
- [ ] Defaults: subckt defaults `trise=0 z1=0.34e-6 z2=0.38e-6 wmin=0.15e-6 pre_layout=1`.
- [ ] Card expressions that use subcircuit parameters (`dlq`, `lov`, `iginvlw`, `cfrw`, `rbulko`, `rwello`, `rjunso`, `rjundo`) stay inside the ADS subcircuit.
- [ ] Extra R/C, diodes, ESD: the IHP MOS subckt has none (`rfmode=1` switches to `PSPNQS103VA`); check other devices one by one.
- [ ] Branch with externally given `as` (>1e-50): implemented (`as_` parameter) but **not numerically verified in this round**.

## 6. Route A: Verilog-A (same model code)

1. Copy the PDK `psp103.va` and the `*.include` files it needs into the **work directory `veriloga/`** (`work/veriloga/`) and point ADS at it (`verilog_dir=` = environment variable `USER_VERILOGA_PATH`). **Do not** use `$HPEESOF_DIR/veriloga`: it contains an old 2005 `PSP.va` and files there are not compiled.
2. Module name `PSP103VA` (does not collide with the built-in `psp103`). Netlist: `model <name> PSP103VA …` + `<name>:inst …`; ADS finds and compiles the module when it meets an unknown device.
3. Compilation uses the MinGW gcc shipped with ADS (`tiburonda\tools\mingw64`); results are cached in `%USERPROFILE%\hpeesof\tiburonda-vams-model-cache`; first compile ~20 s, later runs reuse the cache. `discipline.h` is found in ADS' `tiburonda\verilogams\include`.
4. Compile/load warnings (all of them for this example):
   - `On parameter 'LEVEL': Attempt to assign real value to integer parameter. Rounded to the nearest integer.` (card `level=103.60` → 104; the VA never uses LEVEL, ngspice OSDI also shows 104; no effect)
   - `Aliasparam override detected: 'dta' is being overridden by 'DTA'.` (`dta` exists on model and instance, both 0; no effect)
   - plus `Capacitor/Inductor … is unusually large` (the ideal 1 F / 1 H bias tee; expected).
5. ADS warns about unknown card parameters (`not a valid parameter … Ignoring it`), so a clean route A (only the two warnings above) means all 371 card parameters are accepted by the VA (the SOA parameters `swsoa`, `vgs_max`, … really exist in the PDK VA).

## 7. Route B: built-in model and the version gate

- The built-in `psp103` comes from SiMKit (NXP); here `SiMKit release 5.7`. Syntax: `model <name> psp103 Gender=±1 level=… <params>`.
- **First pass the gate**: does hpeesofsim accept the whole card and which parameters are dropped? The IHP card has 371 (hv: 377) parameters and **only 7 are ignored**: `swsoa`, `vgs_max`, `vgd_max`, `vgb_max`, `vds_max`, `vdb_max`, `vsb_max` (safe-operating-area checks, no electrical effect); the instance `DTA` is ignored too (moved into the model). See `data/psp_param_diff.json`.
- **Version.** The ADS documentation says the built-in psp103 "simulates 103.11" and warns when `version` differs. **Measured behaviour differs**: without `version`, with `version=103.82` and with `version=103.6` the results are identical (Δids = 0) and match the 103.8.2 Verilog-A on all op variables (129 `lp_*` ≤ 1.2e-15, the rest ≤ 1.1e-10; the only outlier is the 5e-21 A noise-level gate tunnelling current igb, 5e-9 relative); with an explicit `version=103.11` ADS switches to an old parameter table (the warning names the model `psp103_simkit_release_4_0`), ignores 10 more parameters (`cfdo ctbo ctgo pscel pscelexp pscew st2vfbo stcto swedge swign`) and Id moves by +12.9 %. Conclusion: **the default (no `version`) is the new code (equivalent to 103.8.x); never write `version=103.11`.** (Measured for this card and this ADS build; re-test for other ADS versions.)
- Not exercised: NQS `pspnqs103`, self-heating `psp103t`.
- **Why the safe-operating-area (SOA) parameters are dropped**: the SOA check is not part of CMC-standard PSP. IHP added it to the 103.8.2 source as an extension (`psp103/Changelog`: "Introduce SOAcheck extension"; `` `ifdef SOAcheck `` in `PSP103_module.include`). The built-in psp103 is the standard code, so it does not know these 7 parameters. They only print warnings (`$strobe`) and change no electrical quantity; the PDK sets `.param SWSOA = 0`, so the check is off by default even in ngspice. Measured at VDS = 1.8 V > `vds_max` = 1.6 V: with `swsoa=1`, ngspice and route A both print `Vds=1.8 has exceeded Vds_max=1.6` and route B does not; all three give a terminal current of 380.6264 µA (`soa_check.py` → `data/soa_check.json`). **General rule for other PDKs**: sort every parameter route B ignores. Ones that only warn or are mere flags are acceptable; any that change electrical behaviour are not. If you need over-voltage warnings, use route A or build your own node-voltage check in ADS.

## 8. Environment pinning (temp / tnom / gmin / tr)

| Item | ngspice | ADS | Note |
|---|---|---|---|
| temperature | `TEMP=27` (log shows 27 / TNOM 27) | `Options Temp=27 Tnom=27` | probe: `$temperature` inside VA = 300.15 K |
| tnom | 27 | 27 (`$simparam("tnom")` = 300.15 K) | |
| gmin | 1e-12 (default) | `Gmin=1e-12`; `$simparam("gmin")` returns **1e-12** (also without the option; a control run with 1e-9 returns 1e-9, proving the option is honoured) | PSP's VA reads `$simparam("gmin",0.0)`; on the ngspice side the probe could not be run because openvaf crashed compiling the probe module, so the default value is assumed |
| model reference temperature | card `tr=27`, `trj=21` | same card values | `trj=21` is the junction reference temperature; identical on both sides is what matters |
| transient | none in this round; `tr` (rise time) not applicable | — | for transient work pin integration method and step on both tools separately |

Reusable probe: a 3-line Verilog-A module `V(o1) <+ $simparam("gmin",-1); V(o2) <+ $temperature;` loaded through resistors to ground, read the DC node voltages.

## 9. Measurement definitions (compare like with like)

- PSP `cgg` is the intrinsic capacitance (no overlap); total gate capacitance = `cgg + cgsol + cgdol`, compared with the AC-derived Cgg (14.1630 fF vs 14.1630 fF here).
- PSP `ids` excludes junction, gate and GIDL currents; terminal currents are compared separately via `ide`, `ige`, `ise`, `ibe`. ngspice `i(vd)` is the current from the + node through the source, i.e. −(current into the drain).
- Small signal exactly as `mos_quick.py`: two ideal voltage sources (ADS: 1 H / 1 F bias tee + 50 Ω ports); gm = Re(Y21)@1 MHz; Cgg = Im(Y11)/ω @100 MHz; fT where |h21| = |Y21/Y11| = 1, 1 MHz–1 THz at 40 points/decade; the interpolation must match (log-log vs ngspice `meas … when` linear differ by 0.045 %: 31.277 vs 31.291 GHz).
- **In ngspice DC sweeps `save` the op variables you want**, otherwise `@dev[var]` is the last point's value at every sweep point (we hit this: 100 % error). `set numdgt=15` gives full-precision output (default is 7 digits).
- The 1 H bias inductor shunts the gate with 1/(ωL): at 100 MHz this gives a ~1.8e-4 relative Cgg error (a measurement-circuit artifact; predicted 1/(ω²·L·Cgg) = 1.788e-4, measured 1.788e-4; with L = 1e4 H it drops to 1.8e-8). gm, fT and S-parameters are not affected.

## 10. Verification recipe and thresholds

| Test | Content | Route A acceptance | Route B |
|---|---|---|---|
| T0 | op variables / `lp_*` item by item (236 common variables per case, 129 of them `lp_*`; max relative difference 5e-9 = noise-level igb current, `lp_*` max 1.3e-15) | reference | reference |
| T1 | `sg13_lv_nmos w=10u l=0.13u ng=2`, VGS=VDS=0.6 V; plus m=2 | Id, gm < 0.01 % | report only |
| T2 | Id–VGS (lv: VDS 0.6; hv: VDS 0.85), Id–VDS family (VGS 0.4/0.6/0.8/1.0 V); only points with Id > 1 nA | Id, gm < 0.01 % | report only |
| T3 | S/Y 1 MHz–1 THz; S error in 0.1–100 GHz (elements with \|S\|>1e-3); gm, Cgg, fT | S ≤ 0.05 dB / 0.5°; fT < 0.5 % | report only |
| T4 | transplant cases 1 (hv), 2a, 2b (lv), all op variables | as T1 | report only |
| T5 | pmos sign check | reference | report only |

Absolute and relative errors are both stored (`data/ads_compare.json`). Summary (the json is authoritative):

| Case | Id (mA) | gm (mS) | fT (GHz, \|h21\|=1) | Id rel. err. A / B | gm rel. err. A / B | fT rel. err. A / B |
|---|---|---|---|---|---|---|
| T1 lv w=10u l=0.13u ng=2 | 0.257328 | 2.485762 | 31.2773 | 1.5e-15 / 1.3e-15 | 2.4e-15 / 2.6e-15 | 2.3e-9 / 2.3e-9 |
| T1 m=2 | 0.514656 | 4.971523 | 31.2773 | 1.5e-15 / 1.3e-15 | 2.6e-15 / 2.8e-15 | 1.1e-9 / 1.1e-9 |
| T4 case 1 hv | 3.960816 | 20.96270 | 10.9237 | 4.4e-16 / 4.4e-16 | 0 / 5.0e-16 | 7.5e-10 / 7.5e-10 |
| T4 case 2a lv ng=5 | 3.960905 | 22.66559 | 66.0259 | 1.1e-15 / 4.4e-16 | 1.5e-16 / 6.1e-16 | 9.0e-11 / 9.0e-11 |
| T4 case 2b lv ng=18 | 1.743490 | 22.66486 | 19.7160 | 2.4e-15 / 2.5e-15 | 2.4e-15 / 2.3e-15 | 3.7e-10 / 3.7e-10 |

- T2 maximum relative error (Id > 1 nA): A: Id 1.1e-10, gm 5.2e-7, gds 5.9e-7; B: Id 1.1e-10, gm 5.2e-7, gds 6.3e-5 (all in the low-current subthreshold region: ~1e-17 A absolute error over a small value); Id–VDS family ≤ 1.5e-12.
- T3: S-parameter difference ≤ 1.3e-8 dB / 9.2e-6° (0.1–100 GHz), gm(AC) 4e-13, fT ≤ 1.2e-7.
- All route-A criteria **PASS** with many orders of margin; route B has the same order of agreement.
- Against the existing `ch1_results.json` / `transplant.json`: fresh ngspice values agree (Id 257.328 µA, gm 2.485762 mS, Vth 434.4268 mV); the old fT 31.29148 GHz used linear interpolation and is reproduced with the same method (log-log gives 31.2773 GHz, 0.045 % apart: interpolation only).

## 11. Version-attribution recipe (A vs B)

1. ngspice vs A: same model code ⇒ the difference is the simulator (convergence, numerics, op definitions, environment). Here ≤ 1e-7 (subthreshold) / 1e-12 (normal).
2. A vs B: difference = ADS built-in version and parameter handling. Look at the ignored-parameter table first, then whether `lp_*` agree, and only then at electrical quantities. Here the 129 `lp_*` agree with ngspice to ≤ 1.3e-15 on both routes and the electrical quantities (ids, gm, cgg, vth) to ≤ 3e-15.
3. Try `version=` explicitly (§7); every "not a valid parameter" warning goes into the table together with the Id change it causes.
4. Change one factor at a time (definition, temp/tnom/gmin, expression, version) and rerun T1 after each.

## 12. pmos sign conventions

- ngspice and ADS both use real terminal voltages: pmos bias VGS, VDS are negative (−0.6 V here); the current sign follows the model (A, B and ngspice agree, T5 error 4e-16).
- The "magnitude only" convention of `mos_quick.py` is used for plots only, never for verification.
- Trap: built-in `psp103` needs `Gender=-1`; `type=-1` gives no warning, but the `ctype` op stays +1 and the pmos behaves as an nmos (Id off by 100 %, S off by 41 dB). The Verilog-A route uses `type=-1`.

## 13. Limitations and how to extend

- **Not covered:** `rfmode=1` (switches to `PSPNQS103VA`, gate resistance and NQS), `pre_layout=0` (the `pre_layout` parameter is kept live in the expressions but not verified), externally given `as/ad/ps/pd`, mismatch/stat models beyond the corner, noise (`tnoimod`, `.noise`), transient, self-heating, HBT (VBIC/HICUM) and passives.
- **Other MOS devices:** add a row to `DEVS` in `ng2ads_psp.py` (corner file, parm file, card name, polarity); pmos is already there and passes T5.
- **HBT:** the PDK ships a HICUM L2 Verilog-A; the one in `$HPEESOF_DIR/veriloga/hicum_l2p2l1.va` is older — use the route-A flow (copy the PDK .va into the work dir), compare op variables (`ic`, `gm`, `cbe`, …) and fT curves; first confirm ADS can compile the .va (compiler support for `ddx`, `$simparam`).
- **Passives:** mostly expressions inside `.subckt` (`rsil`, `cap_cmim` w/l/perimeter formulas): reuse the expression table and `define`; verify with Y-parameters (R, C versus frequency).
- **Other PDKs:** the flow (§1) is unchanged; step 5 (all op variables) is the strongest parameter-equivalence check whenever both tools run the same model code.

## 14. Pitfalls table

| Pitfall | Symptom | Fix |
|---|---|---|
| Running `hpeesofsim.exe` directly | exits at once, code −1073741515 | use ADS Python `CircuitSimulator` |
| Blanks inside an ADS netlist token | parse error | strip blanks, wrap expressions in parentheses |
| `type=-1` on built-in psp103 | pmos acts as nmos, no warning | `Gender=-1` |
| `version=103.11` | Id +12.9 %, extra parameters ignored | do not set `version` |
| ngspice DC sweep without `save` of op variables | flat curve, 100 % error | `save @dev[var] …` |
| ngspice default 7-digit output | error floor ~1e-7 | `set numdgt=15` |
| ngspice `w` formatted with `:.12g` | spurious 1e-12 error | `repr(float)` |
| 1 H bias tee | Cgg@100 MHz off by 1.8e-4 | know it is an artifact, or raise L |
| subckt parameter names `as`, `ad` | reserved-word risk | rename `as_`… |
| treating `.model` as a static card | geometry-dependent parameters (dlq, lov, iginvlw, cfrw…) wrong | keep expressions inside the ADS subcircuit |
| Windows cp950 | UnicodeDecodeError reading json | `encoding="utf-8"`, `PYTHONUTF8=1` |
| openvaf crash compiling the probe module (ngspice side) | cannot probe ngspice `$simparam("gmin")` | assume default 1e-12 and say so; retry with a newer openvaf |

## 15. The other case: binned BSIM4 cards (GF180 example)

The GF180MCU MOS devices (for example `nfet_03v3`) are not PSP but **BSIM4** (`level=54`, `version=4.5`), built into ngspice, so nothing needs compiling. The PDK ships no BSIM4 Verilog-A, so **there is only one route: ADS's built-in BSIM4** (route B in this guide's terms). This was done and validated in chapter 0 of the GF180 course (sister project, `chapters/00-ngspice-ads-report/ads_consistency/report.pdf`, sections 7 and 8).

**What the card looks like** (`.lib nfet_03v3_t` in `sm141064.ngspice`)

- Not one card but **16 binned cards** (`nfet_03v3.0` … `nfet_03v3.15`), each with its own `lmin/lmax/wmin/wmax`: four L bins at 0.28–0.5–1.2–10–50 µm and four W bins at 0.22–0.5–1.2–10–100 µm. ngspice picks the card from the actual L and W.
- Each parameter has a base value plus length, width and area terms (for example `vth0`, `lvth0`, `wvth0`, `pvth0`); `binunit` (2 in this card) sets the length unit of those terms.
- A subcircuit wraps it: the real transistor is `m0`, and the subcircuit passes `as/ad/ps/pd/nf/sa/sb/sd` and the statistical parameters (`par_vth`, `par_k`, …).
- The noise parameters `noia/noib/noic` are expressions (referring to `fnoicor` and others), not numbers.

**Steps into ADS**

1. Turn each binned card into one `model nfetN BSIM4`, mapping every parameter name against ADS's BSIM4 parameter table (`itemdef.ael`). The names are not all identical: the vth0 terms are spelled `Lvtho/Wvtho/Pvtho` in ADS (letter o). **Stop the conversion on any parameter that does not map**; never drop one silently (GF180: zero). Carry `binunit` over unchanged.
2. Use `BinModel nfet_03v3` to pick the card by Length/Width, with exactly ngspice's `lmin..wmax` ranges.
3. Evaluate expressions first: `noia/noib/noic` take their values at `fnoicor=0`; switch statistical variation off (`sw_stat_mismatch=0`) and compare typical only.
4. Reproduce the wrapper with the §5 checklist: pass AD/AS/PD/PS; `nf` is a native BSIM4 instance parameter (GF180 uses `nf`, unlike IHP's `ng`).
5. Verify with §10: one device first (Id, gm, S-parameters), then the whole circuit.

**GF180 results** (one device at the LNA bias, ideal bias tee): Id within 0.00009–0.00012 %, gm within 0.00005–0.00006 %, 3-port S within 0.015 dB at most (that part comes from the frequency grid of ngspice's exported S3P, not from the model). The whole LNA's S-parameters differ by at most 0.00014 dB; noise figure is within 0.063 dB of ngspice `.noise`.

**How it differs from PSP, and the extra checks**

| | PSP (IHP) | Binned BSIM4 (GF180) |
|---|---|---|
| Size effects | PSP's equations handle them; one card covers every size | Switch card by L and W, then length/width terms inside the card |
| Main risks | Expressions inside the subcircuit, the `version` gate, SOA parameters | Parameter-name mapping, bin boundaries, `binunit` |
| Agreement | About 1e-15 (route A runs the same source) | About 1e-6 (each simulator's own BSIM4 implementation) |
| Extra sizes to test | — | **At least one size per bin**, plus **sizes exactly on a boundary** (for example L = 0.5 µm, W = 1.2 µm), to confirm both pick the same card (a recommendation; GF180 chapter 0 tested only the LNA's sizes) |

> The BSIM4 gap (about 1e-6) is larger than PSP's but still far inside the acceptance limits. It may come from details of each simulator's BSIM4 implementation or version; GF180 chapter 0 passed it without chasing the cause further.
