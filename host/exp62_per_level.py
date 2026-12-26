"""Packet errors on the quiet channel 11 for strong signals: is the rest of the loss a matter of level? Interleaved levels, two rounds."""
import json
from exp46_chip_fsk import *
msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; w = wave(msgs); T = len(w) / FS; O = []; SEC = 6
m = Mon(); m.reset()
with HackRF(fs=FS, bw=1750000) as h:
    for rnd in range(2):
        for v in (0, 10, 20, 30):
            m.wr(0x600005b8, 0); m.hold_gain(False); h.stop(); m.cmd("ch", 11); m.wr(0x600005b8, 1 << 18 | 16); h.tx(2462e6 + 1.25e6 - 51e3, v, w); time.sleep(.1); m.hold_gain(); L, r = listen(m, SEC)
            O.append(dict(round=rnd, vga=v, sent=round(3 * SEC / T, 1), good=int(r[0]), bad=int(r[1]), late=int(r[2]))); print(O[-1], flush=True)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp62.json", "w"))
