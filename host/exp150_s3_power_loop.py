"""ESP32-S3: the internal power meter for its own tone, meas_tone_pwr_db(attenuation, frequency, x), and its receiver while it sends (loopback through the estimator)."""
import json
from s3est import *
p = Peer3(); p.reset(); p.ch(1); p.ch(11); O = {}
s16 = lambda v: (v & 0xffff ^ 0x8000) - 0x8000
try:
    p.call("phy_txtone_start", 2462, 0, 8); O["meter"] = {}
    for a in (0, 20, 40, 60, 80, 100, 120): O["meter"][a] = [s16(p.call("meas_tone_pwr_db", a, 64, 20)) for _ in range(4)]
    print("power meter", O["meter"], "tone after", hex(p.rd(T1S3)))
    ready(p); O["loop"] = {}
    for a in (0, 40, 80, 120, None):
        r = []
        for _ in range(7):
            c = p.rd(CT) & 0xfffe0000 | 8192 << 2; p.wr(T1S3, 1 << 29 | (a is not None) << 18 | (-(a or 0) & 0xff) << 10 | 16); p.wr(CT, c); p.wr(CT, c | 1); p.wr(CT, c | 3); x = np.array(p.rd(AC, 4), dtype=np.uint32).astype(np.int32) / 8192; r.append((abs(complex(x[0] + x[3], x[1] - x[2])), abs(complex(x[0] - x[3], x[1] + x[2]))))
        O["loop"][str(a)] = np.median(r, 0).round(2).tolist()
    print("receiver while sending (own tone, image) by attenuation", O["loop"])
finally: off(p); p.call("phy_txtone_stop"); print("end", hex(p.rd(T1S3))); p.reset()
json.dump(O, open("../captures/exp150.json", "w"))
