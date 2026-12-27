"""Delay of the ESP32-S3 loopback without ambiguity (steps of 156 kHz), and whether the tone leaves the chip: the ESP8266 listens."""
import json
from s3loop import *
from rfmon import *
from loopback import iq, ADC
p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); O = {}
def hear():
    """strongest level (dB) near +2.5 MHz minus the boards' offset, over the median; median of 9 captures"""
    r = []
    for _ in range(9): d, fs = m.cap(ADC, 2048); x = iq(d); x = x - x.mean(); S = 20 * np.log10(abs(np.fft.fft(x * np.blackman(2048))) + 1e-9); g = np.fft.fftfreq(2048, 1 / fs); r.append(S[abs(g - 2.533e6) < 6e4].max() - np.median(S))
    return round(float(np.median(r)), 1)
try:
    O["hear_off"] = hear(); clean(p, 11); F = np.r_[np.arange(-40, 0), np.arange(1, 41)]; H = np.array([one(p, abs(int(f)), 40)[0] if f > 0 else one(p, int(f), 40)[0] for f in F]); f = F * 156250.
    t = np.arange(-3.2e-6, 3.2e-6, 2e-9); D = np.array([abs((H / abs(H) * np.exp(2j * np.pi * f * u)).mean()) for u in t]); i = int(D.argmax()); far = abs(t - t[i]) > 3e-7; O["delay_ns"] = float(t[i] * 1e9); print("delay %.0f ns, fit %.4f, next best %.3f" % (t[i] * 1e9, D[i], D[far].max())); O["H"] = [[z.real, z.imag] for z in H]
    for a in (0, 40): one(p, 16, a); O[f"hear_loop_{a}"] = hear()
    end(p); O["hear_end"] = hear(); p.ch(1); p.ch(11); p.call("phy_txtone_start", 2462, 0, 8); p.wr(T1S3, 1 << 29 | 1 << 18 | (-40 & 0xff) << 10 | 16); O["hear_transmitter_40"] = hear(); print({k: v for k, v in O.items() if k != "H"})
finally: off(p); p.call("phy_txtone_stop"); p.reset(); m.reset(); print("end", hex(p.rd(T1S3)))
json.dump(O, open("../captures/exp163.json", "w"))
