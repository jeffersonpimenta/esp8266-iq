"""Which analog registers change between channel 7 and 8 (3.2 dB step of the loopback level)? Reads only."""
import json
from loopback import *
RD = 0x40007268; m = Mon(); O = []
BL = [(119, 0, 32)] + [(b, h, 16) for b in range(97, 112) for h in (0, 1, 2, 3)]
def dump(m):
    m.s.reset_input_buffer(); q = [(b, h, r) for b, h, n in BL for r in range(n)]; v = {}
    for i in range(0, len(q), 20):
        k = q[i:i + 20]; m.s.write("".join(f"x {RD:#x} {b} {h} {r}\n" for b, h, r in k).encode())
        for t in k:
            l = m.s.readline().split()
            if l[:1] != [b"OK"]: raise RuntimeError((t, l))
            v[t] = int(l[1], 16) & 255
    return v
for ch in (7, 8, 6, 9, 8, 7):
    ready(m, 0x40, ch); O.append((ch, dump(m))); print(ch, "ok", flush=True)
m.reset()
for k in O[0][1]:
    lo = [v[k] for c, v in O if c <= 7]; hi = [v[k] for c, v in O if c >= 8]
    if len(set(lo + hi)) > 1: print(k, "ch<=7", [hex(x) for x in lo], "ch>=8", [hex(x) for x in hi], "<== separates" if not set(lo) & set(hi) else "")
json.dump([(c, {str(k): x for k, x in v.items()}) for c, v in O], open("../captures/exp115.json", "w"))
