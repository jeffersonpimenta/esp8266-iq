"""A weaker loopback, so that the whole range of the attenuator is linear: transmit chain partly off, analog scale, receiver front end."""
import json
from loopback import *
m = Mon(); O = []; A = (0, 20, 40, 60, 80, 100, 120)
def run(name, act, **kw):
    global m
    try:
        setup(m, rxgain=0, **kw); act(); dc = null_dc(m); L = []
        for a in A: level(m, 16, a); L.append(look(m, 1.25e6, 1024))
        r = dict(case=name, dc=dc, level=[q[0] for q in L], image=[round(q[0] - q[1]) for q in L], floor=[round(q[0] - q[2]) for q in L])
    except Exception as e: r = dict(case=name, error=repr(e)[:80]); m.s.close(); time.sleep(.3); m = Mon()
    O.append(r); print(r, flush=True)
run("reference", lambda: None)
run("transmit chain off (400076fc)", lambda: m.call(0x400076fc))
run("low gain transmit (400077a0)", lambda: m.call(0x400077a0))
for v in (0, 32, 60, 63): run(f"analog scale argument {v}", lambda: m.call(0x4000678c, v))
for v in (0x180, 0x104, 0x084, 0x004): run(f"PBUS (2,1) = {v:#x}", lambda: m.call(FORCE, 2, 1, v))
for v in (0x4, 0x2, 0x0): run(f"PBUS (3,2) = {v:#x}", lambda: m.call(FORCE, 3, 2, v))
for v in (0x0, 0x1ff): run(f"PBUS (7,1) = {v:#x}", lambda: m.call(FORCE, 7, 1, v))
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp92.json", "w"))
