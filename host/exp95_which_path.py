"""Is the loopback inside the chip? The two analog switches one by one, with the weak setting of PBUS (7,1); and what leaves the antenna, seen by the HackRF."""
import json
from loopback import *
from hackrf import HackRF
m = Mon(); O = {"switches": [], "air": []}
for rnd in range(2):
    for a, b in ((1, 1), (1, 0), (0, 1), (0, 0)):
        setup(m, rxgain=0, switches=False); m.call(I2C, 119, 0, 16, 2, 2, a); m.call(I2C, 119, 0, 24, 7, 7, b); m.call(FORCE, 7, 1, 0x20); null_dc(m); L = []
        for att in (0, 40, 80): level(m, 16, att); L.append(look(m, 1.25e6, 1024)[0])
        O["switches"].append((a, b, L)); print("16[2]", a, "24[7]", b, "levels at attenuation 0, 40, 80:", L, flush=True)
with HackRF(fs=8e6, bw=7000000) as h:
    for att in (0, 40, 80, 120, None):
        ready(m); 
        if att is not None: level(m, 16, att)
        x = h.rx(2461e6, 200000, lna=16, vga=10); f, S = psd(x, 8e6, 1 << 14); w = abs(f - 2.2e6) < 1e5; O["air"].append((att, float(S[w].max()), float(np.median(S)))); print("on the air, attenuation", att, "%.1f dBFS, floor %.1f" % O["air"][-1][1:], flush=True)
m.reset(); json.dump(O, open("../captures/exp95.json", "w"))
