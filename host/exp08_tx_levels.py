"""Level of the tone against attenuation word, TX gain word and generator number."""
import json
from tx import *
from hackrf import HackRF
FC, FS = 2434e6, 16e6; R = {}
def lev(h, off, skip=5):
    f, S = psd(h.fresh(skip), FS); t = 2437e6 + off - 5e4 - FC
    return float(S[abs(f - t) < 6e4].max()), float(np.median(S))
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6)
    with HackRF(fs=FS, bw=14000000) as h:
        h.listen(FC, 16, 20); print("idle", lev(h, 2.5e6))
        with Tone(m, 32, 0, 0):
            for skip in (1, 2, 3, 5, 8): print("settling skip", skip, lev(h, 2.5e6, skip))
            R["att"] = {}
            for a in list(range(0, 64, 8)) + list(range(64, 256, 32)):
                m.wr(T1, 1 << 18 | (-a & 0xff) << 10 | 32); R["att"][a] = lev(h, 2.5e6)
            print("att", {k: round(v[0], 1) for k, v in R["att"].items()}, flush=True)
            m.wr(T1, 1 << 18 | 32); R["gain"] = {}
            for g in [0] + [1 << b for b in range(16)] + [0x3f, 0x7f, 0xff, 0x3ff, 0xfff]:
                m.call(SET_TXGAIN, g); R["gain"][g] = lev(h, 2.5e6)
            print("gain", {hex(k): round(v[0], 1) for k, v in R["gain"].items()}, flush=True)
            m.call(SET_TXGAIN, 0); m.wr(T1, 0)
            for n, r in (("T2", T2), ("T3", T3)):
                m.wr(r, 1 << 18 | 32); print(n, "+2.5:", lev(h, 2.5e6), "-2.5:", lev(h, -2.5e6)); m.wr(r, 0)
        print("idle after", lev(h, 2.5e6))
    json.dump(R, open("../captures/exp08.json", "w"))
