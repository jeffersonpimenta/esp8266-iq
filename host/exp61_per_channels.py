"""Packet error rate of the on-chip receiver against level, on channels 6 and 11. Below VGA 0 dB the wave itself is scaled down."""
import json
from exp46_chip_fsk import *
msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; w = wave(msgs); T = len(w) / FS; O = []; SEC = 6
m = Mon(); m.reset()
with HackRF(fs=FS, bw=1750000) as h:
    for v, a in ((20, 1), (0, 1), (0, .5), (0, .25)):
        for ch in (6, 11):
            m.wr(0x600005b8, 0); m.hold_gain(False); h.stop(); m.cmd("ch", ch); m.wr(0x600005b8, 1 << 18 | 16); h.tx(2407e6 + 5e6 * ch + 1.25e6 - 51e3, v, w * a); time.sleep(.1); m.hold_gain(); L, r = listen(m, SEC)
            O.append(dict(ch=ch, db=round(v + 20 * np.log10(a), 1), sent=round(3 * SEC / T, 1), good=int(r[0]), bad=int(r[1]), late=int(r[2]))); print(O[-1], flush=True)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp61.json", "w"))
