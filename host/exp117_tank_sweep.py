"""Analog block 100, register 4: loopback level for the 16 values of its low four bits, on three channels, up and down."""
import json
from exp113_self_vna import *
RD, WR = 0x40007268, 0x400072d8; m = Mon(); O = []; F0 = words(40)[:SEG * 4]
def lev():
    x = duplex(m, F0); r = []
    for i in range(4): s = slice(i * SEG + SKIP, (i + 1) * SEG - 4); b = np.exp(-2j * np.pi * PH[s]); y = x[s]; r.append(abs(np.mean((y - y.mean()) * b)))
    return float(db(np.mean(r)))
for ch in (1, 7, 13):
    ready(m, 0x40, ch); old = m.call(RD, 100, 0, 4) & 255; R = {v: [] for v in range(16)}
    for seq in (range(16), range(15, -1, -1)):
        for v in seq: m.call(WR, 100, 0, 4, old & 0xf0 | v); R[v].append(lev())
    m.call(WR, 100, 0, 4, old); O.append(dict(ch=ch, old=old, level=R, back=lev())); print("ch", ch, hex(old), "back %.1f" % O[-1]["back"], "\n  mean", [round(float(np.mean(R[v])), 1) for v in range(16)], "\n  up-down max diff %.2f" % max(abs(a - b) for a, b in R.values()), flush=True)
m.reset(); json.dump(O, open("../captures/exp117.json", "w"))
