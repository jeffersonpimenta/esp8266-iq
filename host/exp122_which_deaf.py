"""Which write of tx_cont_en() makes the receiver deaf? The three registers one at a time, with frames both ways and the raw ADC."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); O = []; A, B, C = 0x60000594, 0x60000598, 0x6000059c
ST = dict(none=[], r594=[(A, 0xd80680cc)], r598=[(B, 0x1fffffff)], r59c=[(C, 0x5fffffff)], all3=[(A, 0xd80680cc), (B, 0x1fffffff), (C, 0x5fffffff)], func=None)
def rx8266():
    n = int(m.cmd("o").split()[1]); r = [[int(x) for x in m.s.readline().split()] for _ in range(n)]; return [x[2] for x in r if x[3] == 8]
for rnd in range(2):
    for name in np.random.default_rng(rnd).permutation(list(ST)):
        m.reset(); m.cmd("ch", 11); p.ch(11)
        try:
            if ST[name] is None: m.call("tx_cont_en")
            else:
                for a, v in ST[name]: m.wr(a, v)
            p.clear(); send8266(m, 30, 2500); time.sleep(.02); got = p.frames()[0]; rx8266(); p.send(30, 3000); time.sleep(.02); b = rx8266()
            q = [iq(m.cap(ADC, 1024)[0]) for _ in range(6)]; o = dict(state=str(name), round=rnd, got=len(got), rssi=round(float(got[:, 2].mean()), 1) if len(got) else None, rx_n=len(b), rx=round(float(np.mean(b)), 1) if b else None, adc_std=round(float(np.median([x.std() for x in q])), 1), adc_dc=str(np.round(np.median([x.mean() for x in q]), 1)))
        except Exception as e: o = dict(state=str(name), round=rnd, error=repr(e)[:150])
        O.append(o); print(o, flush=True)
m.reset(); json.dump(O, open("../captures/exp122.json", "w"))
