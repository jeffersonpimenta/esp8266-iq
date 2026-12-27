"""First link between the two boards: loss and level of marked frames, with a silent control before and after."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); m.reset(); O = []; print(p.ping(), "|", m.ping())
for ch in (1, 7, 8, 13, 11, 6):
    m.cmd("ch", ch); p.ch(ch); p.clear(); time.sleep(.5); quiet = p.frames()[1]
    p.clear(); bad = send8266(m, 200, 3000); time.sleep(.05); d, c = p.frames(); got = len(np.unique(d[:, 1])); rs = d[:, 2] if len(d) else np.array([np.nan])
    O.append(dict(ch=ch, refused=bad, got=got, rssi=[float(np.median(rs)), float(rs.std())], noise=float(np.median(d[:, 3])) if len(d) else None, counts=c, quiet=quiet, rate=sorted({(int(a), int(b)) for a, b in d[:, 4:6]}))); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp119.json", "w"))
