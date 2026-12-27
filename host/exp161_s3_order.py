"""Loopback of the ESP32-S3 built from the working receiver: PBUS receive state, nulled, then the transmit words added; search over the words (1,1), (1,2), (5,1), (4,1)."""
import json, itertools
from s3loop import *
p = Peer3(); p.reset(); O = []
def state(g11, g12, g51, g41, g01=0x184):
    for r, v in (((0, 1), g01), ((1, 1), g11), ((1, 2), g12), ((5, 1), g51), ((4, 1), g41)): p.call(FORCE3, *r, v)
try:
    p.ch(1); p.ch(11); ready(p); p.call(DEBUG); p.call("start_tx_tone_step", 1, 16, 60, 0, 0, 0, 0, 0)
    for loop in (0, 1):
        p.call(LOOPEN, loop)
        for g11, g12, tx in itertools.product((0x189, 0x1f9), (0, 0x10, 0x3f), ((0, 0), (0x7f, 0x7f), (0, 0x7f), (0x1ff, 0x7f))):
            state(g11, g12, *tx); w, l = null(p); a = np.array([one(p, 16, 40, 8192) for _ in range(3)]); b = np.array([one(p, 16, 80, 8192) for _ in range(3)]); lv = db(abs(a[:, 0]).mean()); o = dict(loop=loop, g11=hex(g11), g12=hex(g12), tx51=hex(tx[0]), tx41=hex(tx[1]), dc=[round(v) for v in l[:2]], power=round(l[2]), level40=round(float(lv), 1), drop=round(float(lv - db(abs(b[:, 0]).mean())), 1), image=round(float(db(abs(a[:, 1]).mean()) - lv), 1), spread=round(float(a[:, 0].std() / abs(a[:, 0].mean()) * 100), 1), words=[hex(v) for v in w.values()]); O.append(o)
finally: end(p); p.reset()
json.dump(O, open("../captures/exp161.json", "w"))
for o in sorted(O, key=lambda o: o["image"])[:16]: print(o)
print("loop on, all:"); [print({k: v for k, v in o.items() if k != "words"}) for o in O if o["loop"] and o not in sorted(O, key=lambda o: o["image"])[:16]]
