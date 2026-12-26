"""Spectrum of a sigma-delta packet transmission, near the carrier and over +/-10 MHz, against a plain tone and transmitter off."""
import json, threading
from tx import *
from hackrf import HackRF
FS, F = 20e6, 1.27e6; m = Mon(); m.reset(); m.cmd("ch", 6); O = {}; TXT = b"spectrum test " * 17
def look(h, name):
    x = h.rx(2440e6, 1200000, lna=16, vga=20)[100000:]; f, S = psd(x, FS, 8192); f = f + 2440e6 - 2437e6 + 50e3; k = S.max() if name != "off" else 0; T = S.copy(); T[abs(f - 3.05e6) < 8e4] = -200; r = []   # HackRF DC
    for _ in range(10): i = T.argmax(); r.append((round(float(f[i] / 1e6), 3), round(float(T[i] - k), 1))); T[abs(f - f[i]) < 1.5e5] = -200
    O[name] = dict(peak=round(float(S.max()), 1), floor=round(float(np.median(S)), 1), lines=r); print(name, O[name], flush=True)
with HackRF(fs=FS, bw=15000000) as h:
    look(h, "off")
    for att in (48, 80):
        with Tone(m, 16, att, 0):
            look(h, f"plain tone att {att}"); m.wr(T1, 0)
            for fc in (F, 1.25e6):
                th = threading.Thread(target=lambda: m.send_packet(TXT, fc, att=att)); m.s.timeout = 3; th.start(); time.sleep(.12); look(h, f"packet {fc/1e6} MHz att {att}"); th.join()
json.dump(O, open("../captures/exp50.json", "w"))
