"""Does the packet loss depend on the gain that hold_gain() happens to freeze? Quiet channel 11, one level, many holds; the gain index is read each time."""
import json, collections
from exp46_chip_fsk import *
msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; w = wave(msgs); T = len(w) / FS; O = []; SEC = 2
def index(m):
    """most frequent gain index in 26:20 of the debug word (mux 0x20), and its share"""
    m.wr(MUX, 0x20); d, _ = m.cap(ADC, 256); m.wr(MUX, 0x22); c = collections.Counter((np.asarray(d) >> 20 & 127).tolist()).most_common(1)[0]; return c[0], c[1] / len(d)
if __name__ == "__main__":
    m = Mon(); m.reset()
    with HackRF(fs=FS, bw=1750000) as h:
        for v in (20, 0):
            m.wr(0x600005b8, 0); m.hold_gain(False); h.stop(); m.cmd("ch", 11); m.wr(0x600005b8, 1 << 18 | 16); h.tx(2462e6 + 1.25e6 - 51e3, v, w); time.sleep(.1)
            for i in range(11):
                m.hold_gain(False); time.sleep(.02 + .0037 * i); m.hold_gain(); g, share = index(m); L, r = listen(m, SEC); p = [int(l.split()[2]) for l in L if l.startswith(b"PKT")]
                O.append(dict(vga=v, gain_index=g, share=share, sent=round(3 * SEC / T, 1), good=int(r[0]), bad=int(r[1]), level_db=float(np.median(p)) if p else None)); print(O[-1], flush=True)
    m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp63.json", "w"))
