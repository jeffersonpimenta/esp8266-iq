"""Can the estimator of the ESP32-S3 run without an end? Accumulator a read by the capture command for 1.4 ms at different settings of the control word."""
import json
from s3est import *
p = Peer3(); p.reset(); p.ch(1); p.ch(11); ready(p); p.call("phy_force_rx_gain", 1, 40); O = []
base = p.rd(CT) & 0xfffe0000; print("control as found", hex(p.rd(CT)), "0x60006140", hex(p.rd(0x60006140)))
def moving(ctl, seq):
    """start with the sequence of words, then see 1 ms later whether a still moves; and the done bit"""
    for w in seq: p.wr(CT, w)
    time.sleep(.003); w, fs = p.cap(AC, 16384); d = np.flatnonzero(np.diff(w.astype(np.int64))); done = p.rd(0x60006174) >> 16 & 1; return len(d), (float(d[-1] / fs * 1e6) if len(d) else 0.), done
try:
    for name, c in (("length max", base | 0x7fff << 2), ("length 0", base), ("length 1", base | 4), ("bit 17", base | 1 << 17 | 0x7fff << 2), ("bit 18", base | 1 << 18 | 0x7fff << 2), ("bit 17, length 0", base | 1 << 17), ("bit 18, length 0", base | 1 << 18), ("bits 20:19 = 0", base & ~(3 << 19) | 0x7fff << 2), ("bits 20:19 = 1", base & ~(3 << 19) | 1 << 19 | 0x7fff << 2), ("bits 20:19 = 3", base | 3 << 19 | 0x7fff << 2), ("bits 20:19 = 0, length 0", base & ~(3 << 19))):
        for sn, seq in (("c,1,3", (c, c | 1, c | 3)), ("2,3", (c | 2, c | 3)), ("only 2", (c, c | 2))):
            p.wr(T1S3, 1 << 29 | 1 << 18); r = moving(c, seq); O.append((name, sn, r)); p.wr(CT, base)
            if r[0]: print("RUNS ON:", name, sn, "changes %d, last at %.0f us, done %d" % r, flush=True)
finally: p.call("phy_force_rx_gain", 0, 0); p.wr(CT, base); off(p)
print(len(O), "settings;", {(a, b): r[2] for a, b, r in O[:9]}); json.dump(O, open("../captures/exp153.json", "w"))
