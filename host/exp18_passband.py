"""Passband and linearity again, with the gain held by 0x60009a2c bit 21. Replaces exp03."""
import json
from rfmon import *
from hackrf import HackRF
C = 2437e6
def lev(m, off, n=4):
    r = []
    for _ in range(n):
        d, fs = m.cap(ADC, 2048); x = iq(d); f, S = spec(x, fs); t = (off + 5e4 + fs / 2) % fs - fs / 2; r.append((S[abs(f - t) < 4e4].max(), np.median(S), np.mean((abs(x.real) > 505) | (abs(x.imag) > 505))))
    r = np.array(r); return [round(float(v), 2) for v in (np.median(r[:, 0]), np.ptp(r[:, 0]), np.median(r[:, 1]), r[:, 2].max())]
m = Mon(); m.reset(); m.cmd("ch", 6); R = {"bw": {}, "lin": {}}
with HackRF() as h:
    h.tx(C + 1.5e6, gain=40); time.sleep(.2); m.hold_gain(); ref = lev(m, 1.5e6); print("start", ref)
    for g in range(0, 48, 5): h.gain(g); time.sleep(.06); R["lin"][g] = lev(m, 1.5e6)
    print("lin", {g: v[0] for g, v in R["lin"].items()}, "max spread", max(v[1] for g, v in R["lin"].items() if g >= 15), "clip", R["lin"][45][3], flush=True)
    h.gain(35)
    for k in range(-30, 31):
        o = k * .5 + .11; h.freq(C + o * 1e6); time.sleep(.05); R["bw"][round(o, 2)] = lev(m, o * 1e6, 3)
    h.freq(C + 1.5e6); time.sleep(.06); h.gain(40); time.sleep(.1); print("end", lev(m, 1.5e6))
    h.stop(); R["off"] = lev(m, 1.5e6); print("off", R["off"])
print("bw", {o: v[0] for o, v in R["bw"].items()}); json.dump(R, open("../captures/exp18.json", "w"))
