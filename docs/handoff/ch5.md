# Handoff: ch5 → ch6 (2026-12-10)

Read first: `docs/PLAN_RX5G.md` §1 and §5.2, then this page.

- Numbers live in `chapters/05-rx5g-layout/data/`:
  - `postlayout_{tt27,ss85,ffm40}.json`
  - `top_k.json`
  - `top_lengths.json`
  - `rcheck.json`
  - `hbm.json`
  - `density.json`
- Layout: `chapters/05-rx5g-layout/layout/rx_top.gds`, built by `tools/gen_top.py` and run with `tools/run_top.sh`.
- Decisions are recorded in the "ch5 決策紀錄" table in `Progress.md`.

## Sign-off status
| Check | Result |
|---|---|
| DRC (run_drc.py maximal, `--no_density`) | **0 violations** (34 s) |
| LVS (run_lvs.py flat, `--top_lvl_pins`) | **match**, 177 devices / 76 nets after LVS merging (3 `nmoscl_2` placed, 2 after merge) |
| Die / pads | 2600 × 1760 µm = 4.58 mm², 17 pads, PDK bondpad, sealring, ESD on RF, IF×4, LO-out, V_TUNE |
| Inductor coupling (Neumann, placed) | LT ↔ Lg/Ld/Ls: \|k\| ≤ 1.83e-4 (target 0.001 ✅). Lg–Ls 1.85e-3, Lg–Ld 5.3e-4, Ld–Ls 5.4e-4: the Lg–Ls pair inside the LNA is over 0.001. All pairs are simulated as K cards. |
| Matched lengths | lnaout I/Q 740.4/740.4 µm. IF 713.8/711.8 µm (×2). LO I/Q 411.7–421.0 µm. tank↔LT 38/38 µm. tank→isobuf **246.3/216.1 µm (unequal)**. |
| Fill | Mixer demo: density deck 9 → 0 violations. Full chip 1–4 % → waiver "fill at tape-out". |
| HBM 2 kV (estimate, report-only) | Worst is RFIN: PS +54 V / ND −49 V (pessimistic, using the far GND pad). |

## Post-layout results (RC + L + k back-annotated, `tools/postlayout*.py`)
After the tt27 retune: Cd 11.0 → **9.8**, Rd 300 → **360 Ω**. V_TUNE was re-bisected per corner.

| Corner | V_TUNE (V) | f_LO (GHz) | CG I/Q (dB) | IRR (dB) | Phase err (°) | IIP3 (dBm) | LO leak RF pad (dBm) | I33 (mA) |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| ch4 pre-layout tt27 | 1.353 | 3.600 | 25.3 / 25.1 | 40.0 | 0.26 | — | −151 | 32.7 |
| tt27 before retune | 1.671 | 3.598 | 16.3 / 16.0 | 33.7 | 1.34 | −6.3 | −72 | 32.7 |
| **tt27 after retune** | 1.671 | 3.598 | **17.4 / 17.1** | 33.6 | 1.35 | −7.5 | −72 | 32.7 |
| ss85 (report-only) | 1.774 | 3.593 | 9.3 / 11.0 | 20.0 | 1.65 | −4.0 | −74 | 32.8 |
| ff−40 (report-only) | 1.553 | 3.602 | 20.1 / 19.5 | 29.2 | 0.88 | −6.0 | −71 | 31.8 |

- IIP3 is the mean of the three per-level estimates at −35, −30 and −25 dBm.
- The tt27 IIP3 runs left out the K cards (k ≤ 2e-3, so I expect no effect).
- **Trap:** the ch4 V_TUNE gives f_LO = 3.447 GHz post-layout, below f_RF, so there is no IF tone. Always re-bisect V_TUNE before measuring CG. `fullchain.measure_cg` now raises a clear error in this case.

## Known limits (carry into ch6 or the write-up)
1. **About 9 dB CG loss versus pre-layout: root-caused** (`tools/ablate.py`, `ablate2.py`, `data/ablate{,2}_tt27.json`). Add-one / remove-one CG_I deltas:
   - (f) LNA-internal routes: −4.5 / −4.9 dB.
     - s1 −2.6: 5.7 Ω in M1's source degenerates it versus the mirror MR, so I(VDD12) falls 4.29 → 3.39 mA.
     - g0/g −1.5 and d2 −0.7: about 20 Ω of series R in the 50 Ω match loop.
   - (b) LO chain: −2.2 / −2.2 dB. Tank 0.60 → 0.46 V; LO at the mixer gates 1250 → 891 mV; IRR 40 → 34.6 dB.
   - (a) lnaout to the I/Q mixers: −1.7 / −2.0 dB.
   - (d) IF and LO_OUT: −0.2 dB.
   - (e) k: 0 dB.
   - (c) GND merge and rails: not modelled in the deck.
   - One fix loop, simulated:
     - smaller MR (18/0.13, ng 6): +1.0 dB;
     - s1 R/4: +1.4 dB;
     - both: +1.8 dB.

     Not adopted: each needs an LNA layout change plus DRC/LVS, for at most 1.8 dB. Real fix for ch6: re-floorplan Lg/Ls against M1 while keeping the LT↔L* k ≤ 0.001.
   - ss85 is the weak corner: CG 9–11 dB, IRR 20 dB.
   - LVS count note: the "201 devices" in commit 9487455 was the number of instance lines in `lvs/rx_top.cir`. LVS has reported 177 = 177 since then, after merging parallel and series devices, so nothing was removed.
2. LO leakage at the RF pad is −72 dBm versus −151 pre-layout. The back-annotated coupling paths (shared rails, route C) dominate.
3. ss85 and ff−40 are report-only. There is no retune per corner, except V_TUNE.
4. Not done:
   - ptap guard rings around the LNA and VCO;
   - bias RC filters;
   - local decaps for the mixer and iqbuf (only 8 global decaps);
   - antenna check;
   - full-chip fill (waiver).
5. Die is 4.58 mm² versus the 1.78 mm² estimate. Pads plus inductor keep-outs dominate.
6. Assumptions:
   - TopVia R is 3 Ω/cut.
   - In-cell R for the ESD cell is 0.1 Ω.
   - The `nmoscl_2` clamp is an ideal switch with Ron 2 Ω; the PDK gives no Ron or holding voltage.
   - The k model ignores substrate and fill.
7. `img/floorplan.png` is the W5a plan, not the final layout (see `img/rx_top.png`).
8. KLayout 0.30.0: the LVS deck version guard is skipped. Deck patches are in `tools/env.sh` and `run_lvs.sh`.

## Usage
- ch5 total: **$41.85** including the 8 dB root-cause pass and the video re-render (`docs/handoff/ch5_usage.json`).
- Cumulative is about $87.9. The user raised the cap from $85 to $110 at about 16:40.
- ss85 and ff−40 were held by the >$70 rule, then run after the cap was raised.
- W6 done: English guide, zh/en html and pdf, README, site entry, and CHANGELOG/feed.
- Videos: re-rendered with the ablation scene (7b): zh 447 s and en 465 s, **not uploaded**. No .srt files; `build_site_data.py` now links srt only if it exists.
