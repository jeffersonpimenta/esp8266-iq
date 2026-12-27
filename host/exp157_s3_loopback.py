"""Does the ESP32-S3 hear its own tone in PBUS debug mode? Estimator against the tone generator that also feeds the transmitter; words of rom_set_loopback_gain swept."""
import json, itertools
from s3est import *
DEBUG, WORK, LOOPGAIN, LOOPEN, RXON, TXOFF, RXOFF = 0x40005dcc, 0x40005e2c, 0x40005ef8, 0x40005da8, 0x40005e44, 0x40005e50, 0x40005e38
def one(p, f, att, n=8192, on=1):
    """estimator over n samples; the tone at f steps goes to the transmitter with attenuation att"""
    p.wr(T1S3, 1 << 29 | on << 18 | (-att & 0xff) << 10 | f & 0x3ff); c = p.rd(CT) & 0xfffe0000 | n << 2; p.wr(CT, c); p.wr(CT, c | 1); p.wr(CT, c | 3)
    for _ in range(20):
        if p.rd(0x60006174) >> 16 & 1: break
    a, b, c2, d = (np.array(p.rd(AC, 4), dtype=np.uint32).astype(np.int32) / n).tolist(); return complex(a + d, b - c2), complex(a - d, b + c2)
def end(p): off(p); p.call("stop_tx_tone", 1); p.call(LOOPEN, 0); p.call(TXOFF); p.call(RXOFF); p.call(WORK); p.wr(T1S3, 1 << 29)
if __name__ == "__main__":
    p = Peer3(); p.reset(); p.ch(1); p.ch(11); O = []; ready(p)
    try:
        for loop in (0, 1):
            p.call(DEBUG); p.call(LOOPEN, loop)
            for tx, rx, g in itertools.product((0x00, 0x7f, 0x1ff), (0x184, 0x1ff, 0x1c4), (0, 0x3f, 0x1ff)):
                p.call(LOOPGAIN, tx, rx, g); p.call("start_tx_tone_step", 1, 16, 40, 0, 0, 0, 0, 0)
                hi = np.median([abs(one(p, 16, 40)[0]) for _ in range(3)]); lo = np.median([abs(one(p, 16, 80)[0]) for _ in range(3)]); O.append((loop, tx, rx, g, float(hi), float(lo)))
            p.call(LOOPEN, 0); p.call(WORK)
    finally: end(p); print("end", hex(p.rd(T1S3)), p.cmd("p") if hasattr(p, "cmd") else ""); p.reset()
    json.dump(O, open("../captures/exp157.json", "w")); O.sort(key=lambda o: -o[4])
    for o in O[:14] + O[-4:]: print("loop %d tx %#x rx %#x gain %#x: level at att 40 %.2f, att 80 %.2f, drop %.1f dB" % (*o, 20 * np.log10(o[4] / max(o[5], 1e-3))))
