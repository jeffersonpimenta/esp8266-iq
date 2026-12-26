"""T1 and T2 at the same time: two carriers? Levels alone and together, intermodulation, idle controls."""
import json
from tx import *
from hackrf import HackRF
FC, FS = 2437.6e6, 8e6; m = Mon(); m.reset(); m.cmd("ch", 6); R = []
W1, W2 = 32, 13; en = lambda w, a=0: 1 << 18 | (-a & 0xff) << 10 | w & 0x3ff
MARK = {"T1": W1, "T2": W2, "LO": 0, "2T1-T2": 2 * W1 - W2, "2T2-T1": 2 * W2 - W1, "T1+T2": W1 + W2, "-T1": -W1, "-T2": -W2, "control": 25}
def look(h, tag):
    f, S = psd(h.rx(FC, 90000, lna=16, vga=16)[20000:], FS); r = {}
    for k, w in MARK.items(): r[k] = round(float(S[abs(f + FC - (2437e6 + w * 78125 - 50e3)) < 2.5e4].max()), 1)
    r["floor"] = round(float(np.median(S)), 1); R.append((tag, r)); print(f"{tag:16}", r, flush=True)
with HackRF(fs=FS, bw=7000000) as h:
    look(h, "off")
    for att in (0, 24):
        with Tone(m, W1, att, 0):
            m.wr(T1, en(W1, att)); m.wr(T2, 0); look(h, f"T1 att {att}")
            m.wr(T1, 0); m.wr(T2, en(W2, att)); look(h, f"T2 att {att}")
            m.wr(T1, en(W1, att)); look(h, f"both att {att}"); m.wr(T2, en(W1, att)); look(h, f"same freq att {att}")
    look(h, "off")
json.dump(R, open("../captures/exp30.json", "w"))
