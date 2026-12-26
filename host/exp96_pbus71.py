"""PBUS word (7,1): level in the loopback and on the air for the same tone. If both move together it is a gain of the transmitter."""
import json
from loopback import *
from hackrf import HackRF
m = Mon(); O = []
with HackRF(fs=8e6, bw=7000000) as h:
    for att in (40, 100):
        for v in (0x00, 0x04, 0x08, 0x20, 0x40, 0x0f, 0x1f, 0x7f, None):
            setup(m, rxgain=0)
            if v is not None: m.call(FORCE, 7, 1, v)
            null_dc(m); level(m, 16, att); a = look(m, 1.25e6, 1024)[0]; x = h.rx(2461e6, 100000, lna=16, vga=10); f, S = psd(x, 8e6, 1 << 14); w = abs(f - 2.2e6) < 1e5; O.append((att, v, a, round(float(S[w].max()), 1), round(float(np.median(S)), 1))); print("attenuation", att, "word", None if v is None else hex(v), "loopback", a, "air", O[-1][3], "floor", O[-1][4], flush=True)
m.reset(); json.dump(O, open("../captures/exp96.json", "w"))
