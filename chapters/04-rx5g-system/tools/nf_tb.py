"""nf_tb.py - system NF (decision D3): mixer with an ideal LO, explicit trnoise current sources on every MOS (4kT*gamma*gm, gamma = 1, gm from .op,
same convention as ch3's LNA model) and on every resistor of the RF/IF path (4kT/R); Welch-averaged IF-output PSD over several seeds.
Mixer input-referred noise e_n^2 = S_out / CG_gate^2 (V^2/Hz at the RF gate, SSB convention: signal sideband only).
System: F_sys = F_lna + e_n^2 / (4kT * 50 * |Hv|^2),   Hv = V(lnaout)/V(source emf)  (|Hv| = 10^(gv/20)/2, gv = LNA gain pad->mixer gate in dB at 3.5 GHz).
trnoise white source: S_i(one-sided) = 2 NA^2 NT  (calibrated in nf_cal.py), so NA = sqrt(S_i/(2 NT))."""
import sys, json, math, numpy as np
import rx, rxsim, dsp

KB, T0 = 1.380649e-23, 300.0           # ngspice .temp 27 C
NT = 20e-12
GAMMA = 1.0
FLO = 3.6e9

def na(si):
    return math.sqrt(si / (2 * NT))

def mixer_devices(P):
    """(instance path inside the mixer, d, s, kind) for every MOS; resistor list (a, b, R) in the RF/IF path"""
    mx = P["mixer"]
    mos = [("rf1", "n1", "tail", "rf"), ("rf2", "n2", "tailb", "rf"), ("tma", "tail", "gnd", "tail"), ("tmb", "tailb", "gnd", "tail"),
           ("lo1", "ifp", "n1", "lo"), ("lo2", "ifn", "n1", "lo"), ("lo3", "ifn", "n2", "lo"), ("lo4", "ifp", "n2", "lo")]
    res = [("rlp1", "vdd", "ifp", mx["rl"]), ("rln1", "vdd", "ifn", mx["rl"]), ("rdeg", "tail", "tailb", mx["rdeg"]),
           ("rbp", "vcmrf", "rf", mx["rbm"]), ("rbn", "vcmrf", "rfn", mx["rbm"]), ("rlp", "lopi", "vcmlo", mx["rbl"]), ("rln", "loni", "vcmlo", mx["rbl"])]
    return mos, res

def bench(P, gms, noise=False, seed=1, tone=None, lo_amp=0.66, lo_cm=1.45, tstop=1.1e-6, tstep=4e-12, lo_noise_scale=1.0, res_noise=True, only=None):
    """mixer alone (instance Xm) with ideal LO, ideal RF gate source, noise sources (outside the subckt, connected to its internal nodes by hierarchical name)"""
    L = [rx.lib(P, "sim", ["bias", "mixer"])]
    L += [f"Vdd33 vdd33 0 {P['vdd33']}", f"Ib vdd33 ibias {P['ibias']}", "Rir vdd33 iref 5k",
          "Xbias ibias iref vbt vbp vcmlo vcmrf vcmiq vdd33 0 bias",
          f"Vlop lop 0 dc {lo_cm} sin({lo_cm} {lo_amp} {FLO})", f"Vlon lon 0 dc {lo_cm} sin({lo_cm} {-lo_amp} {FLO})"]
    if tone:
        L.append(f"Vrf rf 0 dc 1.5 sin(1.5 {tone[1]} {tone[0]})")
    else:
        L.append("Vrf rf 0 dc 1.5")
    L.append("Xm rf lop lon ifp ifn vdd33 vbt vcmrf vcmlo 0 mixer")
    for n in ("ifp", "ifn"):
        L += [f"Rld_{n} {n} 0 10k", f"Cld_{n} {n} 0 1p"]
    if noise:
        mos, res = mixer_devices(P)
        for name, d, s, kind in mos:
            if only and kind not in only: continue
            si = 4 * KB * T0 * GAMMA * gms[name] * (lo_noise_scale if kind == "lo" else 1.0)
            L.append(f"In_{name} xm.{d} xm.{s} dc 0 trnoise({na(si):.6e} {NT} 0 0 0 0 0)".replace("xm.gnd", "0").replace("xm.vdd", "vdd33"))
        if res_noise:
            for name, a_, b_, R in res:
                if only and "res" not in only: continue
                si = 4 * KB * T0 / R
                f = lambda x: {"vdd": "vdd33", "vcmrf": "vcmrf", "vcmlo": "vcmlo", "gnd": "0"}.get(x, "xm." + x)
                L.append(f"Ir_{name} {f(a_)} {f(b_)} dc 0 trnoise({na(si):.6e} {NT} 0 0 0 0 0)")
    L.append(f".control\nset rndseed={seed}\ntran {tstep} {tstop} 0 {tstep}\nwrdata w.txt v(ifp)-v(ifn)\n.endc")
    return "\n".join(L)

