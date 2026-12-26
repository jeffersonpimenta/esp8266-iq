"""Two-tone intermodulation against the drive of each generator."""
import json
from tx import *
from hackrf import HackRF
FC, FS = 2437.6e6, 8e6; m = Mon(); m.reset(); m.cmd("ch", 6); R = []; W1, W2 = 32, 13
en = lambda w, a=0: 1 << 18 | (-a & 0xff) << 10 | w & 0x3ff
with HackRF(fs=FS, bw=7000000) as h, Tone(m, W1, 24, 0):
    for att in (0, 16, 24, 32, 48, 64, 80, 96, 0):
        m.wr(T1, en(W1, att)); m.wr(T2, en(W2, att)); f, S = psd(h.rx(FC, 90000, lna=16, vga=16)[20000:], FS)
        g = lambda w: round(float(S[abs(f + FC - (2437e6 + w * 78125 - 50e3)) < 2.5e4].max()), 1)
        r = (att, g(W1), g(W2), g(2 * W1 - W2), g(2 * W2 - W1), g(0), round(float(np.median(S)), 1)); R.append(r)
        print("att %d  T1 %.1f  T2 %.1f  IM3 %.1f %.1f  LO %.1f  floor %.1f" % r, f"-> IM3 {max(r[3:5]) - min(r[1:3]):.1f} dBc", flush=True)
json.dump(R, open("../captures/exp31.json", "w"))
