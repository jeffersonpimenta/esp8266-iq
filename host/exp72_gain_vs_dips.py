"""Remedy: do the dips from strong signals outside the channel vanish with less gain? Fixed gain words, channel 11, carrier at VGA 20 dB, two interleaved rounds."""
import json
from rfmon import *
from hackrf import HackRF
from gain import calibrate, set_gain
CYC = 4354; R = 160e6 / CYC; O = []; m = Mon(); m.reset(); m.cmd("ch", 11); dc = calibrate(m); print("dc", dc, flush=True); m.baud(1500000)
with HackRF() as h:
    h.tx(2462e6 + 1.25e6 - 51e3, 20)
    for rnd in range(2):
        for w in (0x70f8, 0x7078, 0x7038, 0x7008, 0x4038, 0x2078, 0x0078):
            set_gain(m, w, dc, 11); time.sleep(.05); x, r = m.stream(1.25e6, R, 2.5, 9); a = abs(x); a0 = np.median(a); k = np.flatnonzero(a < .7 * a0); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1) if len(k) else []; S = 20 * np.log10(abs(np.fft.fft(x[:65536] * np.blackman(65536))) + 1e-9)
            O.append(dict(round=rnd, word=hex(w), level=round(float(a0)), short=sum(len(q) < 5 for q in e), long=sum(len(q) >= 5 for q in e), depth=round(float(np.median([a[q].min() for q in e]) / a0), 2) if e else None, peak_to_floor_db=round(float(S.max() - np.median(S)), 1))); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp72.json", "w"))
