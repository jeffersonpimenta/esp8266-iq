"""Sensitivity limit of the on-chip receiver with the fixed table: the wave is scaled down at VGA 0 dB until packets stop. Two rounds, interleaved gain words.
The HackRF has 8 bits: at -36 dB the wave uses 2 steps, so distortion of the source limits the lowest levels."""
import json
from exp70_irq import *
from gain import calibrate, set_gain
m = Mon(); m.reset(); m.cmd("ch", 11); dc = calibrate(m); m.baud(1500000); O = []
with HackRF(fs=FS, bw=1750000) as h:
    for rnd in range(2):
        for db in (-12, -18, -24, -30, -36):
            h.stop(); h.tx(2462e6 + 1.25e6 - 51e3, 0, w * 10 ** (db / 20))
            for word in (0x7038, 0x7078, 0x70f8):
                m.wr(0x600005b8, 0); set_gain(m, word, dc, 11); time.sleep(.05); m.wr(0x600005b8, 1 << 18 | 16); g = listen2(m, 2, 0); O.append(dict(round=rnd, word=hex(word), db=db, good=g[0], bad=g[1]))
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp78.json", "w")); print("sent for each case about", round(12 / T))
for word in ("0x7038", "0x7078", "0x70f8"): print(word, [(d, sum(o["good"] for o in O if o["word"] == word and o["db"] == d), sum(o["bad"] for o in O if o["word"] == word and o["db"] == d)) for d in (-12, -18, -24, -30, -36)], "(dB, good, bad)")
