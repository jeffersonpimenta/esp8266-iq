"""UART speeds above 921600: link errors, then the fastest correlator stream at each speed that works."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); O = []; good = []
for b in (921600, 1200000, 1500000, 1843200, 2000000):
    try:
        if b != 921600: m.baud(b)
        t = time.time(); e = m.link_errors(); r = dict(baud=b, missing=e[0], wrong=e[1], kB_s=round(200 / (time.time() - t), 1))
    except Exception as x: r = dict(baud=b, error=repr(x)[:90])
    O.append(r); print(r, flush=True)
    if r.get("missing") == 0 == r.get("wrong"): good.append(b)
    m.reset(); m.cmd("ch", 6)
with HackRF() as h:
    for b in good:
        h.stop(); m.reset(); m.cmd("ch", 6); h.tx(2438.25e6 - 50e3, 35); m.hold_gain()
        if b != 921600: m.baud(b)
        for fs in (b / 40 * f for f in (.9, .98)):
            fs = 160e6 / round(160e6 / fs); x, (late, unf) = m.stream(1.25e6, fs, 3, 10 if fs < 40000 else 9); d = np.degrees(abs(np.angle(x[1:] * np.conj(x[:-1]) * np.exp(-1j * np.angle(np.vdot(x[:-1], x[1:]))))))
            O.append(dict(baud=b, fs=fs, n=len(x), late=late, unfinished=unf, level=float(abs(x).mean()), jumps=int((d > 20).sum()))); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp42.json", "w"))
