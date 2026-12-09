# Handoff: ch4 → ch5 (2026-12-10)

Read first: `docs/PLAN_RX5G.md` §1, §3 (ch5 row), §5.2 (W5a–W5e); then this page. Numbers: `chapters/04-rx5g-system/data/{ch4_typ,ch4_corners,design_values,bias_table,lo_leak_k}.json`. Netlists: `chapters/04-rx5g-system/netlist/rx_top_sim.cir` (sim) and per-block `*_lvs.cir` (LVS lines from `tools/rx.py`, the single source of truth).

## G2 decision
At typical full chain the cumulative spend was about $35.6, under the $45 limit. **I/Q stays: two mixers, RC-CR, iqbuf and q_iqbuf all go into ch5.**

## Final blocks (pre-layout, tt27)
Rails: VDD12 (LNA only) and VDD33 (everything else). External Ibias is 100 µA.

| Block | Key devices / values | I (mA) | Area estimate (mm²) |
|---|---|--:|--:|
| LNA (lv) | ch3 core. Cm removed. Cd 11.0 µm side. Cout rfcmim 14.89 µm. **Rd 300 Ω across Ld**. Iref from an hv PMOS mirror. | 4.29 @1.2 V | 0.26 (3 inductors) |
| Mixer ×2 (hv) | RF pair 60/0.45. Tails 540/1.0 (split) with RDEG 80 Ω. LO quad 20/0.45. RL 705 Ω rppd (5 µm wide, parallel strips). CL 0.2 pF. CRFN 4 pF. CLO 1 pF. | 2.9 each | 0.015 each |
| VCO (hv) | Cross-coupled pair 60/0.45. PMOS top source 40/1 ×10 into the inductor3 centre tap. SVaricap w3.74/l0.3/Nx10 ×16. | 4.1 | 0.045 |
| isobuf | Pair 70/0.45. Tail 510/0.5. RD 700 Ω. | 3.7 | 0.01 |
| RC-CR | I path 426 Ω / 0.10 pF; Q path 413 Ω / 0.10 pF. | — | <0.005 |
| iqbuf ×2 | Preamp 40/0.45 + tail 360/0.5, RD 1 k. Output 40/0.45 + tail 720/0.5, RD 700. | ≈10 each | 0.015 each |
| LO test buffer | Pair 40/0.45. Tail 240/0.5. 50 Ω back-termination. CBO 2 pF. Bias from vcmiq/vbq. | 1.8 | 0.01 |
| Bias + biasq | Dividers (rhigh) give VCM_RF 1.55 V, VCM_LO 2.3 V, vcmiq 1.90 V. vbt diode 36/1. | 1.0 | 0.01 + decaps |
| Decaps | 20 pF cmim units (≤ 5625 µm² each) | — | about 0.08 |

The area figures are rough: device and inductor footprint × 1.3, excluding pads and routing. Core total is about 0.5 mm² before pads. Power is about 113 mW (VDD33 32.7 mA).

## Inductors (outer diameter)
| Name | Type | L | Q | Outer |
|---|---|---|---|---|
| Lg | inductor2 w10 s2.1 d226.39 nr3 | 4.51 nH | 7.7 | 295 µm |
| Ld | inductor2 w10 s2.1 d217.33 nr3 | 4.30 nH | 8.0 | 286 µm |
| Ls | inductor2 w12 s2.1 d132.1 nr1 | 0.32 nH | 5.7 | 156 µm |
| LT (VCO tank) | **inductor3** w6 s2.1 d97.82 nr4 | 3.14 nH diff (two halves, k 0.85) | 7.5 | 158 µm |

## Must carry into ch5
- **The inductor coupling limit is now k ≤ 0.001, tighter than the plan's 0.01.**
  - At tt27, k = 0.01 between the tank and Lg gives −31.0 dBm LO leakage at the RF pad; between the tank and Ls, −46.4 dBm.
  - Leakage scales at 20 dB/decade, so k ≈ 0.001 gives about −51 dBm.
  - Update PLAN §1 (floor-plan rule) accordingly.
- **CG/IIP3 margins are thin.**
  - Typical: CG_Q 25.12 dB (0.12 dB margin), IIP3 −10.81 dBm (0.19 dB margin).
  - Route RC will push both below spec. Re-tune Cd and Rd post-route at tt27 first (the GF180 ch8 lesson).
- **Corners are report-only.**
  - CG ranges 20.9–27.3 dB; IIP3 ranges −14.3 to −8.5 dBm.
  - IRR reaches 20.5 dB at ff@85 and 23.6 dB at ss@85.
  - I/Q phase is ≤ 1.83° (pass), and the VCO covers 15/15 (V_TUNE 1.27–1.44 V, about 8 % range margin each side).
- **The I/Q chain is amplitude-limited.** Keep the RC-CR R/C layout symmetric and keep iqbuf next to the mixers (plan §1).
- **SOA.**
  - lv shows 0 warnings in all corners.
  - The hv VDB > 1.6 V hits are a model artefact, counts only.
  - The LO switch Vgb peaks at 3.16 V at cold/fast corners (model limit 3.0 V, rating 3.3 V); this is a known limit.
- **Missing pieces.**
  - IF, LO-out and V_TUNE pads have no ESD yet.
  - The hot-resistor current-density limit is not given in the PDK docs ("contact-limited").
  - System NF is an estimate (mixer trnoise + Friis): single IF channel 5.90 dB, I/Q combined 3.06 dB.

## Budget
- ch4 actual: $18.59 (Opus 4.90, Sonnet 11.08, Fable 2.61; cap $22); per-model JSON in `docs/handoff/ch4_usage.json`.
- Cumulative ≈ $46.0 (end-of-ch4 cap $52).
- Next checkpoint: $70 at ch5 LVS pass.
