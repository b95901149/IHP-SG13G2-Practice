"""fullchain.py - full-chain transient (real VCO) + measurements (CG_I/Q, I/Q phase, IRR, LO leak, currents, two-tone)."""
import sys, json, time, numpy as np
import rx, rxsim, dsp

F_RF = 3.5e9
SAVE = "v(ifpi) v(ifni) v(ifpq) v(ifnq) v(tp) v(tn) v(rfin) v(lnaout) v(xmi.lopi) v(xmi.loni) v(xmq.lopi) v(xmq.loni) v(xlna.d2) v(xlna.d1) v(xlna.g) i12 i33"
NSAVE = len(SAVE.split())

def deck(P, vtune, tones, tstop, tstep=4e-12, corner="mos_tt@27", save=SAVE, extra=""):
    net = rx.top(P, vtune=vtune, rf=tones, kick=True)
    ns = rxsim.nodesets(rx.top(P, vtune=vtune, rf=None, kick=False), corner)
    return net + "\n" + extra + "\n" + ns + f"\n.control\ntran {tstep} {tstop} 0 {tstep}\nlet i12 = -i(vdd12)\nlet i33 = -i(vdd33)\nwrdata w.txt {save}\n.endc\n"

def simulate(P, vtune, tones, tstop=300e-9, corner="mos_tt@27", swsoa=True, tstep=4e-12, name="fc", extra=""):
    return rxsim.run(deck(P, vtune, tones, tstop, tstep, corner, extra=extra), corner, swsoa=swsoa, name=name)

def cols(r):
    a = rxsim.load(r, "w.txt")
    t = a[:, 0]
    return t, {i: a[:, 2 * i + 1] for i in range(NSAVE)}

def lo_freq(t, vd, t0, t1):
    f, a = dsp.spectrum(t, vd, t0, t1, window="hann")
    m = (f > 3.0e9) & (f < 4.2e9)
    k = np.argmax(a * m)
    w = (f > f[k] - 15e6) & (f < f[k] + 15e6)
    p = a[w] ** 2
    return float((f[w] * p).sum() / p.sum()), float(a[k])

def measure_cg(P, vtune, pin=-40.0, tstop=300e-9, twin=200e-9, corner="mos_tt@27", swsoa=True, r=None, extra=""):
    """GF180 definition: CG = 20log10(Vif,diff,pk / Vin,pk matched); LO from the tank spectrum"""
    r = r or simulate(P, vtune, [(F_RF, pin)], tstop, corner, swsoa, extra=extra)
    t, c = cols(r)
    t0, t1 = tstop - twin, tstop
    flo, _ = lo_freq(t, c[4] - c[5], t0, t1)
    fif = flo - F_RF
    vin = dsp.vpk_from_dbm(pin)
    ii, qq = c[0] - c[1], c[2] - c[3]
    fi, ai = dsp.spectrum(t, ii, t0, t1, window="hann"); _, aq = dsp.spectrum(t, qq, t0, t1, window="hann")
    vi, vq = dsp.tone(fi, ai, fif, 2.5e6), dsp.tone(fi, aq, fif, 2.5e6)
    if fif < 20e6 or not (vi > 0 and vq > 0):
        raise RuntimeError(f"measure_cg: no IF tone (f_LO={flo/1e9:.4f} GHz, f_IF={fif/1e6:.1f} MHz, vi={vi:.3g}, vq={vq:.3g}); re-bisect V_TUNE so f_LO > f_RF + 20 MHz")
    # phase via lock-in at the IF frequency (peak found on the Hann spectrum)
    k = np.argmax(ai * ((fi > fif - 2.5e6) & (fi < fif + 2.5e6))); fpk = fi[k]
    zi, zq = dsp.lockin(t, ii, fpk, t0, t1), dsp.lockin(t, qq, fpk, t0, t1)
    ph = float(np.degrees(np.angle(zq / zi)))
    err = abs(abs(ph) - 90.0)
    eps = vq / vi
    phi = np.radians(err)
    irr = 10 * np.log10((1 + 2 * eps * np.cos(phi) + eps ** 2) / (1 - 2 * eps * np.cos(phi) + eps ** 2))
    # LO leakage at the RF pad (50-ohm source resistor is the termination)
    fr, ar = dsp.spectrum(t, c[6], t0, t1, window="hann")
    vleak = dsp.tone(fr, ar, flo, 4e6)
    mean = lambda x: float(np.mean(x[(t >= t0)]))
    out = dict(flo_ghz=flo / 1e9, fif_mhz=fif / 1e6, cg_i_db=float(20 * np.log10(vi / vin)), cg_q_db=float(20 * np.log10(vq / vin)),
               vif_i_mv=vi * 1e3, vif_q_mv=vq * 1e3, amp_ratio_db=float(20 * np.log10(eps)), phase_deg=ph, phase_err_deg=float(err), irr_db=float(irr),
               lo_leak_rfpad_dbm=float(dsp.dbm_from_vpk(vleak)), lo_leak_vpk_uv=vleak * 1e6,
               i_vdd12_ma=mean(c[15]) * 1e3, i_vdd33_ma=mean(c[16]) * 1e3,
               tank_amp_se=float(np.ptp(c[4][t >= t0]) / 2), time_s=r["time"])
    return out, r, (t, c)

def lo_freq_zc(t, vd, t0, t1):
    m = (t >= t0) & (t <= t1)
    tt, v = t[m], vd[m]
    idx = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    tc = tt[idx] - v[idx] * (tt[idx + 1] - tt[idx]) / (v[idx + 1] - v[idx])
    return float((len(tc) - 1) / (tc[-1] - tc[0]))

def tones_iip3(P, vtune, pins, f1=3.49e9, f2=3.51e9, tstop=300e-9, corner="mos_tt@27", swsoa=False, twin=200e-9):
    """two tones from the 50-ohm source; IF lines (actual LO from the tank zero crossings) by joint least squares over the last `twin`"""
    import lin_tb
    jobs = [dict(body=deck(P, vtune, [(f1, p), (f2, p)], tstop, corner=corner), corner=corner, swsoa=swsoa, name="fc2") for p in pins]
    res = rxsim.run_many(jobs)
    rows, soa = [], []
    for p, r in zip(pins, res):
        t, c = cols(r)
        t0, t1 = tstop - twin, tstop
        flo = lo_freq_zc(t, c[4] - c[5], t0, t1)
        fa, fb = flo - f1, flo - f2
        a_ = dsp.lsq_tones(t, c[0] - c[1], [fa, fb, abs(2 * fa - fb), abs(2 * fb - fa)], t0, t1)
        aq = dsp.lsq_tones(t, c[2] - c[3], [fa, fb, abs(2 * fa - fb), abs(2 * fb - fa)], t0, t1)
        rows.append(dict(f1_if=a_[0], f2_if=a_[1], im3_lo=a_[2], im3_hi=a_[3], q_f1_if=aq[0], q_im3_lo=aq[2], flo=flo, fa=fa, fb=fb))
        if swsoa: soa.append(r["soa"]["total"])
        rxsim.cleanup(r)
    return rows, lin_tb.iip3_from(rows, pins)

if __name__ == "__main__":
    P = rx.params()
    vt = float(sys.argv[1]) if len(sys.argv) > 1 else 1.45
    out, r, _ = measure_cg(P, vt)
    print({k: round(v, 4) for k, v in out.items()})
    print("soa", r["soa"]["total"], "ok", r["ok"], rxsim.errs(r, 3))
