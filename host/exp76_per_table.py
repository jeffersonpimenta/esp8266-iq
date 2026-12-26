"""Packet loss against level with the fixed gain table, channel 11, two interleaved rounds; HackRF off as control. Below VGA 0 dB the wave is scaled."""
import json
from exp70_irq import *
from gain import calibrate, set_gain
m = Mon(); m.reset(); m.cmd("ch", 11); dc = calibrate(m); m.baud(1500000); O = []; SEC = 3
with HackRF(fs=FS, bw=1750000) as h:
    for rnd in range(2):
        for word in (0x7038, 0x7078):
            m.wr(0x600005b8, 0); set_gain(m, word, dc, 11); time.sleep(.05); m.wr(0x600005b8, 1 << 18 | 16)
            for v, a in ((20, 1), (10, 1), (0, 1), (0, .5), (0, .25), (None, 0)):
                h.stop()
                if v is not None: h.tx(2462e6 + 1.25e6 - 51e3, v, w * a); time.sleep(.05)
                g = listen2(m, SEC, 0); O.append(dict(round=rnd, word=hex(word), db=None if v is None else round(float(v + 20 * np.log10(a)), 1), sent=0 if v is None else round(3 * SEC / T, 1), good=g[0], bad=g[1])); print(O[-1], flush=True)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp76.json", "w"))
for word in ("0x7038", "0x7078"):
    for d in (20, 10, 0, -6, -12, None): q = [o for o in O if o["word"] == word and o["db"] == d]; print(word, d, "good", sum(o["good"] for o in q), "bad", sum(o["bad"] for o in q), "sent", round(sum(o["sent"] for o in q)))
