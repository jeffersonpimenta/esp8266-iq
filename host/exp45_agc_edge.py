"""AGC state (mux selector 2) and gain index (selector 0) against the time since the edge of a carrier pulse. The samples in the same word give the edge."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); O = {}; w = np.zeros(8000, complex); w[:1600] = 1          # 200 us on, 800 us off at 8 MS/s
with HackRF(fs=8e6, bw=7000000) as h:
    h.tx(2438.2e6, 38, w); time.sleep(.2); m.baud(1500000)
    for sel in (0, 2):
        m.wr(MUX, 0x20 | sel); E = {"rise": [], "fall": []}
        for _ in range(45):
            d, fs = m.cap(ADC, 7168); x = iq(d); a = np.convolve(abs(x - np.median(x.real) - 1j * np.median(x.imag)), np.ones(8) / 8, "same"); st = d >> 20; on = a > 40
            for name, e in (("rise", np.flatnonzero(~on[:-1] & on[1:])), ("fall", np.flatnonzero(on[:-1] & ~on[1:]))):
                for i in e:
                    if i < 150 or i + 700 > len(d): continue
                    if name == "rise" and not (on[i + 20:i + 700].mean() > .95 and on[i - 140:i - 8].mean() < .02): continue
                    if name == "fall" and not (on[i - 140:i - 8].mean() > .95 and on[i + 20:i + 700].mean() < .05): continue
                    E[name].append(st[i - 150:i + 700])
        for name, L in E.items():
            if not L: print("sel", sel, name, "no edges"); continue
            A = np.array(L); r = []
            for us in (-20, -10, -5, -2, -1, 0, .5, 1, 1.5, 2, 3, 4, 6, 8, 12, 20, 40, 80, 110):
                v, n = np.unique(A[:, 150 + round(us * fs / 1e6)], return_counts=True); k = n.argsort()[::-1][:4]; r.append((us, [(hex(int(v[j])), round(float(n[j] / len(A)), 2)) for j in k]))
            O[f"{sel} {name}"] = dict(edges=len(A), t=r); print("sel", sel, name, len(A), "edges"); [print("  ", u, q) for u, q in r]
m.wr(MUX, 0x22); m.reset(); json.dump(O, open("../captures/exp45.json", "w"))
