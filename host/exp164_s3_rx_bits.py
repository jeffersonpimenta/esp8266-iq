"""Which register bits of the ESP32-S3 radio stop its reception? Receive only: each nonzero word of the front end block is set to 0 for 12 marked frames and put back; then the single bits of those that matter."""
import json, sys
from peer import *
from rfmon import *
T0 = time.time(); p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); O = dict(words={}, bits={}, sticky=[])
def got(n=12): p.clear(); send8266(m, n, 1500); time.sleep(.004); return len(np.unique(p.frames()[0][:, 1])) / n
def recover():
    if got() > .7: return False
    p.ch(1); p.ch(11)
    if got() > .7: return True
    p.reset(); p.ch(1); p.ch(11); return True
try:
    print("reference", [got() for _ in range(5)]); A = []
    for b in range(0x60006000, 0x60006400, 0x80): v = p.rd(b, 32); A += [(b + 4 * i, x) for i, x in enumerate(v) if x]
    print(len(A), "nonzero words"); hit = []
    for a, v in A:
        if time.time() - T0 > 50: print("stopped at", hex(a)); break
        p.wr(a, 0); g = got()
        p.wr(a, v)
        if g < .5:
            s = recover(); O["words"][hex(a)] = [hex(v), g, s]; hit.append((a, v))
            if s: O["sticky"].append(hex(a))
    print("words that matter", O["words"], flush=True)
    for a, v in hit:
        r = []
        for b in range(32):
            if v >> b & 1 and time.time() - T0 < 95:
                p.wr(a, v & ~(1 << b)); g = got(); p.wr(a, v)
                if g < .5: r.append((b, g, recover()))
        O["bits"][hex(a)] = r; print(hex(a), hex(v), "bits that stop it when cleared:", r, flush=True)
finally: p.reset(); m.reset(); json.dump(O, open("../captures/exp164.json", "w"))
print("%.0f s" % (time.time() - T0))
