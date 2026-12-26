"""Which PBUS words set the DC offset of the receiver in debug mode? Read all, then change one at a time and watch the mean of I and Q."""
import json
from loopback import *
RD = 0x400074d8; m = Mon(); setup(m, rxgain=0x007); W = {}
for a in range(1, 8):
    for b in (1, 2, 3): W[a, b] = m.call(RD, a, b)
print({f"{a},{b}": hex(v) for (a, b), v in W.items()}, flush=True)
def mean(): d, _ = m.cap(ADC, 512); x = iq(d); return round(float(x.real.mean())), round(float(x.imag.mean())), round(float(x.std()), 1)
print("start", mean()); O = []
for a in (5, 6, 7, 1):
    for b in (1, 2, 3):
        r = []
        for v in (0, 0x40, 0x80, 0xc0, 0x100, 0x140, 0x180, 0x1c0): m.call(FORCE, a, b, v); r.append(mean())
        m.call(FORCE, a, b, W[a, b]); O.append((a, b, r)); print((a, b), r, flush=True)
m.reset(); json.dump(dict(words={f"{a},{b}": v for (a, b), v in W.items()}, sweep=O), open("../captures/exp90.json", "w"))
