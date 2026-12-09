# A 3.5 GHz LNA in IHP SG13G2: From an ngspice Netlist to 15 Process Corners (WSL)

> English translation of the Chinese original (GUIDE_LNA_Design_IHP.md), made with Claude. If anything differs, the Chinese version is authoritative.

> This chapter is the IHP version of Chapter 3 (LNA design) of the [GF180PDK Practice](https://b95901149.github.io/GF180PDK-Practice/?lang=en) course. It also absorbs the former "Chapter 0: starting from an ngspice netlist".
> The GF180 LNA ran 3.3 V devices at 1.8 V; the IHP version uses the **1.2 V `sg13_lv_nmos`** (0.13 µm gate length). It is the same inductively degenerated cascode architecture, in the same band, 5G NR n78 (3.3–3.8 GHz).
> This is the second step of porting the RX-5G receiver (ch2–ch5): ch4 connects this LNA to the mixer, and ch5 draws it into the full-chip layout.
>
> Audience: students who have taken "Introduction to Microwave Systems" but have little measurement or EDA experience.
> Every number in this chapter comes from `data/ch3_results.json` and `data/hbt_compare.json`; running `bash tools/run_all.sh` in WSL regenerates all of them (including the optimisation; a sub-agent measured about 100 seconds).
> Environment: IHP-Open-PDK commit `e73adb40`, ngspice 45.2 + OSDI (PSP103), Python 3 (there is no scipy inside WSL, so the optimiser is hand-written).

| What you will learn | Section |
|---|---|
| The spec table and "how each row is measured" | 1 |
| The pad and ESD are part of the LNA: a fixed input load | 2 |
| When the PDK has no inductor model, how to build `spiral.py` from the pcell formula | 3 |
| Can 1.2 V stack two transistors? The headroom budget | 4 |
| **A noise-simulation trap**: PSP103 noise is 0 under OSDI | 5 |
| Hand-calculation starting point, the gap between formula and simulation, numerical optimisation | 6 |
| Typical result: S11, S21, NF, μ, noise budget | 7 |
| 15 process corners and inductors ±10% | 8 |
| Linearity (IIP3) and SOA: is 1.2 V enough under large signals | 9 |
| Side note: SiGe HBT `npn13G2` vs MOS | 10 |

---

## 1. Specification and architecture

### 1.1 Spec table (how each row is measured is written in the row)

The specs follow the GF180 version, with the difference that **every row includes the pad and ESD** (section 2), and each row says how it is measured.

| Item | Target | How it is measured |
|---|---|---|
| S11 | ≤ −10 dB (3.3–3.8 GHz, typical and 15 corners) | ngspice `.sp`, 50 Ω ports |
| NF | ≤ 2.5 dB @ 3.5 GHz (typical) | noise output of `.sp` (cross-checked with `.noise`, see 5.3) |
| S21 | ≥ 15 dB @ 3.5 GHz | `.sp` |
| Stability | μ > 1 (0.1–20 GHz) | μ computed from the S matrix |
| IIP3 | reported value | two-tone transient (9.1) |
| SOA | every terminal voltage ≤ 1.5 V; `SWSOA=1` (model threshold 1.6 V) with zero warnings | summarised by `tools/sim.py --swsoa` |

"15 corners" = `mos_{tt,ss,ff,sf,fs}` × {−40, 27, 85 °C}. The resistor, capacitor and HBT corners follow the MOS corner (ss pairs with wcs, ff with bcs). This is handled by `tools/sim.py`, built in ch2.

### 1.2 Architecture: inductive source degeneration + cascode

```
RF pad ──┬─ ESD(diodevdd/diodevss) ─ Cin(rfcmim) ─ Lg ─┬─ M1 gate          VDD
         │                                            Cex                  │
   (pad capacitance)                                    │             Ld ‖ Cd
                                                  M1 source ─ Ls ─ GND     │
                         M2 (cascode, gate at VDD) source = M1 drain    M2 drain ─ Cout(rfcmim) ─┬─ OUT (50 Ω)
                                                                                                 Cm
```

The reasons for this architecture are the same as in GF180 chapter 3: `Ls` produces a **noiseless real part** to match 50 Ω, and `Lg` tunes the input to resonance; the cascode transistor `M2` isolates output from input (less Cgd feedback, better stability) and also holds the drain voltage of `M1` fixed.

M1 uses the ordinary `sg13_lv_nmos` pcell (`rfmode=0`) and **not** the `rfnmos` pcell: ch2 confirmed that LVS treats rfnmos as a different device class. The bias is a diode-connected replica of the same device type (a current mirror, ratio 86:8) plus a 20 kΩ resistor to the gate; the reference current is an ideal current source for now, and the real bias circuit is built in ch4.

---

## 2. A fixed input load: the pad and ESD are part of the LNA

The LNA input connects directly to a pad, and a pad always has ESD diodes. The capacitance of these two items cannot be ignored at 3.5 GHz, and it **will not change at ch5 layout either**, so we compute it first and write it into `ch3_results.json["input_load"]`; the LNA optimisation carries it from the start (`tools/input_load.py`).

### 2.1 ESD diodes: simulate the PDK model directly

The PDK has the fixed-size `diodevdd_2kv` (pad → VDD) and `diodevss_2kv` (VSS → pad); the models are in `sg13g2_esd.lib`. The pad is at 0 V DC (a DC-blocking capacitor follows) and VDD = 1.2 V:

| Device | Bias | Capacitance at 3.5 GHz | Model series resistance |
|---|---|---|---|
| `diodevdd_2kv` | reverse 1.2 V | 21.7 fF | 8.3 Ω |
| `diodevss_2kv` | zero bias | 33.0 fF | 5.7 Ω |

### 2.2 Pad capacitance: the model is empty, so we calculate by hand

ch2 already found that the ngspice model of `bondpad` is an empty shell (capacitance 0). So we calculate it ourselves from the layer thicknesses in the process documentation. The PDK default pad is an octagon of 80 µm diameter, stacked from TopMetal2 down to Metal3:

- Area term: C = ε_ox·A / h, with A = 5302 µm² and h = 2.92 µm from Metal3 to the substrate → **62.6 fF**
- Fringe term: with the empirical formula ε_ox·1.40·(t/h)^0.222·perimeter → **17.2 fF**
- Total oxide capacitance **79.8 fF**

But below the pad is not an ideal ground; it is a resistive silicon substrate (50 Ω·cm). Treating the substrate as Rsi ‖ Csi (Rsi ≈ 3.0 kΩ, Csi ≈ 17 fF, estimated with a disc approximation) in series with the oxide capacitance, the **equivalent parallel capacitance at 3.5 GHz is only 15.7 fF, with about 4.6 kΩ of parallel loss added**. The simulation uses the full "oxide capacitance + substrate network", not the equivalent value.

### 2.3 Combined effect on the 50 Ω match

| Item | Value |
|---|---|
| Total shunt capacitance (3.5 GHz equivalent) | 70.4 fF |
| Equivalent shunt resistance | ≈ 4.5 kΩ (mostly substrate loss under the pad) |
| Shunt susceptance | 1.55 mS |
| S11 with an ideal 50 Ω core behind it | −28.2 dB |

Looking at S11 alone, −28 dB seems to matter little; but it means the LNA core must "look like" 49.7 − j3.8 Ω rather than 50 Ω, and `Lg` has to be re-tuned. The 4.5 kΩ shunt loss is also a noise source (the "other" in the section 7 noise budget).

### 2.4 The DC-blocking capacitors use `rfcmim`

The decision from ch2 section 9: series capacitors on the RF path use `rfcmim` (three terminals; the model includes capacitance and resistance to the substrate), and bypass and decoupling use `cmim`. The input blocking capacitor `Cin` is a 60 × 60 µm `rfcmim`, and the output `Cout` is also an `rfcmim`.

---

## 3. `spiral.py`: the PDK gives no inductor model, so we build one

IHP's ngspice model list has **no inductor**. The GF180 version wrote an analytic `spiral.py` itself; the IHP version has a better starting point: the `inductor2` pcell itself carries estimation formulas for L and R.

### 3.1 L and R_dc: use the pcell formula directly

`lEstim` / `rEstim` at `inductors_code.py:72-73` call `inductor_L` in `callbacks/inductor_cb.tcl` (the modified Wheeler formula of Mohan et al., 1999). `spiral.py` copies this formula, and we ran the PDK's Tcl code directly with `tclsh` to compare 5 geometries: **the relative error is ≤ 4×10⁻¹⁶**, that is, identical.

One side finding: the default values in the pcell parameter table (33.303 pH / 577.7 mΩ) are **old constants**; putting the same default geometry into the formula gives 35.24 pH / 589.6 mΩ. Do not use the default values shown in KLayout directly.

### 3.2 Two things the pcell formula does not provide

The pcell formula gives only the DC L and R. At 3.5 GHz there is also:

1. **Skin effect**: TopMetal2 is 3 µm thick, the skin depth at 3.5 GHz is about 1.3 µm, and the AC resistance is 2.27 times the DC value. A two-section R-L ladder network is fitted to R(f), leaving the DC L unchanged (`img/inductor_skin_fit.png`).
2. **Capacitance and loss to the substrate**: the coil metal area × the TopMetal2-to-substrate capacitance per unit area, in series with a substrate Rsi ‖ Csi, split into two halves hung at the two ends (π model).

### 3.3 Two netlists

| Purpose | Form |
|---|---|
| Simulation | π-model `.subckt` (ladder network + substrate network at both ends) |
| LVS | one line `L… inductor w= s= d= nr_r=`, the same as ch2's `lvs_netlist.py` |

### 3.4 The three inductors used in this chapter

| Inductor | Geometry (`inductor2`) | L_dc | R @ 3.5 GHz | Q @ 3.5 GHz | Self-resonant frequency | Outer diameter |
|---|---|---|---|---|---|---|
| Lg | w=10 µm, s=2.1 µm, d=226.39 µm, 3 turns | 4.51 nH | 14.0 Ω | 7.7 | 9.5 GHz | ≈ 295 µm |
| Ls | w=12 µm, s=2.1 µm, d=132.1 µm, 1 turn | 0.32 nH | 1.05 Ω | 5.7 | 82 GHz | ≈ 156 µm |
| Ld | w=10 µm, s=2.1 µm, d=217.33 µm, 3 turns | 4.30 nH | 12.7 Ω | 8.0 | 9.9 GHz | ≈ 280 µm |

![Inductor Q and L versus frequency](img/inductor_q_l.png)

Q is only 6–8, and is one of the leading characters in the noise budget later. These substrate parameters are **estimates, not extracted values**; real electromagnetic verification (openEMS) is listed under ch6.

---

## 4. Can 1.2 V stack two transistors?

The plan's biggest worry is whether stacking two MOS at 1.2 V leaves enough headroom (`tools/headroom.py`). Operating point at tt, 27 °C:

| | Vgs | Vds | Vdsat (≈ 2Id/gm) | Margin Vds − Vdsat |
|---|---|---|---|---|
| M1 | 0.575 V | 0.51 V | ≈ 0.18 V | 0.33 V |
| M2 | 0.69 V | 0.68 V | ≈ 0.24 V | 0.44 V |

Node voltages: M1 source 0.002 V, M1 drain 0.51 V, M2 drain 1.19 V (the load is an inductor, so the DC drop is almost 0). The worst margin over the 15 corners is 0.28 V for M1 and 0.36 V for M2. Another definition (gds rising to 2 times its value at Vds = 1 V) gives a knee voltage of 0.195 V for M1, also far below 0.51 V.

![headroom](img/headroom.png)

Conclusion: **the 1.2 V cascode fits, and the fallback in §6 of the plan is not needed** (single stage + resistive feedback, or a 1.5 V supply). The real voltage limit is not at DC but in the large-signal swing at the M2 drain (section 9).

---

## 5. A noise-simulation trap: PSP103 noise is 0 under OSDI

### 5.1 What happened

While building the HBT comparison table (section 10), the sub-agent found that the MOS NFmin was unreasonably good. We checked with the simplest circuit: one `sg13_lv_nmos` with a 1 kΩ load, the load resistor set noiseless (`noisy=0`), and ran `.noise`:

```
noise v(o) Vg lin 3 1e9 3e9
onoise_spectrum = 0, 0, 0
```

The output noise is **exactly 0**. That is, in our environment (ngspice 45.2 + `psp103.osdi` compiled by OpenVAF 23.5) the MOS produces no noise at all; the HBT uses ngspice's built-in model, and its noise is normal.

### 5.2 Cause (presumed) and what we do about it

OpenVAF 23.5 produces the OSDI 0.3 interface, and this version has **no noise interface**; noise was added in OSDI 0.4 (OpenVAF-reloaded). The model card itself is fine (the thermal noise coefficient `fnt` uses its default of 1).

Switching compilers means downloading a new executable, which this chapter does not do; we use an **external noise model** instead:

- Channel thermal noise: i_n² = 4kTγ·gm. Implemented as a noise resistor Rn = 1/(γ·gm) in series with a 0 V measurement voltage source, then a current-controlled current source `F… d s Vsn 1` copies this noise current between drain and source. gm is obtained from one `.op` run beforehand (computed separately for each corner).
- Gate resistance: a real (noisy) resistor Rg = R□·W_f / (3·L·ng), with R□ = 7 Ω/□ (silicided poly), giving 0.63 Ω for M1.
- Induced gate noise and flicker noise are **ignored** (flicker noise is unimportant at 3.5 GHz).

γ is taken as 1 (a common value for short channels), and γ = 2/3 and 1.5 are reported as sensitivity. These elements exist only in the simulation netlist, not in the LVS netlist.

> This is the most important lesson of the chapter: **however good the numbers from a simulator look, check them once with a small circuit whose answer you know**. Without finding this, the NF would contain only passive-component noise and look much better than reality.

### 5.3 Verifying the NF measurement

| Check | Result |
|---|---|
| Matched 6 dB attenuator (pure resistors) | `.sp` NF 6.00006 dB, theory 6.00005 dB |
| Same LNA, NF computed from source noise with `.noise` | 2.08 dB (T = 300 K) / 2.23 dB (T₀ = 290 K), `.sp` gives 2.00 dB |

The 0.1–0.2 dB difference between `.noise` and `.sp` comes mainly from the reference temperature (the NF definition uses 290 K, the simulation runs at 27 °C = 300 K). The spec table of this chapter uses the `.sp` numbers.

---

## 6. From hand calculation to optimisation

### 6.1 Textbook formulas

Two formulas for the inductively degenerated LNA:

- Real part of input impedance Re(Zin) ≈ ω_T·Ls → must equal 50 Ω
- Resonance ω₀² = 1 / [(Lg + Ls)·Cgs]

First take the M1 parameters from `.op` (`tools/lab.py`), W = 540 µm, Id = 5 mA:

| gm | Cgg | f_T | Ls (hand) | Lg (hand) |
|---|---|---|---|---|
| 65.7 mS | 164 fF | 64 GHz | 0.125 nH | **12.5 nH** |

If a 12.5 nH on-chip inductor has Q = 8, its series resistance at 3.5 GHz is about 34 Ω, and this one part alone raises the NF by more than 2 dB. The hand-calculated starting point itself shows that "following the formula fails the spec".

### 6.2 Numerical optimisation

Python in WSL has no scipy, so `tools/opt.py` contains a hand-written bounded Nelder–Mead: the variables are W1, Id, Lg, Ls, Ld, Cd, Cout, Cex, Cm, and the objective adds up weighted violations of S11 (over the whole band), S21, NF and μ. With 6 restarts and 1308 simulations in total, the cost went from 130 down to 0.386.

Inductors are not free continuous values: each inductor first fixes a "turns + line width" class, then the outer diameter d is solved for the target L and rounded to 0.01 µm (the pcell grid). Ld started as 2 turns, 12 µm wide, needing a 520 µm outer diameter, which is too large, so it was changed to 3 turns, 10 µm and re-optimised.

The final component values:

| Component | Value |
|---|---|
| M1 | W = 258 µm (86 fingers × 3 µm), L = 0.13 µm |
| M2 | W = 132 µm (44 fingers) |
| Id | 4.31 mA (tt27), 3.99–4.74 mA over 15 corners |
| Lg / Ls / Ld | 4.51 / 0.32 / 4.30 nH (table 3.4) |
| Cin | `rfcmim` 60 × 60 µm |
| Cex | 9.5 fF (`cmim` 3.6 µm) |
| Cd | 108 fF (`cmim` 8.44 µm) |
| Cout | 335 fF (`rfcmim` 14.89 µm) |
| Cm (output shunt) | 118 fF (`cmim` 8.8 µm) |

### 6.3 The gap between formula and simulation

The optimiser chose an **M1 half the size of the hand calculation** (258 vs 540 µm), a **much larger Ls** (0.32 vs 0.125 nH) and a **much smaller Lg** (4.5 vs 12.5 nH).

Putting the final values back into the 6.1 formulas: gm/Cgg corresponds to an f_T of about 82 GHz, and ω_T·Ls is about 140 Ω, far above 50 Ω. But the simulated S11 is −13.5 dB. That is, **at this design point the textbook formula can no longer describe the input impedance**: Cgd feedback through the cascode node, Cex, the shunt network of pad and ESD, and the parasitic capacitance of the inductors themselves all change both the real and imaginary parts.

This is exactly the conclusion of the "formula vs. simulation" section in GF180 chapter 3: use the formula to decide **where to start** and **which direction each knob moves**, and leave the final numbers to simulation. Exercise 2 asks you to take this gap apart yourself.

---

## 7. Typical result (tt, 27 °C)

![S11, S21, NF](img/s11_s21_nf.png)

| Item | Spec | Result | |
|---|---|---|---|
| S11 (worst over 3.3–3.8 GHz) | ≤ −10 dB | **−13.5 dB** (centre −17.9 dB) | ✅ |
| S21 @ 3.5 GHz | ≥ 15 dB | **17.5 dB** (lowest in band 15.5 dB) | ✅ |
| NF @ 3.5 GHz | ≤ 2.5 dB | **2.00 dB** (γ = 1) | ✅ |
| μ (minimum over 0.1–20 GHz) | > 1 | 1.00001 (at the 0.1 GHz endpoint); 2.05 at 3.5 GHz | ✅ |
| Id | ≤ 6 mA | 4.31 mA (5.2 mW) | ✅ |

![S11 Smith chart](img/smith_s11.png)

**Read the minimum of μ carefully**: 1.00001 occurs at 0.1 GHz, where S21 and S12 both approach 0, so μ naturally approaches 1⁺; it does not mean the circuit is "close to oscillating", but neither can we claim a stability margin from it. In the band μ = 2.05.

![μ versus frequency](img/mu_stability.png)

NF sensitivity to γ: 1.81 dB at γ = 2/3, 2.00 dB at γ = 1, 2.27 dB at γ = 1.5; all three assumptions are within 2.5 dB.

### 7.1 Noise budget: where the money goes

Composition of the output noise power (tt27, γ = 1):

| Source | Share |
|---|---|
| Signal source 50 Ω (unavoidable) | 62 % |
| **Lg** | **18.4 %** |
| M1 channel | 9.4 % |
| Pad / ESD / MIM loss | 3.8 % |
| M2 channel | 3.3 % |
| Ls | 1.0 % |
| Rg, bias resistor, Ld | 0.7 % each |

![Noise budget](img/noise_budget.png)

Apart from the source, **the biggest noise source is Lg** (Q = 7.7, 14 Ω), twice as much as M1 itself. This agrees with GF180: the on-chip gate inductor is the leading noise contributor of an LNA. It is also why the optimiser pushed Lg down from 12.5 nH to 4.5 nH.

---

## 8. 15 process corners and inductors ±10%

### 8.1 Corners

![15 corners](img/corners.png)

| Item | Spec | Worst of 15 corners | Occurs at |
|---|---|---|---|
| S11 (worst in band) | ≤ −10 dB | −12.1 dB | ff, 85 °C |
| S21 @ 3.5 GHz | ≥ 15 dB | 16.6 dB (highest 18.3) | ss, 85 °C |
| NF | (typical spec) | up to 2.05 dB | ss, 85 °C |
| μ minimum | > 1 | 1.00001 | — |
| Id | — | 3.99–4.74 mA | — |

**All 15 of 15 corners pass**, and SOA has zero warnings at the DC operating point.

### 8.2 Inductors ±10%

The self-built inductor model is not necessarily accurate, so each inductor is offset by ±10%, and then all three together (tt27):

| Case | S11 worst in band | S21 | NF |
|---|---|---|---|
| Nominal | −13.5 | 17.5 | 2.00 |
| Lg −10% / +10% | −10.5 / −10.9 | 17.6 / 17.3 | 1.92 / 2.12 |
| Ls −10% / +10% | −12.7 / −14.3 | 17.7 / 17.3 | 2.00 |
| Ld −10% / +10% | −11.5 / −15.4 | 17.8 / 16.6 | 2.00 |
| **All three −10%** | **−8.6** ❌ | 18.0 | 1.92 |
| All three +10% | −11.8 | 16.3 | 2.12 |

![Inductor sensitivity](img/inductor_sensitivity.png)

Any single inductor off by 10% still passes; with all three **10% low together**, S11 leaves the spec. Since the three inductors are on the same metal layer and use the same formula, the errors are likely to go in the same direction, so this item is listed as a known limitation: if the L can be confirmed with EM simulation (ch6) after the ch5 layout, we will know whether to move the design centre up.

---

## 9. Linearity and SOA

### 9.1 IIP3: two-tone transient

Two tones at 3.45 and 3.55 GHz, 50 Ω source and load; after the transient simulation an FFT is taken over an integer number of periods in 100 ns, with IM3 at 3.35 / 3.65 GHz. IIP3 = Pin + (P_fund − P_IM3)/2 is computed for each input power:

| Input power per tone | −35 dBm | −30 dBm | −25 dBm | −20 dBm |
|---|---|---|---|---|
| IIP3 | −3.9 dBm | −6.0 dBm | −10.4 dBm | −9.7 dBm |

![Two-tone test](img/iip3_two_tone.png)

The IM3 slope is not the ideal 3:1, so the extrapolated value changes with input power; this chapter reports the **worst, −10.4 dBm**. This is the LNA alone; the system IIP3 spec (≥ −11 dBm) is reported in ch4 with two measurement methods.

### 9.2 SOA: a 1.2 V device under large signal

DC is no problem, but when the input is large, the M2 drain (a high-impedance resonant node) swings a lot. Worst corner (ff, −40 °C), 3.5 GHz:

| Input power | M2 drain peak | SWSOA warnings |
|---|---|---|
| −30 dBm | 1.46 V | 0 |
| −27 dBm | 1.57 V | 0 |
| −25 dBm | 1.66 V | 3866 |
| −20 dBm | **1.96 V** | 38592 (all are M2 Vdb > 1.6 V) |

Conclusion: **with input ≤ −30 dBm both the 1.5 V design target and zero warnings are met**; at −20 dBm they are not.

The reason is the gain itself: output swing ≈ √(2·R_d·P_out), and the equivalent drain resistance is about 0.8 kΩ to get more than 15 dB of gain. To hold 1.5 V at −20 dBm as well, the gain would have to drop by about 9 dB, and S21 would fail. Here we choose to **keep the gain and list the safe input limit of −30 dBm as a known limitation**. The n78 received signal is far below −30 dBm; what one really meets is strong interference (blockers), which is looked at together at system level in ch4.

(Counting method: SOA warnings are counted for transient only; the DC operating point uses `.nodeset` to avoid false warnings during Newton iterations, and the result is 0; in AC / `.sp` analysis OSDI evaluates with perturbed values and prints meaningless huge voltages, which are not counted.)

---

## 10. Side note: SiGe HBT `npn13G2` vs MOS

IHP's signature is the SiGe HBT (f_T / f_max about 350 / 450 GHz). Within the budget, this chapter makes only a single-point comparison table, and the system still uses MOS (comparable with GF180). The HBT is `npn13G2`, Nx = 4, VCE = 0.7 V; the MOS is `sg13_lv_nmos` W = 80 µm (40 fingers), VDS = 0.6 V; 3.5 GHz, tt27 (`tools/hbt_compare.py`).

| Current | gm (HBT / MOS) | Input capacitance (HBT / MOS) | f_T (HBT / MOS) | NFmin (HBT / MOS*) |
|---|---|---|---|---|
| 1 mA | 26.1 / 11.9 mS | 25 / 107 fF | 176 / 18.5 GHz | 0.34 / 0.41 dB |
| 2 mA | 40.4 / 19.1 mS | 29 / 111 fF | 246 / 27.9 GHz | 0.46 / 0.30 dB |
| 4 mA | 56.1 / 29.5 mS | 34 / 115 fF | 305 / 41.2 GHz | 0.65 / 0.22 dB |
| 6 mA | 65.0 / 37.1 mS | 37 / 118 fF | 329 / 50.4 GHz | 0.83 / 0.19 dB |

![HBT vs MOS](img/hbt_vs_mos.png)

How to read it:

- At the same current the HBT's gm is about 2 times larger, its input capacitance about 4 times smaller, and its f_T 6–10 times higher.
- The HBT's optimum source impedance is a high impedance of several hundred ohms (550 + j88 Ω at 4 mA), which needs a matching network to transform to 50 Ω.
- **The MOS NFmin (marked *) is computed with the external noise model of section 5**, and it ignores induced gate noise, so it is optimistic; that the MOS looks better than the HBT in the table **must not** be read as "the MOS has better noise". A real comparison has to wait until the PSP noise of OSDI 0.4 is available and be recomputed.
- The HBT's BVCEO is only 1.4–1.6 V, so the swing needs attention just like the 1.2 V MOS.

Both device types have zero SOA warnings.

---

## 11. Known limitations

| Item | Status | Impact / handling |
|---|---|---|
| MOS noise | PSP103 noise under OSDI 0.3 is 0; NF uses an external 4kTγgm + Rg model and ignores induced gate noise | actual NF may be slightly worse; recompute after switching to OpenVAF-reloaded (OSDI 0.4) |
| Large-signal SOA | at −20 dBm the M2 drain peak is 1.96 V with 38592 warnings; only ≤ −30 dBm meets both | keep the gain; blockers are handled at system level in ch4 |
| All three inductors −10% | S11 worst in band −8.6 dB | decide whether to move the design centre after ch6 EM verification of L |
| Minimum of μ | 1.00001 at the 0.1 GHz endpoint (caused by S → 0) | not evidence of stability margin; in band μ = 2.05 |
| IIP3 | varies between −3.9 and −10.4 dBm with input power; the worst value is reported | ch4 reports the system IIP3 with two measurement methods |
| Pre-layout | no routing parasitics; the substrate R and C of the inductors are estimates; the bias is an ideal current source | brought back with the ch4 bias and ch5 post-layout |
| Large inductors | Lg and Ld are about 290 µm outer diameter, Ls about 160 µm | ch5 floorplanning must place them first |

---

## 12. One-command rerun

```bash
cd "/mnt/d/clin/IHP-SG13G2 PDK-practice/chapters/03-lna-design"
bash tools/run_all.sh          # input load → inductor formula check → optimisation (opt.py, 6 rounds) → final values, corners, IIP3, SOA → headroom → plots, json
python3 tools/hbt_compare.py   # HBT comparison table (run separately)
```

All simulations go through `tools/sim.py`, always with `--swsoa`.

---

## 13. Exercises

1. Replace `Lg` with an ideal inductor (infinite Q). How far does the NF drop? Does it agree with the 7.1 noise budget?
2. With the final component values, set M1's Cgd to 0 in `.sp` (or remove M2 and connect the drain directly to AC ground), and see whether Re(Zin) is close to ω_T·Ls. Where does the gap in section 6.3 mainly come from?
3. Change the pad capacitance to an "ideal 80 fF to ground" (not through the substrate network). How much do S11 and NF change?
4. To hold 1.5 V at −20 dBm as well: try lowering the Q of `Ld` (the parallel resistance) or changing the output match, and see how much S21 drops.
5. Use the HBT of section 10 to build the input stage of a 3.5 GHz LNA: what Nx is needed to bring the optimum source impedance close to 50 Ω?

---

## Appendix A: the final netlist (LVS version, `netlist/lna_lvs.cir`)

```spice
.subckt lna_core RFIN OUT VDD VSS IREF
D1 VDD RFIN VSS diodevdd_2kv m=1
D2 VDD RFIN VSS diodevss_2kv m=1
C1 RFIN G0 VSS rfcmim w=60u l=60u wfeed=2u
L1 G0 G VSS inductor w=10u s=2.1u d=226.39u nr_r=3
R1 IREF G VSS rhigh w=1u l=14u m=1 b=0
C2 IREF VSS cmim w=20u l=20u m=1
MR IREF IREF VSS VSS sg13_lv_nmos w=24u l=0.13u ng=8 m=1
M1 D1 G S1 VSS sg13_lv_nmos w=258u l=0.13u ng=86 m=1
C3 G S1 cmim w=3.6u l=3.6u m=1
L2 S1 VSS VSS inductor w=12u s=2.1u d=132.1u nr_r=1
M2 D2 VDD D1 VSS sg13_lv_nmos w=132u l=0.13u ng=44 m=1
C4 VDD VSS cmim w=20u l=20u m=1
L3 D2 VDD VSS inductor w=10u s=2.1u d=217.33u nr_r=3
C5 D2 VDD cmim w=8.44u l=8.44u m=1
C6 D2 OUT VSS rfcmim w=14.89u l=14.89u wfeed=2u
C7 OUT VSS cmim w=8.8u l=8.8u m=1
.ends lna_core
```

The simulation version `netlist/lna_sim.cir` adds: the π-model subckts of the inductors, the pad's "oxide capacitance + substrate network", M1's Rg, and the external noise sources of the two transistors; the bias resistor is an ideal 20 kΩ (the LVS version uses `rhigh` w=1 µm, l=14 µm, about 20 kΩ).

## Appendix B: the files of this chapter

| File | Content |
|---|---|
| `tools/input_load.py` | fixed input load of ESD + pad |
| `tools/spiral.py`, `tools/pcell_check.tcl` | inductor model, and its comparison with the PDK Tcl formula |
| `tools/headroom.py` | 1.2 V cascode headroom |
| `tools/lab.py`, `tools/lna.py` | netlist generators (simulation and LVS versions), single simulation run |
| `tools/opt.py` | Nelder–Mead optimisation |
| `tools/final.py`, `tools/report.py`, `tools/summarize.py` | final values, corners, IIP3, SOA, plots, json |
| `tools/hbt_compare.py` | HBT vs MOS |
| `tools/run_all.sh` | one-command rerun |
| `data/ch3_results.json`, `data/hbt_compare.json` | the single source of the chapter's numbers |
| `netlist/lna_sim.cir`, `netlist/lna_lvs.cir` | final netlists |
