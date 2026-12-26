"""Prediction: no memory is needed. Register 27 alone, bypass off, never a write strobe; the state depends on the order of the values. Each sequence starts from a reset, in shuffled order, twice."""
import json
from dpd import *
from hackrf import HackRF
m = Mon(); m.reset(); O = []; A = (0, 32, 64, 96); w = lambda r, v: m.call(0x400072d8, 119, 0, r, v)
def curve(h):
    L = []
    for a in A: m.wr(T1, 1 << 18 | (-a & 0xff) << 10 | 32); L.append(round(tone_level(h, 12000), 1))
    return L
S = [(None,), (0,), (0x40,), (0x80,), (0xc0,), (0xff,), (0xff, 0), (0xff, 0x40), (0xff, 0x80), (0xff, 0xc0), (0xff, 0x40, 0), (0xff, 0, 0x40), (0xc0, 0x40)]
todo = [(r, s) for r in range(2) for s in S]; np.random.default_rng(1).shuffle(todo := np.array(todo, dtype=object))
with HackRF(fs=8e6, bw=7000000) as h:
    for r, s in todo:
        m.cmd("ch", 11)
        with Tone(m, 32, 0, 0):
            if s[0] is not None:
                w(27, s[0]); w(15, 0x28)
                for v in s[1:]: w(27, v)
            O.append(([v if v is None else int(v) for v in s], curve(h)))
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp111.json", "w"))
for s in S: print(f"{'bypass' if s[0] is None else ' -> '.join(hex(v) for v in s):24}", *[c for q, c in O if tuple(q) == s])
