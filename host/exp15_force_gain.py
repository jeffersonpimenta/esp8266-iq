"""0x60009b00 = index << 24 with bit 23 clear: does it hold any gain index, with good SNR?"""
import json
from exp13_gain_index import *
GF = 0x60009b00
def force(m, i): m.wr(GF, (m.rd(GF) & 0x7fffff) | i << 24)          # bit 23 clear: forced
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); R = {"index": {}, "lin": {}, "agc": hex(m.rd(GF))}; print("default", R["agc"])
    with HackRF() as h:
        h.tx(2438.5e6, gain=26); time.sleep(.2)
        for i in list(range(0, 88, 4)) + [0x31]:
            force(m, i); time.sleep(.005); s = [shot(m) for _ in range(6)]; L = np.array([x[0] for x in s]); R["index"][i] = s
            print(f"index {i:3} seen {sorted({x[2] for x in s})} share {min(x[3] for x in s):.2f} tone {np.median(L):6.1f} spread {np.ptp(L):4.1f} floor {np.median([x[1] for x in s]):6.1f}", flush=True)
        for i in (0x31, 0x40):
            force(m, i); R["lin"][i] = {}
            for g in (0, 5, 10, 15, 20, 25, 30, 35):
                h.gain(g); time.sleep(.08); s = [shot(m) for _ in range(6)]; L = np.array([x[0] for x in s]); R["lin"][i][g] = s
                print(f"index {i:#x} VGA {g:2}: tone {np.median(L):6.1f} spread {np.ptp(L):4.1f} floor {np.median([x[1] for x in s]):6.1f}", flush=True)
    json.dump(R, open("../captures/exp15.json", "w"))