def gms_from_op(P, corner="mos_tt@27"):
    mos, _ = mixer_devices(P)
    ctl = "\n".join(f"let gm_{n} = @n.xm.x{n}.nsg13_hv_nmos[gm]\nprint gm_{n}" for n, *_ in mos)
    body = bench(P, None, noise=False).split(".control")[0] + ".control\nop\n" + ctl + "\n.endc\n"
    r = rxsim.run(body, corner, swsoa=False, name="gm")
    out = {n: r["meas"][f"gm_{n}"] for n, *_ in mos}
    rxsim.cleanup(r)
    return out

def psd_if(t, v, f0=100e6, bw=40e6, t0=100e-9, seglen=200e-9, dt=20e-12):
    tu = np.arange(t0, t[-1], dt); vu = np.interp(tu, t, v)
    n = int(round(seglen / dt)); w = np.hanning(n)
    segs = [vu[i:i + n] for i in range(0, len(vu) - n + 1, n // 2)]
    P = np.mean([np.abs(np.fft.rfft((s - s.mean()) * w)) ** 2 for s in segs], axis=0) * 2 * dt / (w ** 2).sum()
    f = np.fft.rfftfreq(n, dt)
    m = (f > f0 - bw) & (f < f0 + bw)
    return float(P[m].mean()), len(segs)

def run(P=None, seeds=range(1, 13), tstop=1.1e-6, corner="mos_tt@27", lo_noise_scale=1.0, tag=""):
    P = P or rx.params()
    gms = gms_from_op(P, corner)
    tone = (3.5e9, 5e-3)
    jobs = [dict(body=bench(P, gms, False, 1, tone=tone, tstop=200e-9), corner=corner, swsoa=False, name="nfg")]
    jobs += [dict(body=bench(P, gms, True, s, tstop=tstop, lo_noise_scale=lo_noise_scale), corner=corner, swsoa=False, name="nfn") for s in seeds]
    res = rxsim.run_many(jobs)
    a = rxsim.load(res[0], "w.txt"); t = a[:, 0]
    f, sp = dsp.spectrum(t, a[:, 1], 100e-9, 200e-9, window="hann")
    vif = dsp.tone(f, sp, FLO - 3.5e9, 6e6)
    cg_gate = vif / tone[1]
    psds, nseg = [], 0
    for r in res[1:]:
        b = rxsim.load(r, "w.txt")
        p, n = psd_if(b[:, 0], b[:, 1]); psds.append(p); nseg += n
    S = float(np.mean(psds))
    en2 = S / cg_gate ** 2                       # V^2/Hz at the gate, SSB convention
    for r in res: rxsim.cleanup(r)
    return dict(cg_gate_db=20 * np.log10(cg_gate), s_out_v2hz=S, s_out_seed_spread_pct=float(np.std(psds) / np.mean(psds) * 100), n_segments=nseg,
                en_nv_rthz=math.sqrt(en2) * 1e9, en2=en2, gms=gms, seeds=len(psds))

def nf_numbers(res, gv_db, nf_lna_db, rs_eq=None):
    """gv_db: LNA gain pad->mixer gate (3.5 GHz) as 20log10(V(lnaout)/V(matched-input peak) ) = 20log10(2|Hv|)"""
    Hv = 10 ** (gv_db / 20) / 2
    kt4 = 4 * KB * T0
    f_lna = 10 ** (nf_lna_db / 10)
    f_sys = f_lna + res["en2"] / (kt4 * 50 * Hv ** 2)
    out = dict(nf_sys_ssb_db=10 * np.log10(f_sys), mixer_contrib_db=10 * np.log10(f_sys / f_lna))
    if rs_eq:
        fm_ssb = 1 + res["en2"] / (kt4 * rs_eq)
        out.update(mixer_nf_ssb_db=10 * np.log10(fm_ssb), mixer_nf_dsb_db=10 * np.log10(1 + (fm_ssb - 1) / 2), rs_eq=rs_eq)
    return out

if __name__ == "__main__":
    P = rx.params()
    o = run(P, seeds=range(1, 5), tstop=0.6e-6)
    print({k: v for k, v in o.items() if k != "gms"})
