"""Which of the steps of exp82 stops reception? Frames per 1.5 s on channel 3 before and after each single step, reset in between."""
import json, collections
from rfmon import *
from wifilog import frames
m = Mon(); O = []
def count(m, s=1.5): frames(m); time.sleep(s); return frames(m)[3]
for name, act in (("read 0x60009800", lambda: m.rd(0x60009800)), ("phy_get_bb_evm", lambda: m.call("phy_get_bb_evm")), ("phy_get_bb_freqoffset", lambda: m.call("phy_get_bb_freqoffset")),
                  ("0x600098dc |= 15", lambda: m.wr(0x600098dc, m.rd(0x600098dc) | 15)), ("0x60000d48 pulse", lambda: (m.wr(0x60000d48, m.rd(0x60000d48) | 1), m.wr(0x60000d48, m.rd(0x60000d48) & ~1)))):
    m.reset(); m.cmd("ch", 3); d0 = m.rd(0x60009d74); a0 = m.rd(0x600098dc); b = count(m); act(); a = count(m); O.append(dict(step=name, before=b, after=a, x9d74=[hex(d0), hex(m.rd(0x60009d74))], x98dc=[hex(a0), hex(m.rd(0x600098dc))])); print(O[-1], flush=True)
m.reset(); m.cmd("ch", 3); L = []; t = time.time(); frames(m)
while time.time() - t < 12:                                                 # plain reads only
    v = m.rd(0x60009800); k = frames(m)[0]
    if k: L.append((v, k[-1][3], k[-1][4], k[-1][2], len(k)))
print("polls with frames", len(L), "| word by source (beacons):")
for s in sorted({q[2] for q in L}): c = collections.Counter(((q[0] >> 8 & 255) ^ 128) - 128 for q in L if q[2] == s); e = [q[0] >> 16 & 0x1fff for q in L if q[2] == s]; print("  source", s, "offset codes", c.most_common(6), "evm field", np.percentile(e, (10, 50, 90)).tolist())
m.reset(); json.dump(dict(steps=O, reads=[[hex(q[0])] + list(q[1:]) for q in L]), open("../captures/exp84.json", "w"))
