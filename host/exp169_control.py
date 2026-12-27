"""Positive control for 802.15.4: the ESP8266 sends a marked frame (O-QPSK has a constant envelope, so the tone generator can do it) on 2460 MHz, low output; the ESP32-S3 catches and decodes it."""
import json, sys
from s3burst import *
from rfmon import *
from tx import *
from loopback import polar_words, FORCE
import zigbee as Z
if __name__ == "__main__":
    p = Peer3(); p.reset(); p.ch(11); m = Mon(); m.reset(); m.cmd("ch", 11); FW = 160e6 / 12; msg = b"\x07\x00IQ66S3"; w = np.zeros(7168, complex); x = Z.modulate(Z.frame(msg), FW); x = x / abs(x).max(); w[:] = 1e-3; w[60:60 + len(x)] = x; O = []
    base = -26; words = polar_words(w, base, clocks=6, delay=.217e-6)
    try:
        for g in (60,):
            tune(p, 2460, g); q = level(p); R = []
            for on in (0, 1):
                D = []
                for i in range(8):
                    if on:
                        with Tone(m, base & 0x3ff, 60, 0): m.call(FORCE, 7, 1, 0x0f); m.load(words); m.s.reset_input_buffer(); m.s.write(b"u 0x600005b8 7168 500\n"); time.sleep(.02); r = wait(p, 2.5 * q[0], 200, extra=1); m.s.readline(); m.wr(0x600005b8, 0)
                        m.cmd("ch", 11)
                    else: r = wait(p, 2.5 * q[0], 200, extra=1)
                    if r: y = r[0]; D.append(Z.decode(y - y.mean(), r[1]))
                good = [z for z in D if z.get("crc")]; o = dict(gain=g, sending=on, captures=len(D), sfd=sum("sfd" in z for z in D), crc=len(good), right=sum(z["psdu"] == msg for z in good), score=round(float(np.median([z["score"] for z in D])), 2) if D else None, cfo=round(float(np.median([z["cfo"] for z in good])) / 1e3, 1) if good else None); O.append(o); print(o, flush=True)
    finally: p.wr(T1S3, 1 << 29); p.call("phy_force_rx_gain", 0, 0); p.reset(); m.reset()
    json.dump(O, open("../captures/exp169_control.json", "w"))
