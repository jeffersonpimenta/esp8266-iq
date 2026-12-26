"""Second harmonic of a tone at LO + 2.5 MHz: on/off, and moved, so that a HackRF spur is not mistaken for it."""
import json
from tx import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); R = []; FS = 8e6
def lev(h, fc, f0, lna, vga):
    x = h.rx(fc, 80000, lna=lna, vga=vga)[20000:]; f, S = psd(x, FS); k = abs(f + fc - f0) < 8e4; return round(float(S[k].max()), 1), round(float(np.median(S)), 1)
with HackRF(fs=FS, bw=7000000) as h:
    for tag, w in (("off", None), ("+2.5 MHz", 32), ("+1.25 MHz", 16), ("off", None)):
        def go():
            for n in (1, 2):
                for w0 in (32, 16):
                    t = n * (2437e6 + w0 * 78125 - 50e3); r = lev(h, t - 1.6e6, t, 16 if n == 1 else 32, 16 if n == 1 else 30); R.append((tag, n, w0, *r)); print(f"tone {tag:9} harmonic {n}, looking at word {w0}: {r[0]} dBFS, floor {r[1]}", flush=True)
        if w is None: go()
        else:
            with Tone(m, w, 0, 0): go()
json.dump(R, open("../captures/exp22.json", "w"))
