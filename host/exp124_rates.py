"""Frames of the ESP32 at every rate, received by the ESP8266: loss, level, and the carrier offset that the hardware reports (0x60009800)."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); O = []
R = {"1M": 0, "2M": 1, "5.5M": 2, "11M": 3, "6M": 11, "9M": 15, "12M": 10, "18M": 14, "24M": 9, "36M": 13, "48M": 8, "54M": 12, "MCS0": 16, "MCS3": 19, "MCS7": 23}
def rx8266():
    n = int(m.cmd("o").split()[1]); r = [[int(x) for x in m.s.readline().split()] for _ in range(n)]; return [x[2] for x in r if x[3] == 8]
for rnd in range(2):
    for k in np.random.default_rng(rnd).permutation(list(R)):
        rx8266(); cfo = []; bad = 0; n = 0; r = []
        for _ in range(6):
            bad += p.send(10, 2000, R[k]); v = m.rd(0x60009800); r += rx8266(); n += 10
            if v & 1: c = v >> 8 & 255; cfo.append((c - 256 if c > 127 else c) * 107 / 64)
        O.append(dict(rate=str(k), round=rnd, sent=n - bad, got=len(r), rssi=round(float(np.mean(r)), 1) if r else None, cfo_khz=[round(c, 1) for c in cfo]))
for k in R: print(k, [(o["got"], o["sent"], o["rssi"], round(float(np.median(o["cfo_khz"])), 1) if o["cfo_khz"] else None) for o in O if o["rate"] == k])
m.reset(); json.dump(O, open("../captures/exp124.json", "w"))
