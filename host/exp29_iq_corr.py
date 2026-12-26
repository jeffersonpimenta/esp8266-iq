"""Bits 12:2 of the second gain table word: do they change the image rejection? Interleaved with the value 0 as control."""
import json
from gain import *
from exp23_gain_table import *
W = 0x7008
def img(m, n=5):
    r = []
    for _ in range(n):
        d, fs = m.cap(ADC, 2048); f, S = spec(iq(d), fs); near = lambda t: S[abs(f - t) < 3e4].max()
        k = f[abs(f - 1.05e6) < 4e4][S[abs(f - 1.05e6) < 4e4].argmax()]; r.append((near(k), near(k) - near(-k), np.median(S)))
    r = np.array(r); return [round(float(v), 1) for v in (np.median(r[:, 0]), np.median(r[:, 1]), np.ptp(r[:, 1]), np.median(r[:, 2]))]
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); dc = calibrate(m); R = {"dc": dc, "pts": []}; t = time.time()
    with HackRF() as h:
        h.tx(2438e6, gain=38); time.sleep(.2)
        for c in (0, 1, 2, 4, 8, 16, 0, 31, 32, 64, 128, 256, 0, 512, 1024, 0x7e0, 0x7ff, 0x3ff, 0):
            apply(m, W, dc, iqc=c); r = img(m); R["pts"].append((c, *r)); print(f"iqc {c:#05x} level {r[0]} image rejection {r[1]} (spread {r[2]}) floor {r[3]}", flush=True)
        h.stop(); print("off", img(m), round(time.time() - t), "s")
    m.reset(); json.dump(R, open("../captures/exp29.json", "w"))
