"""First look at the loopback: tone on and off, switches on and off, two receiver gains. HackRF closed."""
import json
from loopback import *
m = Mon(); O = []
for rnd in range(2):
    for name, kw in (("switches on", {}), ("switches off", dict(switches=False)), ("switches on, low RX gain", dict(rxgain=0x007)), ("switches off, low RX gain", dict(switches=False, rxgain=0x007)), ("ROM loopback gain", dict(loopgain=(0x1ff, 0x185, 0x7e, 6)))):
        try:
            setup(m, **kw); off = look(m, 1.25e6); tone(m, 16, 40); a = look(m, 1.25e6); m.wr(0x600005b8, 1 << 18 | (-(40) & 0xff) << 10 | (-24 & 0x3ff)); b = look(m, -24 * 78125.); O.append(dict(round=rnd, case=name, tone_off=off, tone_1250=a, tone_m1875=b))
        except Exception as e: O.append(dict(round=rnd, case=name, error=repr(e)[:80])); m.s.close(); time.sleep(.3); m = Mon()
        print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp88.json", "w"))
