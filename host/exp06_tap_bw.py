"""Passband and I/Q order of each debug-mux tap, AGC on. Level is relative to total power, so AGC steps cancel."""
import json
from rfmon import *
from hackrf import HackRF
MUX = 0x60009a28; TAPS = {0x02: 10, 0x0a: 9, 0x12: 7, 0x1a: 7}
def dec(w, b):
    s = lambda v: ((v.astype(np.int32) & ((1 << b) - 1)) ^ (1 << b - 1)) - (1 << b - 1)
    return s(w >> b) + 1j * s(w)
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); R = {}
    with HackRF() as h:
        h.tx(2437e6, gain=35)
        for o in (-16, -12, -10, -8.5, -7, -4, 1.5, 4, 7, 8.5, 10, 12, 16):
            h.freq(2437e6 + o * 1e6); time.sleep(.12); row = []
            for v, b in TAPS.items():
                m.wr(MUX, v); L = []
                for _ in range(3):
                    d, fs = m.cap(ADC, 1024); x = dec(d, b); f, S = spec(x, fs); t = o * 1e6 + 5e4; al = lambda q: (q + fs / 2) % fs - fs / 2
                    g = 20 * np.log10(512 / (1 << b - 1)); p = S[abs(f - al(t)) < 4e4].max() + g; i = S[abs(f - al(-t)) < 4e4].max() + g
                    L.append((p, p - np.median(S) - g, p - i))
                row.append(np.median(L, 0).round(1).tolist())
            R[o] = row; print(f"{o:+6.1f} MHz | " + " | ".join(f"{v:#04x} {r[0]:6.1f} dBFS snr {r[1]:4.0f} img {r[2]:4.0f}" for v, r in zip(TAPS, row)), flush=True)
    m.wr(MUX, 0x22); json.dump(R, open("../captures/exp06.json", "w"))
