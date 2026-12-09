"""lin_tb.py - LNA + both mixers + bias with an ideal differential 3.6 GHz LO (amplitude/CM as delivered by the iqbuf): CG and two-tone IIP3 at the RF pad.
Tones 3.49 / 3.51 GHz (IF 110 / 90 MHz, IM3 at 130 / 70 MHz, no IM3 on a fundamental's IF), window = 100 ns (coherent with all tones), rect window, 40 ns settling."""
import sys, json, numpy as np
import rx, rxsim, dsp

F1, F2, FLO = 3.49e9, 3.51e9, 3.6e9
PINS = [-45.0, -40.0, -35.0, -30.0]

def bench(P, tones, lo_amp=0.66, lo_cm=1.45, mode="lna", tstop=140e-9, tstep=4e-12, vgate_probe=True):
    L = [rx.ESD_INC, rx.lib(P, "sim", ["lna", "bias", "mixer"])]
    L += [f"Vdd12 vdd12 0 {P['vdd12']}", f"Vdd33 vdd33 0 {P['vdd33']}", f"Ib vdd33 ibias {P['ibias']}",
          "Xbias ibias iref vbt vbp vcmlo vcmrf vcmiq vdd33 0 bias", "Xlna rfin lnaout vdd12 0 iref lna",
          f"Vlop lop 0 dc {lo_cm} sin({lo_cm} {lo_amp} {FLO})", f"Vlon lon 0 dc {lo_cm} sin({lo_cm} {-lo_amp} {FLO})",
          "Xmi lnaout lop lon ifpi ifni vdd33 vbt vcmrf vcmlo 0 mixer", "Xmq lnaout lop lon ifpq ifnq vdd33 vbt vcmrf vcmlo 0 mixer"]
    for n in ("ifpi", "ifni", "ifpq", "ifnq"):
        L += [f"Rld_{n} {n} 0 10k", f"Cld_{n} {n} 0 1p"]
    for i, (f, pdbm) in enumerate(tones):
        L.append(f"Vrf{i} s{i} s{i + 1} dc 0 sin(0 {2 * dsp.vpk_from_dbm(pdbm):.6e} {f})")
    L += [f"Vrfg s{len(tones)} 0 0", "Rs s0 rfin 50"]
    L.append(f".control\ntran {tstep} {tstop} 0 {tstep}\nwrdata w.txt v(ifpi)-v(ifni) v(lnaout)\n.endc")
    return "\n".join(L)

def analyse_tones(t, vif, f1, f2, flo, t0, t1, win="rect", dt=2e-12):
    f, a = dsp.spectrum(t, vif, t0, t1, dt=dt, window=win)
    fa, fb = flo - f1, flo - f2      # IF of f1, f2
    out = dict(f1_if=dsp.tone(f, a, fa, 1.5e6), f2_if=dsp.tone(f, a, fb, 1.5e6),
               im3_lo=dsp.tone(f, a, abs(2 * fa - fb), 1.5e6), im3_hi=dsp.tone(f, a, abs(2 * fb - fa), 1.5e6))
    return out

def iip3_from(rows, pins):
    """rows: per-pin dicts; IIP3 = Pin + (P_fund - P_im3)/2 using worst (lower-IIP3) side; also slopes"""
    pf = np.array([20 * np.log10(0.5 * (r["f1_if"] + r["f2_if"])) for r in rows])
    p3 = np.array([20 * np.log10(0.5 * (r["im3_lo"] + r["im3_hi"]) + 1e-18) for r in rows])
    ii = np.array(pins) + (pf - p3) / 2
    sl_f = np.polyfit(pins, pf, 1)[0]; sl_3 = np.polyfit(pins, p3, 1)[0]
    return dict(iip3_each=[float(x) for x in ii], slope_fund=float(sl_f), slope_im3=float(sl_3), pf_db=[float(x) for x in pf], p3_db=[float(x) for x in p3])

def run(P, corner="mos_tt@27", pins=PINS, **kw):
    tstop = kw.pop("tstop", 140e-9)
    jobs = [dict(body=bench(P, [(3.5e9, -40.0)], tstop=tstop, **kw), corner=corner, swsoa=False, name="lin1")]
    jobs += [dict(body=bench(P, [(F1, p), (F2, p)], tstop=tstop, **kw), corner=corner, swsoa=False, name="lin2") for p in pins]
    res = rxsim.run_many(jobs)
    out = {}
    a = rxsim.load(res[0], "w.txt"); t = a[:, 0]
    f, sp = dsp.spectrum(t, a[:, 1], tstop - 100e-9, tstop, window="hann")
    vif = dsp.tone(f, sp, FLO - 3.5e9, 3e6)
    out["cg_db"] = float(20 * np.log10(vif / dsp.vpk_from_dbm(-40.0)))
    out["lna_gv_db_at_pad_chain"] = float(20 * np.log10(dsp.tone(*dsp.spectrum(t, a[:, 2], tstop - 100e-9, tstop, window="hann")[:2], 3.5e9, 20e6) / dsp.vpk_from_dbm(-40.0)))
    rows = []
    for p, r in zip(pins, res[1:]):
        b = rxsim.load(r, "w.txt")
        rows.append(analyse_tones(b[:, 0], b[:, 1], F1, F2, FLO, tstop - 100e-9, tstop))
    out["rows"] = rows
    out.update(iip3_from(rows, pins))
    
    out["pins"] = pins
    for r in res: rxsim.cleanup(r)
    return out

if __name__ == "__main__":
    P = rx.params()
    o = run(P)
    print({k: (np.round(v, 2).tolist() if isinstance(v, (list, np.ndarray)) and k != "rows" else v) for k, v in o.items() if k != "rows"})
