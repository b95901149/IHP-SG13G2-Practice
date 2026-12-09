# Handoff: ch3 → ch4 (2026-12-10)

Read first: `docs/PLAN_RX5G.md` §1.2, §3 (ch4 row), §4, §5; then this page. Numbers are in `chapters/03-lna-design/data/ch3_results.json` (and `hbt_compare.json`).

## LNA (final, pre-layout)
Inductively degenerated cascode, `sg13_lv_nmos` L = 0.13 µm, VDD 1.2 V, Id 4.31 mA (tt27; 3.99–4.74 mA over 15 corners). Includes pad + ESD as a fixed input load.

| Spec | Result tt27 | 15 corners worst |
|---|---|---|
| S11 3.3–3.8 GHz ≤ −10 dB | −13.5 dB | −12.1 dB (ff@85) |
| S21 @3.5 GHz ≥ 15 dB | 17.5 dB (in-band min 15.5) | 16.6 dB (ss@85) |
| NF @3.5 GHz ≤ 2.5 dB | 2.00 dB (γ=1; 1.81 / 2.27 for γ=2/3 / 1.5) | 2.05 dB |
| μ > 1 (0.1–20 GHz) | 1.00001 at the 0.1 GHz edge; 2.05 at 3.5 GHz | same |
| IIP3 (two-tone 3.45/3.55 GHz) | −10.4 dBm (worst of −35…−20 dBm per tone) | tt27 only |
| SOA | DC 0 warnings; transient ≤ −30 dBm: 1.46 V, 0 warnings | −20 dBm: 1.96 V (known limit) |

LVS netlist (`chapters/03-lna-design/netlist/lna_lvs.cir`); the sim version is `netlist/lna_sim.cir` (π inductor models, pad oxide + substrate network, Rg, noise sources, ideal Rb 20 k):
```spice
.subckt lna_core RFIN OUT VDD VSS IREF
D1 VDD RFIN VSS diodevdd_2kv m=1
D2 VDD RFIN VSS diodevss_2kv m=1
C1 RFIN G0 VSS rfcmim w=60u l=60u wfeed=2u
L1 G0 G VSS inductor w=10u s=2.1u d=226.39u nr_r=3      * Lg 4.51 nH, Q 7.7
R1 IREF G VSS rhigh w=1u l=14u m=1 b=0                  * ~20 k
C2 IREF VSS cmim w=20u l=20u m=1
MR IREF IREF VSS VSS sg13_lv_nmos w=24u l=0.13u ng=8 m=1  * mirror 86:8, Iref = Id/10.75
M1 D1 G S1 VSS sg13_lv_nmos w=258u l=0.13u ng=86 m=1
C3 G S1 cmim w=3.6u l=3.6u m=1                          * Cex 9.5 fF
L2 S1 VSS VSS inductor w=12u s=2.1u d=132.1u nr_r=1     * Ls 0.32 nH
M2 D2 VDD D1 VSS sg13_lv_nmos w=132u l=0.13u ng=44 m=1
C4 VDD VSS cmim w=20u l=20u m=1
L3 D2 VDD VSS inductor w=10u s=2.1u d=217.33u nr_r=3    * Ld 4.30 nH, Q 8.0
C5 D2 VDD cmim w=8.44u l=8.44u m=1                      * Cd 108 fF
C6 D2 OUT VSS rfcmim w=14.89u l=14.89u wfeed=2u         * Cout 335 fF
C7 OUT VSS cmim w=8.8u l=8.8u m=1                       * Cm 118 fF
.ends lna_core
```
Output is matched to 50 Ω. ch4 must re-tune Cout/Cm (or Cd) for the mixer input impedance.

## Ready to use
- `chapters/03-lna-design/tools/`: `spiral.py` (pcell lEstim/rEstim, identical to the Tcl to 4e-16, plus skin ladder and substrate π; it emits the sim subckt and the LVS line), `input_load.py`, `lna.py` (netlist builder: sim and LVS), `lab.py` (one-shot sim, own Nelder–Mead), `run_all.sh`.
- Fixed input load: ESD 21.7 + 33.0 fF; pad oxide 79.8 fF (hand-calculated, 80 µm octagon TM2..M3) in series with substrate Rsi 3.0 k ‖ Csi 17 fF. Total ≈ 70 fF / 4.5 kΩ equivalent at 3.5 GHz.

## Known limits / traps
- **PSP103 under our OSDI (OpenVAF 23.5, OSDI 0.3) gives zero MOS noise.** NF uses an external 4kTγgm (Rn + 0 V sense + CCCS F) plus a real Rg (7 Ω/sq). Induced gate noise is ignored. Any ch4 noise (system NF) needs the same model on every MOS, or OpenVAF-reloaded (OSDI 0.4). Downloading it needs the user's OK.
- Large-signal SOA: the M2 drain exceeds 1.5 V above −30 dBm. Blockers need a system-level look.
- All three inductors −10 % together: S11 −8.6 dB. Inductor substrate R/C are estimates (EM in ch6).
- Pre-layout. The bias is an ideal Iref (ch4 builds the bias block). Inductor outer diameters: Lg 295, Ld 280, Ls 156 µm.
- `sim.py`: SOA counts are only meaningful in .op/.tran. AC/.sp prints garbage OSDI values, so exclude them. Use `.nodeset` to avoid false DC warnings.
- HBT side table: npn13G2 Nx=4 has 2× gm, ¼ Cin, fT 176–329 GHz at 1–6 mA. The MOS NFmin there is optimistic (external model).

## Budget
ch3 actual: $8.94 API-equivalent (Opus 4.04, Sonnet 4.90; limit $11); per-model JSON in `docs/handoff/ch3_usage.json`. Cumulative ≈ $27.4 vs the $31 checkpoint. Next checkpoint G2 (ch4 typical full chain): $45.
