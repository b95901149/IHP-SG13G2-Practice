"""dsp.py - small helpers: lock-in at a known frequency, Hann spectrum, dBm conversions."""
import numpy as np

def lockin(t, v, f, t0, t1):
    """complex phasor (peak amplitude, phase ref cos) of v at frequency f over [t0,t1], t resampled uniformly"""
    m = (t >= t0) & (t <= t1)
    tt, vv = t[m], v[m]
    w = 2 * np.pi * f
    z = 2 * np.trapezoid(vv * np.exp(-1j * w * tt), tt) / (tt[-1] - tt[0])
    return z  # abs = peak amplitude, angle = phase (cos reference)

def resample(t, v, dt, t0, t1):
    tu = np.arange(t0, t1, dt)
    return tu, np.interp(tu, t, v)

def spectrum(t, v, t0, t1, dt=2e-12, window="hann"):
    tu, vu = resample(t, v, dt, t0, t1)
    n = len(vu)
    w = np.hanning(n) if window == "hann" else np.ones(n)
    X = np.fft.rfft(vu * w) / (w.sum() / 2)
    f = np.fft.rfftfreq(n, dt)
    return f, np.abs(X)

def tone(f, a, f0, bw=3e6):
    m = (f > f0 - bw) & (f < f0 + bw)
    return float(a[m].max()) if m.any() else 0.0

def vpk_from_dbm(p):
    return float(np.sqrt(2 * 50 * 1e-3 * 10 ** (p / 10)))

def dbm_from_vpk(v, r=50.0):
    return 10 * np.log10(max(v, 1e-30) ** 2 / (2 * r) / 1e-3)


def lsq_tones(t, v, freqs, t0, t1, dt=2e-12):
    """joint least-squares amplitudes (peak) of tones at `freqs` (+ DC + linear drift) over [t0,t1]: immune to window leakage between close lines"""
    tu, vu = resample(t, v, dt, t0, t1)
    x = tu - tu[0]
    cols = [np.ones_like(x), x / (x[-1] + 1e-30)]
    for f in freqs:
        cols += [np.cos(2 * np.pi * f * x), np.sin(2 * np.pi * f * x)]
    A = np.stack(cols, axis=1)
    sol, *_ = np.linalg.lstsq(A, vu, rcond=None)
    return [float(np.hypot(sol[2 + 2 * i], sol[3 + 2 * i])) for i in range(len(freqs))]
