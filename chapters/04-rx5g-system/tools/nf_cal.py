"""nf_cal.py - calibrate ngspice trnoise: current source I(NA, NT) into R -> one-sided voltage PSD vs frequency; also timestep regularity"""
import numpy as np, rxsim
R = 1000.0; NT = 4e-12; NA = 1e-6
body = f"I1 0 n dc 0 trnoise({NA} {NT} 0 0 0 0 0)\nR1 n 0 {R}\n.control\nset rndseed=3\ntran {NT} 3u 0 {NT}\nwrdata w.txt v(n)\n.endc\n"
r = rxsim.run(body, swsoa=False, name="ncal")
a = rxsim.load(r, "w.txt"); t, v = a[:, 0], a[:, 1]
print("steps", len(t), "dt min/mean/max", np.diff(t).min(), np.diff(t).mean(), np.diff(t).max())
dt = NT
tu = np.arange(100e-9, 3e-6, dt); vu = np.interp(tu, t, v)
n = 2500
segs = [vu[i:i + n] for i in range(0, len(vu) - n + 1, n)]
w = np.hanning(n)
P = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0) * 2 * dt / (w ** 2).sum()
f = np.fft.rfftfreq(n, dt)
for lo, hi in [(20e6, 60e6), (60e6, 140e6), (200e6, 400e6), (1e9, 2e9), (3e9, 4e9), (10e9, 20e9), (50e9, 100e9)]:
    m = (f > lo) & (f < hi)
    print(f"{lo/1e9:.2f}-{hi/1e9:.2f} GHz  S_i = {P[m].mean()/R**2:.3e}  /(2 NA^2 NT) = {P[m].mean()/R**2/(2*NA**2*NT):.2f}")
print("var", v[t > 100e-9].var(), "expected S*BW", 2 * NA ** 2 * NT / (2 * NT))
