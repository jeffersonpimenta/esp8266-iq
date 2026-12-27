"""Was each rate really used? Air time from the header that the ESP8266 received, for 1000 byte frames; and what arrives for the HT rates."""
import json, collections
from peer import *
from rfmon import *
p = Peer(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); O = {}
def raw():
    n = int(m.cmd("o").split()[1]); return [[int(x) for x in m.s.readline().split()] for _ in range(n)]
for k, r in (("none", None), ("1M", 0), ("2M", 1), ("5.5M", 2), ("11M", 3), ("6M", 11), ("9M", 15), ("12M", 10), ("18M", 14), ("24M", 9), ("36M", 13), ("48M", 8), ("54M", 12), ("MCS0", 16), ("MCS3", 19), ("MCS7", 23)):
    raw(); bad = p.send(30, 11000, r, 1000) if r is not None else time.sleep(.35); time.sleep(.02); q = raw()
    c = collections.Counter((x[3], x[1]) for x in q).most_common(3); us = c[0][0][1] if c else 0; O[k] = [str(c), bad]
    print(k, "refused", bad, "(type, air us): count", c, "-> about %.1f Mbit/s" % (8 * 1004 / (us - (192 if us > 0 and k in ("1M", "2M", "5.5M", "11M") else 20))) if us > 192 or us > 20 else "", flush=True)
m.reset(); json.dump(O, open("../captures/exp125.json", "w"))
