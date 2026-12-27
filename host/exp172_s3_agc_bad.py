"""Waits for the state in which the free AGC of the ESP32-S3 loses frames, then varies the transmit power of the ESP8266 in that state. Prediction: less power brings the frames back."""
import json
from peer import *
from rfmon import *
p = Peer3(); p.reset(); m = Mon(); m.reset(); p.ch(1); O = []; t0 = time.time(); CH = (11, 6, 13, 1); W = (82, 74, 66, 58, 50, 40, 20, 0)
def rx(w, g=None, n=10):
    m.call("system_phy_set_max_tpw", w); p.call("phy_force_rx_gain", int(g is not None), g or 0); p.clear(); b = send8266(m, n, 1500); time.sleep(.004); d, c = p.frames(); return round(len(np.unique(d[:, 1])) / max(1, n - b), 2), (float(np.median(d[:, 2])) if len(d) else None)
k = polls = bad = 0
try:
    while time.time() - t0 < 85 and bad < 25:
        ch = CH[k % 4]; k += 1; p.ch(ch); m.cmd("ch", ch); time.sleep(.02); polls += 1
        a = rx(82); state = "bad" if a[0] < .3 else "good"
        if state == "bad" or k % 12 == 0:
            bad += state == "bad"; r = {w: rx(w) for w in np.random.default_rng(k).permutation(W).tolist()}; f = {g: rx(82, g) for g in (10, 20, 30, 40, 50, 60)}; e = rx(82); O.append(dict(t=round(time.time() - t0, 1), ch=ch, state=state, power={str(w): r[w] for w in W}, gain={str(g): v for g, v in f.items()}, end=e))
finally: p.call("phy_force_rx_gain", 0, 0); p.reset(); m.reset(); json.dump(O, open("../captures/exp172.json", "w"))
print("polls", polls, "bad", bad)
for s in ("bad", "good"):
    S = [o for o in O if o["state"] == s and (o["end"][0] < .3) == (s == "bad")]
    if S: print(s, len(S), "| free AGC by power dBm", {w / 4: round(float(np.mean([o["power"][str(w)][0] for o in S])), 2) for w in W}, "| full power by forced gain", {g: round(float(np.mean([o["gain"][str(g)][0] for o in S])), 2) for g in (10, 20, 30, 40, 50, 60)}, "| times", [o["t"] for o in S][:30])
