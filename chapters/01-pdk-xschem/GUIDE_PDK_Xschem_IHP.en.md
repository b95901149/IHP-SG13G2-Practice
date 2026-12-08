# IHP SG13G2 PDK Device Tour, Transistor Transplant and Xschem Drawing (WSL)

> English translation of the Chinese original (GUIDE_PDK_Xschem_IHP.md), made with Claude. If anything differs, the Chinese version is authoritative.

> This chapter is the IHP version of Chapter 1 of the [GF180PDK Practice](https://b95901149.github.io/GF180PDK-Practice/?lang=en) course. The structure is the same: first get to know the PDK, then look up transistor parameters with one command, and finally draw a circuit in Xschem and run ngspice.
> There is one extra section, "Transistor transplant": we move the input transistor of the GF180 RX-5G LNA to the IHP process, and re-size and re-bias it.
>
> Audience: students who have taken "Introduction to Microwave Systems" but have little measurement or EDA experience.
> Every number in this chapter comes from `data/ch1_results.json`. You can regenerate them all with one command: `bash tools/run_all.sh`.
> Environment: IHP-Open-PDK commit `e73adb40` (v0.3.0-1152), ngspice 45.2, OpenVAF 23.5.0, Xschem 3.4.4, simulation temperature 27 °C, typical process corner (`mos_tt`).

| What you will learn | Section |
|---|---|
| Install the IHP PDK and let ngspice recognize the PSP103 transistor model (OSDI) | 1 |
| Which devices are in the PDK, and how to read their names | 2, 3 |
| Look up Id, gm, Cgg and fT with one command, and plot the sweep | 4 |
| How the same LNA transistor differs on GF180 and on IHP | 5 |
| Draw a testbench in Xschem and cross-check the results | 6 |
| Move the same model into ADS: how far apart are two simulators? | 7 |

---

## 1. Prepare the environment

### 1.1 Required software

| Software | Version | Purpose |
|---|---|---|
| WSL Ubuntu | 24.04 or later | All open-source tools run on Linux |
| ngspice | ≥ 42 (45.2 used here) | Circuit simulation; must support **OSDI** (loading compiled Verilog-A models) |
| OpenVAF | 23.5.0 | Compiles the PDK's Verilog-A models into `.osdi` files |
| Xschem | 3.4.4 or later | Schematic drawing |
| Python 3 | with numpy, matplotlib | Small tools for this chapter |
| IHP-Open-PDK | commit `e73adb40` | Process data: models, symbols, rules |

See [docs/INSTALL.en.md](../../docs/INSTALL.en.md) for installation details.

### 1.2 Why IHP needs one extra step: compiling the models

GF180 transistors use the BSIM4 model, which is built into ngspice, so they work as soon as the PDK is installed. The MOSFETs of IHP SG13G2 use the **PSP 103** model. It is released as Verilog-A source code, so you must first compile it into an `.osdi` file with OpenVAF, and ngspice loads that file when it starts. The git version of the PDK **does not include compiled files**, so you have to do it once yourself:

```bash
git clone https://github.com/IHP-GmbH/IHP-Open-PDK /root/IHP-Open-PDK     # or install with ciel
# Download OpenVAF 23.5.0 and put openvaf in /usr/local/bin
cd /root/IHP-Open-PDK/ihp-sg13g2/libs.tech/verilog-a
bash openvaf-compile-va.sh                  # produces 6 .osdi files under ../ngspice/osdi/
export PDK_ROOT=/root/IHP-Open-PDK PDK=ihp-sg13g2
cp $PDK_ROOT/$PDK/libs.tech/ngspice/.spiceinit ~/.spiceinit
```

`.spiceinit` is a setup file that ngspice reads every time it starts. The one shipped with the PDK loads 6 modules:

| Module | Used for |
|---|---|
| `psp103`, `psp103_nqs` | MOSFETs (lv / hv, nmos / pmos) |
| `r3_cmc` | Three-terminal resistor |
| `mosvar` | MOS varactor |
| `cap_cmomi`, `cap_cmomf` | Metal interdigitated capacitors |

![Environment check](img/t01_env_check.png)

### 1.3 Check that the models loaded

`tools/crosscheck.py` starts ngspice, lists the loaded devices, and looks for error messages such as `unknown device`. Result in this chapter: all 6 modules loaded, 0 lines of error messages.

![OSDI check](img/t05_osdi_check.png)

> If you see `unknown device`, nine times out of ten ngspice did not read `.spiceinit`. It only reads the one in the **current folder** and the one in your **home folder**.

---

## 2. What is in the PDK

### 2.1 What process is SG13G2

IHP SG13G2 is a 130 nm **SiGe BiCMOS** process. Besides ordinary CMOS, it has fast SiGe heterojunction bipolar transistors (HBTs), mainly used for millimeter-wave and high-speed communication. How it differs from GF180:

| Item | GF180MCU D | IHP SG13G2 |
|---|---|---|
| Node | 180 nm CMOS | 130 nm SiGe BiCMOS |
| Core NMOS | `nfet_03v3` (3.3 V, Lmin 0.28 µm) | `sg13_lv_nmos` (1.2 V, max 1.5 V, Lmin 0.13 µm) |
| High-voltage NMOS | `nfet_06v0` etc. | `sg13_hv_nmos` (3.3 V, Lmin 0.45 µm) |
| MOS model | BSIM4 (built into ngspice) | PSP 103 (OSDI, must be compiled) |
| Special devices | MIM capacitor, poly resistor | SiGe HBT `npn13G2`, MIM `cap_cmim`, `rsil` / `rppd` / `rhigh` resistors |
| Corner syntax | `.lib sm141064.ngspice typical` | `.lib cornerMOSlv.lib mos_tt` |

### 2.2 How to read device names

`sg13_lv_nmos`: **sg13** (process) + **lv** (low voltage, the 1.2 V core device; hv is the 3.3 V I/O device) + **nmos**.

**The size parameters are the easiest to get wrong:**

| Parameter | GF180 `nfet_03v3` | IHP `sg13_lv_nmos` |
|---|---|---|
| Width | `w` (total width) | `w` (**total width**) |
| Number of fingers | `nf` | **`ng`** (writing `nf` is ignored) |
| Parallel multiplier | `m` | `m` |

So the GF180 setting `w=100u l=0.28u nf=10 m=2` must be written on IHP as `w=100u l=… ng=10 m=2`.

### 2.3 The 47 symbols by category

`python3 tools/pdk_catalog.py` scans the PDK's Xschem symbol library `sg13g2_pr` and produces [pdk_catalog.md](pdk_catalog.md):

| Category | Count | Examples |
|---|--:|---|
| MOS | 8 | `sg13_lv_nmos`, `sg13_hv_pmos`, RF version `sg13_lv_rf_nmos` |
| HBT | 6 | `npn13G2`, `npn13G2l`, `npn13G2v` |
| Passive | 14 | `cap_cmim`, `rsil`, `rhigh`, `inductor` |
| ESD | 6 | `diodevdd_2kv`, `diodevss_4kv` |
| Diode | 4 | `dantenna`, `isolbox` |
| MOS capacitor | 3 | `moscap_n`, `sg13_svaricap` |
| BJT | 1 | `pnpMPA` |
| Pad | 1 | `bondpad` |
| Helper | 4 | Annotations for Xschem, not devices |

Note that `inductor` has only an electromagnetic (EM) model and no ngspice model. In the later LNA chapter you will build an equivalent circuit for the inductor yourself, the same as in the GF180 course.

---

## 3. Find the device you want quickly

### 3.1 Search with `pdk_catalog.py`

```bash
python3 tools/pdk_catalog.py find nmos 1.2v     # keyword search
python3 tools/pdk_catalog.py show sg13_lv_nmos  # show pins, parameters, model
```

![Find a device](img/t02_catalog_find.png)

### 3.2 The PDK's built-in test circuits

The PDK ships a whole set of test circuits in `libs.tech/xschem/sg13g2_tests/`, one for each kind of device. The fastest way to learn a device is to open its test circuit first and see how others wired it.

![Index of PDK test circuits](img/x01_pdk_tests_index.png)

![DC test circuit of the lv nmos](img/x02_pdk_test_lv_nmos.png)

In this chapter we run `dc_lv_nmos.sch` and `dc_hv_nmos.sch` **unchanged** as a reference for our own tools (Section 6.3).

---

## 4. Look up transistor parameters quickly

### 4.1 A single operating point

```bash
python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vgs 0.6 --vds 0.6
```

![mos_quick operating point](img/t03_mos_quick_op.png)

| Parameter | Value | How it is obtained |
|---|---|---|
| Id | 257.3 µA | op |
| Vth (constant-current method) | 374 mV | VGS at which Id reaches 100 nA × W/L |
| Vth (PSP model output) | 434 mV | op variable `vth` |
| Vdsat | 194 mV | op variable `vdss` |
| gm | 2.486 mS | AC small signal, same as the op value (error 0.000%) |
| gm/Id | 9.66 V⁻¹ | |
| Cgg | 14.16 fF | AC |
| fT | 31.3 GHz | AC, frequency where \|h21\| = 1 |

**Why are the two Vth values different?** Vth has no single definition. The model output is an internal parameter of the model; the constant-current method is the common measurement definition (the VGS at which Id reaches a given current). Both are listed to remind you: **when you compare Vth, always say which definition you used**.

**The op variable names of PSP are different from BSIM4.** An OSDI device is named like this in ngspice: `@n.xm1.nsg13_lv_nmos[gm]`. It starts with `n.`, not `@m.xm1.m0[gm]` as in GF180; even a PMOS starts with `n.`. Cgg must be computed as `cgg + cgsol + cgdol`, because PSP lists the gate overlap capacitances separately, and using `cgg` alone gives too small a value. `mos_quick.py` already handles all this.

### 4.2 Sweep the bias: Id, gm/Id and fT at a glance

```bash
python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vds 0.6 --sweep --png img/mos_sweep_sg13_lv_nmos.png
```

![Sweep command](img/t04_mos_quick_sweep.png)

![sg13_lv_nmos sweep](img/mos_sweep_sg13_lv_nmos.png)

For this 10 µm / 0.13 µm transistor at VDS = 0.6 V:

- The highest gm/Id is about 27.9 V⁻¹ (weak inversion).
- The highest fT is about **77 GHz**, at VGS = 1.13 V and Id = 3.48 mA. In the curves of Section 5, the highest fT of the GF180 `nfet_03v3` is about 21 GHz.

### 4.3 Try it yourself

1. Double `--w` to 20u (`--ng 4`). Do Id, gm and Cgg exactly double? What about gm/Id and fT?
2. Change `--l` to 0.26u. How much does fT drop?
3. Switch to `sg13_hv_nmos` (default L = 0.45 µm) and compare fT at VGS = 1.0 V.

---

## 5. Transistor transplant: move the GF180 LNA transistor to IHP

The input transistor M1 of the GF180 RX-5G LNA is `nfet_03v3 w=100u l=0.28u nf=10 m=2`, biased at VGS = 0.90 V, in a cascode structure with VDD = 1.8 V. The question: **if we move the same circuit architecture to IHP, how should we choose and adjust the transistor?**

> This is not a contest of which process is better: the two nodes are different (180 vs 130 nm), so they should not be compared directly. The goal is to get the same circuit architecture running on a new process, and to see clearly which parameters change.

### 5.1 Four comparison cases

| Case | Device | Method | VDS / VDD |
|---|---|---|---|
| 0 | GF180 `nfet_03v3` | Baseline. **Recomputed on the spot** with the same script and the same extraction method, not copied from old numbers | 0.85 V / 1.8 V (the actual VDS of M1 in the cascode) |
| 1 | IHP `sg13_hv_nmos` | Same W (100 µm × ng 10 × m 2), L set to the hv minimum 0.45 µm; adjust VGS so that Id equals case 0 | 0.85 V / 1.8 V |
| 2a | IHP `sg13_lv_nmos` | L = 0.13 µm; find W and VGS so that gm **and** Id both equal case 0 | 0.55 V / 1.2 V |
| 2b | IHP `sg13_lv_nmos` | Same gm, but raise gm/Id to 13 V⁻¹ (a lower-power bias); find W and VGS | 0.55 V / 1.2 V |

For lv devices the width of each finger is kept within 5 µm (common in RF, gives a smaller gate resistance), so `ng` is derived from the total width and not forced to 10.

```bash
python3 tools/transplant.py
```

![transplant output](img/t06_transplant.png)

### 5.2 Comparison table

(Id, gm and so on already include m = 2; data: [data/transplant_table.md](data/transplant_table.md))

| Item | 0 GF180 | 1 IHP hv | 2a IHP lv (same gm, same Id) | 2b IHP lv (gm/Id≈13) |
|---|---|---|---|---|
| W per device × ng × m | 100 × 10 × 2 | 100 × 10 × 2 | 21.7 × 5 × 2 | 87.8 × 18 × 2 |
| L (µm) | 0.28 | 0.45 | 0.13 | 0.13 |
| VGS (V) | 0.900 | 0.993 | 0.775 | 0.518 |
| Id (mA) | 3.961 | 3.961 | 3.961 | **1.743** |
| Vth constant-current / model (V) | 0.564／0.640 | 0.599／0.623 | 0.379／0.438 | 0.377／0.435 |
| Vdsat (V) | 0.244 | 0.300 | 0.289 | 0.156 |
| gm (mS) | 22.67 | 20.96 | 22.67 | 22.66 |
| gm/Id (V⁻¹) | 5.72 | 5.29 | 5.72 | 13.0 |
| gm/gds (intrinsic gain) | 24.9 | 34.6 | 15.8 | 16.4 |
| Cgg (fF) | 262 | 354 | **61** | 204 |
| fT (GHz) | 15.1 | 10.9 | **66.1** | 19.7 |
| Id/W (µA/µm) | 19.8 | 19.8 | 91.1 | 9.9 |
| VDD − 2·Vdsat (V) | 1.313 | 1.201 | 0.621 | 0.887 |

Notes: the Id of case 0 is 3.96 mA, not the 3.56 mA in the GF180 LNA file, because here VDS is fixed at 0.85 V and everything is recomputed. The headroom in the last row assumes the cascode M2 has the same size as M1 (Vdsat2 ≈ Vdsat1); the remaining voltage is the room available for the output swing.

![gm/Id vs Id/W](img/transplant_gmid.png)

![fT vs Id/W](img/transplant_ft.png)

> The curves use gm/(2π·Cgg), and the markers use \|h21\| = 1 from the AC simulation. Cgg includes the gate-to-bulk capacitance, while \|h21\| mainly sees only Cgs + Cgd, so the markers usually sit a little above the curves. The two fT definitions are different; use the same one when you compare.

### 5.3 How to read the table

1. **The hv device (case 1) is not an RF choice.** With the same width but L going from 0.28 to 0.45 µm, Cgg grows (354 fF) and fT is only 10.9 GHz, even lower than GF180. It is meant for 3.3 V I/O.
2. **The lv device can reach the same gm with a much smaller transistor (case 2a).** The total width drops from 200 µm to 43.5 µm, Cgg is only 61 fF, and fT reaches 66 GHz. The price is that the intrinsic gain falls to 15.8 (short channel, larger gds), and the headroom is only 0.62 V.
3. **gm/Id is the knob that trades current for area (case 2b).** For the same 22.7 mS, biasing at gm/Id = 13 V⁻¹ needs only 1.74 mA, a **56% current saving**. The price is a bigger transistor (Cgg 204 fF) and fT falling to 19.7 GHz, which is still higher than the GF180 baseline. For an LNA around 3.5 GHz this is usually the better starting point.
4. **The input match must be redone.** The input impedance of an LNA is mainly set by Cgs. The Cgg of GF180 is about 262 fF; for IHP 2a and 2b it is 61 fF and 204 fF, so the gate inductor and the source degeneration inductor must be redesigned. This is left for the later LNA chapter.
5. **Voltage limit.** The lv device is rated 1.2 V, maximum 1.5 V. The drain with an inductor load swings above VDD, so the VDS of the upper cascode transistor needs care; this is the main risk of the later LNA chapter. The PDK also has an RF version `sg13_lv_rf_nmos` (and the subcircuit option `rfmode=1`), which includes parasitics such as gate resistance in the model. Switch to it when you design RF circuits.

---

## 6. Draw a circuit in Xschem

### 6.1 Start

```bash
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/01-pdk-xschem/xschem"
export PDK_ROOT=/root/IHP-Open-PDK PDK=ihp-sg13g2
xschem tb_nmos_char.sch
```

The `xschemrc` in this folder first loads the PDK's xschemrc, so that the `sg13g2_pr` symbol library appears in the Insert dialog. Xschem 3.4.4 warns about one missing cheatsheet symbol (the PDK was written for version 3.4.8); you can ignore it.

### 6.2 The testbench

![Finished testbench](img/x03_tb_complete.png)

The wiring is the same as the nfet testbench in Chapter 1 of the GF180 course:

| Element | Setting |
|---|---|
| M1 | `sg13_lv_nmos`, `w=10u l=0.13u ng=2 m=1` |
| VG | Gate voltage, 0.6 V |
| VD | Drain voltage, 0.6 V |
| MODELS block | `.lib $::SG13G2_MODELS/cornerMOSlv.lib mos_tt` |
| NGSPICE block | `op` prints Id, Vth, Vdsat, gm, gds; then `dc VD 0 1.2 0.01 VG 0.3 0.9 0.1` sweeps the Id–VDS family of curves |

The drawing shortcuts and steps are the same as in the GF180 course; see [Sections 5.2–5.3 of Chapter 1 of the GF180 course](https://b95901149.github.io/GF180PDK-Practice/?lang=en#ch01).

### 6.3 Netlist, simulation and cross-check

Click **Netlist** to generate the netlist, then click **Simulate** to run it. M1 in the netlist looks like this:

![Netlist](img/t07_netlist.png)

![Id–VDS curves](img/x04_waves.png)

> Note: in the waveform window, type the node name as `i(id)`, not `id`. ngspice renames this vector when it stores it in the raw file.

**Computing the same number in different ways** is the best habit for both simulation and measurement:

| Comparison | A | B | Difference |
|---|---|---|---|
| This chapter's testbench vs `mos_quick.py` | 257.328 µA | 257.328 µA | 0.0000% |
| PDK `dc_lv_nmos.sch` (unchanged) vs `mos_quick.py` | 259.054 µA | 259.054 µA | 0.0001% |
| PDK `dc_hv_nmos.sch` (unchanged) vs `mos_quick.py` | — | — | 0.0002% |
| gm from AC vs gm from the model op | the four transplant cases | | 0.000% |
| Cgg from AC vs Cgg from the model op | cases 0, 2a, 2b | case 1 | 0.000% / 0.75% |

---

## 7. Cross-check with ADS: one model, two simulators

All the numbers so far come from ngspice. Can we trust them? The most direct test is to move **the same IHP model** into the commercial simulator Keysight ADS 2025, compute again at the same bias, and see how far apart the two are. This follows the GF180 course's chapter 0 (ngspice × ADS).

### 7.1 Why two routes

IHP's model source is PSP **103.8.2** (Verilog-A); the ADS documentation says its built-in `psp103` is 103.11. Compared directly, a difference could come from the simulator or from the model version, and you could not tell which. So we do both:

| Route | Model used in ADS | What it shows |
|---|---|---|
| A | ADS compiles the PDK's own `psp103.va` (the **same source code** as ngspice's OSDI) | Only simulator differences remain |
| B | ADS built-in `psp103`, with the PDK model-card parameters copied over | The usual commercial-PDK approach; simulator + model-version differences |

**Why should the two routes agree at all?** IHP did not invent its own transistor model. The SG13G2 MOS devices use the industry-standard **PSP 103** (a CMC standard model; the source is maintained by NXP / CEA-Leti). IHP did three things:

1. measured its own wafers and extracted a parameter set (the model card);
2. wrapped the card and the w, l, ng geometry formulas in a subcircuit (that is `sg13_lv_nmos`);
3. made a few small source changes (listed in the PDK's `psp103/Changelog`: the AD/AS/PD/PS area calculation, DTA/TRISE as instance parameters, flicker-noise naming, and a **new safe-operating-area check**).

So ngspice's OSDI, the Verilog-A that ADS compiles (route A) and the psp103 built into ADS (route B, code from NXP's SiMKit) are all implementations of **the same PSP equations**. Fed the same card in the same environment, they should give the same answer, and this section proves it with numbers. The only difference: route A runs IHP's modified code and knows every card parameter; route B runs the standard code, which lacks IHP's additions. In practice only the 7 safe-operating-area parameters are missing (see 7.4).

Where porting a model usually goes wrong (full method in [docs/MODEL_EXTRACTION_ngspice_to_ADS.md](../../docs/MODEL_EXTRACTION_ngspice_to_ADS.md)):

1. **The model card is not a fixed list of numbers.** IHP puts the card inside the subcircuit; some parameters are expressions of w, l and ng (e.g. `cfrw='2e-16/ng'`), and the source/drain areas depend on whether ng is odd or even. All of this must be translated to ADS syntax, not pre-computed.
2. **Same environment on both sides**: temperature 27 °C, Tnom 27 °C, gmin 1e-12.
3. **Compare like with like**: PSP's `cgg` excludes overlap capacitance and `ids` excludes junction currents; fT uses the same frequencies and interpolation as `mos_quick.py`.

```powershell
cd chapters\01-pdk-xschem\ads
.\run_ads_compare.ps1        # about 4-5 minutes; writes data\ads_compare.json and img\ads_vs_ngspice_*.png
```

### 7.2 Results

(Relative error = |ADS − ngspice| ÷ ngspice; the two numbers are route A / route B.)

| Case | Id (mA) | gm (mS) | fT (GHz) | Id error | gm error | fT error |
|---|---|---|---|---|---|---|
| Section 4 example: lv w=10u l=0.13u ng=2, VGS=VDS=0.6 V | 0.257328 | 2.485762 | 31.2773 | 1.5e-15 / 1.3e-15 | 2.4e-15 / 2.6e-15 | 2.3e-9 / 2.3e-9 |
| Same, m=2 | 0.514656 | 4.971523 | 31.2773 | 1.5e-15 / 1.3e-15 | 2.6e-15 / 2.8e-15 | 1.1e-9 / 1.1e-9 |
| Transplant case 1 (hv) | 3.960816 | 20.96270 | 10.9237 | 4.4e-16 / 4.4e-16 | 0 / 5e-16 | 7.5e-10 / 7.5e-10 |
| Transplant case 2a (lv, ng=5) | 3.960905 | 22.66559 | 66.0259 | 1.1e-15 / 4.4e-16 | 1.5e-16 / 6.1e-16 | 9e-11 / 9e-11 |
| Transplant case 2b (lv, ng=18) | 1.743490 | 22.66486 | 19.7160 | 2.4e-15 / 2.5e-15 | 2.4e-15 / 2.3e-15 | 3.7e-10 / 3.7e-10 |

Also: the largest Id error over the Id–VGS and Id–VDS sweeps is 1.1e-10; S-parameters over 0.1–100 GHz differ by at most 1.3e-8 dB and 9.2e-6°; all 129 internal PSP parameters agree to 1e-15. Every acceptance criterion for route A (Id, gm < 0.01 %; S ≤ 0.05 dB / 0.5°; fT < 0.5 %) passes, and route B passes them too. As an extra check at a point outside the test list (VGS = 0.61 V), a hand-written deck gives ADS 282.98507 µA and ngspice 282.9851 µA.

![ADS vs ngspice Id–VGS](ads/img/ads_vs_ngspice_idvg.png)

![ADS vs ngspice error](ads/img/ads_vs_ngspice_err.png)

> The two simulators differ only in the 15th digit: they solve **the same equations**, and what is left is floating-point rounding. ngspice + OSDI is as trustworthy as the commercial tool, provided the model and the environment really are the same.

### 7.3 Pitfalls we hit (all in the extraction guide)

| Pitfall | Effect | Fix |
|---|---|---|
| Built-in psp103 with `version=103.11` | Switches to older code; Id off by **12.9 %** | Leave version out (or use 103.82); then it matches 103.8.2 |
| pmos written as `type=-1` | ADS silently ignores it; the pmos becomes an nmos | Use `Gender=-1` in ADS |
| 1 H inductor as the bias tee | Cgg at 100 MHz off by 1.8e-4 (the inductor shunts the gate) | A measurement artifact, not a model difference; disappears with a larger L |
| ngspice DC sweep without `save` for op variables | gm etc. read as 0, looking like a 100 % error | `save @n.xm1...[gm]` before the sweep |
| Route B ignores 7 parameters (`swsoa` and six `v*_max`) | Only safe-operating-area warnings; I–V unaffected | See 7.4; listed in the parameter-diff table |

### 7.4 Safe-operating-area (SOA) parameters: the one thing route B lacks

The SOA check is something IHP added to PSP 103 (Changelog: "Introduce SOAcheck extension"). When it is on, the simulator prints a warning whenever a terminal-pair voltage goes past its limit, telling you the device may be overstressed. It **only warns; it changes no current or capacitance**.

| Parameter | Meaning | lv (1.2 V device) | hv (3.3 V device) |
|---|---|---|---|
| `swsoa` | switch (0 = off, 1 = on) | 0 | 0 |
| `vgs_max` | limit on the magnitude of Vgs | 1.6 V | 3.0 V |
| `vgd_max` | limit on the magnitude of Vgd | 1.6 V | 3.0 V |
| `vgb_max` | limit on the magnitude of Vgb | 1.6 V | 3.0 V |
| `vds_max` | limit on the magnitude of Vds | 1.6 V | 3.0 V |
| `vdb_max` | limit on the magnitude of Vdb | 1.6 V | 1.6 V |
| `vsb_max` | limit on the magnitude of Vsb | 1.6 V | 1.6 V |

(Values from the PDK model card; the same for nmos and pmos. The lv warning threshold of 1.6 V is a little above the 1.5 V maximum in Section 2's table: it is an "already too far" alarm, so still design to 1.5 V.) Note that `swsoa` defaults to **0**: the first line of `sg13g2_moslv_mod.lib` / `sg13g2_moshv_mod.lib` is `.param SWSOA = 0`, so **the check is off by default even in ngspice**.

Test: lv nmos (w=10u l=0.13u ng=2) at VGS = 0.6 V, VDS = 1.8 V (above 1.6 V).

| Simulator / route | swsoa = 0 | swsoa = 1 | Drain terminal current |
|---|---|---|---|
| ngspice (OSDI) | no message | `Vds=1.8 has exceeded Vds_max=1.6`, `Vdb=1.8 has exceeded Vdb_max=1.6` | 380.6264 µA |
| ADS route A | no message | the same two lines | 380.6264 µA |
| ADS route B | 7 lines of "not a valid parameter … Ignoring it" | the same; **no** warning | 380.6264 µA |

The current agrees to 10 digits in all three, with the check on or off. (This is the drain **terminal** current `i(vd)`. PSP's internal `ids` is 380.2975 µA; the missing 0.33 µA is GIDL and junction current at 1.8 V, a live example of 7.1's "compare like with like".)

How to turn it on:

- **ngspice**: add `.param SWSOA=1` after `.lib cornerMOSlv.lib mos_tt`.
- **ADS route A**: change `swsoa=0.0` to `swsoa=1.0` in the model line `ng2ads_psp.py` writes.
- **ADS route B**: not available. Use route A, or check node voltages against the table yourself after the run.

```powershell
cd chapters\01-pdk-xschem\ads
& "C:\Program Files\Keysight\ADS2025_Update1\tools\python\python.exe" soa_check.py   # writes data\soa_check.json
```

> Bottom line: for small-signal checks (I–V, S-parameters, fT) route B is entirely adequate. For large-signal design (PAs, oscillators, an LNA hit by a strong blocker) you want the simulator to flag over-voltage for you; use route A, or ngspice with `SWSOA=1`.

This section verifies only the standard MOS model (`rfmode=0`, pre-layout); the RF variant (`rfmode=1`), noise, HBTs and passives are left for later chapters.

## 8. Tips for beginners

1. **Run the PDK's own test circuits first.** If they run, your environment is fine; then if your own circuit fails, the problem is in your circuit.
2. **State the conditions for every number**: VGS, VDS, W/L/ng/m, process corner, temperature. The comparison table above could not be compared if the VDS row were missing.
3. **One quantity can have several definitions** (Vth, fT). Use the same one when you compare.
4. **Simulation is not measurement.** Everything here is typical corner, 27 °C, with no layout parasitics.

## 9. Command cheat sheet

| What you want | Command |
|---|---|
| Search devices | `python3 tools/pdk_catalog.py find <keyword>` |
| Show a device | `python3 tools/pdk_catalog.py show sg13_lv_nmos` |
| Look up an operating point | `python3 tools/mos_quick.py sg13_lv_nmos --w 10u --l 0.13u --ng 2 --vgs 0.6 --vds 0.6` |
| Plot a sweep | The line above plus `--sweep --png out.png` |
| GF180 reference | `python3 tools/mos_quick.py nfet_03v3 --pdk gf180mcuD --w 100u --l 0.28u --nf 10 --m 2 --vgs 0.9 --vds 0.85` |
| Transplant table | `python3 tools/transplant.py` |
| Regenerate everything in this chapter | `bash tools/run_all.sh` (or `make ch1`; `SKIP_SHOTS=1` skips screenshots, about 40 seconds) |

## 10. Common errors

| Symptom | Cause | Fix |
|---|---|---|
| `unknown device`, or the `sg13_lv_nmos` model is not found | ngspice did not read `.spiceinit`, or the `.osdi` files are not compiled yet | Run `openvaf-compile-va.sh`; put `.spiceinit` in your home folder or the simulation folder |
| Changed `nf` but nothing changed | The finger parameter on IHP is `ng` | Use `ng` |
| `@m.xm1.m0[gm]` cannot be printed | OSDI devices have different names | Use `@n.xm1.nsg13_lv_nmos[gm]` (look it up with ngspice `show`) |
| Cgg is smaller than expected | Only `cgg` was taken | Add `cgsol + cgdol` |
| `id` is not found in the waveform window | The name in the raw file is `i(id)` | Type `i(id)` |
| Results look odd after setting VDD to 1.8 V on an lv device | It exceeds the lv maximum of 1.5 V | Use 1.2 V for lv; use hv if you need 1.8 V or more |

---

*This course was made with the help of Claude Code: Opus 5.5 wrote the plan and this text, Fable 5.2 reviewed the plan, and Sonnet 5.5 wrote and ran the simulation scripts. All numbers can be reproduced with `tools/run_all.sh`.*
