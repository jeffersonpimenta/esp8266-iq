"""Mux 0x20: do bits 26:20 hold the gain index?  Then: does 0x6000982c force it, as 0x3ff5c02c does on the ESP32?"""
import json
from rfmon import *
from hackrf import HackRF
MUX, GR = 0x60009a28, 0x6000982c
def shot(m, n=2048):
    """tone level dBFS, floor, most common index and its share"""
    d, fs = m.cap(ADC, n); f, S = spec(iq(d), fs); g = (d >> 20) & 0xff; v, c = np.unique(g, return_counts=True)
    return float(S[abs(f - 1.55e6) < 4e4].max()), float(np.median(S)), int(v[c.argmax()]), float(c.max() / len(g))
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); R = {"agc": [], "force": []}
    with HackRF() as h:
        h.tx(2438.5e6, gain=30); time.sleep(.2)
        for g in (0, 8, 14, 20, 26, 32, 38):
            h.gain(g); time.sleep(.08); s = [shot(m) for _ in range(8)]; R["agc"] += [(g, *x) for x in s]
            print(f"VGA {g:2}:", " ".join(f"{a:.0f}/i{i:#x}({c:.0%})" for a, b, i, c in s), flush=True)
        h.gain(26); time.sleep(.1); old = m.rd(GR); print("0x6000982c =", hex(old), "stable:", [hex(m.rd(GR)) for _ in range(5)])
        for bit in range(32):
            m.wr(GR, old ^ 1 << bit); s = [shot(m, 1024) for _ in range(4)]; m.wr(GR, old)
            print(f"flip {bit:2}:", " ".join(f"{a:.0f}/{b:.0f}/i{i:#x}" for a, b, i, c in s), flush=True); R["force"] += [(bit, *x) for x in s]
    json.dump(R, open("../captures/exp13.json", "w"))
