"""The ESP8266 tuned away from the channel in small steps: frames received and the offset that the hardware reports, for DSSS and OFDM rates."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); O = []
R = {"1M": 0, "11M": 3, "6M": 11, "24M": 9, "54M": 12}; D = [0, -400, -250, -150, -80, -40, 40, 80, 150, 250, 400, 0]
def rx():
    n = int(m.cmd("o").split()[1]); r = [[int(x) for x in m.s.readline().split()] for _ in range(n)]; return sum(x[3] == 8 for x in r)
for d in D:
    m.tune(2462, round(d * 1.024))
    for k, r in R.items():
        rx(); got = 0; c = []
        for _ in range(5):
            m.rd(0x60009800); p.send(6, 1500, r); v = m.rd(0x60009800); g = rx(); got += g
            if v & 1 and g: x = v >> 8 & 255; c.append(x - 256 if x > 127 else x)
        O.append(dict(shift_khz=d, rate=k, got=got, codes=c))
    print(f"{d:5d} kHz", {o["rate"]: (o["got"], o["codes"]) for o in O[-len(R):]}, flush=True)
m.reset(); json.dump(O, open("../captures/exp126.json", "w"))
