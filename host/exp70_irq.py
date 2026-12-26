"""Interrupts on or off during reception, interleaved, channel 11: short dips and late reads of the stream, packet loss of the on-chip receiver."""
import json
from exp46_chip_fsk import *
msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; w = wave(msgs); T = len(w) / FS; CYC = 4354; R = 160e6 / CYC; O = []
def listen2(m, sec, irq):
    m.s.reset_input_buffer(); m.s.timeout = sec + 3; m.s.write(f"d {int(sec*1000)} {irq}\n".encode())
    while True:
        l = m.s.readline()
        if l.startswith(b"OK") or not l: return [int(v) for v in l.split()[1:]]
def setup(m, h, v, wv, on): m.wr(0x600005b8, 0); m.hold_gain(False); h.stop(); m.cmd("ch", 11); m.wr(0x600005b8, on); h.tx(2462e6 + 1.25e6 - 51e3, v, wv); time.sleep(.1); m.hold_gain()
if __name__ == "__main__":
    m = Mon(); m.reset(); m.baud(1500000)
    with HackRF(fs=FS, bw=1750000) as h:
        setup(m, h, 20, None, 0)
        for i in range(6):
            x, r = m.stream(1.25e6, R, 2, 9, irq=i % 2 == 0); a = abs(x); a = a / np.median(a); k = np.flatnonzero(a < .7); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1) if len(k) else []
            O.append(dict(test="stream", irq=i % 2 == 0, late=r[0], short=sum(len(q) < 5 for q in e), long=sum(len(q) >= 5 for q in e))); print(O[-1], flush=True)
        for i in range(12):
            if i % 2 == 0: setup(m, h, 20, w, 1 << 18 | 16)
            g = listen2(m, 3, int((i + i // 2) % 2 == 0)); O.append(dict(test="packets", irq=(i + i // 2) % 2 == 0, good=g[0], bad=g[1], late=g[2])); print(O[-1], flush=True)
    m.wr(0x600005b8, 0); m.reset(); print(m.ping()); json.dump(O, open("../captures/exp70.json", "w"))
    for q in (True, False): L = [o for o in O if o["test"] == "packets" and o["irq"] == q]; print("interrupts", "on " if q else "off", "bad", sum(o["bad"] for o in L), "of", sum(o["bad"] + o["good"] for o in L))
