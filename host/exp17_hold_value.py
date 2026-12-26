"""Gain held by 0x60009a2c bit 21: is it the same after a reset, does it depend on the signal when set, and which bits move it?"""
import json
from exp13_gain_index import *
H = 0x60009a2c
def lev(m, n=3): s = [shot(m, 1024) for _ in range(n)]; return round(float(np.median([x[0] for x in s])), 1), round(float(np.median([x[1] for x in s])), 1), hex(s[0][2])
def hold(m): m.wr(H, m.rd(H) | 1 << 21)
if __name__ == "__main__":
    m = Mon(); R = {"reset": [], "flip": []}
    with HackRF() as h:
        h.tx(2438.5e6, gain=30)
        for g0 in (0, 0, 20, 20, 40, 40):
            h.gain(g0); time.sleep(.1); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); time.sleep(.05); hold(m); h.gain(30); time.sleep(.08); r = lev(m); R["reset"].append((g0, *r)); print("held at VGA", g0, "-> at VGA 30:", r, flush=True)
        for k in range(3): m.wr(H, m.rd(H) & ~(1 << 21)); time.sleep(.02); hold(m); print("release and hold again:", lev(m))
        ref = lev(m, 6)
        for a in (H, 0x60009a64, 0x60009b00, 0x60009b08, 0x60009a24, 0x60009a30, 0x60009a34, 0x6000982c):
            for b in range(32):
                if a == H and b == 21: continue
                o = m.rd(a); m.wr(a, o ^ 1 << b); r = lev(m, 2); m.wr(a, o); R["flip"].append((a, b, o, *r))
                if abs(r[0] - ref[0]) > 1.5: print(f"{a:#x}.{b:<2} old {o:08x} {r}  after restore {lev(m, 2)}  ref {ref}", flush=True)
    json.dump(R, open("../captures/exp17.json", "w"))
