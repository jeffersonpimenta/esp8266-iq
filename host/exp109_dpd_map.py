"""How large is the predistortion memory, and which address belongs to which amplitude? All 4096 addresses filled with one value, then parts set to zero."""
import json
from dpd import *
from hackrf import HackRF
m = Mon(); m.reset(); O = []; A = (0, 16, 32, 48, 64, 96)
def curve(h):
    L = []
    for a in A: m.wr(T1, 1 << 18 | (-a & 0xff) << 10 | 32); L.append(round(tone_level(h), 1))
    return L
with HackRF(fs=8e6, bw=7000000) as h:
    m.cmd("ch", 11)
    with Tone(m, 32, 0, 0):
        print("bypass     ", curve(h)); t = time.time()
        for v in (0xff, 0x80, 0x7f, 0x40, 0x20, 0x01, 0x00):
            write(m, np.full(4096, v)); O.append((f"all {v:#04x}", curve(h))); print(*O[-1], round(time.time() - t, 1), flush=True)
        for v in (0xff, 0x40):
            for lo, n in [(0, 64), (64, 64), (128, 64), (192, 64)] + [(256 * i, 256) for i in range(1, 16)]:
                f = np.full(4096, v); f[lo:lo + n] = 0; write(m, f); O.append((f"all {v:#04x}, {lo}..{lo+n-1} zero", curve(h))); print(*O[-1], flush=True)
                if time.time() - t > 62: break
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp109.json", "w"))
