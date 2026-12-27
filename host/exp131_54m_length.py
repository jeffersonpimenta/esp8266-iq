"""What is left of the loss at 54 Mbit/s: against frame length and channel, at limits of 10 dBm and 20.5 dBm. Shuffled, three rounds."""
import json, itertools
from peer import *
from rfmon import *
p = Peer(); m = Mon(); m.reset(); O = []; L = (40, 200, 600, 1400); C = (1, 6, 11, 13)
for rnd in range(3):
    for ch in np.random.default_rng(rnd).permutation(C):
        m.cmd("ch", ch); p.ch(ch); m.cmd("j", 3, 12)
        for i in np.random.default_rng(rnd + 50).permutation(8):
            n, w = list(itertools.product(L, (40, 82)))[i]; m.call("system_phy_set_max_tpw", w); p.clear(); bad = send8266(m, 50, 2000, n); time.sleep(.02); d, c = p.frames()
            O.append(dict(ch=int(ch), len=n, power=w, round=rnd, sent=50 - bad, got=len(d), crc=c[2], rssi=round(float(d[:, 2].mean()), 1) if len(d) else None))
for w in (40, 82):
    print(w / 4, "dBm, frames received of 150 (three rounds)")
    for n in L: print(f"  {n:5d} bytes", {ch: (sum(o["got"] for o in q), [o["got"] for o in q], q[0]["rssi"]) for ch in C for q in [[o for o in O if (o["ch"], o["len"], o["power"]) == (ch, n, w)]]})
print("refused", sum(50 - o["sent"] for o in O)); m.reset(); json.dump(O, open("../captures/exp131.json", "w"))
