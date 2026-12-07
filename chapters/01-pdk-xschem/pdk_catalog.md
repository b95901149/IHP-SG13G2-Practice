# IHP SG13G2 元件目錄（精簡版）

PDK commit `e73adb404573`（v0.3.0-1152-ge73adb40），來源：`libs.tech/xschem/sg13g2_pr`，共 47 個符號。
大類：MOS／HBT／被動／ESD／其他；電壓為標稱值（lv 最大 1.5 V）。

| 元件 | 大類 | 電壓 | 說明 |
|---|---|---|---|
| `annotate_bip_params` | 輔助 |  | Xschem 用：在圖上標註 BJT op 值（非元件） |
| `annotate_fet_params` | 輔助 |  | Xschem 用：在圖上標註 FET op 值（非元件） |
| `bondpad` | Pad |  | 接合墊（含寄生 RC 子電路） |
| `cap_cmim` | 被動 |  | MIM 電容（≈1.5 fF/µm²），線性好，RF 匹配首選 |
| `cap_cmomf` | 被動 |  | 金屬指叉式 MOM 電容（OSDI 模型 cap_cmomf） |
| `cap_cmomi` | 被動 |  | 金屬指叉式 MOM 電容（OSDI 模型 cap_cmomi） |
| `cap_cpara` | 被動 |  | 寄生電容（子電路 cparasitic） |
| `cap_rfcmim` | 被動 |  | RF 用 MIM 電容（含寄生子電路） |
| `dantenna` | 二極體 |  | 天線效應保護二極體（N） |
| `diodevdd_2kv` | ESD |  | ESD 二極體（接 VDD，2 kV HBM） |
| `diodevdd_4kv` | ESD |  | ESD 二極體（接 VDD，4 kV） |
| `diodevss_2kv` | ESD |  | ESD 二極體（接 VSS，2 kV） |
| `diodevss_4kv` | ESD |  | ESD 二極體（接 VSS，4 kV） |
| `dpantenna` | 二極體 |  | 天線效應保護二極體（P） |
| `gallery` | 輔助 |  | 元件總覽頁（子電路符號） |
| `inductor` | 被動 |  | 螺旋電感（單層，只有 EM/s2p 模型，無 ngspice 模型） |
| `inductor3` | 被動 |  | 三繞組螺旋電感（只有 EM 模型） |
| `isolbox` | 二極體 |  | 深 N 井隔離盒（寄生二極體模型） |
| `moscap_n` | MOS 電容 | 1.2 V | NMOS 閘極電容（可當變容器） |
| `moscap_p` | MOS 電容 | 1.2 V | PMOS 閘極電容 |
| `nmoscl_2` | ESD |  | ESD 箝位 NMOS（2 kV 版） |
| `nmoscl_4` | ESD |  | ESD 箝位 NMOS（4 kV 版） |
| `npn13G2` | HBT |  | SiGe HBT（fT/fmax ≈ 350/450 GHz），4 腳（C B E 與基板），VBIC |
| `npn13G2_5t` | HBT |  | npn13G2 的 5 腳版（多一個溫度節點 dt） |
| `npn13G2l` | HBT |  | 低壓/低 BVceo 版 HBT（較高 fT） |
| `npn13G2l_5t` | HBT |  | npn13G2l 的 5 腳版 |
| `npn13G2v` | HBT |  | 高壓版 HBT（較高 BVceo） |
| `npn13G2v_5t` | HBT |  | npn13G2v 的 5 腳版 |
| `ntap1` | 被動 |  | N 井接點（基板/井接觸電阻模型） |
| `ntap1_ring` | 被動 |  | 環形 N 井接點 |
| `pnpMPA` | BJT |  | 寄生垂直 PNP（能隙參考、溫度感測） |
| `ptap1` | 被動 |  | P 基板接點 |
| `ptap1_ring` | 被動 |  | 環形 P 基板接點 |
| `rhigh` | 被動 |  | 高阻 poly 電阻（≈1.3 kΩ/□） |
| `rppd` | 被動 |  | P+ poly 電阻（≈250 Ω/□） |
| `rsil` | 被動 |  | 矽化 poly 電阻（≈7 Ω/□，低阻） |
| `schottky_nbl1` | 二極體 |  | 蕭特基二極體 |
| `sg13_hv_nmos` | MOS | 3.3 V | 高壓 NMOS（Lmin 0.45 µm），I/O、開關；不適合 RF |
| `sg13_hv_pmos` | MOS | 3.3 V | 高壓 PMOS（Lmin 0.4 µm） |
| `sg13_hv_rf_nmos` | MOS | 3.3 V | 高壓 NMOS 的 RF 版 |
| `sg13_hv_rf_pmos` | MOS | 3.3 V | 高壓 PMOS 的 RF 版 |
| `sg13_lv_nmos` | MOS | 1.2 V | 低壓 NMOS（Lmin 0.13 µm），類比/RF 首選；PSP103 |
| `sg13_lv_pmos` | MOS | 1.2 V | 低壓 PMOS（Lmin 0.13 µm） |
| `sg13_lv_rf_nmos` | MOS | 1.2 V | 低壓 NMOS 的 RF 版（含閘極電阻/寄生，Lmin 0.72 µm 預設），或 lv_nmos 加 rfmode=1 |
| `sg13_lv_rf_pmos` | MOS | 1.2 V | 低壓 PMOS 的 RF 版 |
| `sg13_svaricap` | MOS 電容 | 3.3 V | MOS 變容器（hv varactor） |
| `sub` | 輔助 |  | 基板標籤（非元件） |
