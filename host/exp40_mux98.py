"""Mux bits 9:8: which bit fields of the word carry the received tone, at which side of the spectrum, and with what level?"""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); O = []; D = {}
with HackRF() as h:
    h.tx(2438.2e6, 35); time.sleep(.2); m.hold_gain()
    for on in (1, 0):
        if not on: h.stop()
        for mux in (0x20, 0x120, 0x220, 0x320, 0x128, 0x130, 0x228, 0x230): m.wr(MUX, mux); D[on, mux] = m.cap(ADC, 4096)
m.wr(MUX, 0x22); m.reset()
W = np.blackman(4096); f = np.fft.fftfreq(4096)
def pk(x, k): S = abs(np.fft.fft((x - x.mean()) * W)) + 1e-9; return 20 * np.log10(S[abs(abs(f) - k) < .0015].max() / np.median(S))
for mux in (0x20, 0x120, 0x220, 0x320, 0x128, 0x130, 0x228, 0x230):
    u, fs = D[1, mux]; z = D[0, mux][0]; k = 1.25e6 / fs; live = int(np.bitwise_and.reduce(u) ^ np.bitwise_or.reduce(u)); r = []
    for w in (5, 6, 7, 8, 9, 10, 11, 12):
        for s in range(0, 33 - w):
            g = lambda q: (((q >> s) & (1 << w) - 1).astype(int) ^ 1 << w - 1) - (1 << w - 1)
            x = g(u); 
            if x.std() > .5: r.append((round(pk(x, k), 1), s, w, round(float(x.std()), 1), round(float(g(z).std()), 1)))
    r.sort(reverse=True); O.append(dict(mux=mux, live=live, best=r[:12])); print(f"mux {mux:#05x} live {live:08x}", " ".join(f"[{s+w-1}:{s}] {p:.0f}dB std {a}/{b}" for p, s, w, a, b in r[:7]), "words", [f"{v:08x}" for v in u[:4]], flush=True)
json.dump(O, open("../captures/exp40.json", "w")); np.savez_compressed("../captures/exp40.npz", **{f"{k[0]}_{k[1]:x}": v[0] for k, v in D.items()})
