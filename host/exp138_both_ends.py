"""The channel measured by the ESP8266 (raw preambles) and by the ESP32 (its CSI) in opposite directions, on three channels, two rounds."""
import json
from exp137_chip_finds import *
from csi8266 import *
p = Peer(); m = Mon()
def esp32(m, p):
    m.cmd("j", 3, 11); m.call("system_phy_set_max_tpw", 40); p.clear(); send8266(m, 32, 3000); time.sleep(.02); h = np.array([x[4] for x in p.csi() if len(x[4]) == 64]); h = np.fft.fftshift(h, axes=1)[:, 32 + P.K[U]]; r = h[0]
    return np.mean([v * np.exp(-1j * np.angle(np.vdot(r, v))) / np.linalg.norm(v) for v in h], 0)
D = {}
for rnd in (0, 1):
    for ch in (1, 6, 11):
        m.reset(); m.cmd("ch", ch); p.ch(ch); m.s.timeout = 5; a = esp32(m, p); p.s.reset_input_buffer(); p.s.write(b"t 1200 1000 11 100\n"); time.sleep(.05); T, L, X, c = preambles(m, 100, 1100); p.s.timeout = 4; p.s.readline(); D[ch, rnd] = (a, X); print(ch, rnd, "preambles", c, flush=True)
m.reset(); np.savez_compressed("../captures/exp138.npz", **{f"{c}_{r}_{n}": v for (c, r), q in D.items() for n, v in zip(("esp32", "x"), q)})
