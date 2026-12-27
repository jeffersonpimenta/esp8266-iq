"""Does the free AGC of the ESP32-S3 fail when the signal is too strong? Frames against the transmit power of the ESP8266 and the receiver gain, shuffled in every round, channel 11."""
import json, itertools
from peer import *
from rfmon import *
p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); O = []; W = (0, 20, 40, 60, 82); G = (None, 10, 20, 30, 40, 50, 60); A = list(itertools.product(W, G)); t0 = time.time(); rnd = 0
try:
    while time.time() - t0 < 48:
        for i in np.random.default_rng(rnd).permutation(len(A)):
            w, g = A[i]; m.call("system_phy_set_max_tpw", w); p.call("phy_force_rx_gain", int(g is not None), g or 0); p.clear(); b = send8266(m, 10, 1500); time.sleep(.004); d, c = p.frames(); O.append(dict(t=round(time.time() - t0, 2), round=rnd, w=w, g=g, ok=len(np.unique(d[:, 1])) / max(1, 10 - b), rssi=float(np.median(d[:, 2])) if len(d) else None))
        rnd += 1
finally: p.call("phy_force_rx_gain", 0, 0); p.reset(); m.reset(); json.dump(O, open("../captures/exp171.json", "w"))
print("rounds", rnd); print("share received; rows power dBm, columns gain", G)
for w in W: print("%5.1f" % (w / 4), ["%.2f (%s)" % (np.mean([o["ok"] for o in O if (o["w"], o["g"]) == (w, g)]), (lambda v: round(float(np.median(v))) if v else None)([o["rssi"] for o in O if (o["w"], o["g"]) == (w, g) and o["rssi"] is not None])) for g in G])
for r in range(rnd): print("round", r, "free by power", [[o["ok"] for o in O if o["round"] == r and o["g"] is None and o["w"] == w][0] for w in W if [1 for o in O if o["round"] == r and o["g"] is None and o["w"] == w]], "forced 30 at full", [o["ok"] for o in O if o["round"] == r and o["g"] == 30 and o["w"] == 82])
