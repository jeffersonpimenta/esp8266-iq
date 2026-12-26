"""Each case from a reset, shuffled, twice: value written to all 4096 addresses, an optional second fill, then the resting value of register 27 (no strobe)."""
import json
from dpd import *
from hackrf import HackRF
m = Mon(); m.reset(); O = []; A = (0, 32, 64, 96); w = lambda r, v: m.call(0x400072d8, 119, 0, r, v)
def curve(h):
    L = []
    for a in A: m.wr(T1, 1 << 18 | (-a & 0xff) << 10 | 32); L.append(round(tone_level(h, 12000), 1))
    return L
S = [((v,), e) for v in (0, 0x40, 0x80, 0xff) for e in (0, 0xff)] + [((0xff,), 0x40), ((0xff, 0), 0), ((0xff, 0x40), 0), ((0xff, 0x80), 0), ((0xff, 0xff), 0), ((0x40, 0xff), 0)]
todo = [(r, i) for r in range(2) for i in range(len(S))]; np.random.default_rng(2).shuffle(todo)
with HackRF(fs=8e6, bw=7000000) as h:
    for r, i in todo:
        m.cmd("ch", 11); f, e = S[i]
        with Tone(m, 32, 0, 0):
            for v in f: write(m, np.full(4096, v))
            w(27, e); O.append((int(i), curve(h)))
m.reset(); json.dump(dict(att=A, cases=S, runs=O), open("../captures/exp112.json", "w"))
for i, (f, e) in enumerate(S): print(f"fill {' then '.join(hex(v) for v in f):16} rest {e:#04x}", *[c for q, c in O if q == i])
