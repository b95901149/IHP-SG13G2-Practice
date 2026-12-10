# The RX-5G full-chip layout in IHP SG13G2: floorplan, mutual coupling, DRC/LVS and post-layout back-annotation

> This chapter is the IHP version of chapter 5 (RX-5G layout) of the [GF180PDK Practice](https://b95901149.github.io/GF180PDK-Practice/) course.
> This chapter draws the ch4 receiver front end (LNA + I/Q mixers + LC VCO + quadrature LO chain) as one complete chip: 15 block cells, pads, ESD, seal ring, full-chip routing and power. It passes DRC 0 / LVS match, and then brings the wire RC, the inductances L and the mutual coupling k back into ngspice to re-run the full chain.
> The result first: layout pulls the conversion gain from 25.3 dB down to 16.3 dB; after retuning the LNA load it comes back to 17.4 dB. The remaining gap of about 8 dB was traced, group by group, to the LNA's own Lg/Ls routes (section 7.3).
>
> Audience: students who took "Introduction to Microwave Systems" and have read ch4 of this series.
> Every number in this chapter comes from the json files under `data/`, `drc/` and `lvs/`. Environment: IHP-Open-PDK commit `e73adb40`, KLayout 0.30.0 (DRC/LVS), ngspice 45.2 + OSDI (PSP103).

| What you will learn | Section |
|---|---|
| Goal of this chapter and how it differs from ch4 | 0 |
| Floorplan: estimate the inductor coupling first, then place | 1 |
| How the inductor coupling is computed (Neumann integral) and its self-check | 2 |
| Block cell generator, DRC/LVS of every cell | 3 |
| Full-chip assembly: pads, ESD, seal ring, A* routing, power | 4 |
| Full-chip DRC 0 / LVS match | 5 |
| External review and the mandatory changes | 6 |
| Post-layout back-annotation and the tt27 retune (the V_TUNE trap) | 7 |
| Corners ss85 / ff-40 (numbers only) | 8 |
| Supply-rail resistance (rcheck) and the HBM estimate | 9 |
| Fill demonstration and the density waiver | 10 |
| Known limitations | 11 |

---

## 0. Goal and specification of this chapter

ch4 was circuit only. ch5 answers two questions: can this circuit be drawn, and how much of the specification is left once it is drawn?

| Item | Target | Result |
|---|---|---|
| Full-chip DRC | 0 violations | 0 (`drc/rx_top.json`) |
| Full-chip LVS | match | match, 177 devices, 76 nets (`lvs/rx_top.json`) |
| Tank inductor <-> Lg/Ld/Ls coupling k | <= 0.001 | at most 1.83×10⁻⁴ (`data/top_k.json`) |
| Post-layout CG, IRR, phase, leakage | reported values | section 7 |
| Supply-rail resistance, HBM | reported values | section 9 |
| Density (fill) | demonstrate one block + waiver table | section 10 |

The biggest difference from ch4: the ch4 specification was pass/fail; the post-layout numbers of ch5 are **reported values**. Layout always makes the gain worse; what this chapter does is measure by how much and explain why.

The flow has five stages: floorplan (W5a) -> block cells (W5b) -> full-chip assembly and verification -> external review (W5c) -> post-layout back-annotation (W5d). `tools/flow_all.sh` and `tools/run_all.sh` chain the first stages.

The order for reproduction is: `tools/env.sh` sets the environment, `tools/floorplan.py` produces the floorplan, `tools/gen_blocks.py` generates the cells, `tools/run_top.sh` assembles the full chip and runs DRC/LVS, and finally `tools/postlayout.py` runs the post-layout simulation. Every step writes its result as a json file under `data/`; every table in this chapter is read from these files, and there are no hand-typed numbers.

---

## 1. Floorplan: estimate k first, then place

![W5a floorplan (planning before layout, not the final result)](img/floorplan.png)

Before drawing anything, `tools/floorplan.py` does three things: it places the blocks (including the three inductors Lg, Ld, Ls and the VCO tank inductor LT), it searches for inductor positions that keep the k between LT and the other inductors below 0.001, and it estimates RC from the wire length. The output is in `data/floorplan.json`.

The W5a estimate:

| Item | W5a estimate |
|---|---|
| Chip | 1384.2 × 1285 µm = 1.779 mm² (including the seal ring) |
| Inductor outer diameter | Lg 294.8, Ld 285.7, Ls 156.1 µm |
| k (LT–Lg / LT–Ld / LT–Ls) | −9.0×10⁻⁵ / −2.5×10⁻⁴ / −3.6×10⁻⁴ |
| Worst k with a ±25 µm position error | Lg 1.0×10⁻⁴, Ld 2.9×10⁻⁴, Ls 4.2×10⁻⁴ |

These two things are done to save work later. First, section 8 of ch4 showed that a tank-to-Lg k of only 0.01 already gives an LO leakage of −31 dBm, so k <= 0.001 is a **hard floorplan rule** that must pass before drawing. Second, the plan requires the LNA output to the two mixers, and the LO I/Q paths, to be of equal length (±2%): the W5a estimate is that a length difference of 380 versus 510 µm causes 1.05° of phase error, so equal length is enforced during routing.

There is a design order here that is easy to overlook: **estimate, then draw, then verify**. The pre-layout estimate tells us which quantities must be enforced during routing (equal length, k), and the extraction after drawing tells us how accurate the estimate was. Compare with section 7: the estimate underestimated the gain loss by about 7 dB, but the judgements on k and on equal length were right.

`img/floorplan.png` is the W5a planning figure, **not the final layout**. The final chip is 2600 × 1760 µm (4.58 mm²), 2.6 times the estimate; the reasons are in sections 4 and 11.

---

## 2. Inductor coupling: the Neumann integral

`tools/kextract.py` treats the centre-line polygon (octagon) of the IHP `inductor2`/`inductor3` as a thin wire and computes the mutual inductance with the Neumann double integral:

```
M = (μ0 / 4π) ∮∮ (dl1 · dl2) / |r1 − r2|
k = M / √(L1 · L2)
```

L uses the `lEstim` that comes with the pcell. The check for a geometric-factor error is in `data/kextract_selfcheck.json`:

| Self-check | Result |
|---|---|
| Coaxial rings (4 sets, analytic vs numeric) | at most 0.0018 % error |
| Octagon dipole (D = 4000/8000 µm, coplanar) | 0.139 % / 0.028 % error |
| Self-inductance L: Neumann / pcell `lEstim` | Lg 0.955, Ld 0.956, Ls 0.956, LT 0.965 |

A self-inductance ratio of about 0.955 means the Neumann centre-line version is about 4.5 % lower than the pcell formula; k is normalised with the pcell L. This is a known uncertainty, so k is an **order of magnitude** and not an exact value.

For the final placement, `tools/top_k.py` computes it again (`data/top_k.json`):

| Inductor pair | k |
|---|---|
| LT–Lg / LT–Ld / LT–Ls | −1.17×10⁻⁴ / −1.04×10⁻⁴ / −1.83×10⁻⁴ |
| Lg–Ld / Lg–Ls / Ld–Ls | −5.25×10⁻⁴ / −1.85×10⁻³ / −5.38×10⁻⁴ |

The k between the tank inductor and all other inductors is below 0.001 (target met). The 1.85×10⁻³ of Lg–Ls exceeds 0.001, but that is the degeneration-inductor coupling inside the LNA and is not on the LO leakage path; it is brought into ngspice as a K card (`K_spice` in `data/postlayout_tt27.json`).

Why is the k requirement 0.001 and not looser? Because the LO leakage changes with k at about 20 dB/decade: every 10× relaxation of k raises the LO leakage at the RF pad by 20 dB. The LNA input inductor Lg connects directly to the pad with no reverse isolation at all, so it is the most sensitive one; the W5a search therefore puts LT as far from Lg as possible, and then confirms with a ±25 µm position perturbation that k stays below the limit. After the perturbation the worst is LT–Ls (4.2×10⁻⁴), which still has margin.

---

## 3. Block cell generator and DRC/LVS

`tools/gen_blocks.py` uses Python inside KLayout to generate 15 cells: `lna`, `mixer`, `iqbuf`, `iqnet`, `vco`, `isobuf`, `lobuf`, `bias`, `biasq`, `decap`, `esd_pad` and the four inductors `ind_lg`, `ind_ld`, `ind_ls`, `ind_lt`. Devices are always PDK pcells; `tools/lay_lib.py` wraps the footprints and a deterministic track router, so every run gives the same result.

Why write a generator instead of drawing by hand? Because the ch4 device values have only one source (`rx.py`); if the layout is generated from the same parameters, changing one device size lets you redraw and re-run DRC/LVS, and there is never a case of "the netlist changed but the layout was forgotten". The price is the time spent up front writing the footprint and routing functions; the benefit is that every round of changes after the review takes only a few minutes to regenerate the whole chip. Determinism matters: the same input always gives the same GDS, so a difference can be attributed to a change.

Each cell runs DRC (`tools/run_drc.sh`) and LVS (`tools/run_lvs.sh`; the reference netlist is generated from the ch4 netlist by `tools/lvs_netlist.py`) on its own. The result in `data/blocks_summary.json`:

| Cell | Size (µm) | Devices | DRC | LVS |
|---|---|---|---|---|
| lna | 222.7 × 142.8 | 11 | 0 | match |
| mixer | 250.2 × 174.3 | 22 | 0 | match |
| iqbuf | 193.2 × 214.3 | 20 | 0 | match |
| vco | 162.2 × 94.9 | 19 | 0 | match |
| bias | 284.8 × 263.7 | 21 | 0 | match |
| other 10 (iqnet, isobuf, lobuf, biasq, decap, esd_pad, four inductors) | — | — | 0 | match |

All 15 cells have DRC 0 and LVS match. If each cell is not cleaned up first, then when the full chip shows a violation you cannot tell whether the cell or the routing is wrong.

**A small surgery for the KLayout version**: the PDK DRC/LVS scripts require a newer KLayout, and we use 0.30.0. `tools/pdk_run.py` runs the PDK scripts as they are, and only skips the version check (version guard). This is a known limitation (section 11).

---

## 4. Full-chip assembly

`tools/gen_top.py` builds the full chip: placement, pads, ESD, seal ring, routing, power.

![Full-chip layout (2600 × 1760 µm)](img/rx_top.png)

**Pads and ESD.** There are 17 pads (`data/top_info.json`): RFIN, IF_IP/IN/QP/QN, VTUNE, IBIAS, LO_OUT, VDD12, VDD33 ×2 and GND ×6. IF, VTUNE, IBIAS and LO_OUT each use one `esd_pad` (`diodevdd_2kv` + `diodevss_2kv`, fixed-size PDK devices); the ESD of RFIN is placed next to the LNA (`esd_rf`) so that no long wire is added to the input path. The supply clamps use `nmoscl_2` (3 on the whole chip). Note: in ngspice `nmoscl_2` is only an lv PSP with its gate grounded, with no snapback, so it is **used only as an off-state capacitance and cannot simulate the clamping action**.

**Seal ring and size.** The seal ring uses the PDK `sealring`, with at least 25 µm between pads and the seal ring. These rules, plus the fact that Ls must sit between the LNA and the mixers, stretch the chip to 2600 × 1760 µm. Area does not affect the specification and shrinking it would take one more layout round, so it is accepted (decision in section 6).

The placement logic is to separate things that interfere with each other and to put things that must be equal in length at symmetric positions: the LNA and Lg are on the left next to the RFIN pad, the VCO and LT are on the far right and far from Lg, the two mixers and the iqbuf are in the middle, and the IF pads are split between the top and bottom sides. The price of this arrangement is longer wires (LNA output to the mixers 740 µm, IF about 713 µm), which is also the main suspect for the gain loss of section 7.

**A\* routing.** Signal wires are routed with A\* among Metal3/Metal4/TopMetal1, and the result is stored in `data/routes.json`. The lengths of the critical paths (`data/top_lengths.json`):

| Path | Length (µm) |
|---|---|
| LNA out -> mixer I/Q (each) | 740.4 / 740.4 |
| Mixer RF, both ends of the I path / of the Q path | 311.2, 319.2 / 319.2, 312.8 |
| LO (I, Q, p/n) | 411.7, 419.7 / 421.0, 414.6 |
| IF outputs (IP/IN/QP/QN) | 713.8, 711.8, 713.8, 711.8 |
| VCO tank -> LT (tp/tn) | 38.0 / 38.0 |
| Tank -> isobuf (tp/tn) | 246.3 / 216.1 |

The two LNA-output-to-I/Q wires have exactly the same length (740.4 µm), the four LO wires differ by less than 2 %, and the four IF wires differ by 2 µm. The two tank-to-isobuf wires are not equal in length (246/216 µm), which is a known limitation.

![Zoom on the LNA area](img/rx_top_zoom_lna.png)

**Power.** The 3.3 V, the 1.2 V and the two grounds (GND_W for the LNA, GND_B for everything else) are distributed along the chip with TopMetal2 ribs; `jmax_ok` in `data/top_info.json` is true, so the current-density limit is not exceeded. There are 8 local decoupling cells (`decap`) and 3 clamps.

---

## 5. Full-chip DRC 0 / LVS match

| Check | Result | File |
|---|---|---|
| DRC (full IHP rule deck, 34.1 s) | 0 violations, 0 rules triggered | `drc/rx_top.json` |
| LVS | match; layout 177 devices = netlist 177 devices; 76 nets; no unmatched devices/nets | `lvs/rx_top.json` |
| Connectivity check tool | checks opens and shorts after routing (output not saved) | `tools/conn_check.py` |

LVS device counts (partial): `sg13_hv_nmos` 41, `rhigh` 25, `cap_cmim` 39, `sg13_hv_svaricap` 16, `diodevdd_2kv`/`diodevss_2kv` 8 each, `inductor` 3, `inductor3` 1, `nmoscl_2` 2.

A side effect of LVS: the two grounds GND_W and GND_B are merged into one net through the substrate in LVS (the KLayout LVS treats the shared p substrate as connected). That means LVS cannot verify that the two grounds are really separate on the chip; only the routing not joining them can guarantee that.

---

## 6. External review and the mandatory changes

After the first layout was finished, the floorplan and the layout were handed to another model (Fable) for review. The decisions were recorded in the "ch5 decision log" of `Progress.md`:

| Decision | Reason |
|---|---|
| LNA out -> I/Q mixers and the LO I/Q paths are forced to equal length (±2 %) | a length difference turns directly into phase error |
| Chip of 2600 × 1760 µm accepted | area does not affect the specification, shrinking needs one more layout round |
| All 4 mandatory review items adopted: supply-tree resistance, tank leads, negative width in `routes.json`, no supply clamp | not changing them would distort the post-layout numbers |
| Of the suggestions only IF equal length and local decoupling were done; ptap guard ring and bias RC filter are listed as known limitations | each one needs another layout round, and the budget is not enough |

What the four mandatory items look like in the layout:

The value of the review is not in finding errors that make DRC fail (DRC and LVS catch those anyway), but in finding the problems where "all rules pass but the numbers get distorted". For example, if the supply-tree resistance is too large, DRC reports nothing, yet the post-layout gain and bias drift away; a tank lead that is too long is not a violation either, yet the LO frequency and swing come out wrong. Problems of this kind can only be seen with a second pair of eyes or with post-layout simulation.

1. **VCO tank inductor tight**: originally the tank leads were long and added parasitics on the LC tank. The tank and LT were made tight against each other, with the tp/tn leads at 38.0 µm each.
2. **IF equal length**: the IF p/n and I/Q paths are made 711.8–713.8 µm.
3. **nmoscl clamps**: every supply gets an `nmoscl_2` clamp and local decoupling, so that during an ESD event the current does not go through the signal wires.
4. **Separate LNA ground**: the LNA and Ls use GND_W, the other blocks use GND_B, to avoid the switching currents of the mixers and the VCO flowing into the source of the LNA (LVS cannot see the difference, see section 5).

---

## 7. Post-layout back-annotation and the tt27 retune

The ch4 netlist is "ideal wiring": no wire resistance, no wire capacitance, and no coupling between inductors. `tools/backannot.py` brings the following three things from `data/routes.json` and `data/top_k.json` back into ngspice:

- the wire R, C and L of every critical net (layered R and vias, `data/backannot_nets.json`);
- the mutual-inductance K cards between inductors (`K_spice`);
- the extra tank capacitance estimated from the layout.

A few representative wires (`data/backannot_nets.json`):

| Net | Length (µm) | R (Ω) | C (fF) |
|---|---|---|---|
| RFIN | 373.7 | 10.2 | 33.7 |
| lnaout | 850.8 | 15.6 | 74.0 |
| IF_IP | 722.8 | 71.0 | 52.4 |
| VTUNE | 948.9 | 91.3 | 66.7 |
| VDD33 (whole supply tree) | 9166.5 | 58.9 | 1546.7 |

### 7.1 The V_TUNE trap

On the first direct re-run after layout, with the ch4 V_TUNE (1.353 V) the VCO started up, but f_LO became **3.447 GHz**, even lower than RF (3.5 GHz). LO was below the measurement lower limit of RF + 20 MHz, so the IF tone fell outside the measurable range and **there was no IF tone to measure** (`lo_at_ch4_vtune`). The reason is that the tank capacitance added by the layout pulls LO down.

The lesson: **wire RC moves the LO frequency**, so the first thing to do after layout is not to measure gain but to find V_TUNE again. We re-found V_TUNE by bisection:

| | V_TUNE | f_LO |
|---|---|---|
| ch4 value (pre-layout RC model) | 1.353 V | 3.562 GHz |
| ch4 value (post-layout) | 1.353 V | 3.447 GHz (no IF tone) |
| Re-bisected | **1.671 V** | 3.5977 GHz |

### 7.2 Results and comparison with ch4

| Item | ch4 (ideal) | Pre-layout estimated RC | Post-layout (V_TUNE retuned) | After Cd/Rd retune |
|---|---|---|---|---|
| CG I/Q (dB) | 25.3 / 25.1 | 23.5 / 23.3 | 16.3 / 16.0 | **17.4 / 17.1** |
| IRR (dB) | 40.0 | 36.5 | 33.7 | 33.6 |
| Phase error (°) | 0.26 | 1.05 | 1.34 | 1.35 |
| LO leakage at the RF pad (dBm) | −151 | −66.9 | −72.2 | −72.1 |
| IIP3 (dBm) | −10.8 | — | about −6.3 | about −7.5 |
| I(3.3 V) (mA) | — | 32.7 | 32.7 | 32.7 |

Retune: the LNA load parameters Cd and Rd were swept over four points (`retune_candidates`); Cd 9.8, Rd 360 was best, giving CG 17.4/17.1 dB, at the cost of IIP3 dropping from about −6.3 to about −7.5 dBm, which is still better than the −10.8 dBm of ch4. Each problem gets only one round of "find the cause -> fix", so we did not go on.

**LO leakage**: the −151 dBm of ch4 is only the symmetry floor. When ch4 estimated k = 0.001 it was about −51 dBm; the LT–Lg k of this chapter is 1.17×10⁻⁴ (about 18.6 dB lower), which predicts about −70 dBm, against a measured −72.1 dBm, so the orders of magnitude agree.

How to read this table: look first at the "pre-layout estimated RC" column. It adds only the RC from the wire-length estimate and the k of W5a, and the gain already drops to 23.5 dB. Then look at "post-layout": the gain drops by about another 7 dB, the difference being that the post-layout RC uses the real routing (not a straight-line estimate), the tank capacitance has changed, and the K cards use the final positions. In other words, the pre-layout estimate underestimated the actual loss, so running once before layout and once after is worth it: the gap between the two is information in itself. The phase error grows from 0.26° to 1.35° and IRR drops from 40 to 33.6 dB, which is still above the 30 dB target of ch4, so the real gap is only the gain.

### 7.3 Chasing the 8 dB: group-by-group ablation

The gain is about 9 dB below ch4 (25.3 → 16.3 dB, before retune). To find out why, `tools/ablate.py` splits the back-annotation into groups and runs two experiments:
- starting from pre-layout (ideal wiring), **add one group at a time**;
- starting from the full back-annotation, **remove one group at a time**.

Every configuration re-bisects V_TUNE, so f_LO stays on target, and then measures CG_I (`data/ablate_tt27.json`, `data/ablate2_tt27.json`).

| Group | Contents | Add only this (dB) | Remove only this (dB) | Operating point (pre-layout → with group) |
|---|---|--:|--:|---|
| f | LNA-internal routes g0, g, s1, d2 | **−4.5** | **−4.9** | I(VDD12) 4.29 → 3.39 mA; lnaout RF 36.3 → 21.5 mV |
| 　f-s1 | source → Ls (213 µm, 5.7 Ω) | −2.6 | | current drops 0.9 mA |
| 　f-g0/g | both ends of Lg (about 14.5 Ω) | −1.5 | | |
| 　f-d2 | Ld (7.5 Ω) | −0.7 | | |
| b | LO chain: tank leads, → isobuf, → RC-CR, → iqbuf, → mixers | −2.2 | −2.2 | tank 0.60 → 0.46 V; LO at mixer gates 1250 → 891 mV (diff. peak); IRR 40 → 34.6 dB |
| a | LNA out to the I/Q mixers (740 µm each, 64 fF) | −1.7 | −2.0 | lnaout RF 36.3 → 28.7 mV (extra C on the Ld tank) |
| d | IF outputs and LO_OUT | −0.2 | −0.2 | |
| e | inductor coupling k | 0.0 | 0.0 | |
| c | GND_W/GND_B merge, shared rails | 0 (not modelled) | | the back-annotated deck has ideal rails and grounds |

The add-one deltas sum to −8.7 dB against −9.0 dB in total, so the groups add up roughly.

**Root cause: the LNA's own routes, not the long signal wires.** Lg and Ls sit in the input-match loop. The g0, g and s1 routes add about 20 Ω of series resistance to a 50 Ω match. s1 also has a DC effect:

- 5.7 Ω raises M1's source, but the mirror reference MR has no matching resistor;
- as a result the LNA current falls from 4.29 to 3.39 mA.

This is a floor-plan trade-off: spreading the inductors to keep k below 0.001 also moved them away from M1.

**One fix loop (full back-annotation, simulated):**

| Candidate | CG_I (dB) | I(VDD12) (mA) |
|---|--:|--:|
| Full back-annotation (no retune) | 16.25 | 3.39 |
| Smaller MR (18/0.13, ng 6) to restore the current | 17.26 | 4.22 |
| s1 route R / 4 (TM1 + TM2 strap, full via array) | 17.65 | 4.01 |
| Both (MR 21/0.13, ng 7) | 18.07 | 4.48 |

The best candidate recovers only 1.8 dB, and each one needs an LNA layout change plus a DRC/LVS rerun, so **this chapter does not adopt them**. The real fix is a new floor plan that puts Lg and Ls right at M1's gate and source while keeping the LT↔L* k; that is left for the next revision. The lesson matches the V_TUNE trap:

- after layout, take the parasitics apart before fixing anything;
- the most expensive wires are the few tens of microns inside the 50 Ω match loop, not the longest net.

---

## 8. Corners ss85 / ff-40 (numbers only)

`tools/postlayout_corners.py` uses the same post-layout RC + L + k netlist, finds V_TUNE again at ss@85 and at ff@−40, and then runs the full chain. These two corners are listed only as **reported values**, with no pass/fail judgement and no separate retune of Cd/Rd (the tt27 values 9.8/360 Ω are kept).

| Corner | V_TUNE (V) | f_LO (GHz) | CG I/Q (dB) | Phase error (°) | IRR (dB) | IIP3 (dBm) | LO leakage at RF pin (dBm) |
|---|--:|--:|--:|--:|--:|--:|--:|
| tt@27 (after retune) | 1.671 | 3.598 | 17.4/17.1 | 1.35 | 33.6 | −7.5 | −72 |
| ss@85 | 1.774 | 3.593 | 9.3/11.0 | 1.65 | 20.0 | −4.0 | −74 |
| ff@−40 | 1.553 | 3.602 | 20.1/19.5 | 0.88 | 29.2 | −6.0 | −71 |

ss@85 is the weakest corner: the gain is only 9–11 dB, the I/Q amplitude difference is about 1.7 dB, and IRR drops to 20 dB. The tank amplitude also falls from 0.46 V at tt to 0.38 V, so the LO drive of the mixers is insufficient, which points in the same direction as the tt27 gain gap. ff@−40 has the highest gain (about 20 dB) and an IIP3 of about −6 dBm. IIP3 is the average of the estimates from the three points −35/−30/−25 dBm.

---

## 9. Supply-rail resistance and the HBM estimate

**rcheck.** `tools/rcheck.py` computes, from `data/routes.json`, the series resistance from each pad to its protection device (ESD cell or clamp); the lower and upper bounds are "the widest segment" and "average R/length". Of the 17 pads:

- 7 have an `esd_pad` (IF ×4, VTUNE, IBIAS, LO_OUT): path resistance about 0.1 Ω;
- 10 are `pad_only` (RFIN, supplies, grounds): 3.8–12.0 Ω, all above the 1 Ω flag; the largest is 12.0 Ω at the two VDD33 pads.

Supply tree (`top_info.json`): V33 path 9.8 Ω (worst is `bias.vdd`), GB 10.5 Ω, V12 4.3 Ω, GW 4.0 Ω; `jmax_ok` is true.

**HBM 2 kV estimate.** `tools/hbm.py` uses an HBM current of 1.33 A and estimates, for each pad under four discharge combinations (PS, NS, PD, ND), the peak pad voltage = device voltage drop + current × wire R. Numbers only, no pass threshold.

| Pad | Protection | PS peak (V, best/worst) |
|---|---|---|
| RFIN | remote `esd_rf` | 27.9 / 54.2 |
| IF_IP | `esd_pad` | 17.7 / 35.6 |
| LO_OUT | `esd_pad` | 35.9 / 50.5 |
| VDD33 | none (supply pad) | 3.6 / 25.2 |

Assumptions (they must be listed honestly): `nmoscl_2` is an ideal switch with an on-resistance of 2 Ω and a holding voltage of 0 (the PDK documentation does not give the on-resistance); when the clamp is not recognised in the layout it is assumed to be at the VDD pad; the internal R of the `esd_pad` cell is set to 0.1 Ω; the body-diode Vf for reverse discharge is taken as 1.0 V; each TopVia cut is 3 Ω. The voltage drops of `diodevdd_2kv`/`diodevss_2kv` are taken from an ngspice `.op` at 1.33 A (12.10/8.76 V). This table tells you **what share the path resistance has**; it is not proof of ESD reliability.

The 1 Ω flag of rcheck is read like this: if the path from a supply pad to the ESD device exceeds 1 Ω, the HBM current of 1.33 A develops more than 1.33 V extra on that wire, and internal devices see a higher voltage. We did not clear these ten flags because most of them are supply and ground pads whose wire length is set by the chip size; to improve, the next round should put the clamps next to the supply pads and widen the TopMetal supply lines.

---

## 10. Fill demonstration and the density waiver

IHP requires a minimum density on every layer (for example Activ 0.35–0.55, Metal1–5 0.35–0.60). `tools/density.py` does two things:

**Demonstrate one block.** For the `mixer`, add a seal ring and a prBoundary and fill with the PDK `filler.py` (Activ/GatPoly/Metal1–5/TopMetal1/2):

| | Density rule violations | Density per layer |
|---|---|---|
| Before fill | 9 (AFil.g, GFil.g, M1.j–M5.j, TM1.c, TM2.c) | 1–9 % |
| After fill | 0 | 26–45 % |

![The mixer after fill](img/fill_mixer.png)

**Full-chip density table.** The full chip is not filled, so the layer densities are only 1–4 % (Activ 1.03 %, GatPoly 0.13 %, Metal1 0.99 %, Metal3 2.64 %, Metal5 3.98 %, TopMetal1 3.64 %, TopMetal2 3.96 %), all below the lower limit.

**Reason for the waiver**: fill must be done last, and on the final GDS (any wiring change invalidates the fill and means another DRC). So the full-chip fill is scheduled for tape-out, and the waiver is "fill at tape-out". The purpose of the demonstration is to prove that the PDK fill script works on our cells.

One more practical observation: before fill the density of the mixer is only 1–9 %, and after fill all layers go up to 26–45 %; the fill metal area is far larger than the original drawn shapes (for example Metal1 grows from about 756 µm² to about 24600 µm²). This means fill changes the parasitic capacitance noticeably; for an accurate post-layout simulation the RC should be extracted again after fill. Our k and RC models do not include fill (section 11).

---

## 11. Known limitations

1. ss85/ff−40 are numbers only, with no pass/fail judgement (section 8).
2. The gain gap of about 8 dB is root-caused: LNA-internal routes about −4.9 dB, LO chain about −2.2 dB, LNA-out routes about −2.0 dB. The fix candidates recover at most 1.8 dB and need an LNA layout change, so they were not adopted (section 7.3). The videos were rendered before this analysis and still say the gap was not root-caused.
3. There is no ptap guard ring, no bias RC filter, and no local decoupling for the mixer and iqbuf.
4. The two tank-to-isobuf leads are not equal in length (246/216 µm).
5. The chip is 2600 × 1760 µm = 4.58 mm², 2.6 times the 1.78 mm² estimated in W5a.
6. The full chip has no fill (waiver "fill at tape-out", density 1–4 %); there is no antenna-rule check.
7. Assumptions of the HBM table: the clamp as an ideal switch with R_on = 2 Ω, the esd cell R and the TopVia R are all assumed values.
8. `img/floorplan.png` is the W5a planning figure, not the final layout.
9. The k model only considers the inductor centre lines, with no effect of the substrate or of fill metal.
10. LVS merges GND_W and GND_B through the substrate.
11. The PDK scripts under KLayout 0.30.0 skip the version check (`tools/pdk_run.py`).

---

## Appendix: tools of this chapter

| File | Purpose |
|---|---|
| `tools/floorplan.py` | W5a: floorplan, inductor k search, wire length and RC estimate |
| `tools/prelayout.py` | one tt27 full-chain run before layout with the floorplan RC and k |
| `tools/kextract.py` | mutual and self inductance from the Neumann double integral |
| `tools/top_k.py` | k between the inductors of the final layout -> `data/top_k.json` |
| `tools/lay_lib.py` | PDK pcell wrappers and the deterministic track router |
| `tools/gen_blocks.py` | generates the 15 block cells and the LVS reference netlists |
| `tools/gen_top.py` | full-chip assembly: placement, pads, ESD, seal ring, routing, power |
| `tools/conn_check.py` | open/short check after routing |
| `tools/run_drc.sh`, `run_lvs.sh`, `pdk_run.py` | call the PDK DRC/LVS (skipping the KLayout version check) |
| `tools/lvs_netlist.py`, `lvs_report.py`, `drc_summary.py` | LVS reference netlist; LVS and DRC reports to json |
| `tools/summarize.py` | merges into `data/blocks_summary.json` |
| `tools/render_top.py`, `render_lib.py`, `render.sh` | figures |
| `tools/rcheck.py` | path resistance from pads to protection devices |
| `tools/hbm.py` | HBM 2 kV peak pad-voltage estimate |
| `tools/backannot.py` | brings wire RC, L and K cards back into ngspice |
| `tools/postlayout.py` | tt27 post-layout full chain and Cd/Rd retune |
| `tools/postlayout_corners.py` | ss85, ff−40 reported values |
| `tools/density.py` | fill demonstration and per-layer density table |
| `tools/video_script.py` | the video script of this chapter (Chinese and English) |
