"""The hidden tone function of the ESP32-S3, heard by the raw receiver of the ESP8266 (tuned 1 MHz lower). Short; control before and after."""
import json
from peer import *
from rfmon import *
p = Peer3(); m = Mon(); m.reset(); m.cmd("ch", 11); m.tune(2461); p.ch(11); O = []
def hear():
    S = 0
    for _ in range(4): f, s = spec(iq(m.cap(ADC, 4096)[0]), 160e6 / 28); S = S + 10 ** (s / 10)
    S = 10 * np.log10(S / 4); S[abs(f) < 3e4] = -200; i = int(S.argmax()); return round(f[i] / 1e3, 1), round(float(S[i]), 1), round(float(np.median(S)), 1)
def show(n): r = hear(); g = [hex(x) for x in p.rd(0x60006040, 5)]; O.append((n, r, g)); print(f"{n:28s} peak {r[0]:8.1f} kHz {r[1]:6.1f} dBFS median {r[2]:6.1f}  regs", g, flush=True)
show("off")
try:
    for a in ((2462, 0, 8), (2462, 200, 8), (2462, 0, 40)): p.call("phy_txtone_start", *a); show(f"phy_txtone_start{a}"); p.call("phy_txtone_stop"); show("stopped")
finally: m.reset()
json.dump(O, open("../captures/exp141.json", "w")); print(p.ping())
