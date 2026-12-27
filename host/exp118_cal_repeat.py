"""Is block 100 register 4 a constant per channel? Value after repeated resets, reads only."""
import json
from loopback import *
m = Mon(); O = []
for i in range(5):
    m.reset(); r = {}
    for ch in (1, 6, 7, 8, 9, 13, 1, 7): m.cmd("ch", ch); time.sleep(.03); r.setdefault(ch, []).append(m.call(0x40007268, 100, 0, 4) & 255)
    O.append(r); print({c: [hex(x) for x in v] for c, v in r.items()}, flush=True)
json.dump(O, open("../captures/exp118.json", "w"))
