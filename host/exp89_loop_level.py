"""Loopback level against the attenuation of the tone, for receiver gains and with the switches on or off: saturated, linear, or a digital copy?"""
import json
from loopback import *
m = Mon(); O = []; A = (0, 40, 80, 100, 120, 140, 160, 180, 200, 220, 240)
def stats(x):
    c = lambda v: float(np.mean((v <= v.min() + 1) | (v >= v.max() - 1))); return round(float(x.real.mean())), round(float(x.imag.mean())), round(c(x.real), 2), round(c(x.imag), 2)
for sw in (True, False):
    for rg in (0x000, 0x007, 0x038, 0x1ff):
        for path in ("RX on", "RX off"):
            if path == "RX off" and rg: continue
            setup(m, switches=sw, rxgain=rg)
            if path == "RX off": m.call(0x40007688)
            L = []
            for att in A: m.wr(0x600005b8, 1 << 18 | (-att & 0xff) << 10 | 16); L.append(look(m, 1.25e6, 1024)[0])
            m.wr(0x600005b8, 0); d, _ = m.cap(ADC, 1024); x = iq(d); m.wr(0x600005b8, 1 << 18 | (-40 & 0xff) << 10 | 16); d, _ = m.cap(ADC, 1024); y = iq(d)
            O.append(dict(switches=sw, rxgain=hex(rg), path=path, level=L, dc_and_clip_tone_off=stats(x), dc_and_clip_att40=stats(y), rng=[float(y.real.min()), float(y.real.max())])); print(sw, hex(rg), path, "level", L, "off (I, Q mean, share at the rails)", stats(x), "att 40", stats(y), O[-1]["rng"], flush=True)
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp89.json", "w"))
