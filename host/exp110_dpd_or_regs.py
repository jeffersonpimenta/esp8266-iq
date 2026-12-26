"""Memory or plain registers? (a) memory contents changed, last write the same; (b) contents the same, registers 5, 6, 27 changed without the write strobe."""
import json
from dpd import *
from hackrf import HackRF
m = Mon(); m.reset(); O = []; A = (0, 32, 64, 96); w = lambda r, v: m.call(0x400072d8, 119, 0, r, v)
def curve(h):
    L = []
    for a in A: m.wr(T1, 1 << 18 | (-a & 0xff) << 10 | 32); L.append(round(tone_level(h, 12000), 1))
    return L
def one(addr, v): w(27, v); w(5, addr >> 4); w(6, addr & 15); w(15, 0x2c); w(15, 0x28)
def case(name, act): act(); O.append((name, curve(h))); print(f"{name:58}", O[-1][1], flush=True)
with HackRF(fs=8e6, bw=7000000) as h:
    m.cmd("ch", 11)
    with Tone(m, 32, 0, 0):
        case("bypass, untouched", lambda: None)
        for v in (0x00, 0x40, 0xff):
            for last in (0x00, 0xff): case(f"(a) memory {v:#04x}, last write {last:#04x} at 0xfff", lambda: (write(m, np.full(4096, v)), one(0xfff, last)))
        write(m, np.full(4096, 0x40))
        for r5 in (0x00, 0x01, 0x10, 0x40, 0x80, 0xc0, 0xff): case(f"(b) memory 0x40, register 5 = {r5:#04x}, no strobe", lambda: w(5, r5))
        w(5, 0xff)
        for r6 in (0, 5, 10, 15): case(f"(b) register 6 = {r6}, no strobe", lambda: w(6, r6))
        for r27 in (0, 0x40, 0x7f, 0x80, 0xc0, 0xff): case(f"(b) register 27 = {r27:#04x}, no strobe", lambda: w(27, r27))
        w(27, 0); w(15, 0x2a)
        for r5 in (0, 0xff): case(f"(c) bypass on, register 5 = {r5:#04x}", lambda: w(5, r5))
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp110.json", "w"))
