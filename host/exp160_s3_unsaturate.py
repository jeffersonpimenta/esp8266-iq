"""Which PBUS word takes the I branch of the ESP32-S3 loopback out of saturation? Mean I, Q with the tone off and the level of the tone, one word at a time and then all pairs of the useful ones."""
import json
from s3loop import *
p = Peer3(); p.reset(); O = []
def look(tag, **k):
    i, q, w = mean(p, 4096); a = one(p, 16, 40, 4096); O.append((tag, i, q, w, float(db(a[0])), float(db(a[1])))); return i, q, w, db(a[0]), db(a[1]) - db(a[0])
try:
    start(p, 11); print("start", np.round(look("start"), 1))
    base = {(4, 1): 0x7f, (5, 1): 0x7f, (0, 1): 0x184, (1, 1): 0x1f9, (1, 2): 0x3f}
    for r, v0 in base.items():
        for v in [0, 0x1ff] + [v0 ^ 1 << b for b in range(9)]:
            p.call(FORCE3, *r, v); x = look(f"{r} {v:#x}")
            if abs(x[0]) < 490: print("free:", r, hex(v), "mean %.0f %.0f power %.0f level %.1f image %.1f" % x, flush=True)
        p.call(FORCE3, *r, v0)
    p.call(LOOPEN, 0); print("loop off", np.round(look("loop off"), 1)); p.call(LOOPEN, 1); p.call("stop_tx_tone", 1); print("tone stopped", np.round(mean(p), 1))
    p.call(TXOFF); print("TX off", np.round(mean(p), 1)); p.call(RXON, 0x3f); print("RX on", np.round(mean(p), 1)); w, l = null(p); print("RX on, nulled", {k: hex(v) for k, v in w.items()}, np.round(l, 1))
finally: end(p); p.reset()
json.dump(O, open("../captures/exp160.json", "w"))
