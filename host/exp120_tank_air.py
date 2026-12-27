"""Analog block 100, register 4 with real Wi-Fi frames, both directions: does it act on the transmitter or on the receiver of the ESP8266?"""
import json
from peer import *
from rfmon import *
RD, WR = 0x40007268, 0x400072d8; V = [0, 4, 8, 9, 10, 11, 12, 13, 15]; p = Peer(); m = Mon(); O = []; rng = np.random.default_rng(3)
def rx8266():
    n = int(m.cmd("o").split()[1]); r = [[int(x) for x in m.s.readline().split()] for _ in range(n)]; return [x[2] for x in r if x[3] == 8]
for ch in (11, 1):
    m.reset(); m.cmd("ch", ch); p.ch(ch); time.sleep(.1); old = m.call(RD, 100, 0, 4) & 255
    for rnd in range(3):
        for v in rng.permutation(V):
            m.call(WR, 100, 0, 4, 0x40 | int(v)); p.clear(); bad = send8266(m, 40, 2500); time.sleep(.02); a = p.frames()[0]; mid = m.call(RD, 100, 0, 4) & 15
            rx8266(); p.send(40, 3000); time.sleep(.02); b = rx8266(); O.append(dict(ch=ch, round=rnd, v=int(v), kept=(mid, m.call(RD, 100, 0, 4) & 15), tx_n=len(a), refused=bad, tx=a[:, 2].tolist(), rx=b))
    m.call(WR, 100, 0, 4, old); print("ch", ch, "factory", hex(old))
    for v in V:
        q = [o for o in O if o["ch"] == ch and o["v"] == v]; f = lambda k: [round(float(np.mean(o[k])), 1) if o[k] else None for o in q]
        print(f"  {v:2d} sent by 8266 {f('tx')} n {[o['tx_n'] for o in q]} | received by 8266 {f('rx')} n {[len(o['rx']) for o in q]} kept {[o['kept'] for o in q]}", flush=True)
m.reset(); json.dump(O, open("../captures/exp120.json", "w"))
