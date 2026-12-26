"""Weak packets, hold_gain() and fixed table interleaved, channel 11."""
import json
from exp70_irq import *
from gain import calibrate, set_gain
m = Mon(); m.reset(); m.cmd("ch", 11); dc = calibrate(m); O = []
with HackRF(fs=FS, bw=1750000) as h:
    for i in range(16):
        k = ("hold", "table")[i % 2]; a = (1, .25)[i // 2 % 2]
        if i % 2 == 0: h.stop(); h.tx(2462e6 + 1.25e6 - 51e3, 0, w * a)
        m.wr(0x600005b8, 0); m.reset(); m.baud(1500000); m.cmd("ch", 11); time.sleep(.1)
        if k == "hold": m.hold_gain()
        else: set_gain(m, 0x7078, dc, 11); time.sleep(.05)
        m.wr(0x600005b8, 1 << 18 | 16); g = listen2(m, 3, 0); O.append(dict(mode=k, db=round(float(20 * np.log10(a))), good=g[0], bad=g[1])); print(O[-1], flush=True)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp77.json", "w"))
for k in ("hold", "table"):
    for d in (0, -12): q = [o for o in O if o["mode"] == k and o["db"] == d]; print(k, d, "good", sum(o["good"] for o in q), "bad", sum(o["bad"] for o in q), "sent", round(len(q) * 9 / T))
