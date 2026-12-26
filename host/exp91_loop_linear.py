"""Loopback with the DC offset removed: level against attenuation (up to 127, the field is signed), receiver gains, transmit gains, switches."""
import json
from loopback import *
m = Mon(); O = []; A = (20, 40, 60, 80, 90, 100, 110, 120, 127)
for tg in (0x000, 0x1ff):
    for sw in (True, False):
        for rg in (0x000, 0x007, 0x038):
            setup(m, switches=sw, rxgain=rg, txgain=tg); dc = null_dc(m); off = look(m, 1.25e6, 1024); L = []
            for a in A: level(m, 16, a); q = look(m, 1.25e6, 1024); L.append((q[0], round(q[0] - q[1]), round(q[0] - q[2])))
            O.append(dict(txgain=hex(tg), switches=sw, rxgain=hex(rg), dc=dc, off=off, level_image_floor=L)); print(hex(tg), sw, hex(rg), "dc", dc, "off", off, [q[0] for q in L], "image", [q[1] for q in L], "floor", [q[2] for q in L], flush=True)
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp91.json", "w"))
