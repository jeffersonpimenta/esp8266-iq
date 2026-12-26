"""Selectivity of the on-chip packet receiver. usage: exp51_selectivity.py TAG
A: the packets themselves moved off the channel (they should vanish). B: packets on channel plus a carrier at an offset, stronger by some dB."""
import json, sys
from exp46_chip_fsk import *
tag = sys.argv[1]; msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; w = wave(msgs); T = len(w) / FS; O = []; t = np.arange(len(w)) / FS
m = Mon(); print(m.ping()); m.reset(); m.cmd("ch", 6); m.wr(0x600005b8, 1 << 18 | 16); SEC = 2.4
def run(h, name, x, v):
    m.hold_gain(False); h.stop(); h.tx(2438.25e6 - 51e3, v, x); time.sleep(.05); m.hold_gain(); L, r = listen(m, SEC); O.append(dict(case=name, sent=round(3 * SEC / T, 1), good=int(r[0]), bad=int(r[1]), late=int(r[2]))); print(O[-1], flush=True)
q = lambda f: round(f * len(w) / FS) / len(w) * FS                    # whole cycles in the repeated wave
with HackRF(fs=FS, bw=1750000) as h:
    for d in (0, 20, 40, 80, 120, 160, 200, 400): run(h, f"A {d} kHz", w * np.exp(2j * np.pi * q(d * 1e3) * t), 34)
    for d, db in ((40, 0), (40, 15), (80, 0), (80, 15), (160, 0), (160, 15), (250, 15), (250, 25)):
        a = 10 ** (db / 20); x = (w / .9 + a * np.exp(2j * np.pi * q(d * 1e3) * t)) / (1 + a) * .95; run(h, f"B {d} kHz +{db} dB", x, 38)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open(f"../captures/exp51_{tag}.json", "w"))
