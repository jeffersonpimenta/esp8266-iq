"""Bits 14:10 of the gain word (not covered by the ROM PBUS function): effect on carrier level and floor."""
from exp23_gain_table import *
DC = (223, 258, 246, 256)
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); R = {}
    with HackRF() as h:
        h.tx(2438e6, gain=20); time.sleep(.2); m.hold_gain(); print("held AGC", look(m)); m.hold_gain(False)
        for lo in (0x008, 0x078):
            for hi in range(32):
                g = hi << 10 | lo; apply(m, g, DC); R[hex(g)] = r = look(m, 5); print(f"{g:#06x} level {r[0]:6.1f}±{r[1]/2:.1f} floor {r[2]:6.1f} snr {r[0]-r[2]:5.1f} DC {r[3]:.0f},{r[4]:.0f}", end="\n" if hi % 2 else "   |   ", flush=True)
    m.reset(); json.dump(R, open("../captures/exp26.json", "w"))
