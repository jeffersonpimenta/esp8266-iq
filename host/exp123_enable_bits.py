"""Single bits of the enable words found with tx_cont_en(): 0x60000594 bits 20 and 21 (cleared), 0x60000598 every bit that the function sets. Frames both ways and the raw ADC."""
import json, sys
from peer import *
from rfmon import *
p = Peer(); m = Mon(); O = []; A, B = 0x60000594, 0x60000598; rnd = int(sys.argv[1])
T = [("none", None, 0)] + [("594 clear", A, 1 << 20), ("594 clear", A, 1 << 21)] + [("598 set", B, 1 << i) for i in range(29) if (0x1fffffff & ~0x119f4047) >> i & 1]
def rx8266():
    n = int(m.cmd("o").split()[1]); r = [[int(x) for x in m.s.readline().split()] for _ in range(n)]; return [x[2] for x in r if x[3] == 8]
m.reset(); m.cmd("ch", 11); p.ch(11); fresh = True
for i in np.random.default_rng(rnd).permutation(len(T)):
    name, a, b = T[i]; o = dict(what=name, bit=b.bit_length() - 1, round=rnd)
    try:
        if a: old = m.rd(a); m.wr(a, old & ~b if a == A else old | b)
        p.clear(); send8266(m, 15, 2500); time.sleep(.02); got = p.frames()[0]; rx8266(); p.send(15, 3000); time.sleep(.02); r = rx8266(); q = [iq(m.cap(ADC, 512)[0]) for _ in range(4)]
        o.update(got=len(got), rssi=round(float(got[:, 2].mean()), 1) if len(got) else None, rx_n=len(r), rx=round(float(np.mean(r)), 1) if r else None, std=round(float(np.median([x.std() for x in q])), 1), dc=str(np.round(np.median([x.mean() for x in q]))))
        if a: m.wr(a, old)
        if len(got) < 14 or len(r) < 14: m.reset(); m.cmd("ch", 11)
    except Exception as e: o["error"] = repr(e)[:120]; m.reset(); m.cmd("ch", 11)
    O.append(o)
m.reset(); json.dump(O, open(f"../captures/exp123_{rnd}.json", "w"))
for o in sorted(O, key=lambda o: (o["what"], o["bit"])): print({k: v for k, v in o.items() if k != "round"})
