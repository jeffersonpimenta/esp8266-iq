"""Repeatability and tuning of the estimator of the ESP32-S3: many runs at a few frequencies around a known tone, forced receiver gain, two lengths."""
import json
from s3est import *
from tx import *
p = Peer3(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); ready(p); O = []
try:
    with Tone(m, 32, 60):                                                      # +2.5 MHz
        for g in (None, 40, 20):
            if g is not None: p.call("phy_force_rx_gain", 1, g)
            for n in (2048, 16384, 32767):
                r = {f: np.median([abs(measure(p, f, n)[0]) for _ in range(9)]) for f in (8, 14, 15, 16, 17, 18, 24)}; sp = np.std([abs(measure(p, 16, n)[0]) for _ in range(9)]); print("gain", g, "n", n, {f"{f*.15625:.2f}": round(float(v), 2) for f, v in r.items()}, "spread at 2.5: %.2f" % sp, "no tone generator %.2f" % abs(measure(p, 16, n, 0)[0]), flush=True); O.append((g, n, {k: float(v) for k, v in r.items()}))
        print("status after a run", hex(p.rd(0x60006174)), hex(p.rd(CT)))
finally: p.call("phy_force_rx_gain", 0, 0); off(p); m.reset()
json.dump(O, open("../captures/exp148.json", "w"))
