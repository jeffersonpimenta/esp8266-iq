"""Phase jumps of the narrowband stream on a busy and on quiet channels, two interleaved rounds."""
import json
from rfmon import *
from hackrf import HackRF
from wifilog import frames
m = Mon(); m.reset(); m.baud(1500000); O = []; FS = 160e6 / 4354
with HackRF() as h:
    for rnd in range(2):
        for ch in (3, 6, 11, 13):
            f = 2407e6 + 5e6 * ch; h.stop(); m.hold_gain(False); m.cmd("ch", ch); h.tx(f + 1.25e6 - 50e3, 34); time.sleep(.1); m.hold_gain(); x, r = m.stream(1.25e6, FS, 4, 9)
            d = np.degrees(abs(np.angle(x[1:] * np.conj(x[:-1]) * np.exp(-1j * np.angle(np.vdot(x[:-1], x[1:])))))); j = np.flatnonzero(d > 20); a = abs(x); O.append(dict(round=rnd, ch=ch, n=len(x), late=r[0], jumps=len(j), groups=int((np.diff(j) > 200).sum() + 1) if len(j) else 0, level=float(np.median(a)), amp_outliers=int((abs(a / np.median(a) - 1) > .2).sum()))); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp59.json", "w"))
