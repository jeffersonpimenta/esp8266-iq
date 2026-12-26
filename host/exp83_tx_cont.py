"""tx_cont_en(): the factory's continuous transmitter. On top of the known transmit path, short bursts on channel 11, HackRF listens."""
import json
from tx import *
from hackrf import HackRF
m = Mon(); m.reset(); O = []
with HackRF(fs=8e6, bw=7000000) as h:
    for rnd in range(2):
        for cont in (0, 1):
            for tone in (0, 1):
                m.reset(); m.cmd("ch", 11)
                with Tone(m, 16, 40, 0, bool(tone)):
                    if cont: m.call("tx_cont_en")
                    r = [hex(m.rd(0x60000594 + 4 * i)) for i in range(3)]; x = h.rx(2462e6 - 1e6, 400000, lna=16, vga=10)
                f, S = psd(x, 8e6); p = peaks(f, S, 3); O.append(dict(round=rnd, tx_cont=cont, tone=tone, regs=r, median=round(float(np.median(S)), 1), peaks=[(round(float(a / 1e3) - 1000), round(float(b), 1)) for a, b in p])); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp83.json", "w"))
