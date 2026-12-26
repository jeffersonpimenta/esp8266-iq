"""Do these single-bit changes hold the RX gain?  Tone level against HackRF level; a held gain gives slope 1."""
import json
from exp13_gain_index import *
C = {"agc": None, "9a2c.21": (0x60009a2c, 21), "9a64.4": (0x60009a64, 4), "9b08.27": (0x60009b08, 27)}
if __name__ == "__main__":
    m = Mon(); R = {}
    with HackRF() as h:
        h.tx(2438.5e6, gain=20)
        for n, c in C.items():
            m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); R[n] = {}
            if c: m.wr(c[0], m.rd(c[0]) ^ 1 << c[1])
            for g in range(0, 41, 5):
                h.gain(g); time.sleep(.06); R[n][g] = [shot(m, 1024) for _ in range(8)]
            print(f"{n:8}", " ".join(f"{g}:{np.median([x[0] for x in s]):.1f}±{np.ptp([x[0] for x in s])/2:.1f}/f{np.median([x[1] for x in s]):.0f}/{'+'.join(hex(i) for i in sorted({x[2] for x in s}))}" for g, s in R[n].items()), flush=True)
    m.reset(); m.cmd("ch", 6); print("ctrl 9a68", hex(m.rd(0x60009a68)))
    for ctl in (None, 30, 0x1e0): 
        if ctl is not None: m.wr(0x60009a68, ctl)
        print("table read, ctrl", ctl, [hex(x) for x in m.rd(0x60009e00 + 0x2c * 4, 8)])
    json.dump(R, open("../captures/exp16.json", "w"))
