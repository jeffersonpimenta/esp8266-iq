"""Why are 54 Mbit/s frames of the ESP8266 lost? Loss against transmit power, shuffled, three rounds, 6 Mbit/s as a control."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); O = []; P = (82, 70, 60, 50, 40, 28, 16, 4)      # 0.25 dBm steps
for rnd in range(3):
    for w in np.random.default_rng(rnd).permutation(P):
        m.call("system_phy_set_max_tpw", int(w))
        for k, r in (("54M", 12), ("6M", 11)):
            m.cmd("j", 3, r); p.clear(); bad = send8266(m, 60, 2000, 200); time.sleep(.02); d, c = p.frames(); O.append(dict(power=int(w), rate=k, round=rnd, sent=60 - bad, got=len(d), rssi=round(float(d[:, 2].mean()), 1) if len(d) else None))
for w in P: print(w / 4, "dBm", {k: [(o["got"], o["sent"], o["rssi"]) for o in O if o["power"] == w and o["rate"] == k] for k in ("54M", "6M")})
m.reset(); json.dump(O, open("../captures/exp128.json", "w"))
