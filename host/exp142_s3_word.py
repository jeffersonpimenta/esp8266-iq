"""Does the tone word of the ESP32-S3 (0x60006040) work like the one of the ESP8266 (0x600005b8)? Frequency field, fraction bits, attenuation, second generator."""
import json
from peer import *
from rfmon import *
T1, T2, FR = 0x60006040, 0x60006044, 0x60006050; p = Peer3(); m = Mon(); m.reset(); m.cmd("ch", 11); m.tune(2461); p.ch(11); O = {}; H = 1 << 29
from gain import *
def hear(k=1, n=4096):
    S = 0
    for _ in range(3): f, s = spec(iq(m.cap(ADC, n)[0]), 160e6 / 28); S = S + 10 ** (s / 10)
    S = 10 * np.log10(S / 3); S[abs(f) < 3e4] = -200; o = []
    for _ in range(k): i = int(S.argmax()); o.append((round(f[i] / 1e3, 1), round(float(S[i]), 1))); S[abs(f - f[i]) < 5e4] = -200
    return o if k > 1 else o[0]
w = lambda f, a, on=1: H | on << 18 | (-a & 0xff) << 10 | f & 0x3ff
p.call("phy_txtone_start", 2462, 0, 8); base = p.rd(T1); att0 = -((base >> 10 & 0xff) - 256); print("base", hex(base), "attenuation", att0)
fold = lambda k: (k + 2857.143) % 5714.286 - 2857.143
try:
    O["freq"] = []
    for f in (0, 1, 2, 4, 8, 16, -1, -4, -8): p.wr(T1, w(f, att0)); r = hear(); O["freq"].append((f, *r))
    f0 = O["freq"][0][1]; print("frequency field: shift/step kHz", [(f, r[0], round((r[0] - f0) / f, 2) if f else None) for f, *r in O["freq"]])
    p.wr(T1, w(0, att0)); O["frac"] = []
    for q in range(4): old = p.rd(FR); p.wr(FR, old & ~3 | q); O["frac"].append((q, *hear())); p.wr(FR, old)
    print("fraction bits:", O["frac"]); O["att"] = []
    for a in (0, 20, 40, 60, 80, 100, 120, 127): p.wr(T1, w(4, a)); O["att"].append((a, *hear()))
    print("attenuation:", O["att"]); p.wr(T1, w(8, 80)); p.wr(T2, w(-8, 80) & ~H); O["two"] = hear(3); print("two generators:", O["two"]); p.wr(T2, 0); p.wr(T1, w(0, 0, 0)); O["bit18"] = hear(); print("bit 18 clear:", O["bit18"])
finally: p.call("phy_txtone_stop"); m.reset()
json.dump(O, open("../captures/exp142.json", "w"))
