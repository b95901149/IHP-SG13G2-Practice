# The IHP SG13G2 RX-5G Receiver Front End: System Simulation of LNA + I/Q Mixers + VCO (Circuit Level)

> English translation of the Chinese original (GUIDE_RX5G_System_IHP.md), made with Claude. If anything differs, the Chinese version is authoritative.

> This chapter is the IHP version of Chapter 4 (RX-5G system) and the I/Q architecture of Chapter 8 of the [GF180PDK Practice](https://b95901149.github.io/GF180PDK-Practice/?lang=en) course.
> It connects the ch3 LNA to two Gilbert mixers (I and Q), one LC VCO and a quadrature LO chain, runs a full-chain transient in ngspice, and sweeps 15 process corners. This chapter is circuit only; layout is in ch5.
> Compared with GF180 v4, this chapter drops the pi low-pass and the Wilkinson divider: the LO test output is now a single hv buffer driving the pad directly.
>
> Audience: students who have taken "Introduction to Microwave Systems" and have read ch3 of this series.
> Every number in this chapter comes from `data/ch4_typ.json`, `data/ch4_corners.json` and the other json files in the same folder. Running `bash tools/run_typ.sh` in WSL regenerates the typical results (about 8 minutes). The 15 corners are run in the background by `tools/corners.py` (32 cores in parallel).
> Environment: IHP-Open-PDK commit `e73adb40`, ngspice 45.2 + OSDI (PSP103), `tools/sim.py`.

| What you will learn | Section |
|---|---|
| The spec table, and how each row is measured | 1 |
| How to split the two supplies, and why the bias-interface table comes first | 2 |
| The blocks: LNA with a new load, mixer, top-biased VCO, quadrature LO chain | 3 |
| Typical full-chain results: CG, I/Q, IRR, IIP3 | 4 |
| System noise figure: how to estimate it without a MOS noise model | 5 |
| Three problems caught by the external review | 6 |
| 15 process corners: what passes, what is only reported | 7 |
| LO leakage: why -151 dBm is not the answer | 8 |
| Known limitations and the hand-off to ch5 | 9 |

---

## 1. Spec table (how each row is measured is written in the row)

| Item | Target | How it is measured |
|---|---|---|
| Conversion gain CG (I, Q) | typical >= 25 dB | Full-chain transient, real VCO, RF -40 dBm at 3.5 GHz; CG = 20 log(V_IF,diff peak / V_in peak at the matched input), the same definition as GF180 |
| IIP3 | typical >= -11 dBm | **Both are reported**: lin_tb (ideal LO) and full chain; two tones at 3.49 / 3.51 GHz |
| I/Q phase error | <= 3 deg, 15 corners | Full-chain transient, phase difference of the I and Q IF minus 90 deg |
| IRR | typical >= 30 dB; corners >= 25 dB as a stretch goal | Computed from the amplitude ratio ε and the phase error φ |
| VCO | 15/15 corners cover 3.6 GHz | V_TUNE swept with the whole receiver attached |
| System SSB NF | reported value | Mixer trnoise + Friis (section 5) |
| LO leakage at the RF pad | reported value | Full-chain transient; k comes from ch5, this chapter only runs two points, k = 0 and k = 0.01 |

The frequency plan is the same as GF180: RF 3.5 GHz, LO 3.6 GHz, IF 100 MHz (low-IF), image at 3.7 GHz.

**A two-tone trap**: with tones at 3.45 / 3.55 GHz and an LO at 3.6 GHz, the third-order product 2f2 - f1 = 3.65 GHz converts to an IF of 50 MHz, which coincides with the IF of f2 itself (3.6 - 3.55 = 50 MHz), so the measured IM3 would be wrong. With 3.49 / 3.51 GHz instead, the fundamental IFs fall at 110 / 90 MHz and the IM3 products at 130 / 70 MHz, so the four spectral lines do not overlap.

The IRR formula:

```
IRR = 10·log10[(1 + 2ε·cosφ + ε²) / (1 − 2ε·cosφ + ε²)]
```

ε is the Q/I amplitude ratio (linear) and φ is the phase error.

---

## 2. Supplies and the bias-interface table

### 2.1 Only two supplies

| Supply | Used by |
|---|---|
| VDD12 = 1.2 V | LNA (`sg13_lv_nmos`, exactly as in ch3) |
| VDD33 = 3.3 V | 2 mixers, VCO, isobuf, 2 iqbuf, LO test buffer, bias (all `sg13_hv_*`) |

GF180 v4 used three supplies, of which 1.8 V fed the LNA and the VCO. In the IHP version the LNA runs at 1.2 V and the VCO uses a 3.3 V top bias (section 3.3), so two supplies are enough, and there is one pad and one decoupling capacitor fewer.

### 2.2 Make the interface table first, then connect the full chain

The project plan lists "VCO swing and the bias interface to the hv buffer" as the place where ch4 is most likely to get stuck, so the first step is not to design blocks but to write the DC level at every block boundary into one table: the upstream DC, the downstream DC, what couples them, and why. The table is in `design/bias_interface.md` (design targets), and the simulated values are in `data/bias_table.json`.

| # | Interface | Upstream DC | Downstream DC | Coupling |
|---|---|---|---|---|
| I1 | LNA OUT to the two mixer RF gates | M2 drain 1.2 V | VCM_RF 1.55 V | `rfcmim` Cout |
| I4 | iqbuf to the mixer LO gates | 3.3 V - I·R | VCM_LO 2.3 V | `cmim` 1 pF + 10 kΩ |
| I5 | Mixer IF output | >= 2.0 V | external 10 kΩ ‖ 1 pF | direct |
| I6 | VCO tank to isobuf | about 1.0 V, swing ±0.6 V | vcmiq 1.90 V | `cmim` |
| I9 | SVaricap | tank 1.0 V | V_TUNE 0-3.3 V | direct |
| I10 | Bias to LNA IREF | hv PMOS mirror (VDD33) | lv diode MR | direct |

Only the key rows are listed; see `design/bias_interface.md` for the rest.

This table makes two things clear from the start:
- The lv LNA and the hv mixers are connected only in AC. The lv devices never see 3.3 V.
- At every AC-coupling point the downstream side has its own bias resistor, so resizing the upstream block does not move the downstream operating point.

The first full-chain `.op` missed in only one place: the IF DC was 1.994 V, slightly below the 2.0 V target, and reducing RL fixed it.

---

## 3. The blocks

The full netlist is generated by `tools/rx.py`, and every component value lives in one dictionary (a single source of numbers). The same dictionary also generates the LVS netlist of each block, `netlist/*_lvs.cir`, for ch5. All inductors go through ch3's `spiral.py`. Every MOS carries a lumped gate resistor (7 Ω/sq).

### 3.1 LNA: the load changes from 50 Ω to the gates of two mixers

The ch3 LNA output was matched to 50 Ω. In the receiver its load becomes the RF gates of two mixers, a capacitive high impedance, so matching to 50 Ω no longer makes sense. Three things are done here:
- Remove Cm.
- Tune Cd (side length 8.44 → 11.0 µm) so that the drain tank, loaded by the two mixers, resonates at 3.5 GHz.
- **Place a 300 Ω resistor Rd across Ld**.

That last resistor is the result of the first "find the cause, then fix" round. Without Rd, the LNA voltage gain was about 25.5 dB and the CG was 29 dB, but the full-chain IIP3 was only -13.7 dBm, which fails. The cascade IIP3 formula is:

```
1/IIP3_sys ≈ 1/IIP3_LNA + G_LNA/IIP3_mix
```

The higher the LNA gain, the more the mixer's nonlinearity is amplified. Lowering the Q of the drain tank with Rd trades the extra gain for linearity. Rd is not in the LNA's signal input, so the LNA NF is unchanged (2.00 dB, re-verified with ch3's external noise model).

The LNA reference current also changes from ch3's ideal current source to an hv PMOS mirror in the bias block, supplied from VDD33. M1 carries 4.29 mA, against 4.31 mA in ch3.

| LNA (loaded by the mixers, tt27) | Value |
|---|---|
| Pad to mixer-gate voltage gain at 3.5 GHz | 21.33 dB |
| Worst S11 (3.3-3.8 GHz) | -11.46 dB |
| NF at 3.5 GHz | 2.00 dB |

### 3.2 Gilbert mixers (two)

The topology follows GF180 v4 `mixer()`:
- The RF pair is pseudo-differential; RF- is AC-grounded with 4 pF.
- The tail current source is split into two devices with an 80 Ω degeneration resistor RDEG between them.
- The four LO switches are AC-coupled through 1 pF.
- The IF load is RL ‖ CL.

The devices are changed to `sg13_hv_nmos` (L >= 0.45 µm). The final sizes:

| Device | Size / value |
|---|---|
| RF pair | 60/0.45 µm |
| Four LO switches | 20/0.45 µm |
| Tail | 540/1.0 µm (enlarged in section 6) |
| RL | 705 Ω (`rppd`, parallel strips 5 µm wide, section 6) |
| CL | 0.2 pF |

The IF pole is at about 1.1 GHz, far above the 100 MHz IF.

### 3.3 VCO: why "top bias"

The plan specifies an hv NMOS cross-coupled pair, an `inductor3` center-tapped inductor and an `SVaricap`. What remains to decide is where the current source goes:

| Option | Problem |
|---|---|
| 1.2 V supply, NMOS tail | The hv Vth is 0.70 V (process spec VTNHV10x045); with the gate at 1.2 V only about 0.3 V is left for the tail at the source, so it cannot swing |
| 3.3 V supply, NMOS tail | The cross-coupled pair sources sit at about 2.5 V, so VSB is far beyond the model's 1.6 V threshold and the body effect raises Vth further |
| **3.3 V supply, PMOS current source on the center tap (adopted)** | The cross-coupled pair sources are grounded, with no body effect; the tank DC is about 1.0 V; the PMOS has more than 2 V of room |

The final design:

| Device | Size / value |
|---|---|
| Cross-coupled pair | 60/0.45 µm |
| PMOS current source | 40/1 µm ×10, about 4.1 mA |
| Tank inductor `inductor3` | w 6, d 97.82, 4 turns, L = 3.14 nH, Q 7.5, outer diameter 158 µm |
| Varactor | `SVaricap` w 3.74 / l 0.3 / Nx 10, ×16, no fixed capacitor |

The tuning range is 3.26-3.99 GHz (-9.4% / +10.8% around 3.6 GHz). At tt27, 3.600 GHz corresponds to V_TUNE = 1.35 V, with a single-ended swing of 0.56-0.67 V.

Two debugging lessons:
- **Mutual-inductance polarity of the center-tapped inductor**: `inductor3` is modelled as "two halves + k = 0.85". In the first version the second half had the wrong direction, so the differential inductance became 2L(1-k), the tank impedance was only about 2 Ω, and the circuit did not oscillate at all. The current direction has to run from the center tap all the way to the other end so that the L0 of the two halves add in the same direction.
- **Calibrate V_TUNE on the complete receiver**: a V_TUNE calibrated on a VCO-only testbench made the LO run at 3.623 GHz once the RC-CR and iqbuf were attached. The Miller capacitance of the later stages pulls the frequency, so the tuning curve is always swept with the whole receiver attached.

**Start-up margin** (added at Fable's request): the loop gain gm·Rp/2 is 2.08 at tt27 and 1.77 at ss@85. Multiplying the tank resistance by another 1.3 as a worst case lowers it to 1.36, and the transient still starts up (swing 0.34 V).

### 3.4 Quadrature LO chain and LO test buffer

The chain works the same way as in GF180 v4:

```
VCO tank → isobuf (isolation) → RC-CR (I low-pass, Q high-pass, ωRC = 1 at 3.6 GHz) → iqbuf / q_iqbuf (two stages) → mixer LO gates
```

Every stage is an hv differential pair on VDD33, with its tail on a dedicated bias branch vbq. The RC-CR values are 426 Ω / 0.10 pF for the I path and 413 Ω / 0.10 pF for the Q path.

The LO test output replaces GF180's pi low-pass + Wilkinson: one hv differential pair takes the signal straight from the tank, with a single-ended output, a 50 Ω back termination and a connection to the pad. This saves three inductors and also removes GF180's lo1/lo2 imbalance problem.

---

## 4. Typical full-chain results (tt, 27 °C)

The final design (including the fixes of section 6):

| Item | Spec | Result |
|---|---|---|
| CG I / Q | >= 25 dB | **25.29 / 25.12 dB** |
| IIP3 full chain | >= -11 dBm | **-10.81 dBm** |
| IIP3 lin_tb (ideal LO) | >= -11 dBm | **-10.76 dBm** (CG 25.37 dB) |
| I/Q amplitude ratio | n/a | -0.17 dB |
| I/Q phase error | <= 3 deg | **0.26 deg** |
| IRR | >= 30 dB | **40.0 dB** |
| f_LO (V_TUNE 1.353 V) | 3.6 GHz | 3.6000 GHz |
| Current | n/a | VDD12 4.29 mA, VDD33 32.7 mA (about 113 mW in total) |
| lv SOA | 0 warnings | 0 |

![IF waveforms](img/chain_if_waveforms.png)

![Full-chain IIP3](img/iip3_chain.png)

**CG and IIP3 clear their limits by only a hair, and that is deliberate.** The two pull against each other through Rd, RL and the LO swing: 1 dB more gain costs roughly 1 dB of IIP3. The final design point puts both right at the line (CG_Q only 0.12 dB over, IIP3 only 0.19 dB over). This is the edge at which both can pass at once without changing the ch3 LNA (IIP3 -10.4 dBm).

The two ways of measuring IIP3 differ by only 0.05 dB. This means the quality of the LO (real VCO plus I/Q chain, versus an ideal sine) has almost no effect on linearity; the bottleneck is the LNA and the mixer's RF pair.

Most of the power goes into the LO chain: the isobuf, the two iqbuf and the LO test buffer together take about 61 mW. GF180 v4 had the same situation: to keep enough swing on both I/Q paths at ss/85 °C, the buffer tail currents cannot be cut.

---

## 5. System noise figure: how to estimate it without MOS noise

ch3 found that PSP103 MOS noise is always 0 in our OSDI 0.3. Adding noise to the full-chain transient is too expensive, so the measurement is done in two parts:

1. **Mixer alone + ideal LO.** Every mixer MOS gets an external `trnoise` current source (4kTγ·gm, γ = 1, gm taken from `.op`), and every resistor gets 4kT/R. The trnoise PSD scaling is calibrated first; then the IF noise PSD is measured with 12 seeds and Welch averaging and converted to an input-referred noise voltage e_n = 4.95 nV/√Hz.
2. **Friis with the LNA.** The LNA NF of 2.00 dB is taken from the ch3 method, and the LNA-to-mixer-gate voltage gain is the simulated value.

When calculating, be clear about which NF is meant:

| Definition | NF |
|---|---|
| Single IF channel SSB, including noise from the image band (3.7 GHz) | **5.90 dB** |
| I/Q combined (image suppressed) | **3.06 dB** |
| Signal band only, single mixer (old method) | 3.90 dB |

Where the three numbers differ:
- The single IF path of a low-IF receiver receives noise from both the signal band and the image band. The LNA still has 20.9 dB of gain at 3.7 GHz, so the single-path NF is about 2 dB higher than counting the signal band alone.
- After I/Q combining, the image is suppressed. The noise of the two mixers is uncorrelated, so the mixer term's contribution is halved.

The four LO switches use "fixed gm" noise sources, which is an approximation. Doubling their noise as an upper bound turns the three numbers into 6.34 / 3.48 / 4.58 dB. The I/Q combined value is an analytical calculation, not a simulation of the combined channel.

---

## 6. Three problems caught by the external review

After the typical full chain passed everything for the first time, the netlist, the bias table and the typical results were handed to Fable for review (files only, no simulation). The verdict was "do not run the 15 corners yet", with three mandatory fixes:

| # | Problem | Evidence | Fix | Result |
|---|---|---|---|---|
| M1 | Not enough headroom for the tail current sources | At tt the tail Vds was only 0.33-0.49 V and the current was already below the mirror ratio; the gate common mode is a fixed divider, so at ss/-40 °C the rise in Vth eats Vds directly | Run the 15-corner `.op` first and list Vds - Vdsat device by device; lower the overdrive of the tail mirror (reference diode 4 → 36 µm, tails scaled in proportion); vcmiq 1.75 → 1.90 V | Worst case over the 15 corners is 0.107 V (mixer tail, ss@85); currents are back to the mirror ratio |
| M2 | The load poly resistors were only 1 µm wide yet carried mA-level current | Mixer RL 1.54 mA, iqbuf 2.5 mA; only 1.7-3.6 squares, so the end resistance dominates and I/Q matching is poor | Changed to 5 µm wide, up to 3 strips in parallel, each >= 3 squares | The PDK documentation only says "current density is limited by the contacts" and gives no mA/µm number, so this is listed as a known limitation |
| M3 | An LO leakage of -140 dBm is not a result | A fully symmetric circuit with no coupling; it is just a numerical floor | Relabelled as the k = 0 floor, and run k = 0.01 separately | See section 8 |

Other suggestions that were adopted:
- The LO test buffer now uses its own bias nodes (vcmiq / vbq) and no longer shares vcmrf with the mixer RF gates. When a bias node is shared, device mismatch lets the LO leak to the RF node through the bias line.
- NF is now reported as three numbers (section 5).
- The start-up margin was added (section 3.3).

M1 and M2 change the LO swing, so the typical run was redone after the fixes. CG and IIP3 had dropped to 25.1 dB and -11.2 dBm, and one more round of joint tuning brought them back:
- A larger LO swing (iqbuf output pair reduced to 40 µm, isobuf RD changed to 700 Ω).
- VCM_RF changed to 1.55 V.
- RL changed to 705 Ω.

---

## 7. 15 process corners

At each corner, the VCO is first swept with the complete receiver to find the V_TUNE that gives 3.600 GHz (equivalent to assuming the PLL is locked), and then the single-tone and two-tone full chains are run.

![15-corner overview](img/corners_summary.png)

| Item | How it is judged | Result |
|---|---|---|
| I/Q phase error <= 3 deg | pass/fail over 15 corners | **Pass**, maximum 1.83 deg (ff@27) |
| VCO covers 3.6 GHz | pass/fail over 15 corners | **15/15**; V_TUNE 1.27-1.44 V; lowest f_max 3.934 GHz, highest f_min 3.304 GHz, leaving about 8% on each side for layout parasitics |
| CG >= 25 dB | judged at typical only | Corners 20.9-27.3 dB; 8 corners below 25 dB (all of 85 °C, all three ff temperatures, sf@27) |
| IIP3 >= -11 dBm | judged at typical only | Corners -14.3 to -8.5 dBm; 6 corners below -11 dBm |
| IRR >= 25 dB (stretch goal) | reported | 13/15; ss@85 23.6 dB, ff@85 20.5 dB |
| Tail Vds - Vdsat | reported | Worst 0.107 V |

![VCO tuning curves over 15 corners](img/vco_tuning_15corners.png)

A few observations:
- **Temperature is the main driver of CG.** For every MOS corner, 85 °C is the lowest: gm falls with temperature, the resistors get larger, and the Q of the drain tank changes with them. Within one corner, when CG is low IIP3 is usually low too, because the nonlinearity becomes more pronounced when the LO swing is insufficient.
- **IRR is set by amplitude, not by phase.** The RC-CR always gives a 90° phase difference between the two paths at ωRC = 1, so the phase error is small (< 2°). R and C vary from corner to corner, and the two amplitudes are no longer equal (-1.64 to +1.15 dB); at the worst corner, ff@85, IRR is only 20.5 dB. To improve it, use a two-stage RC-CR or add limiting in the iqbuf; GF180 v4 reached the same conclusion.
- Why are CG and IIP3 only reported as numbers at the corners, with no pass/fail? The two pull against each other through Rd, and guaranteeing both over 15 corners would take another design round (for example a bias that compensates the LNA gain over temperature). Following the plan's rule of "at most one find-the-cause-then-fix round per problem", this is listed as a known limitation.

**SOA**:
- lv has 0 warnings at all corners; the LNA M2 drain peak is 1.25 V.
- hv has two kinds of warnings:
  - Every hv device whose drain exceeds 1.6 V triggers the VDB threshold of the model card (1.6 V, against a process rating of 3.3 V). This is model conservatism, so only the count is reported.
  - The gate peak of the LO switches at low-temperature / fast corners is 3.16 V, above the model's 3.0 V threshold but still below the process rating of 3.3 V (+10%). Lowering VCM_LO to 2.12 V was tried: all warnings disappeared, but the typical IIP3 dropped to -11.9 dBm, so it was not adopted and is listed as a known limitation.

---

## 8. LO leakage: why -151 dBm is not the answer

In a fully symmetric circuit with no inductor mutual coupling at all, the LO leaking to the RF pad is only -151 dBm (the corrected value). This is the numerical symmetry floor, not a prediction. The real leakage path is the magnetic coupling k between the VCO tank inductor and the LNA inductors, which can only be computed once ch5 has a layout. This chapter gives each of them k = 0.01 for now (the two halves of the tank with the same sign, the worst case) just to see the order of magnitude:

| Coupling | LO leakage at the RF pad |
|---|---|
| k = 0 (symmetry floor) | -151.2 dBm |
| Tank to Lg, k = 0.01 | **-31.0 dBm** |
| Tank to Ls, k = 0.01 | -46.4 dBm |
| Tank to Lg and Ls, 0.01 each | -29.6 dBm |

The leakage varies by roughly 20 dB/decade with k, so at k = 0.001 it is about -51 dBm. Lg is connected directly to the RF pad with no reverse isolation in between, so it is the most sensitive one. GF180 v4 measured -36.6 dBm at k = 0.0095, the same order of magnitude.

**Conclusion for ch5**: the k between the tank inductor and Lg must be pushed down to about 0.001, ten times stricter than the 0.01 originally written in the plan. The plan's floorplan rule "start routing only if k <= 0.01" needs to change to 0.001.

---

## 9. Known limitations and hand-off

Known limitations:
1. CG and IIP3 meet their targets only at typical, with margins of just 0.12 dB and 0.19 dB; the worst corner has CG 20.9 dB and IIP3 -14.3 dBm.
2. The IRR stretch goal (>= 25 dB at the corners) is not met at ss@85 and ff@85, because of the RC-CR amplitude imbalance.
3. The gate peak of the LO switches at low-temperature / fast corners is 3.16 V, above the model threshold of 3.0 V (but not above the process rating).
4. The system NF is an estimate of "mixer trnoise + Friis", not a full-chain noise simulation; the noise of the switch MOS is approximate; the I/Q combined value is an analytical calculation.
5. The PDK documentation gives no number for the current-density limit of the poly resistors.
6. The parasitics of the inductors and cmim are still estimates; there is no routing RC (ch5 brings it back). The IF, LO and V_TUNE pads do not yet have ESD.
7. The power of 113 mW, of which the LO chain takes about 61 mW, is on the high side.

**G2 checkpoint**: when the typical full chain was complete, the project had spent about $35.6 in total, below the $45 threshold, so **the dual I/Q mixers are kept for ch5** and not reduced to a single mixer.

The hand-off summary for ch5 is in `docs/handoff/ch4.md`: final component values, area estimates per block, the inductor and outer-diameter list, and the floorplan requirement of k <= 0.001.

---

## Appendix: tools of this chapter

| File | Purpose |
|---|---|
| `tools/rx.py` | Netlist generator (single source of numbers; one netlist for simulation and one for LVS) |
| `tools/bias_table.py`, `tail_check.py` | Bias-interface `.op` verification, 15-corner tail headroom |
| `tools/vco_tb.py`, `vco_corners.py`, `vt_cal.py`, `startup.py` | VCO tuning, corners, V_TUNE calibration, start-up margin |
| `tools/lin_tb.py`, `fullchain.py`, `corners.py` | lin_tb, full-chain transient, 15 corners |
| `tools/nf_tb.py`, `nf_cal.py` | Mixer trnoise noise and its calibration |
| `tools/leak_k.py` | LO leakage vs k |
| `tools/run_typ.sh` | One-command typical regeneration |
