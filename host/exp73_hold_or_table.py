"""hold_gain() against a fixed gain table, interleaved: dips of a carrier, then packet loss of the on-chip receiver. Channel 11, VGA 20 dB."""
import json
from exp70_irq import *
from gain import calibrate, set_gain
m = Mon(); m.reset(); m.cmd("ch", 11); dc = calibrate(m); O = []
def mode(m, k):
    """the board must see the wanted signal already"""
    m.wr(0x600005b8, 0); m.reset(); m.baud(1500000); m.cmd("ch", 11); time.sleep(.1)
    if k == "hold": m.hold_gain()
    else: set_gain(m, 0x7038, dc, 11); time.sleep(.05)
with HackRF(fs=FS, bw=1750000) as h:
    h.tx(2462e6 + 1.25e6 - 51e3, 20)
    for i in range(8):
        k = ("hold", "table")[i % 2]; mode(m, k); x, r = m.stream(1.25e6, R, 2, 9); a = abs(x); a0 = np.median(a); q = np.flatnonzero(a < .7 * a0); e = np.split(q, np.flatnonzero(np.diff(q) > 2) + 1) if len(q) else []
        O.append(dict(test="carrier", mode=k, level=round(float(a0)), short=sum(len(v) < 5 for v in e), long=sum(len(v) >= 5 for v in e))); print(O[-1], flush=True)
    h.stop(); h.tx(2462e6 + 1.25e6 - 51e3, 20, w)
    for i in range(12):
        k = ("hold", "table")[i % 2]; mode(m, k); m.wr(0x600005b8, 1 << 18 | 16); g = listen2(m, 3, 0); O.append(dict(test="packets", mode=k, good=g[0], bad=g[1])); print(O[-1], flush=True)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp73.json", "w"))
for k in ("hold", "table"): L = [o for o in O if o["test"] == "packets" and o["mode"] == k]; print(k, "bad", sum(o["bad"] for o in L), "of", sum(o["bad"] + o["good"] for o in L))
