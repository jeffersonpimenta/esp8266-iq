"""Swap test: put the value of the other side of the step into one analog register, watch the loopback level, put it back."""
import json
from exp113_self_vna import *
RD, WR = 0x40007268, 0x400072d8; m = Mon(); w = words(40); O = []
lev = lambda: float(db(measure(m, w)[0]).mean())
SW = {7: [(100, 0, 4, 0x49), (98, 1, 5, 0x6c), (119, 0, 26, 0x39), (106, 2, 5, 0x15)], 8: [(100, 0, 4, 0x4a), (98, 1, 5, 0x6d), (119, 0, 26, 0x3a), (106, 2, 5, 0x16)]}
for ch in (7, 8):
    ready(m, 0x40, ch)
    for rnd in range(2):
        for b, h, r, v in SW[ch]:
            old = m.call(RD, b, h, r) & 255; a = lev(); m.call(WR, b, h, r, v); got = m.call(RD, b, h, r) & 255; x = lev(); m.call(WR, b, h, r, old); c = lev()
            O.append((ch, rnd, b, r, old, got, a, x, c)); print(f"ch{ch} block {b} reg {r}: {old:#x}->{got:#x} level {a:.2f} -> {x:.2f} -> {c:.2f}", flush=True)
m.reset(); json.dump(O, open("../captures/exp116.json", "w"))
