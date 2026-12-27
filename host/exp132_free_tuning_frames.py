"""Free tuning with real frames: the ESP8266 is set to channel 1 or 11 and then moved with Mon.tune() to the channel where the ESP32 listens. Compared with the normal channel change; and a control without retuning."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); O = []; f = lambda ch: 2407 + 5 * ch
def rx():
    n = int(m.cmd("o").split()[1]); return [x[2] for x in [[int(y) for y in m.s.readline().split()] for _ in range(n)] if x[3] == 8]
def test(how, home, ch, rnd):
    m.reset(); m.cmd("ch", home); p.ch(ch)
    if how == "tuned": m.tune(f(ch))
    m.cmd("j", 3, 11); p.clear(); bad = send8266(m, 50, 2500); time.sleep(.02); d = p.frames()[0]; rx(); p.send(50, 2500, 11); time.sleep(.02); r = rx()
    O.append(dict(how=how, home=home, ch=ch, round=rnd, tx=len(d), sent=50 - bad, tx_rssi=round(float(d[:, 2].mean()), 1) if len(d) else None, rx=len(r), rx_rssi=round(float(np.mean(r)), 1) if r else None)); print({k: v for k, v in O[-1].items() if k != "round"}, flush=True)
T = [("normal", c, c) for c in (1, 6, 11, 13)] + [("tuned", 1, c) for c in (6, 11, 13)] + [("tuned", 11, c) for c in (1, 6)] + [("control", 1, 6), ("control", 11, 1)]
for rnd in range(2):
    for i in np.random.default_rng(rnd).permutation(len(T)): test(*T[i], rnd)
m.reset(); json.dump(O, open("../captures/exp132.json", "w"))
