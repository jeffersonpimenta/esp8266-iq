"""Packet error rate of the on-chip receiver, 50 s per level."""
from exp46_chip_fsk import *
msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; w = wave(msgs); T = len(w) / FS; O = []
m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(0x600005b8, 1 << 18 | 16)
with HackRF(fs=FS, bw=1750000) as h:
    for v in (30, 5):
        m.hold_gain(False); h.stop(); h.tx(2438.25e6 - 51e3, v, w); time.sleep(.1); m.hold_gain(); L, r = listen(m, 50)
        O.append(dict(vga=v, sent=round(150 / T, 1), good=int(r[0]), bad=int(r[1]), late=int(r[2]))); print(O[-1], flush=True)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp47.json", "w"))
