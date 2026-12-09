"""lo_tb.py - quadrature LO chain with an ideal differential tank source (3.6 GHz): amplitude, CM, I/Q phase error at the mixer LO gates."""
import sys, numpy as np
import rx, rxsim, dsp

def bench(P, f=3.6e9, amp=0.6, vcm=0.995, tstop=24e-9, tstep=4e-12):
    L = [rx.ESD_INC, rx.lib(P, "sim", ["bias", "biasq", "mixer", "isobuf", "iqnet", "iqbuf", "q_iqbuf"])]
    L += [f"Vdd33 vdd33 0 {P['vdd33']}", f"Ib vdd33 ibias {P['ibias']}", "Rir vdd33 iref 5k",
          "Xbias ibias iref vbt vbp vcmlo vcmrf vcmiq vdd33 0 bias", "Xbq ibias vbq vdd33 0 biasq",
          f"Vtp tp 0 dc {vcm} sin({vcm} {amp} {f})", f"Vtn tn 0 dc {vcm} sin({vcm} {-amp} {f})",
          "Xiso tp tn iso_p iso_n vdd33 vcmiq vbq 0 isobuf",
          "Xph iso_p iso_n i_xp i_xn q_yp q_yn vcmiq 0 iqnet",
          "Xib i_xp i_xn i_op i_on vdd33 vcmiq vbq 0 iqbuf", "Xqb q_yp q_yn q_op q_on vdd33 vcmiq vbq 0 q_iqbuf",
          "Vrf rf 0 1.5", "Xmi rf i_op i_on ifpi ifni vdd33 vbt vcmrf vcmlo 0 mixer", "Xmq rf q_op q_on ifpq ifnq vdd33 vbt vcmrf vcmlo 0 mixer",
          f".control\ntran {tstep} {tstop} 0 {tstep}\nwrdata w.txt v(xmi.lopi) v(xmi.loni) v(xmq.lopi) v(xmq.loni) v(iso_p) v(iso_n) v(i_xp) v(i_xn) v(q_yp) v(q_yn)\n.endc"]
    return "\n".join(L)

def measure(P, f=3.6e9, amp=0.6, corner="mos_tt@27", tstop=24e-9):
    r = rxsim.run(bench(P, f, amp, tstop=tstop), corner, swsoa=False, name="lo")
    a = rxsim.load(r, "w.txt")
    t = a[:, 0]
    col = lambda k: a[:, 2 * k + 1]
    t0, t1 = tstop - 12e-9, tstop
    ph = lambda x: dsp.lockin(t, x, f, t0, t1)
    zi = ph(col(0)) - ph(col(1)); zq = ph(col(2)) - ph(col(3))
    zt = ph(col(4)) - ph(col(5))
    zxi = ph(col(6)) - ph(col(7)); zxq = ph(col(8)) - ph(col(9))
    rxsim.cleanup(r)
    m = (t >= t0)
    out = dict(amp_i_diff=float(abs(zi)), amp_q_diff=float(abs(zq)), ratio_db=float(20 * np.log10(abs(zq) / abs(zi))),
               phase_deg=float(np.degrees(np.angle(zq / zi))), dc_lopi=float(col(0)[m].mean()), iso_diff=float(abs(zt)),
               rcnet_i=float(abs(zxi)), rcnet_q=float(abs(zxq)), rcnet_phase=float(np.degrees(np.angle(zxq / zxi))))
    return out

if __name__ == "__main__":
    P = rx.params()
    print({k: round(v, 3) for k, v in measure(P).items()})
