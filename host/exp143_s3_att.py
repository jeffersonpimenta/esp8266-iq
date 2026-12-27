"""Attenuation field of the ESP32-S3 tone word with a fixed receiver gain, up and down; and how fast the word can be written."""
import json
from peer import *
from rfmon import *
import gain
T1 = 0x60006040; p = Peer3(); m = Mon(); m.reset(); m.cmd("ch", 11); m.tune(2461); p.ch(11); O = {}; H = 1 << 29
def lev(fk):
    x = iq(m.cap(ADC, 2048)[0]); x = x - x.mean(); n = np.arange(2048); w = np.blackman(2048); return max(20 * np.log10(abs(np.sum(x * w * np.exp(-2j * np.pi * (fk + d) * 1e3 * n * 28 / 160e6))) / w.sum() / 512 + 1e-9) for d in np.arange(-3, 3.1, .5)), abs(x).max()
w = lambda f, a: H | 1 << 18 | (-a & 0xff) << 10 | f & 0x3ff
dc = gain.calibrate(m); print("dc", dc)
p.call("phy_txtone_start", 2462, 0, 8)
try:
    for g in (0x7008, 0x3008, 0x1008, 0x0008):
        gain.set_gain(m, g, dc, 11); m.tune(2461); time.sleep(.05); p.wr(T1, w(4, 0)); a = lev(1654); print("gain", hex(g), "level %.1f max %.0f" % a)
        if a[1] < 300: break
    A = list(range(0, 128, 12)); R = {a: [] for a in A}
    for q in (A, A[::-1]):
        for a in q: p.wr(T1, w(4, a)); R[a].append(round(float(lev(1654)[0]), 1))
    print("attenuation: level", R); O["att"] = R; O["gain"] = g
    k = p.play(T1, [w(4, 0)] * 8000); print("word period ns", k * 1e9 / 240); O["ns"] = k * 1e9 / 240
finally: p.call("phy_txtone_stop"); m.reset()
json.dump(O, open("../captures/exp143.json", "w"))
