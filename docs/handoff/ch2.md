# Handoff: ch2 → ch3 (2026-12-09)

Read first: `docs/PLAN_RX5G.md` §1.2, §3 (ch3 row), §4, §5; then this page. The numbers are in `chapters/02-layout-drc-lvs/data/ch2_results.json`.

## Ready to use
- **`tools/sim.py`** (W0): ngspice+OSDI runner. It loads lv+hv MOS corner files plus RES/CAP/HBT. 15 corners (`--corners all`), parallel, `--swsoa`. SOA warnings are counted per (device, type, max). JSON out. `--selftest` re-computes the ch1 point exactly (257.328 µA, 0.000 %). `--check-direction`: wcs = slow (rsil +15 % R, cmim +10 % C vs typ); bcs = fast.
  - The netlist body carries its own `.control` block. Every `name = number` line comes back in `meas`. The `.meas`-failure path and the hv SOA message format are untested.
  - Run it inside WSL: `bash tools/sim_selftest.sh`.
- **Usage tools**: `tools/claude_usage.py`, `ch_usage_models.py`, `claude_windows.py`. Transcripts are in `%USERPROFILE%/.claude/projects/D--clin-IHP-SG13G2-PDK-practice/`.
- **ch2 layout kit** (`chapters/02-layout-drc-lvs/tools/`):
  - `zoo_lib.pcell()`: calls the PDK pcells.
  - `lvs_netlist.py`: device-list JSON → LVS netlist. Inductors take `w s d nr_r`; bondpad is dropped; rfmode is 0.
  - `run_drc.sh`: uses `--no_density`. `run_lvs.sh`: uses flat mode, `--top_lvl_pins --ignore_top_ports_mismatch`.
  - `drc_summary.py` and `lvs_report.py` write JSON.
  - All 16 device types pass DRC (0) and LVS (match): lv/hv nmos/pmos, cmim, rfcmim, rsil, rppd, rhigh, SVaricap (`sg13_hv_svaricap`), inductor2 (LVS class `inductor`), inductor3, diodevdd/vss_2kv, nmoscl_2, bondpad (layout only), sealring.

## Decisions
- **MIM**: series caps in the RF path use `rfcmim` (its model has substrate Cox/Csub/Rsub and series L; valid for w,l 7–75 µm). Bypass and decap use `cmim`. ch2's `lna_in` still uses cmim (it is only an LVS demo). ch3 switches it.
- The pcell traps are `Calculate="C"` for cmim and `Calculate="R"` for the resistors. Never use the rfnmos pcell.

## Known limits carried forward
- KLayout in WSL is 0.30.0; the PDK pins ≥ 0.30.5. Because of that:
  - `pdk_run.py` skips the version guard.
  - LVS uses a patched deck copy (`make_deck.sh` adds a lowercase-model-name line). It is not verified on 0.30.5. Upgrading KLayout would remove both hacks.
- Density, filler and antenna checks were not run (ch5). `nmoscl_2` is unlabelled.
- Pcells load from the ciel copy (`/root/.ciel/ihp-sg13g2`) because the git submodule is empty. The decks come from `/root/IHP-Open-PDK`.

## ch3 starts with
1. The fixed input load:
   - ESD diodes. Their model is available via sim.py.
   - Pad capacitance, calculated by hand, because the bondpad model is empty.
   - Write it into `ch3_results.json`.
2. A `spiral.py` that uses the pcell `lEstim`/`rEstim` (`inductors_code.py:72-73`).
3. A Vdsat/headroom budget for a 1.2 V cascode. Then the LNA with sim.py over 15 corners and SOA.

## 進度回報
每 30–60 分鐘更新 `Progress.md` 頂端的「目前狀態」，以中文為主（`docs/PLAN_RX5G.md` §5.1）。

## Budget
W0+ch2 actual: $10.52 API-equivalent (Opus 2.35, Sonnet 8.17; limit $12); per-model JSON in `docs/handoff/ch2_usage.json`. Cumulative cap check at the end of ch3: $31.
