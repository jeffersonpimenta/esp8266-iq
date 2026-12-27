"""Effect of each offset word of the ESP32-S3 on the mean of I and Q, then nulling, then linearity and image of the loopback."""
import json
from s3loop import *
p = Peer3(); p.reset(); O = {}
try:
    for words in ((0x7f, 0x184, 0x3f), (0x7f, 0x184, 0)):
        start(p, 11, words); print("words", words, "mean I, Q, power", np.round(mean(p), 1), [hex(p.call(0x40005df0, b, r)) for b, r in ((2, 1), (3, 1), (2, 2), (3, 2))])
        for r in ((2, 1), (3, 1), (2, 2), (3, 2)):
            for q in ((2, 1), (3, 1), (2, 2), (3, 2)): p.call(FORCE3, *q, 0x100)
            print("  word", r, {hex(v): np.round((p.call(FORCE3, *r, v), mean(p))[1][:2], 1).tolist() for v in (0, 0x80, 0xc0, 0x100, 0x140, 0x180, 0x1ff)}, flush=True)
        w, left = null(p); print("  nulled", {str(k): hex(v) for k, v in w.items()}, "left", np.round(left, 2)); r = {}
        for a in (0, 20, 40, 60, 80, 100, 120):
            z = np.array([one(p, 16, a) for _ in range(7)]); r[a] = [round(float(db(z[:, 0].mean())), 1), round(float(z[:, 0].std() / abs(z[:, 0].mean()) * 100), 2), round(float(db(z[:, 1].mean()) - db(z[:, 0].mean())), 1)]
        O[str(words)] = [{str(k): v for k, v in w.items()}, left, r]; print("  [level dB, spread %, image dB]", r, flush=True)
finally: end(p); p.reset()
json.dump(O, open("../captures/exp159.json", "w"))
